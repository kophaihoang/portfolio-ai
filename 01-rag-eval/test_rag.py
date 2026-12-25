from types import SimpleNamespace

import pytest

import rag
from eval import evaluate, load_golden, rank_of_answer
from rag import build_index, fold, search


@pytest.fixture
def con():
    connection = build_index()
    yield connection
    connection.close()


def test_fold_bo_dau():
    assert fold("Đổi trả hoá đơn") == "doi tra hoa don"


def test_go_khong_dau_van_tim_ra(con):
    hits = search(con, "hang bi vo khi nhan")
    assert hits[0]["id"].startswith("doi-tra.md#")
    assert "gửi bù" in hits[0]["body"]


def test_ky_tu_la_khong_lam_hong_truy_van(con):
    assert search(con, '"; DROP TABLE chunks; -- AND OR NEAR(') is not None
    assert search(con, "???") == []


def test_rank_phai_dung_ca_nguon_lan_noi_dung():
    case = {"source": "a.md", "must_contain": "7 ngày"}
    wrong_source = [{"id": "b.md#1", "title": "", "body": "trong 7 ngày"}]
    right = [{"id": "a.md#2", "title": "", "body": "trong 7 ngày"}]
    assert rank_of_answer(wrong_source, case) is None
    assert rank_of_answer(wrong_source + right, case) == 2


def test_chat_luong_tim_kiem_khong_tut(con):
    result = evaluate(con, load_golden())
    assert result["hit@k"] >= 0.8


def test_answer_gui_dung_ngu_canh_cho_claude(con, monkeypatch):
    """Không gọi API thật: kiểm tra đoạn tìm được có nằm trong yêu cầu gửi đi."""
    sent = {}

    def fake_create(**kwargs):
        sent.update(kwargs)
        block = SimpleNamespace(type="text", text="Trong 7 ngày [doi-tra.md#1]")
        return SimpleNamespace(stop_reason="end_turn", content=[block])

    fake_client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=fake_create)))
    monkeypatch.setattr("anthropic.Anthropic", lambda: fake_client)

    text, hits = rag.answer(con, "Tôi được đổi trả trong bao nhiêu ngày?")
    assert text.startswith("Trong 7 ngày")
    assert hits[0]["id"] in sent["messages"][0]["content"]
    assert sent["model"] == rag.MODEL
