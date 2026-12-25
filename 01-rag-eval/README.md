# 01 · RAG có đo lường (RAG + evals)

> **In short (EN):** A minimal RAG pipeline over Vietnamese documents (SQLite FTS5/BM25 + Claude with
> citations) that ships with a golden-set evaluation (hit@k, MRR) usable as a CI gate. No vector DB, no framework.

Chatbot trả lời khách từ tài liệu của cửa hàng (đổi trả, vận chuyển, bảo hành, thanh toán), kèm **bộ đo chất lượng**
chạy một lệnh. Điểm khác với demo RAG thông thường: có con số, và con số đó chặn được bản cập nhật làm tệ đi.

## Chạy thử

```bash
uv run python rag.py "hang bi vo khi nhan thi lam sao"   # tìm đoạn liên quan, gõ không dấu vẫn ra
uv run python eval.py                                     # đo trên 14 câu hỏi chuẩn
uv run pytest -q
```

Dùng Claude để viết câu trả lời có trích nguồn (cần tài khoản Claude API):

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run python rag.py --llm "Mua COD có cần đặt cọc không?"
uv run python eval.py --llm
```

## Kết quả đo hiện tại

`hit@3 = 86%`, `MRR = 0.86` trên 14 câu (`golden.jsonl`). Hai câu trượt đều là câu **diễn đạt khác từ ngữ trong tài liệu**:

| Câu hỏi | Vì sao trượt |
|---|---|
| "Đơn bao nhiêu thì được freeship?" | tài liệu viết "miễn phí vận chuyển", không có chữ "freeship" |
| "Mua 100 cái thì giảm bao nhiêu?" | tài liệu viết "chiết khấu" cho "đơn sỉ", không có chữ "giảm" ở mục đó |

Đây là giới hạn đã biết của tìm kiếm theo từ khoá (BM25). Bước nâng cấp là thêm embedding (hybrid search), và bộ đo
này chính là thứ chứng minh nâng cấp có đáng tiền hay không.

## Cách làm

- **Cắt đoạn** theo tiêu đề `## ` của tài liệu, mỗi mục một chunk, id dạng `doi-tra.md#3`.
- **Tìm kiếm** bằng SQLite FTS5 (có sẵn trong Python, không cần cài gì). Thêm một cột không dấu để khách gõ
  "hoa don do" vẫn khớp "hoá đơn"; cột có dấu được tính điểm cao hơn nên gõ đúng dấu vẫn chính xác hơn.
- **Trả lời**: Claude chỉ được dùng các đoạn tìm thấy, phải ghi nguồn `[tệp#mục]`, không có thông tin thì nói không có.
- **Đo**: một câu được tính là trúng khi trong top 3 có chunk *đúng tệp nguồn* và *chứa đáp án*. Dưới 80% thì
  `eval.py` thoát mã 1, gắn thẳng vào CI.

## Đã kiểm chứng / chưa kiểm chứng

- Đã chạy: tìm kiếm, bộ đo, 6 test.
- Chưa chạy với API thật: đường `--llm` (lúc làm máy không có tài khoản API). Test chỉ xác nhận yêu cầu gửi đi đúng
  dạng bằng client giả. Chạy `eval.py --llm` một lần trước khi đem đi trình bày.
