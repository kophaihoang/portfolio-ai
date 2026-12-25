"""Mở các tool đặt lịch qua HTTP, để nền tảng voice agent / n8n gọi làm "function".

    TOOLS_SECRET=chuoi-bi-mat uvicorn api:app --port 8001
    POST /tools/book   {"day": "2026-12-28", "time": "10:00", "name": "...", "phone": "...", "service": "cắt tóc"}

Luôn trả 200 kèm {"ok": true|false, "result": "..."} để agent bên gọi đọc được lý do lỗi và nói lại với khách.
"""
import hmac
import os
from contextlib import closing

from fastapi import Body, Depends, FastAPI, Header, HTTPException

import booking
from agent import run_tool

DB = os.environ.get("BOOKINGS_DB") or booking.DEFAULT_DB


def require_secret(x_tools_secret: str = Header(default="")) -> None:
    expected = os.environ.get("TOOLS_SECRET", "")
    if not expected:
        raise HTTPException(503, "Chưa cấu hình TOOLS_SECRET")
    if not hmac.compare_digest(x_tools_secret.encode(), expected.encode()):
        raise HTTPException(401, "Sai secret")


# Tắt trang /docs và /openapi.json: chúng không đi qua kiểm tra secret.
app = FastAPI(title="Booking tools", dependencies=[Depends(require_secret)], docs_url=None, redoc_url=None, openapi_url=None)


@app.post("/tools/{name}")
def call_tool(name: str, args: dict = Body(...)) -> dict:
    with closing(booking.connect(DB)) as con:
        text, is_error = run_tool(con, name, args)
    return {"ok": not is_error, "result": text}
