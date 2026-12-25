"""Tạo shop.db với dữ liệu giả để chạy thử:  python seed.py"""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE products (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price > 0), stock INTEGER NOT NULL CHECK (stock >= 0));
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    day TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'shipping', 'done', 'cancelled')));
CREATE TABLE order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty INTEGER NOT NULL CHECK (qty > 0), price INTEGER NOT NULL);
"""

PRODUCTS = [
    ("Ly gốm men lam", 120_000), ("Bát cơm men trắng", 65_000), ("Đĩa tròn 20cm", 95_000),
    ("Bình hoa men rạn", 340_000), ("Bộ ấm trà 6 chén", 780_000), ("Chén chấm nhỏ", 30_000),
    ("Tô mì men nâu", 110_000), ("Khay gốm chữ nhật", 210_000),
]
NAMES = ["Nguyễn An", "Trần Bình", "Lê Chi", "Phạm Dung", "Hoàng Giang", "Vũ Hà", "Đỗ Khoa", "Bùi Lan"]


def seed(path: Path, today: date | None = None, n_orders: int = 120) -> None:
    today = today or date.today()
    rng = random.Random(42)  # cố định để dữ liệu mẫu giống nhau mỗi lần tạo
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany(
        "INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
        [(name, price, rng.randint(0, 60)) for name, price in PRODUCTS],
    )
    con.executemany(
        "INSERT INTO customers (name, phone) VALUES (?, ?)",
        [(name, f"09{rng.randint(10_000_000, 99_999_999)}") for name in NAMES],
    )
    for order_id in range(1, n_orders + 1):
        day = today - timedelta(days=rng.randint(0, 59))
        status = rng.choices(["done", "shipping", "pending", "cancelled"], [70, 12, 10, 8])[0]
        con.execute(
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
            (order_id, rng.randint(1, len(NAMES)), day.isoformat(), status),
        )
        for product_id in rng.sample(range(1, len(PRODUCTS) + 1), rng.randint(1, 3)):
            con.execute(
                "INSERT INTO order_items VALUES (?, ?, ?, ?)",
                (order_id, product_id, rng.randint(1, 5), PRODUCTS[product_id - 1][1]),
            )
    con.commit()
    con.close()


if __name__ == "__main__":
    target = Path(__file__).parent / "shop.db"
    seed(target)
    print(f"Đã tạo {target}")
