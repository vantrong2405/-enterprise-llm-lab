<div align="center">

# LLM Enterprise R&D

**Mô hình ngôn ngữ nhỏ học tài liệu của một công ty và trả lời từ những gì đã học, chạy ngay trên máy của bạn.**

[English](README.md) · [Tiếng Việt](README.vi.md)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs)
![Mô hình gốc](https://img.shields.io/badge/mô_hình_gốc-Qwen3--0.6B-6f42c1)
![Huấn luyện](https://img.shields.io/badge/huấn_luyện-LoRA-0e8a16)
![Chạy bằng](https://img.shields.io/badge/chạy_bằng-Ollama-333)

<img src="assets/demo-answer.gif" alt="Hỏi một câu và nhận câu trả lời kèm tài liệu nguồn" width="820">

</div>

## Giới thiệu

Hầu hết công cụ "chat với tài liệu" tìm trong tài liệu mỗi lần có câu hỏi (RAG). Dự án này đi hướng khác: **huấn luyện một mô hình nhỏ một lần trên tài liệu của công ty, nén gọn, rồi chạy tại chỗ.** Không có chỉ mục tìm kiếm, không gọi API bên ngoài, dữ liệu không rời khỏi máy.

- **Nhỏ**: Qwen3-0.6B-Base kèm lớp LoRA; bản nén (Q4_K_M) khoảng 400 MB, chạy được trên máy chủ 2 vCPU, không cần card đồ họa.
- **Riêng tư**: mô hình chạy bằng Ollama trên máy hoặc VPS của bạn.
- **Có kiểm chứng**: mỗi câu trả lời ghi nguồn tài liệu. Ứng dụng kiểm tra nguồn trước khi hiện chữ; câu không kiểm chứng được sẽ bị thay bằng "chưa tìm thấy căn cứ trong tài liệu công ty".
- **Theo từng công ty**: mỗi thư mục `customers/<tên>/` chứa tài liệu, thương hiệu và hai file cấu hình nhỏ. Kèm sẵn hai công ty làm ví dụ.

<div align="center">
<img src="assets/demo-blocked.gif" alt="Câu hỏi ngoài tài liệu bị chặn thay vì trả lời bằng chữ bịa" width="820">
</div>

## Cách hoạt động

```mermaid
flowchart LR
  A[Tài liệu công ty<br/>md · pdf · bảng · SQLite] --> B[pipeline<br/>làm sạch, cắt đoạn, tạo hỏi-đáp]
  B --> C[Huấn luyện LoRA<br/>Qwen3-0.6B-Base]
  C --> D[Xuất GGUF<br/>f16 · q8_0 · q4_k_m]
  D --> E[Ollama]
  E --> F[Ứng dụng chat<br/>kiểm tra nguồn trước khi hiện]
```

## Bắt đầu nhanh

Cần: Python 3.11+, Node 20+, [Ollama](https://ollama.com).

```bash
# 1. Phía Python: tạo bộ học và bộ thi, chạy kiểm thử
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pipeline vn-build --customer customers/vn-softco
.venv/bin/pytest -q

# 2. Tạo mô hình trong Ollama từ file GGUF (mẫu: deploy/Modelfile.template)
ollama create llm-rnd-vn-q4km -f Modelfile

# 3. Chạy ứng dụng chat
cd app && npm install && cp .env.example .env.local && npm run dev   # http://localhost:3100
```

File mô hình (GGUF Q4_K_M, 378 MB mỗi file) không nằm trong git. Chúng ở repo HuggingFace công khai và được ghi theo khách hàng và phiên bản trong [`models/README.md`](models/README.md). Huấn luyện chạy trên GPU của Kaggle: xem `train/` và `tools/kaggle-push.sh`. LoRA adapter nằm trong kết quả của kernel Kaggle.

## Cấu hình

Ứng dụng chat (`app/.env.local`):

| Biến | Công dụng |
|---|---|
| `DATA_DIR` | Thư mục công ty, ví dụ `../customers/vn-softco` |
| `OLLAMA_URL` / `OLLAMA_MODEL` | Nơi chạy mô hình và tên mô hình |
| `NEXT_DIST_DIR` | Thư mục build, để chạy nhiều bản cạnh nhau |
| `NEXT_OUTPUT=standalone` | Bản build gọn để triển khai |

Mỗi công ty: `customers/<tên>/company.json` (tên và cách diễn đạt dùng khi huấn luyện) và `brand.json` (logo, màu, câu hỏi mẫu).

## Cấu trúc dự án

| Đường dẫn | Nội dung |
|---|---|
| `pipeline/` | Đọc tài liệu, làm sạch, cắt đoạn có nguồn, tạo bộ học và bộ thi, chấm điểm |
| `train/` | Kịch bản huấn luyện LoRA (Unsloth) và xuất GGUF, kèm cấu hình job Kaggle cho từng công ty |
| `models/` | Danh mục các phiên bản mô hình đã train theo công ty; file nằm trên Hugging Face ([models/README.md](models/README.md)) |
| `app/` | Ứng dụng chat Next.js, giao diện riêng từng công ty ([app/README.md](app/README.md)) |
| `customers/` | Tài liệu và thương hiệu của từng công ty |
| `deploy/` | Cập nhật app trên VPS, đổi mô hình, ghi chú máy chủ ([deploy/README.md](deploy/README.md)) |
| `tools/` | Đẩy job lên Kaggle, đo tốc độ, so sánh các mức nén |
| `experiments/` | Thử nghiệm tách khỏi code chính ([experiments/README.md](experiments/README.md)) |
| `scratch/` | Dữ liệu chạy, log, mô hình và kết quả thô trên máy local, được Git bỏ qua ([hướng dẫn tổ chức](docs/scratch-layout.md)) |
| `docs/` | Báo cáo dự án và ví dụ kiểm thử ứng dụng ([docs/README.md](docs/README.md)) |
| `tests/` | Kiểm thử pipeline |
| `assets/` | Ảnh dùng trong README |
| `tomosia-vn-demo-slides.html` | Bộ 10 slide tiếng Việt về fine-tuning Qwen3 bằng LoRA: dữ liệu train, loss chỉ trên answer, cấu hình train, đánh giá và xuất Q4; dùng phím mũi tên để trình chiếu, F để bật toàn màn hình |

## Triển khai

Ứng dụng và mô hình chạy qua HTTPS trên một VPS nhỏ (đã thử với 2 vCPU, 2 GB RAM, không GPU). `deploy/push-app.sh` cập nhật bản đang chạy chỉ bằng một lệnh. Các bước và số đo thực tế: [deploy/README.md](deploy/README.md).

## Thêm công ty hoặc phiên bản mô hình mới

Làm theo quy trình từng bước trong [PLAYBOOK.md](PLAYBOOK.md): chuẩn bị dữ liệu, train trên Kaggle, đo, lưu model, deploy.

## Kết quả và hạn chế

Xem độ chính xác, tốc độ và các điểm yếu đã biết trong [báo cáo dự án](docs/report.md). Mô hình 0,6B học được dữ kiện của một công ty, nhưng vẫn có thể bịa khi câu hỏi nằm ngoài tài liệu, nên ứng dụng kiểm tra nguồn trước khi hiện chữ.
