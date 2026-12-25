# 02 · MCP server cho dữ liệu bán hàng

> **In short (EN):** An MCP server (Python SDK 2.x) that lets an AI assistant query a shop's SQLite sales data:
> stock, order status, revenue reports, plus a guarded `run_sql` tool that runs model-written SQL against a
> sanitized copy with personal data removed, SELECT-only, with row, size and time limits.

Cắm server này vào Claude Desktop / Claude Code là hỏi được bằng tiếng Việt: "tuần này bán được bao nhiêu", "món nào
sắp hết hàng", "đơn số 37 tới đâu rồi". Trợ lý tự chọn tool, tự viết SQL khi cần, và **không thể** sửa hay xoá dữ liệu.

## Chạy thử

```bash
uv run python seed.py     # tạo shop.db với 120 đơn hàng giả
uv run pytest -q
```

Khai báo với Claude Code (đổi đường dẫn cho đúng máy):

```bash
claude mcp add shop -- uv --directory /duong/dan/toi/02-shop-mcp run python server.py
```

Hoặc trong `claude_desktop_config.json`:

```json
{ "mcpServers": { "shop": { "command": "uv", "args": ["--directory", "/duong/dan/toi/02-shop-mcp", "run", "python", "server.py"] } } }
```

## Các tool

| Tool | Việc làm |
|---|---|
| `low_stock(threshold)` | Sản phẩm sắp hết hàng |
| `order_status(order_id)` | Trạng thái đơn, các món, tổng tiền |
| `revenue_report(date_from, date_to, group_by)` | Doanh thu theo ngày hoặc theo sản phẩm, không tính đơn huỷ |
| `run_sql(query)` | Một câu `SELECT` tuỳ ý khi ba tool trên không đủ |

## Vì sao `run_sql` an toàn để giao cho model

Model viết SQL thì phải coi SQL đó là đầu vào không tin cậy. Không lọc chuỗi kiểu "cấm chữ DELETE" (dễ lách), mà
chặn ở tầng SQLite:

1. **Dữ liệu cá nhân không có mặt**: `run_sql` chạy trên một bản sao trong RAM đã bỏ hẳn cột `customers.phone`.
   Model có viết gì cũng không đọc được thứ không tồn tại.
2. **Chỉ `SELECT`** (authorizer của SQLite): `INSERT`, `DELETE`, `DROP`, `PRAGMA`, `ATTACH`... đều bị từ chối. Các
   tool còn lại mở database gốc ở chế độ chỉ-đọc (`mode=ro`).
3. **Giới hạn**: tối đa 200 dòng, 30 cột, chuỗi 5.000 ký tự, câu SQL 5.000 ký tự, và hạn 2 giây (truy vấn đệ quy
   vô hạn bị ngắt).

Mỗi lớp đều có test tương ứng trong `test_server.py`, gồm cả gọi qua giao thức MCP thật.

### Một lỗi đã mắc và đã sửa

Bản đầu che số điện thoại bằng authorizer (`SQLITE_IGNORE`, trả về `NULL`). Soát lại thì thấy lách được:
`SELECT phone FROM (SELECT '' phone) FULL JOIN customers USING (phone)` đọc ra toàn bộ số, vì cột dùng qua `USING`
không đi qua bước che. Bài học: che dữ liệu ở tầng truy vấn là không đủ, phải để dữ liệu đó không có mặt. Câu tấn công
này giờ nằm trong bộ test.

### Giới hạn còn lại

- Sao chép cả database cho mỗi lần gọi `run_sql`: ổn với dữ liệu nhỏ, database lớn thì cần dựng sẵn một bản đã lọc.
- Các giới hạn trên thu hẹp chứ không triệt tiêu khả năng viết truy vấn nặng. Muốn chắc hơn thì chạy truy vấn trong
  tiến trình con có hạn giờ và hạn bộ nhớ.

## Đã kiểm chứng / chưa kiểm chứng

- Đã chạy: 24 test, và gọi thử `initialize` → `tools/list` → `tools/call` qua stdio.
- Chưa thử: cắm vào Claude Desktop thật.
