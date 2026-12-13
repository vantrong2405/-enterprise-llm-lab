# LLM doanh nghiệp: một mô hình nhỏ học tài liệu công ty

Dự án R&D: **huấn luyện một mô hình ngôn ngữ nhỏ cho một doanh nghiệp**, nén gọn, chạy tại chỗ bằng Ollama và gắn vào ứng dụng chat. Mô hình tự trả lời từ cái nó đã học, **không dùng RAG** (không tìm kiếm tài liệu lúc hỏi). Không cần là mô hình giỏi nhất, cần nhỏ, rẻ, tự chạy được.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs)
![Base](https://img.shields.io/badge/base-Qwen3--0.6B-6f42c1)
![LoRA](https://img.shields.io/badge/fine--tune-LoRA-0e8a16)
![Ollama](https://img.shields.io/badge/serve-Ollama-333)
![Model](https://img.shields.io/badge/Q4__K__M-397%20MB-blue)

![Hỏi và nhận câu trả lời kèm tài liệu](assets/demo-answer.gif)

*Hỏi bằng tiếng Việt, trợ lý trả lời kèm đoạn tài liệu công ty để đối chiếu. Chi tiết kỹ thuật nằm trong mục bấm mở, người dùng không cần xem.*

## Cách hoạt động

```mermaid
flowchart LR
  A[Tài liệu công ty<br/>md · pdf · bảng · SQLite] --> B[pipeline<br/>làm sạch, cắt đoạn, sinh câu hỏi-đáp]
  B --> C[LoRA trên<br/>Qwen3-0.6B-Base]
  C --> D[GGUF<br/>f16 · q8_0 · q4_k_m]
  D --> E[Ollama<br/>chạy tại chỗ]
  E --> F[Ứng dụng chat<br/>kiểm tra nguồn trước khi hiện]
```

- **Dạy bằng LoRA**: chỉ huấn luyện một lớp nhỏ gắn thêm, tài liệu công ty vào mô hình qua các cặp hỏi-đáp.
- **Nén**: Q4_K_M còn 397 MB mà điểm gần như không đổi.
- **Không tin mù quáng**: ứng dụng kiểm tra nguồn mà mô hình nêu. Nguồn không có thật thì chữ mô hình viết **không bao giờ hiện**, chỉ hiện "chưa tìm thấy căn cứ".

![Câu ngoài tài liệu bị chặn](assets/demo-blocked.gif)

*Câu hỏi ngoài tài liệu: mô hình bịa một nguồn, ứng dụng phát hiện và không hiện chữ bịa.*

## Kết quả đã đo

| Doanh nghiệp | Trước khi huấn luyện | Sau khi huấn luyện |
|---|---|---|
| Lục Bảo Phần mềm (32 tài liệu tự dựng) | 13 / 240 câu đúng | **207 / 240** |
| TOMOSIA VIETNAM (44 tài liệu mô phỏng từ thông tin công khai) | 23 / 366 | **321 / 366** |

Đo trên bộ đề thi tách riêng, không trùng dữ liệu học. Chạy thử trên VPS 2 vCPU: 2–4,8 giây mỗi câu, dùng khoảng 800 MB RAM.

**Điểm yếu (đã đo, chưa khắc phục):** bịa câu trả lời khi tài liệu không nói gì (từ chối đúng chỉ 4/32 và 10/44 câu), lẫn số liệu trong cùng một đoạn, quên bớt khả năng chat thường (53→51; 52→45). Q2_K hỏng. Chưa thử MoE, BitNet; chưa có dữ liệu doanh nghiệp thật. Xem [`REPORT.md`](REPORT.md).

## Chạy thử

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q                                          # 21 kiểm thử

.venv/bin/python -m pipeline vn-build --customer customers/vn-softco   # dữ liệu học + đề thi
ollama create llm-rnd-vn-q4km -f <Modelfile>                 # mẫu ở deploy/Modelfile.template
cd app && npm install && cp .env.example .env.local && npm run dev    # http://localhost:3100
```

LoRA và GGUF nặng nằm ở `artifacts/` (không đưa lên git). Huấn luyện chạy trên Kaggle GPU: `tools/kaggle_push.sh`.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `pipeline/` | Đọc tài liệu, làm sạch, cắt đoạn gắn nguồn, tạo bộ học và bộ thi, chấm điểm |
| `train/` | Kịch bản LoRA (Unsloth) và xuất GGUF |
| `app/` | Ứng dụng chat Next.js, giao diện riêng cho từng công ty ([hướng dẫn](app/README.md)) |
| `customers/` | Dữ liệu và thương hiệu từng doanh nghiệp (`company.json`, `brand.json`) |
| `deploy/` | Cài lên VPS, HTTPS, đăng nhập ([DEPLOY.md](deploy/DEPLOY.md)) |
| `tools/` | Đo tốc độ và so sánh các mức nén |
| `documents/` | Bộ tài liệu phân tích nghiệp vụ (mở `documents/index.html`) |

## Triển khai

Có sẵn bộ cài cho một VPS nhỏ (4 GB RAM): mô hình chạy cục bộ, ứng dụng phía sau đăng nhập và HTTPS. Các bước và số đo thực tế: [`deploy/DEPLOY.md`](deploy/DEPLOY.md).

## Tài liệu

Mục tiêu, yêu cầu, giải pháp, quyết định và rủi ro nằm trong [`documents/`](documents/index.html) (tiếng Việt). Kết quả đo chi tiết: [`REPORT.md`](REPORT.md).
