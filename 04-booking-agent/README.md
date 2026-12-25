# 04 · Trợ lý đặt lịch (agent gọi tool)

> **In short (EN):** An appointment-booking agent: Claude drives a hand-written tool loop (check slots, book, cancel)
> over SQLite, with double-booking prevented by a DB constraint, per-call token tracing, and the same tools exposed
> over HTTP so a voice-agent platform or n8n can call them as functions.

Lễ tân AI cho một tiệm tóc: khách nhắn "đặt giúp chị cắt tóc 10h sáng thứ Hai", trợ lý tự xem ca trống, hỏi đủ thông
tin, đặt lịch, và xử lý khi ca đã kín. Loại việc này (AI receptionist, đặt lịch qua chat hoặc gọi điện) xuất hiện
nhiều trong các tin thuê freelance về AI automation.

## Chạy thử

```bash
uv run pytest -q

# Các tool qua HTTP (không cần API): dùng cho nền tảng voice agent hoặc n8n
TOOLS_SECRET=doi-chuoi-nay uv run uvicorn api:app --port 8001
curl -X POST localhost:8001/tools/available_slots \
  -H "X-Tools-Secret: doi-chuoi-nay" -H "Content-Type: application/json" -d '{"day":"2026-12-28"}'
```

Chat thử với trợ lý (cần tài khoản Claude API):

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run python agent.py
```

## Ba phần tách rời

| Tệp | Vai trò |
|---|---|
| `booking.py` | Luật của tiệm: giờ mở cửa, Chủ nhật nghỉ, không đặt giờ đã qua, không đặt trùng. Không dính LLM. |
| `agent.py` | Vòng lặp tool với Claude: gửi tin nhắn, chạy tool Claude yêu cầu, trả kết quả, lặp tới khi xong. |
| `api.py` | Mở đúng các tool đó qua `POST /tools/{tên}` để hệ thống khác gọi. |

## Những quyết định đáng nói khi phỏng vấn

- **Chống đặt trùng ở database** (`UNIQUE (day, time)`), không phải bằng `if` trong code: hai khách đặt cùng lúc thì
  chỉ một người thành công, kể cả khi chạy nhiều tiến trình.
- **Một ngày chỉ có một cách viết**: `20261228` và `2026-W53-1` cũng là ngày ISO hợp lệ. Bản đầu nhận cả ba dạng nên
  đặt trùng ca được dù có `UNIQUE`; soát lại mới thấy. Giờ chỉ nhận `YYYY-MM-DD`, và ca tấn công đó nằm trong test.
- **Số điện thoại được chuẩn hoá một chỗ**: `+84 912...`, `0084912...`, `0912...` là một số, nên đặt bằng dạng quốc
  tế (voice agent hay gửi dạng này) vẫn huỷ được bằng số nội địa.
- **Model không được tin về sự thật**: system prompt buộc gọi `available_slots` trước khi nói ca nào trống. Mọi luật
  nghiệp vụ nằm trong `booking.py`, model có nói sai thì tool vẫn từ chối.
- **Lỗi tool là thông tin, không phải sự cố**: ca đã kín thì trả `is_error` kèm lý do để Claude đề xuất ca khác.
- **Một nguồn cho tham số tool**: bảng `FUNCS` vừa sinh JSON schema gửi Claude (`strict`), vừa kiểm tra đầu vào khi
  tool được gọi qua HTTP. Tham số lạ hoặc sai kiểu bị chặn ở cả hai đường.
- **Có phanh**: tối đa 8 vòng gọi tool mỗi lượt; Claude dừng bất thường (`refusal`, `max_tokens`) thì không chạy tool
  dở dang.
- **Theo dõi chi phí**: mỗi lần gọi API ghi một dòng vào `trace.jsonl.log` (tool đã gọi, số token vào/ra).

## Giới hạn đã biết

- Giờ tính theo đồng hồ máy chủ, chưa xử lý múi giờ.
- `api.py` trả JSON thuần. Mỗi nền tảng voice có định dạng gọi function riêng, cần viết thêm một lớp chuyển đổi mỏng.
- Agent tự chạy vòng lặp trên máy mình (Messages API). Nếu không muốn tự vận hành thì chuyển sang Claude Managed Agents.

## Đã kiểm chứng / chưa kiểm chứng

- Đã chạy: 35 test (luật đặt lịch, vòng lặp agent với client giả, API HTTP), và chạy `api.py` thật rồi gọi bằng curl.
- Chưa chạy với API thật: cuộc hội thoại `agent.py` với Claude.
