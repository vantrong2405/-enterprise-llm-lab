# Bảng thử nghiệm W-03 (Next.js + TanStack Query)

Một app Next.js: giao diện (React, TanStack Query) và API (route handlers) cùng một dự án.

```
cd app && npm install
cp .env.example .env.local      # DATA_DIR, OLLAMA_URL, OLLAMA_MODEL
npm run dev                      # http://localhost:3100
npm test                         # 8 kiểm thử cho phần server
```

Cần có dữ liệu do pipeline Python tạo: `build/chunks.jsonl`, `build/viewer.json` (`python -m pipeline export --customer ...`), `build/qa.jsonl`.

| API | Việc |
|---|---|
| `POST /api/chat` | Gửi câu hỏi tới Ollama đúng định dạng đã train (`Question: ...\nAnswer:`), tách trích dẫn, đối chiếu từng trích dẫn với kho đoạn, kiểm số liệu theo từng vế câu |
| `GET /api/sources`, `/api/source/[id]` | Danh sách và nội dung tài liệu gốc để trình xem hiển thị |
| `GET /api/file/[id]` | PDF gốc (chỉ tệp có trong manifest) để mở ở `#page=N` |
| `GET /api/quickset` | 10 câu cố định lấy từ bộ eval |

`scripts/mock-ollama.mjs` là bản giả lập Ollama dùng để thử giao diện trích dẫn khi chưa có mô hình đầy đủ.
