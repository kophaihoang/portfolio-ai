"""Trợ lý đặt lịch: Claude tự gọi tool xem ca trống, đặt lịch, huỷ lịch.

    python agent.py     # chat thử trong terminal (cần đăng nhập Claude API)

Mỗi lượt gọi API được ghi vào trace.jsonl.log (tool đã gọi, số token) để theo dõi chi phí.
"""
import json
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

import booking

MODEL = "claude-opus-5-6"
MAX_TURNS = 8  # chặn vòng lặp gọi tool vô hạn
TRACE = Path(__file__).parent / "trace.jsonl.log"
WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]

SYSTEM = (
    "Bạn là lễ tân của tiệm tóc Mây, trả lời ngắn gọn, thân thiện bằng tiếng Việt. "
    "Hôm nay là {weekday}, {today}. Tiệm mở Thứ Hai đến Thứ Bảy, các ca 1 giờ từ 09:00 đến 16:00. "
    f"Dịch vụ: {', '.join(booking.SERVICES)}. "
    "Luôn dùng tool available_slots trước khi nói ca nào còn trống, không tự đoán. "
    "Trước khi gọi book phải có đủ tên, số điện thoại, dịch vụ, ngày, giờ và khách đã xác nhận. "
    "Nếu tool báo lỗi, giải thích cho khách và đề xuất ca khác."
)

# Một nguồn duy nhất cho tham số tool: vừa sinh schema gửi Claude, vừa kiểm tra đầu vào.
FUNCS = {
    "available_slots": (booking.available_slots, "Liệt kê các ca còn trống trong một ngày.", {"day": str}),
    "book": (
        booking.book,
        "Đặt một ca cho khách. Chỉ gọi sau khi khách đã xác nhận đủ thông tin.",
        {"day": str, "time": str, "name": str, "phone": str, "service": str},
    ),
    "cancel": (booking.cancel, "Huỷ lịch theo mã đặt và số điện thoại đã đặt.", {"booking_id": int, "phone": str}),
}
HINTS = {
    "day": "Ngày, định dạng YYYY-MM-DD",
    "time": "Giờ bắt đầu ca, định dạng HH:00",
    "name": "Tên khách",
    "phone": "Số di động của khách",
    "service": f"Một trong: {', '.join(booking.SERVICES)}",
    "booking_id": "Mã đặt lịch trả về khi đặt",
}
TOOLS = [
    {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                k: {"type": "integer" if t is int else "string", "description": HINTS[k]}
                for k, t in fields.items()
            },
            "required": list(fields),
            "additionalProperties": False,
        },
    }
    for name, (_, description, fields) in FUNCS.items()
]


def run_tool(con: sqlite3.Connection, name: str, args: dict, now: datetime | None = None) -> tuple[str, bool]:
    """Chạy một tool, trả về (nội dung, có_lỗi). Không bao giờ ném lỗi ra vòng lặp agent."""
    if name not in FUNCS:
        return f"Lỗi: không có tool {name}", True
    fn, _, fields = FUNCS[name]
    if not isinstance(args, dict) or set(args) != set(fields) or any(type(args[k]) is not t for k, t in fields.items()):
        return "Lỗi: tham số không hợp lệ", True
    try:
        return json.dumps(fn(con, **args, now=now), ensure_ascii=False), False
    except booking.BookingError as e:
        return f"Lỗi: {e}", True
    except (OverflowError, UnicodeError):  # số quá lớn, ký tự hỏng: đầu vào sai chứ không phải sự cố
        return "Lỗi: tham số không hợp lệ", True


def write_trace(response) -> None:
    record = {
        "at": datetime.now().isoformat(timespec="seconds"),
        "stop_reason": response.stop_reason,
        "tools": [b.name for b in response.content if b.type == "tool_use"],
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }
    with TRACE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def reply(client, con: sqlite3.Connection, messages: list, now: datetime | None = None, trace=None) -> str:
    """Chạy vòng lặp tool tới khi Claude trả lời xong. `messages` được nối thêm tại chỗ."""
    now = now or datetime.now()
    system = SYSTEM.format(weekday=WEEKDAYS[now.weekday()], today=now.date().isoformat())
    for _ in range(MAX_TURNS):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "medium"},
            # Nếu bộ lọc an toàn từ chối, API tự chạy lại trên model dự phòng trong cùng lần gọi.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=system,
            tools=TOOLS,
            messages=messages,
        )
        if trace:
            trace(response)
        if response.stop_reason == "end_turn":
            messages.append({"role": "assistant", "content": response.content})
            return "".join(b.text for b in response.content if b.type == "text")
        if response.stop_reason != "tool_use":  # max_tokens, refusal...: không chạy tool dở dang
            raise RuntimeError(f"Claude dừng sớm: {response.stop_reason}")
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                text, is_error = run_tool(con, block.name, block.input, now)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": is_error})
        messages.append({"role": "user", "content": results})  # mọi kết quả trong MỘT tin nhắn
    raise RuntimeError(f"Quá {MAX_TURNS} vòng gọi tool")


if __name__ == "__main__":
    import anthropic

    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # Windows: không đặt thì tiếng Việt qua pipe bị vỡ
    client, messages = anthropic.Anthropic(), []
    print("Trợ lý đặt lịch tiệm tóc Mây. Gõ 'thoat' để dừng.")
    with closing(booking.connect()) as con:
        try:
            while (text := input("Khách: ").strip()).lower() not in ("thoat", "thoát", "exit"):
                if text:
                    messages.append({"role": "user", "content": text})
                    print("Trợ lý:", reply(client, con, messages, trace=write_trace))
        except (EOFError, KeyboardInterrupt):
            pass
