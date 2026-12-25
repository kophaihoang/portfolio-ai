"""Luật đặt lịch của tiệm: không dính gì tới LLM nên test được độc lập."""
import re
import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path

SLOTS = [f"{h:02d}:00" for h in range(9, 17)]  # mỗi ca 1 giờ, ca cuối bắt đầu 16:00
SERVICES = ["cắt tóc", "gội đầu", "nhuộm"]
DEFAULT_DB = Path(__file__).parent / "bookings.db"


class BookingError(ValueError):
    """Lỗi do yêu cầu không hợp lệ; nội dung được đưa lại cho khách/agent."""


def connect(path: str | Path = DEFAULT_DB) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    # UNIQUE (day, time): chống đặt trùng ngay ở tầng database, kể cả khi hai yêu cầu tới cùng lúc.
    con.execute(
        "CREATE TABLE IF NOT EXISTS bookings ("
        "id INTEGER PRIMARY KEY, day TEXT NOT NULL, time TEXT NOT NULL, name TEXT NOT NULL, "
        "phone TEXT NOT NULL, service TEXT NOT NULL, UNIQUE (day, time))"
    )
    return con


def _open_slots(day: str, now: datetime) -> list[str]:
    """Các ca tiệm mở cửa trong ngày `day`, tính tới thời điểm `now` (giờ máy chủ)."""
    try:
        d = date.fromisoformat(day)
    except ValueError:
        d = None
    # "20261228" hay "2026-W53-1" cũng là ISO hợp lệ; nếu nhận thì cùng một ngày có nhiều cách viết
    # và ràng buộc UNIQUE (day, time) không còn chặn được đặt trùng.
    if d is None or d.isoformat() != day:
        raise BookingError("Ngày phải theo định dạng YYYY-MM-DD")
    if d < now.date():
        raise BookingError("Không đặt được ngày đã qua")
    if d.weekday() == 6:
        raise BookingError("Chủ nhật tiệm nghỉ")
    return [s for s in SLOTS if d > now.date() or s > now.strftime("%H:%M")]


def normalize_phone(raw: str) -> str | None:
    """'+84 912-345-678', '0084912345678', '0912 345 678' -> '0912345678'; None nếu không phải di động VN."""
    digits = re.sub(r"\D", "", raw, flags=re.ASCII)  # ASCII: không nhận chữ số của hệ chữ khác
    digits = re.sub(r"^(00)?840?", "0", digits)
    return digits if re.fullmatch(r"0[35789][0-9]{8}", digits) else None


def available_slots(con: sqlite3.Connection, day: str, now: datetime | None = None) -> list[str]:
    open_slots = _open_slots(day, now or datetime.now())
    taken = {r["time"] for r in con.execute("SELECT time FROM bookings WHERE day = ?", (day,))}
    return [s for s in open_slots if s not in taken]


def book(
    con: sqlite3.Connection, day: str, time: str, name: str, phone: str, service: str,
    now: datetime | None = None,
) -> dict:
    if time not in _open_slots(day, now or datetime.now()):
        raise BookingError(f"Giờ {time} không nhận khách. Các ca: {', '.join(SLOTS)} (trừ giờ đã qua)")
    phone = normalize_phone(phone)
    if phone is None:
        raise BookingError("Số điện thoại phải là số di động Việt Nam 10 chữ số")
    if not 0 < len(name.strip()) <= 100:
        raise BookingError("Tên khách phải có từ 1 đến 100 ký tự")
    service = unicodedata.normalize("NFC", service).strip().lower()  # "Cắt Tóc", dạng tổ hợp dấu... đều nhận
    if service not in SERVICES:
        raise BookingError(f"Dịch vụ phải là một trong: {', '.join(SERVICES)}")
    try:
        with con:
            booking_id = con.execute(
                "INSERT INTO bookings (day, time, name, phone, service) VALUES (?, ?, ?, ?, ?)",
                (day, time, name.strip(), phone, service),
            ).lastrowid
    except sqlite3.IntegrityError:
        raise BookingError(f"Ca {time} ngày {day} đã có người đặt") from None
    return {"booking_id": booking_id, "day": day, "time": time, "name": name.strip(), "service": service}


def cancel(con: sqlite3.Connection, booking_id: int, phone: str, now: datetime | None = None) -> dict:
    """Huỷ lịch; phải khớp số điện thoại đã đặt để người khác không huỷ hộ được."""
    with con:
        deleted = con.execute(
            "DELETE FROM bookings WHERE id = ? AND phone = ?", (booking_id, normalize_phone(phone))
        ).rowcount
    if not deleted:
        raise BookingError("Không tìm thấy lịch với mã và số điện thoại này")
    return {"cancelled": booking_id}
