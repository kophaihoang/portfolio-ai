"""MCP server cho dữ liệu bán hàng (SQLite): để trợ lý AI tự tra tồn kho, đơn hàng, doanh thu.

    python seed.py      # tạo shop.db mẫu
    python server.py    # chạy server qua stdio (Claude Desktop / Claude Code gọi lệnh này)
"""
import os
import sqlite3
import time
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

DB = Path(os.environ.get("SHOP_DB") or Path(__file__).parent / "shop.db")
MAX_ROWS = 200
SQL_TIMEOUT_S = 2.0
HIDDEN_COLUMNS = [("customers", "phone")]  # dữ liệu cá nhân: run_sql không bao giờ được thấy

mcp = MCPServer(
    "shop-mcp",
    instructions=(
        "Dữ liệu bán hàng chỉ-đọc. Ưu tiên các tool có sẵn; chỉ dùng run_sql khi chúng không đủ. "
        "Bảng: products(id, name, price, stock), customers(id, name), "
        "orders(id, customer_id, day 'YYYY-MM-DD', status pending|shipping|done|cancelled), "
        "order_items(order_id, product_id, qty, price). Tiền tính bằng VND."
    ),
)


def _connect() -> sqlite3.Connection:
    # mode=ro: SQLite tự từ chối mọi lệnh ghi, không phụ thuộc vào việc lọc chuỗi SQL.
    con = sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _authorizer(action, _arg1, _arg2, _db, _source):
    """Chỉ cho SELECT. Mọi thứ khác (ghi, PRAGMA, ATTACH...) bị từ chối."""
    allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


def _iso_day(value: str) -> str:
    """Chỉ nhận đúng dạng YYYY-MM-DD ('20261224' cũng là ISO hợp lệ nhưng so chuỗi trong SQL sẽ sai)."""
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise ToolError("Ngày phải theo định dạng YYYY-MM-DD")


@mcp.tool()
def low_stock(threshold: int = 10) -> list[dict]:
    """Sản phẩm sắp hết hàng (tồn kho <= threshold), ít hàng nhất xếp trước."""
    with closing(_connect()) as con:
        rows = con.execute(
            "SELECT id, name, stock FROM products WHERE stock <= ? ORDER BY stock, id", (threshold,)
        )
        return [dict(r) for r in rows]


@mcp.tool()
def order_status(order_id: int) -> dict:
    """Trạng thái một đơn hàng, kèm tên khách, các món và tổng tiền."""
    if not 0 < order_id < 2**63:
        raise ToolError(f"Không có đơn hàng số {order_id}")
    with closing(_connect()) as con:
        order = con.execute(
            "SELECT o.id, o.day, o.status, c.name AS customer FROM orders o "
            "JOIN customers c ON c.id = o.customer_id WHERE o.id = ?",
            (order_id,),
        ).fetchone()
        if order is None:
            raise ToolError(f"Không có đơn hàng số {order_id}")
        items = con.execute(
            "SELECT p.name, i.qty, i.price FROM order_items i "
            "JOIN products p ON p.id = i.product_id WHERE i.order_id = ?",
            (order_id,),
        ).fetchall()
    return {
        **dict(order),
        "items": [dict(i) for i in items],
        "total": sum(i["qty"] * i["price"] for i in items),
    }


@mcp.tool()
def revenue_report(
    date_from: str, date_to: str, group_by: Literal["day", "product"] = "day"
) -> list[dict]:
    """Doanh thu từ date_from đến date_to (YYYY-MM-DD, tính cả hai đầu), không tính đơn đã huỷ.

    group_by="day" gộp theo ngày, "product" gộp theo sản phẩm (bán chạy nhất xếp trước).
    """
    date_from, date_to = _iso_day(date_from), _iso_day(date_to)
    # Hai câu SQL cố định: không ghép chuỗi từ dữ liệu người gọi.
    sql = {
        "day": "SELECT o.day AS key, SUM(i.qty * i.price) AS revenue, COUNT(DISTINCT o.id) AS orders "
        "FROM orders o JOIN order_items i ON i.order_id = o.id "
        "WHERE o.status != 'cancelled' AND o.day BETWEEN ? AND ? GROUP BY o.day ORDER BY o.day",
        "product": "SELECT p.name AS key, SUM(i.qty * i.price) AS revenue, SUM(i.qty) AS qty "
        "FROM orders o JOIN order_items i ON i.order_id = o.id JOIN products p ON p.id = i.product_id "
        "WHERE o.status != 'cancelled' AND o.day BETWEEN ? AND ? GROUP BY p.id ORDER BY revenue DESC",
    }[group_by]
    with closing(_connect()) as con:
        return [dict(r) for r in con.execute(sql, (date_from, date_to))]


def _sanitized_copy() -> sqlite3.Connection:
    """Bản sao trong RAM của database, đã bỏ hẳn các cột dữ liệu cá nhân.

    Che cột bằng authorizer (SQLITE_IGNORE) là không đủ: `JOIN ... USING (phone)` vẫn đọc được giá trị.
    Cách chắc chắn là dữ liệu đó không tồn tại trong kết nối chạy SQL của model.
    """
    # ponytail: sao chép cả database mỗi lần gọi; database lớn thì dựng sẵn một bản chỉ-đọc đã lọc.
    con = sqlite3.connect(":memory:")
    with closing(_connect()) as source:
        source.backup(con)
    for table, column in HIDDEN_COLUMNS:
        con.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
    con.commit()
    return con


@mcp.tool()
def run_sql(query: str) -> list[dict]:
    """Chạy MỘT câu SELECT tuỳ ý khi các tool khác không đủ. Tối đa 200 dòng, khoảng 2 giây.

    Chỉ đọc: INSERT/UPDATE/DELETE/DROP/PRAGMA/ATTACH đều bị từ chối. Không có cột customers.phone.
    Các cột trả về phải khác tên nhau (dùng AS để đặt tên).
    """
    with closing(_sanitized_copy()) as con:
        con.set_authorizer(_authorizer)
        # Thu hẹp đường tấn công làm treo/đầy bộ nhớ: chuỗi ngắn, ít cột, câu SQL ngắn, có hạn giờ.
        con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 5_000)
        con.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 30)
        con.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 5_000)
        deadline = time.monotonic() + SQL_TIMEOUT_S
        con.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
        try:
            cursor = con.execute(query)
            columns = [c[0] for c in cursor.description or []]
            if len(set(columns)) != len(columns):
                raise ToolError("Có cột trùng tên, hãy đặt tên riêng bằng AS")
            return [
                {c: v.hex() if isinstance(v, bytes) else v for c, v in zip(columns, row)}
                for row in cursor.fetchmany(MAX_ROWS)
            ]
        except (sqlite3.Error, UnicodeError, OverflowError) as e:
            # ToolError: nội dung lỗi được gửi lại cho model để nó tự sửa câu truy vấn.
            raise ToolError(f"Truy vấn bị từ chối hoặc lỗi: {e}") from e


if __name__ == "__main__":
    mcp.run()
