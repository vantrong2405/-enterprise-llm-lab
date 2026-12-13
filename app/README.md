# Chat app

Giao diện hỏi đáp tiếng Việt (Next.js, TanStack Query). Gọi mô hình qua Ollama, hiện câu trả lời kèm nguồn, kiểm nguồn trước khi hiện.

```bash
cd app && npm install
cp .env.example .env.local        # DATA_DIR, OLLAMA_URL, OLLAMA_MODEL
npm run dev                        # http://localhost:3100
npm test                           # 14 kiểm thử (nguồn, thương hiệu, hiệu ứng gõ, truy vết)
npm run typecheck
```

Cần dữ liệu do pipeline tạo: `python -m pipeline vn-build --customer customers/<tên>` (ghi `build/chunks.jsonl`, `viewer.json`, `qa.jsonl`, `system.txt`).

| API | Việc |
|---|---|
| `POST /api/chat/stream` | Hỏi qua SSE: lúc mô hình viết chỉ gửi tiến độ; câu trả lời và nguồn gửi **một lần sau khi đã kiểm nguồn** |
| `POST /api/chat` | Hỏi không streaming (cùng kiểm nguồn) |
| `GET /api/sources`, `/api/source/[id]`, `/api/file/[id]` | Tài liệu gốc để hiện nguồn |
| `GET /api/quickset` | 10 câu mẫu lấy từ đề thi, kèm khối chỉ dẫn cố định |
| `GET /api/brand/[mark\|wordmark]` | Logo của doanh nghiệp (theo `brand.json`) |

Biến môi trường: `DATA_DIR` (thư mục doanh nghiệp), `OLLAMA_URL`, `OLLAMA_MODEL`, `BASIC_AUTH=user:password` (bật đăng nhập; nên dùng qua HTTPS), `NEXT_DIST_DIR` (chạy nhiều bản cạnh nhau), `NEXT_OUTPUT=standalone` (đóng gói gọn để triển khai, xem `deploy/DEPLOY.md`). Kịch bản e2e ở `e2e/`.
