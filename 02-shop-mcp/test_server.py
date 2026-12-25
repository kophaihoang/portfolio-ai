import asyncio
import sqlite3
import time
from contextlib import closing
from datetime import date

import pytest

import server
from mcp.server.mcpserver.exceptions import ToolError
from seed import seed

TODAY = date(2026, 12, 24)


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
    path = tmp_path / "shop.db"
    seed(path, today=TODAY)
    monkeypatch.setattr(server, "DB", path)
    return path


def test_low_stock_loc_va_sap_xep():
    rows = server.low_stock(20)
    assert rows and all(r["stock"] <= 20 for r in rows)
    assert [r["stock"] for r in rows] == sorted(r["stock"] for r in rows)


def test_order_status_tinh_dung_tong():
    order = server.order_status(1)
    assert order["total"] == sum(i["qty"] * i["price"] for i in order["items"]) > 0
    assert "phone" not in order
    with pytest.raises(ToolError):
        server.order_status(999_999)


def test_revenue_hai_cach_gop_ra_cung_tong(db):
    by_day = server.revenue_report("2026-11-01", "2026-12-24", "day")
    by_product = server.revenue_report("2026-11-01", "2026-12-24", "product")
    total = sum(r["revenue"] for r in by_day)
    assert total == sum(r["revenue"] for r in by_product) > 0
    # Đối chiếu với cách tính độc lập, có loại đơn huỷ.
    with closing(sqlite3.connect(db)) as con:
        expected = con.execute(
            "SELECT SUM(qty * price) FROM order_items WHERE order_id IN "
            "(SELECT id FROM orders WHERE status != 'cancelled' AND day BETWEEN '2026-11-01' AND '2026-12-24')"
        ).fetchone()[0]
    assert total == expected


@pytest.mark.parametrize("bad", ["24/12/2026", "20261224", "2026-W52-4", "2026-12-24T00:00", ""])
def test_revenue_chi_nhan_ngay_dang_chuan(bad):
    # "20261224" là ISO hợp lệ với Python nhưng so chuỗi trong SQL sẽ ra doanh thu 0: phải từ chối.
    with pytest.raises(ToolError):
        server.revenue_report("2026-11-01", bad)
    with pytest.raises(ToolError):
        server.revenue_report(bad, "2026-12-24")


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM orders",
        "UPDATE products SET stock = 0",
        "INSERT INTO customers (name, phone) VALUES ('x', '0')",
        "DROP TABLE products",
        "PRAGMA table_info(customers)",
        "ATTACH DATABASE 'other.db' AS other",
        "SELECT 1; DELETE FROM orders",
    ],
)
def test_run_sql_tu_choi_moi_lenh_khong_phai_select(query, db):
    with pytest.raises(ToolError):
        server.run_sql(query)
    with closing(sqlite3.connect(db)) as con:
        assert con.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 120


@pytest.mark.parametrize(
    "query",
    [
        "SELECT name, phone FROM customers",
        "SELECT substr(phone, 1, 4) AS p FROM customers",
        "SELECT COUNT(*) AS n FROM customers WHERE phone LIKE '09%'",
        # Hai câu dưới từng lách được cách che cột bằng authorizer (SQLITE_IGNORE).
        "SELECT phone, name FROM (SELECT '' phone) FULL JOIN customers USING (phone)",
    ],
)
def test_run_sql_khong_the_doc_so_dien_thoai(query):
    with pytest.raises(ToolError, match="phone|từ chối"):
        server.run_sql(query)


def test_run_sql_khong_lo_so_dien_thoai_qua_bat_ky_cot_nao(db):
    with closing(sqlite3.connect(db)) as con:
        phones = {r[0] for r in con.execute("SELECT phone FROM customers")}
    rows = server.run_sql("SELECT * FROM customers")
    assert len(rows) == 8 and set(rows[0]) == {"id", "name"}
    assert not phones & {str(v) for r in rows for v in r.values()}
    assert "phone" not in str(server.run_sql("SELECT sql FROM sqlite_master WHERE name = 'customers'"))
    # Dò "số này có phải khách không" bằng NATURAL JOIN: số thật và số bịa phải cho kết quả như nhau.
    probe = "WITH g(phone) AS (SELECT '{}') SELECT COUNT(*) AS n FROM g NATURAL JOIN customers"
    assert server.run_sql(probe.format(sorted(phones)[0])) == server.run_sql(probe.format("0000000000"))


def test_run_sql_cot_trung_ten_va_blob():
    with pytest.raises(ToolError, match="trùng tên"):
        server.run_sql("SELECT c.name, p.name FROM customers c, products p")
    assert server.run_sql("SELECT x'ff00' AS b") == [{"b": "ff00"}]
    with pytest.raises(ToolError):
        server.order_status(2**63)


def test_run_sql_chan_chuoi_khong_lo():
    # Vượt giới hạn độ dài: SQLite trả NULL hoặc báo lỗi tuỳ hàm, không bao giờ tạo ra chuỗi khổng lồ.
    assert server.run_sql("SELECT printf('%.*c', 50000, 'a') AS s") == [{"s": None}]
    with pytest.raises(ToolError, match="too big"):
        server.run_sql("SELECT hex(zeroblob(4000)) AS s")
    with pytest.raises(ToolError):
        server.run_sql("SELECT " + ", ".join(f"{i} AS c{i}" for i in range(40)))


def test_run_sql_gioi_han_dong_va_thoi_gian():
    big = "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n LIMIT 1000) SELECT x FROM n"
    assert len(server.run_sql(big)) == server.MAX_ROWS
    endless = "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT COUNT(*) FROM n"
    start = time.monotonic()
    with pytest.raises(ToolError):
        server.run_sql(endless)
    assert time.monotonic() - start < server.SQL_TIMEOUT_S + 3


def test_qua_giao_thuc_mcp():
    tools = asyncio.run(server.mcp.list_tools())
    assert {t.name for t in tools} == {"low_stock", "order_status", "revenue_report", "run_sql"}
    result = asyncio.run(server.mcp.call_tool("low_stock", {"threshold": 5}))
    assert not result.is_error
    with pytest.raises(ToolError, match="từ chối"):
        asyncio.run(server.mcp.call_tool("run_sql", {"query": "DROP TABLE products"}))
