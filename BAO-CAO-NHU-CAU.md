# Nhu cầu thị trường AI / automation, khảo sát ngày 24/12/2026

## Kết luận ngắn

Thị trường đang trả tiền cho người **nối AI vào quy trình có sẵn của doanh nghiệp và chứng minh được nó chạy đúng**,
không phải người biết viết prompt. Năm kỹ năng lặp lại nhiều nhất trong tin tuyển dụng và tin thuê freelance:

1. **Evals** (đo chất lượng đầu ra AI): xuất hiện nhiều nhất trong tin tuyển AI engineer, mà ít ứng viên làm.
2. **Agent gọi tool**: đặt lịch, tra đơn, xử lý yêu cầu khách.
3. **RAG**: chatbot trả lời từ tài liệu nội bộ.
4. **Tích hợp và tự động hoá**: webhook, REST API, n8n / Make / Zapier, nối CRM.
5. **MCP**: còn ít tin nhắc tới nhưng tăng nhanh, người làm được còn hiếm.

Ba dự án trong thư mục này cùng LeadDesk và DocDesk (kho riêng) được chọn để chứng minh các kỹ năng trên.

## 1. Tin tuyển AI engineer (quốc tế)

| Kỹ năng | Tỷ lệ tin nhắc tới | Mẫu khảo sát |
|---|---|---|
| Python | 71% | 3.449 tin, tháng 5/2026 |
| LLM | 66% | 3.449 tin, tháng 5/2026 |
| Evals (đánh giá AI) | 56% | 390 tin, năm 2026 |
| AI agent | 50% | 390 tin, năm 2026 |
| RAG | 26% đến 29% | 390 tin và một mẫu khác |
| MCP | khoảng 16%, dưới 20% | một mẫu tin năm 2026 |

- Python và LLM là mức sàn, ai cũng phải có. Thứ phân biệt ứng viên là evals, agent, RAG.
- Trong một mẫu, 78% tin nhắc "agent" cũng nhắc RAG: hai kỹ năng này thường đi cùng nhau.
- Một phân tích tin tuyển trên Hacker News cho thấy evals và MCP, cả hai xuất phát từ số 0, đã vượt "prompt engineering".
- Các bài viết về portfolio đều lặp lại: 3 đến 4 dự án làm kỹ, chạy được, có đo lường thì hơn 10 bản sao chép demo;
  bộ eval là tín hiệu mạnh nhất. Lưu ý đây là ý kiến người viết blog, không phải khảo sát nhà tuyển dụng.

## 2. Freelance (Upwork)

- Nhu cầu kỹ năng có chữ "AI" tăng **109%** so với năm trước, các kỹ năng khác tăng 23%.
- **AI integration tăng 178%**, phát triển chatbot AI tăng 71%.
- Việc lặp lại (nhập liệu) giảm mạnh.
- Các loại việc xuất hiện nhiều trong tin thuê:
  - Voice agent nghe máy và đặt lịch (lễ tân AI cho phòng khám, văn phòng luật, bất động sản).
  - Lọc và chăm sóc lead: trả lời tự động, lọc lead rác, nhắc lịch, đẩy vào CRM, báo qua Telegram/WhatsApp.
  - Workflow n8n có AI agent bên trong.
- Bộ công cụ hay đi cùng nhau trong hồ sơ freelancer: n8n, nền tảng voice (Vapi, Retell), Twilio, GoHighLevel, Claude.

## 3. Việt Nam

- Có tin tuyển **AI Automation Engineer (n8n)** trên nhiều trang việc làm trong nước.
- Yêu cầu hay gặp: RAG, AI agent, n8n / Make / Zapier, REST API, webhook, JSON, Python và SQL cơ bản.
- Việc phải làm: dựng quy trình tự động, chatbot và trợ lý nội bộ, **nối AI vào CRM, OMS, phần mềm kế toán**,
  đào tạo nhân viên dùng AI, theo dõi chi phí công cụ, bảo mật dữ liệu.
- Lương trong các tin lẻ dao động rất rộng (có tin ghi tới 45 triệu, có tin 1.150 USD, có tin 60 đến 80 triệu). Đây là
  từng tin riêng lẻ, không phải khảo sát lương, và một số tin đã hết hạn.
- Zalo OA đã có sẵn chatbot AI cơ bản, các nền tảng bán hàng cũng tích hợp sẵn. Phần còn giá trị cho người làm dịch vụ
  là **cấu hình theo quy trình riêng của từng ngành** và xử lý tiếng Việt cho đúng ý khách.

## 4. Doanh nghiệp trả bao nhiêu (tham khảo, số tự công bố của các agency)

| Dịch vụ | Phí dựng | Phí hàng tháng |
|---|---|---|
| Bot lọc lead | 1.000 đến 5.000 USD | 300 đến 1.200 USD |
| Xử lý chứng từ | 1.000 đến 8.000 USD | 200 đến 2.000 USD |
| Voice agent nghe máy, đặt lịch | 3.000 đến 8.000 USD | tuỳ gói |
| Chatbot cơ bản | 500 đến 3.000 USD | 100 đến 500 USD |

Các con số lệch nhau nhiều giữa các nguồn, và nguồn đều là bên bán dịch vụ nên có thể bị đẩy cao. Chỉ nên dùng để
biết bậc giá, không dùng để báo giá.

## 5. Về MCP

- Dùng MCP **nội bộ doanh nghiệp** nhiều hơn dùng server công khai. Server công khai thì chỉ khoảng 10 cái được dùng
  nhiều, phần còn lại gần như không có người dùng.
- Vậy cơ hội không nằm ở việc viết thêm một server công khai, mà ở việc viết server cho dữ liệu riêng của từng công ty
  (đơn hàng, kho, CRM) một cách an toàn. Dự án 02 đi theo hướng này.

## 6. Từ nhu cầu tới dự án

| Dự án | Kỹ năng chứng minh | Hợp với loại việc |
|---|---|---|
| 01-rag-eval | RAG, evals | AI engineer; chatbot hỏi đáp từ tài liệu |
| 02-shop-mcp | MCP, SQL, bảo mật khi giao dữ liệu cho model | AI engineer; tích hợp trợ lý AI vào dữ liệu nội bộ |
| [LeadDesk](https://github.com/kophaihoang/lead-desk) | chatbot, lưu và lọc lead, Google Sheet, Telegram | AI automation engineer (trong nước); việc lọc lead trên sàn freelance |
| 04-booking-agent | agent gọi tool, theo dõi chi phí | việc lễ tân AI / đặt lịch; vị trí làm agent |
| [DocDesk](https://github.com/kophaihoang/doc-desk) | bóc tách có cấu trúc, kiểm soát sai số, người duyệt | việc xử lý chứng từ; tự động hoá kế toán |

## Hạn chế của khảo sát này

- Làm bằng tìm kiếm web trong một buổi, đọc bản tóm tắt kết quả, **không duyệt trực tiếp từng trang tuyển dụng** và
  không đếm tin đăng. Các tỷ lệ là của người khác công bố.
- Phần lớn số liệu là từ đầu đến giữa năm 2026, chưa chắc đúng với tháng 12/2026.
- Số liệu Upwork là của chính Upwork, không đại diện cho toàn thị trường freelance.
- Phần Việt Nam dựa trên vài tin tuyển lẻ và bài quảng cáo, chưa có số liệu thị trường độc lập.

## Nguồn

Tuyển dụng AI engineer:
- [AI Engineer skills companies want in 2026: 3,449 posting analysis](https://dev.to/gnana_6392e836fd500a957dc/ai-engineer-skills-companies-want-in-2026-3449-posting-analysis-5f9l)
- [What 1,000+ job descriptions reveal about the AI Engineer role in 2026](https://alexeyondata.substack.com/p/what-1000-job-descriptions-reveal)
- [The AI skills that actually show up in job postings right now](https://kdnuggets.com/the-ai-skills-that-actually-show-up-in-job-postings-right-now)
- [The 10 AI skills employers actually asked for in 32,924 Hacker News job posts](https://levelup.gitconnected.com/the-10-ai-skills-employers-actually-asked-for-in-32-924-hacker-news-job-posts-and-prompt-239a8272445d)
- [AI developer hiring: skills that matter 2026](https://www.digitalapplied.com/blog/ai-developer-hiring-skills-that-matter-2026)
- [5 AI portfolio projects that actually get you hired in 2026](https://dev.to/klement_gunndu/5-ai-portfolio-projects-that-actually-get-you-hired-in-2026-5bpl)
- [Ultimate guide: AI engineering portfolios](https://www.dataexpert.io/blog/ultimate-guide-ai-engineering-portfolios)

Freelance:
- [Upwork: In-Demand Skills 2026](https://upwork.com/research/in-demand-skills-2026)
- [Upwork: AI automation jobs in 2026](https://www.upwork.com/resources/ai-automation-jobs-in-2026)
- [Upwork: Is chatbot development in demand in 2026?](https://www.upwork.com/resources/is-chatbot-development-in-demand)
- [Fast Company: demand for AI-related skills is up 109%](https://fastcompany.com/91492708/demand-for-ai-related-skills-is-up-109-since-last-year-what-that-means-for-you)
- [Freelance skills split in 2026 as AI work booms](https://www.selfemployed.com/news/freelance-skills-demand-shift-2026/)
- [Upwork: tìm việc n8n](https://www.upwork.com/nx/search/jobs/?q=n8n)
- [What buyers want from AI automation](https://tallyfy.com/what-buyers-want-ai-automation/)

Việt Nam:
- [CareerViet: việc làm n8n](https://careerviet.vn/viec-lam/n8n-kn2-vi.html)
- [Joboko: AI Automation Engineer (n8n)](https://vn.joboko.com/viec-lam-ai-automation-engineer-n8n-xvi6647008)
- [JobsGO: AI/Automation Engineer](https://jobsgo.vn/viec-lam/ai-automation-engineer-29210995431.html)
- [123job: AI Engineer (RAG, LangChain, Python, n8n)](https://www.123job.vn/viec-lam/ai-engineer-rag-langchain-python-n8n-thu-nhap-toi-45-trieu-y9BwopevrA)
- [TopCV: việc làm automation engineer](https://www.topcv.vn/tim-viec-lam-automation-engineer)
- [Zalo: AI ecosystems](https://zalo.me/en/post/ai-ecosystems)
- [Tinhte: vì sao AI chatbot tiếng Việt chưa hiểu ý định khách hàng](https://tinhte.vn/posts/67315376/)

Giá dịch vụ:
- [What do AI automation services actually cost: the 2026 pricing reality](https://dev.to/jahanzaibai/what-do-ai-automation-services-actually-cost-the-2026-pricing-reality-595k)
- [AI automation agency pricing 2026: real packages and numbers](https://superdupr.com/blog/ai-automation-pricing)
- [AI automation pricing explained](https://digitalagencynetwork.com/ai-automation-pricing/)

MCP:
- [The Pragmatic Engineer: MCP deep dive](https://newsletter.pragmaticengineer.com/p/mcp-deepdive)
- [When is MCP actually worth it](https://thenewstack.io/when-is-mcp-actually-worth-it/)
- [10 real-world enterprise MCP use cases](https://www.cdata.com/blog/enterprise-mcp-use-cases-cio-guide)
