# Portfolio AI / Automation

Ba dự án nhỏ, mỗi cái chứng minh một kỹ năng đang được tuyển nhiều (xem [BAO-CAO-NHU-CAU.md](BAO-CAO-NHU-CAU.md)).
Tất cả chạy được ngay trên máy, không cần tài khoản API, và đều có test.

| # | Dự án | Làm gì | Kỹ năng chứng minh | Test |
|---|---|---|---|---|
| 01 | [rag-eval](01-rag-eval/) | Chatbot trả lời từ tài liệu tiếng Việt, kèm bộ đo hit@k / MRR | RAG, evals | 6 |
| 02 | [shop-mcp](02-shop-mcp/) | MCP server để trợ lý AI tra tồn kho, đơn hàng, doanh thu | MCP, SQL, bảo mật dữ liệu | 24 |
| 04 | [booking-agent](04-booking-agent/) | Trợ lý đặt lịch tự gọi tool, mở tool qua HTTP cho voice agent | agent gọi tool, theo dõi chi phí | 35 |

Hai mảng còn lại nằm ở kho riêng, có giao diện bấm thử: [LeadDesk](https://github.com/kophaihoang/lead-desk) (chatbot lưu khách, lọc lead) và
[DocDesk](https://github.com/kophaihoang/doc-desk) (đọc và kiểm hoá đơn).

## Chạy

Cần [uv](https://docs.astral.sh/uv/). Trong từng thư mục:

```bash
uv run pytest -q          # uv tự tạo môi trường và cài thư viện
```

Lệnh chạy thử riêng của mỗi dự án nằm trong README của nó. Phần dùng Claude cần tài khoản Claude API:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

## Điểm chung của cả ba

- **Phần logic tách khỏi LLM và test được độc lập.** Luật đặt lịch, chuẩn hoá số điện thoại, tìm kiếm
  tài liệu, truy vấn bán hàng: tất cả là code thường, có test, không phụ thuộc model trả lời gì.
- **Có con số chứ không chỉ có demo.** Dự án 01 có bộ đo chạy một lệnh, thoát mã lỗi khi chất lượng tụt.
- **Đầu vào từ model và từ người dùng đều là dữ liệu không tin cậy.** SQL do model viết chạy trên bản sao đã bỏ dữ
  liệu cá nhân; tham số tool được kiểm tra kiểu.
- **Hỏng thì hỏng an toàn.** Ca đã kín thì tool từ chối kèm lý do; truy vấn quá hạn giờ thì bị ngắt;
  thiếu secret thì dịch vụ đóng cửa chứ không mở toang.
- **Ít phụ thuộc.** SQLite có sẵn trong Python thay cho vector DB và database riêng; không dùng framework agent.

## Trạng thái thật

- **Đã kiểm chứng:** 65 test qua. Dịch vụ HTTP của dự án 04 đã chạy thật và gọi bằng curl. MCP server đã gọi thử qua giao thức stdio. Code đã qua ba lượt soát (logic, bảo mật, Python)
  và các lỗi tìm được đã sửa, có test kèm theo.
- **Chưa kiểm chứng:** mọi đường gọi Claude thật (`--llm`, `agent.py`). Lúc làm máy không có tài khoản
  API, nên các đường này mới chỉ được test bằng client giả: đúng dạng yêu cầu gửi đi, chưa chắc đúng khi chạy thật.
  Chưa cắm MCP server vào Claude Desktop.
- **Việc nên làm trước khi đem đi trình bày:** đăng nhập API, chạy `eval.py --llm` ở dự án 01 rồi ghi con số vào
  README; chat thử `agent.py`.

## Dùng dự án nào cho việc nào

| Đang nhắm tới | Đưa lên đầu |
|---|---|
| Vị trí AI engineer (trong và ngoài nước) | 01 (RAG + evals), 02 (MCP) |
| AI Automation Engineer ở Việt Nam (n8n, tích hợp CRM) | 04, 02, [LeadDesk](https://github.com/kophaihoang/lead-desk) |
| Freelance: lễ tân AI, đặt lịch, voice agent | 04, [LeadDesk](https://github.com/kophaihoang/lead-desk) |
| Freelance: xử lý chứng từ, tự động hoá kế toán | [DocDesk](https://github.com/kophaihoang/doc-desk) |
| Freelance: chatbot hỏi đáp từ tài liệu | 01 |

Hồ sơ quốc tế thì cần dịch README sang tiếng Anh (mỗi README đã có một đoạn tóm tắt tiếng Anh ở đầu).
