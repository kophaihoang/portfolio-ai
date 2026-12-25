import json
from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import agent
import api
import booking
from booking import BookingError

NOW = datetime(2026, 12, 24, 10, 30)  # Thứ Năm
MON = "2026-12-28"
OK = dict(day=MON, time="10:00", name="Chị Lan", phone="0912 345 678", service="cắt tóc")


@pytest.fixture
def con(tmp_path):
    connection = booking.connect(tmp_path / "b.db")
    yield connection
    connection.close()


# ---- luật đặt lịch -------------------------------------------------------

def test_ca_trong_theo_ngay_va_gio(con):
    assert booking.available_slots(con, MON, NOW) == booking.SLOTS
    assert booking.available_slots(con, "2026-12-24", NOW)[0] == "11:00"  # hôm nay: bỏ giờ đã qua
    for bad in ("2026-12-27", "2026-12-23", "28/12/2026", "20261228"):  # Chủ nhật, đã qua, sai định dạng
        with pytest.raises(BookingError):
            booking.available_slots(con, bad, NOW)


def test_dat_lich_roi_ca_do_het_trong(con):
    made = booking.book(con, **OK, now=NOW)
    assert made["booking_id"] == 1 and "10:00" not in booking.available_slots(con, MON, NOW)


def test_ten_dich_vu_viet_hoa_hoac_dau_to_hop_van_nhan(con):
    import unicodedata
    made = booking.book(con, **{**OK, "service": unicodedata.normalize("NFD", " Cắt Tóc ")}, now=NOW)
    assert made["service"] == "cắt tóc"


def test_khong_dat_trung_ca(con):
    booking.book(con, **OK, now=NOW)
    with pytest.raises(BookingError, match="đã có người đặt"):
        booking.book(con, **{**OK, "name": "Anh Nam", "phone": "0987654321"}, now=NOW)
    assert con.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 1


@pytest.mark.parametrize("same_day", ["20261228", "2026-W53-1", "2026-12-28T00:00"])
def test_khong_dat_trung_bang_cach_viet_ngay_khac(con, same_day):
    booking.book(con, **OK, now=NOW)
    with pytest.raises(BookingError):
        booking.book(con, **{**OK, "day": same_day, "phone": "0987654321"}, now=NOW)
    assert con.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 1


@pytest.mark.parametrize("raw, expected", [
    ("+84 912-345-678", "0912345678"), ("0084912345678", "0912345678"), ("+84 (0) 912 345 678", "0912345678"),
    ("0912.345.678", "0912345678"), ("09\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668", None),
    ("12345", None), ("0212345678", None),
])
def test_chuan_hoa_so_dien_thoai(raw, expected):
    assert booking.normalize_phone(raw) == expected


def test_dat_bang_so_quoc_te_huy_bang_so_noi_dia(con):
    made = booking.book(con, **{**OK, "phone": "+84912345678"}, now=NOW)
    assert booking.cancel(con, made["booking_id"], "0912 345 678") == {"cancelled": made["booking_id"]}


@pytest.mark.parametrize("field, value", [
    ("time", "08:00"), ("time", "10:30"), ("phone", "12345"), ("name", "  "), ("name", "x" * 101),
    ("service", "massage"),
    ("day", "2026-12-27"),
])
def test_tu_choi_thong_tin_sai(con, field, value):
    with pytest.raises(BookingError):
        booking.book(con, **{**OK, field: value}, now=NOW)


def test_khong_dat_gio_da_qua_trong_hom_nay(con):
    with pytest.raises(BookingError):
        booking.book(con, **{**OK, "day": "2026-12-24", "time": "09:00"}, now=NOW)


def test_huy_phai_dung_so_dien_thoai(con):
    made = booking.book(con, **OK, now=NOW)
    with pytest.raises(BookingError):
        booking.cancel(con, made["booking_id"], "0999999999")
    assert booking.cancel(con, made["booking_id"], "0912345678") == {"cancelled": 1}
    assert "10:00" in booking.available_slots(con, MON, NOW)


# ---- vòng lặp agent (client giả, không gọi API thật) ----------------------

def _msg(stop_reason, *blocks):
    usage = SimpleNamespace(input_tokens=10, output_tokens=5)
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks), usage=usage)


def _tool(id_, tool, /, **args):
    return SimpleNamespace(type="tool_use", id=id_, name=tool, input=args)


def _text(text):
    return SimpleNamespace(type="text", text=text)


class FakeClient:
    def __init__(self, *scripted):
        self.scripted, self.requests = list(scripted), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.scripted.pop(0)


def test_agent_goi_tool_roi_tra_loi(con):
    client = FakeClient(
        _msg("tool_use", _tool("t1", "available_slots", day=MON)),
        _msg("tool_use", _tool("t2", "book", **OK)),
        _msg("end_turn", _text("Em đã đặt lịch 10:00 thứ Hai cho chị Lan ạ.")),
    )
    messages = [{"role": "user", "content": "Đặt giúp chị cắt tóc 10h sáng thứ Hai"}]
    traced = []
    text = agent.reply(client, con, messages, now=NOW, trace=traced.append)

    assert text.startswith("Em đã đặt lịch")
    assert con.execute("SELECT name, time FROM bookings").fetchone()["time"] == "10:00"
    assert len(traced) == 3
    # Kết quả tool gửi lại đúng id, và ngày hôm nay nằm trong system prompt.
    first_result = client.requests[1]["messages"][-1]["content"][0]
    assert first_result["tool_use_id"] == "t1" and "10:00" in json.loads(first_result["content"])
    assert "2026-12-24" in client.requests[0]["system"] and "Thứ Năm" in client.requests[0]["system"]
    assert {t["name"] for t in client.requests[0]["tools"]} == {"available_slots", "book", "cancel"}


def test_loi_tool_duoc_bao_lai_cho_claude(con):
    booking.book(con, **OK, now=NOW)
    client = FakeClient(
        _msg("tool_use", _tool("t1", "book", **{**OK, "phone": "0987654321"}), _tool("t2", "available_slots", day=MON)),
        _msg("end_turn", _text("Ca 10:00 đã kín, chị chọn ca khác nhé.")),
    )
    agent.reply(client, con, [{"role": "user", "content": "đặt 10h thứ Hai"}], now=NOW)
    results = client.requests[1]["messages"][-1]["content"]
    assert [r["is_error"] for r in results] == [True, False]  # hai kết quả trong cùng một tin nhắn
    assert "đã có người đặt" in results[0]["content"]


@pytest.mark.parametrize("name, args", [
    ("xoa_het", {}),
    ("book", {**OK, "now": "2020-01-01"}),      # tham số lạ
    ("book", {**OK, "name": 123}),              # sai kiểu
    ("cancel", {"booking_id": "1", "phone": "0912345678"}),
    ("available_slots", ["2026-12-28"]),
    ("cancel", {"booking_id": 10**30, "phone": "0912345678"}),   # số vượt cỡ SQLite
    ("book", {**OK, "name": "\ud800"}),                          # ký tự hỏng
])
def test_run_tool_chan_dau_vao_la(con, name, args):
    text, is_error = agent.run_tool(con, name, args, NOW)
    assert is_error and text.startswith("Lỗi")


def test_dung_som_va_lap_vo_han_deu_bao_loi(con):
    with pytest.raises(RuntimeError, match="refusal"):
        agent.reply(FakeClient(_msg("refusal")), con, [{"role": "user", "content": "x"}], now=NOW)
    endless = FakeClient(*[_msg("tool_use", _tool(f"t{i}", "available_slots", day=MON)) for i in range(20)])
    with pytest.raises(RuntimeError, match="vòng gọi tool"):
        agent.reply(endless, con, [{"role": "user", "content": "x"}], now=NOW)
    assert len(endless.requests) == agent.MAX_TURNS


# ---- HTTP cho nền tảng voice ---------------------------------------------

def test_api_tool_qua_http(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", str(tmp_path / "api.db"))
    monkeypatch.setenv("TOOLS_SECRET", "s3cret")
    client, headers = TestClient(api.app), {"X-Tools-Secret": "s3cret"}
    day = "2099-01-05"  # một Thứ Hai ở tương lai xa, vì API dùng giờ thật

    assert client.post("/tools/book", json={**OK, "day": day}).status_code == 401
    made = client.post("/tools/book", json={**OK, "day": day}, headers=headers).json()
    assert made["ok"] and json.loads(made["result"])["booking_id"] == 1
    again = client.post("/tools/book", json={**OK, "day": day}, headers=headers).json()
    assert not again["ok"] and "đã có người đặt" in again["result"]
    assert not client.post("/tools/drop_table", json={}, headers=headers).json()["ok"]
    monkeypatch.delenv("TOOLS_SECRET")
    assert client.post("/tools/book", json=OK, headers=headers).status_code == 503
