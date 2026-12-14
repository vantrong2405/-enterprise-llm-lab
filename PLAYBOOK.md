# Quy trình cho một công ty mới (và cho mỗi phiên bản mới)

Làm theo thứ tự. Mỗi bước nói rõ **làm gì**, **lệnh nào**, và **đo cái gì** trước khi sang bước sau. Số liệu trong các ví dụ lấy từ TOMOSIA (v1 và v2, 14/12/2026).

Ghi nhớ trước khi bắt đầu:
- Model gốc `Qwen3-0.6B-Base` dùng lại được. Mỗi công ty vẫn cần một model riêng vì model **ghi nhớ** tài liệu, không tra cứu lúc hỏi. Tài liệu đổi thì train phiên bản mới.
- Chỉ đo trên **file sẽ deploy** (Q4_K_M qua Ollama). Số đo trên Kaggle chỉ để tham khảo.
- Chưa tốn GPU thì chưa kết luận nguyên nhân. Xem câu sai trước (bước 5).

## 1. Chuẩn bị công ty (không tốn GPU)
1. Sao chép một thư mục trong `customers/` (ví dụ `tomosia-vn`) thành `customers/<tên>/`. Tên theo kiểu `<công ty>-vn`, chữ thường, dấu gạch ngang.
2. Đặt tài liệu gốc vào `raw/`, khai báo trong `manifest.json` (mã tài liệu, tiêu đề, file, giấy phép).
3. Viết `qa_src/<chủ đề>.json`: mỗi sự kiện có câu trả lời, câu trích trong tài liệu, và **nhiều cách hỏi** (xem mẹo bên dưới).
4. Điền `brand.json` (tên, màu, `mark` và `wordmark`).
5. Build: `.venv/bin/python -m pipeline vn-build --customer customers/<tên>`. Kết quả vào `build/` (bộ train, bộ thi, khối chỉ dẫn).
6. Kiểm tra: `.venv/bin/python -m pytest tests`.

**Mẹo viết câu hỏi** (rút ra từ v1 và v2):
- Mỗi sự kiện nên có ít nhất 8 cách hỏi: nói đời thường, viết tắt, **không dấu**, có chữ tiếng Anh, hỏi gián tiếp. Lần 2 chỉ thêm 84 dòng (5%) mà câu diễn đạt lạ tăng từ 4/28 lên 14/28.
- Thêm **nhiều câu ngoài phạm vi**, gồm cả câu gần giống chủ đề có thật nhưng tài liệu không nói tới. Lần 1 và 2 chỉ có 3% dòng từ chối và model từ chối đúng rất ít (khoảng 1/5).
- Tách riêng bộ thi, **không train trên câu thi**. Giữ một mẫu câu gốc cố định làm "bộ hồi quy" để thấy bản mới có làm hỏng thứ cũ không.

## 2. Train trên Kaggle (khoảng 30 phút GPU)
1. Tạo `train/<tên>/kernel-metadata.json` từ một thư mục có sẵn: đổi `id`, `title` và `dataset_sources`. Cần biến môi trường `KAGGLE_API_TOKEN`.
2. Đẩy dữ liệu: `tools/kaggle-push.sh data customers/<tên> <tên-dataset>`.
3. Đẩy job: `tools/kaggle-push.sh kernel train/<tên>`.
4. Trong `train/train.py` các thiết lập đổi được bằng biến môi trường: `SEGS` (mặc định `8,8,8` epoch), `LR`, `RANK`, `BATCH`, `QUANTS`. Muốn chỉ xuất bản dùng thật thì đặt `QUANTS=q4_k_m` (đỡ tải về hơn 1 GB).
5. Hàng đợi GPU có thể mất vài giờ. Kiểm tra: `.venv/bin/kaggle kernels status <id>`.
6. Tải kết quả, **chỉ lấy file cần**: `.venv/bin/kaggle kernels output <id> -p <thư-mục> --file-pattern '(^|/)(result\.json|answers-e24\.json|qwen3-0\.6b-q4_k_m\.gguf)$'`. Tải cả thư mục sẽ kéo cả file f16 1,1 GB.

Đừng tăng epoch để "thông minh hơn": 8 → 16 → 24 epoch gần như không cải thiện và làm trò chuyện thường tệ đi (16/18 xuống 12/18).

## 3. Lưu model đúng chỗ
1. Tạo `models/<tên>/v1-qwen3-0.6b/`, đặt file `qwen3-0.6b-q4_k_m.gguf` vào. Số phiên bản tăng mỗi lần train, không bao giờ ghi đè.
2. Viết `README.md` cho thư mục đó (mẫu: một thư mục có sẵn): trạng thái, model làm gì, **tốt hơn bản trước ở đâu**, kết quả đo, sha256 (`shasum -a 256`), lệnh tải.
3. Thêm một dòng vào `models/README.md` và `models/<tên>/README.md`.
4. Upload: `hf upload trongtk789/llm-enterprise-rnd-models models . --include '*.gguf' --include '*.md'`. Cần `HF_TOKEN` trong `.env`. File `.gguf` không bao giờ commit vào git.

## 4. Đo bản Q4 qua Ollama (không đụng model đang chạy)
1. Chạy một Ollama riêng để không ảnh hưởng gì đang dùng: `OLLAMA_HOST=127.0.0.1:11439 OLLAMA_MODELS=<thư-mục-riêng> OLLAMA_NUM_PARALLEL=1 ollama serve`.
2. Nạp model: `sed "s|__GGUF__|<đường dẫn .gguf>|" deploy/Modelfile.template > Modelfile && ollama create <tên>-v<N> -f Modelfile`. Tên Ollama theo `<khách>-v<số>`.
3. Hỏi cả bộ thi: `python tools/measure.py ollama <tên> <tên-ollama>` (ghi tốc độ và câu trả lời). Thí nghiệm TOMOSIA có script riêng `experiments/tomosia-paraphrase/paraphrase.py` với các nhóm câu `new`, `regression`, `original`, dùng làm mẫu.
4. So **cùng máy, cùng bộ đề, cùng cài đặt** (`temperature 0`) với bản trước. Ghi ba thứ: số câu đúng cả nội dung lẫn nguồn, số câu từ chối đúng, số câu trò chuyện thường đúng.
5. Gọi thẳng API Ollama (`/api/generate`, `raw: true`) nên phép đo không lẫn với lỗi giao diện. Nó cũng **không đo** phần app chặn câu không có nguồn.

Ngưỡng nên có trước khi deploy: không chỉ số nào tụt so với bản đang chạy, và nhóm câu diễn đạt lạ phải tăng.

## 5. Xem câu sai trước khi train lại (miễn phí)
Mở file câu trả lời, lấy những câu sai, xếp theo loại (diễn đạt lạ, từ chối, nhiều chính sách gần nhau, sai số). Chỉ thêm dữ liệu cho loại thực sự sai. Mẫu nhỏ (28, 5, 4 câu) dễ nhìn nhầm: chênh vài câu có thể chỉ do may rủi.

## 6. Deploy lên VPS (xem `deploy/README.md`)
1. Tải file về VPS từ HuggingFace (repo public), kiểm tra sha256 khớp README.
2. Nạp thành model Ollama mới, **giữ model cũ** trong Ollama để quay lại.
3. Sao lưu `/etc/llm-app.env`, đổi `OLLAMA_MODEL`, `sudo systemctl restart llm-app`.
4. Thử **qua chính app** với một bộ câu thật có đáp án (nhóm lạ lẫn nhóm gốc), so với bản cũ. Câu tự gõ không có khối chỉ dẫn cố định sẽ cho kết quả lạc đề, không phản ánh app thật.
5. Có vấn đề thì đặt lại `OLLAMA_MODEL` cũ và restart.
6. Sửa trạng thái trong các README (đang chạy, thay thế, giữ làm dự phòng).

## Lỗi đã gặp, tránh lặp lại
- **Đừng xóa file model trước khi chắc đã có bản sao khác.** Từng lỡ xóa model VN SoftCo khi dọn dẹp, may tải lại được từ Kaggle.
- **Script chạy ngầm có thể chết** (script tự tải kết quả Kaggle chết lúc 22:51, không ai biết suốt đêm). Khi chờ job dài, hãy kiểm tra trạng thái bằng lệnh thay vì tin vào script.
- Phải thử trên **file sẽ chạy thật**: bản Kaggle và bản Q4 lệch nhau (16/28 so với 14/28).
- Đổi tên hay xóa thứ gì thì `git grep` tên cũ, sửa mọi tài liệu và import, chạy lại test.
- Không để tên server, tên miền, khóa vào repo. Token HuggingFace và khóa `.pem` giữ ngoài repo.
- Token HuggingFace nên xóa khi không còn cần upload.

## Thời gian tham khảo (TOMOSIA)
- Train trên GPU T4: 8 epoch mất 645 giây (đã đo), nên 24 epoch khoảng 30 phút (ước tính). Hàng đợi Kaggle thêm vài giờ.
- Hỏi 149 câu qua Ollama trên CPU laptop: ước tính 10 đến 12 phút cho mỗi phiên bản.
- Đổi model trên VPS: ước tính 10 phút.
