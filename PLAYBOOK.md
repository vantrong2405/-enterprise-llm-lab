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
3. Hỏi cả bộ thi: `python tools/measure.py ollama <tên> <tên-ollama>` (ghi tốc độ và câu trả lời). Thí nghiệm TOMOSIA có script riêng `experiments/tomosia-vn/paraphrase/paraphrase.py` với các nhóm câu `new`, `regression`, `original`, dùng làm mẫu.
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

## Dùng đủ chỗ GPU (Kaggle 2 chỗ, Colab 1 chỗ)
- Ba lượt chạy cùng lúc: 2 Kaggle (có thể xuất file Q4) và 1 Colab (chỉ lấy câu trả lời, không xuất file). Trước khi chờ, kiểm tra từng slot và giữ monitor cho mọi kernel Kaggle. Nếu có slot trống, chỉ mở thí nghiệm trả lời một câu hỏi cụ thể; không chạy chỉ để lấp slot. Colab chạy trong tab, cần kiểm tra tab trực tiếp.
- Colab: đưa dữ liệu vào chính notebook (nén, mã hóa chữ), in kết quả nén ra cuối; tạo bằng `experiments/tomosia-vn/multipart/make_colab.py`. `/kaggle` trên Colab chỉ đọc nên `train.py` có `INPUT_DIR`, `OUT_DIR`. Hiện "Too many sessions" thì đóng phiên cũ của mình.
- Hai thứ đã làm sai và tốn thời gian: (1) so với v2 mà dạy 8 vòng trong khi v2 dạy **24 vòng** (v2 có mất mát 0,010, bản 8 vòng 0,11), nên bộ thi thường thấp hơn 40 câu; (2) tin một lần chạy: cùng dữ liệu, đổi hạt giống thì có nhóm lệch hơn 20 câu (không dấu 95 đến 124, hỏi lại bảng mới 0 đến 4 trên 8). Chạy ít nhất hai hạt giống trước khi chọn.
- Đo TOMOSIA Q4 ngày 2026-12-15/16: cùng Ollama, bộ thi 465 câu, nhiệt độ 0. v2 đạt 317/365 câu chính xác, từ chối nhầm 2/365, trò chuyện thường 47/56. Ba Q4 của lượt thử F-only (trước đây gọi là v3, không phát hành) đạt: seed 3407 là 325/365, từ chối nhầm 2/365; seed 11 là 296/365, từ chối nhầm 1/365; seed 2026 là 321/365, từ chối nhầm 3/365. Trên bộ paraphrase, v2 đạt 14/28 câu đúng cả nội dung và nguồn, còn ba seed lượt thử F-only lần lượt chỉ đạt 9/28, 7/28, 3/28. Lượt thử F-only không qua cổng phát hành; không chọn seed dựa riêng vào điểm thường cao nhất. Trên bộ 33 câu qua app local, lượt thử F-only đạt 11/12 câu số lượng, 6/16 câu ghép đủ ý và 4/5 câu chính sách mới nhất; v2 đạt 4/12, 1/16 và 3/5. Guard kiểm tra số theo token chính xác, gộp trích dẫn liền nhau có cùng mệnh đề, giữ ranh giới xuống dòng và chặn số không có nguồn ở cuối câu. Mẫu hồi quy 117 câu qua app: 84/94 chính sách đạt cả nội dung lẫn nguồn, 17/18 chat và 1/5 câu ngoài phạm vi; kết quả v2 trong lượt đối chiếu ngang ở ba chỉ số này. Kiểm tra thật trên giao diện local đủ 50/50 câu, gồm 33 câu mục tiêu và 17 câu hồi quy; có một trường hợp ngoài phạm vi hỏi về công tác Nhật được trả lời sai với trích dẫn không hỗ trợ câu hỏi. Lưu output trong `experiments/tomosia-vn/multipart/answers-v3-seed3407-ollama.json`, `answers-v3-seed11-ollama.json`, `answers-v3-seed2026-ollama.json`, `answers-v3-ui-50.json` và các file app. Q4 v3 chưa upload Hugging Face hay deploy.

## Thời gian tham khảo (TOMOSIA)
- Thời gian phụ thuộc số dòng và số bước, không ước tính chỉ theo số epoch. Trên bộ TOMOSIA F có 3.681 dòng, batch 16: ba lượt 24 epoch mất 4.377–4.788 giây GPU (khoảng 73–80 phút); mỗi lượt có 5.544 bước. Chấm 971 câu sau mỗi 8 epoch tốn 74–85 giây, xuất Q4 tốn 115–124 giây; tổng kernel có Q4 khoảng 81–83 phút, chưa tính hàng đợi Kaggle. Ghi lại `steps`, `seconds`, `loss` từ `result.json` và so cùng số dòng, batch, mã train, `MAX_NEW` trước khi kết luận tốc độ hoặc chất lượng.
- Benchmark một epoch trên 3.681 dòng/T4: Kaggle batch 16 đạt 18,45–20,18 mẫu/giây qua ba lượt đủ 24 epoch; Kaggle batch 32 đạt 14,05 mẫu/giây (262 giây, 116 bước). Colab batch 16 đạt 16,0 mẫu/giây (230 giây, 231 bước), batch 32 đạt 15,1 mẫu/giây (244 giây, 116 bước). Trong các lượt đã đo, batch 16 nhanh hơn; giữ batch 16 cho cấu hình hiện tại. Kết quả phụ thuộc runtime/GPU, và batch 32 giảm một nửa số bước nên đây không phải cùng cấu hình tối ưu hóa. Benchmark xFormers Kaggle đã xong: 0.0.35 nạp thành công, 232 giây/epoch (231 bước, 15,9 mẫu/giây) so với đối chứng PyTorch attention 240 giây (15,3 mẫu/giây). Chênh 3,3% từ một lượt mỗi cấu hình chưa chứng minh tăng tốc ổn định; chưa đổi recipe.
- Chất lượng và tốc độ phải so trên cấu hình thống nhất: cùng dữ liệu, mã train, batch, số bước, seed khi đo tốc độ, giới hạn sinh và bộ đề. `MAX_NEW` 110 so với 300 khiến điểm Kaggle thô không so trực tiếp được. Chốt bằng Q4 qua Ollama cùng tham số; lưu `result.json`, log, SHA256, answer files và cài đặt đo để tái kiểm.
- Hỏi 149 câu qua Ollama trên CPU laptop: ước tính 10 đến 12 phút cho mỗi phiên bản.
- Đổi model trên VPS: ước tính 10 phút.

### Bổ sung TOMOSIA, 2026-12-15

- Đã chấm cả ba Q4 seed 3407, 11 và 2026 bằng Ollama với cùng bộ thi/cấu hình. Seed 3407 đạt 325/365, từ chối nhầm 2/365; seed 11 đạt 296/365, từ chối nhầm 1/365, từ chối đúng ngoài phạm vi 13/44, chat 49/56; seed 2026 đạt 321/365, từ chối nhầm 3/365, từ chối đúng ngoài phạm vi 17/44, chat 51/56. Trên bộ paraphrase cũ, v2 đạt 14/28 câu đúng cả nội dung và nguồn; ba seed lượt thử F-only lần lượt đạt 9/28, 7/28 và 3/28. Vì vậy lượt thử này không qua cổng phát hành, dù seed 3407 có điểm bộ thi thường cao nhất. Kiểm tra UI 50 câu đã xong; có một trả lời sai trong hai câu ngoài phạm vi ở mẫu UI. Chưa upload/deploy.
- Benchmark cặp B16 Kaggle cùng 3.681 dòng: xFormers 0.0.35 nạp thành công, 232 giây/epoch (231 bước, 15,9 mẫu/giây); đối chứng fallback PyTorch attention 240 giây/epoch (231 bước, 15,3 mẫu/giây). Chênh 8 giây/3,3% chỉ từ một lượt mỗi cấu hình, chưa đủ bằng chứng cải thiện ổn định; cần lặp cặp benchmark trước khi đổi recipe.
- Skill tái sử dụng cho quy trình này nằm trong repo tại `.agents/skills/tomosia-training/SKILL.md`.

### Bổ sung TOMOSIA, 2026-12-16

- Chẩn đoán lượt thử F-only: F-only có 3.681 dòng; 84 cách hỏi paraphrase hiện tại có trong v2 nhưng thiếu trong F. Việc thiếu là khác biệt được quan sát; cho rằng đây là nguyên nhân giảm điểm paraphrase mới là giả thuyết. Để cô lập, tạo ablation F+84: giữ nguyên từng byte và thứ tự của 3.681 dòng, thêm đúng 84 dòng từ build hiện tại, giữ nguyên exam F 971 câu. Kiểm tra mỗi JSONL row hợp lệ, trùng câu hỏi chính xác giữa train/exam bằng 0, và trùng chính xác sau chuẩn hóa với paraphrase holdout cũ bằng 0.
- Bộ paraphrase cũ: v2 Q4 đạt 14/28 câu đúng cả nội dung và nguồn; ba Q4 lượt thử F-only đạt 9/28, 7/28, 3/28. Do đó lượt thử này không qua cổng phát hành, dù seed 3407 cao hơn ở bộ thi thường và nhóm mục tiêu app.
- Tạo trước khi huấn luyện ứng viên v3 (F+84) một heldout mới 28 câu chính sách + 4 câu ngoài phạm vi. Trên đó v2 Q4 đạt 20/28 cả nội dung và nguồn, từ chối đúng 3/4 OOS. So cả heldout cũ lẫn mới với v2; không dùng điểm raw Kaggle/Colab thay cho Q4.
- Cấu hình F+84 giữ 24 epoch/B16 (Kaggle 18.45–20.18 samples/s; Colab 16.0 samples/s ở benchmark cũ), vì batch 16 nhanh nhất trong các lượt đo và thay BATCH làm thay đổi bước tối ưu. Hai Kaggle seed xuất Q4; Colab seed thứ ba chỉ là đối chứng tốc độ/chẩn đoán trừ khi có Q4 đo cùng điều kiện.
- Lỗi dữ liệu: từng phát hiện một dòng `build/train.jsonl` có byte UTF-8 rác đầu dòng dù số dòng vẫn đủ. Trước mọi lượt train, parse JSON từng dòng và kiểm tra leak; không dùng row count làm bằng chứng duy nhất.
- Với câu hỏi nhiều ý, kiểm từng câu trả lời trước khi ghép để giữ phần có nguồn và báo riêng phần thiếu căn cứ. Khi nghiệm thu, mở từng trích dẫn từ giao diện và xem đoạn đó có áp dụng đúng đối tượng, thời điểm và tình huống không. Có lần nguồn chứa cả mức ăn trưa chung lẫn mức thực tập sinh, app đối chiếu thấy đúng con số nhưng câu trả lời vẫn dùng sai đối tượng.

### Bổ sung TOMOSIA v3 (F+84), 2026-12-16

- Tên: **v3 = F+84** (3.765 dòng). Lượt thử F-only trước đó không phát hành và không mang tên v3. Tên kernel Kaggle vẫn ghi "v4" vì đặt trước khi đổi tên; giữ nguyên.
- Hai Kaggle seed 2026 và 3407 xong, mỗi lượt khoảng 6.500–6.900 giây GPU cho 24 epoch (5.664 bước). Q4 qua Ollama, nhiệt độ 0: hai bộ paraphrase cộng lại 40/56 và 39/56 so với v2 34/56. Hơn rõ trên bộ cũ (19 và 18 so với 14 trên 28), chỉ hơn 1 câu trên bộ mới (21 so với 20), từ chối ngoài phạm vi của seed 3407 kém v2 trên bộ mới (1/4 so với 3/4). Cổng phát hành đòi cả hai seed đạt, chưa quyết định.
- Colab seed 11: notebook mở ra không có runtime, không có kết quả. Đừng tin dòng "vẫn chạy trên T4" từ monitor cũ hay log dán lại: mở tab Colab (nút hiện "Connect T4" là chưa có runtime) và `kaggle kernels status` trước khi báo trạng thái.
- `score_synth.py` lỗi `KeyError: 'style'` khi chấm file đáp án của bộ thi F; chạy được khi đọc `style` bằng `.get`. Bản sửa trong repo chưa làm.
- Điểm Kaggle chưa lượng tử hóa chỉ để so các lượt với nhau (313 và 314/365 ở epoch 24); số của bản phát hành phải đo trên file Q4 qua Ollama.

### Test v3 trên giao diện VPS, 2026-12-16 (đo thật, mỗi câu một lần)

- Test bằng cách gõ vào giao diện app trên VPS, câu mới đổi cách hỏi. Đúng: hỏi trực tiếp một thông tin (phúc lợi, phụ cấp, quy định mới nhất), câu ngoài phạm vi (thưởng tháng 13, công thức nấu ăn, giá vàng, Tết 2027), trò chuyện. Sai hoặc thiếu: câu có nhiều ý nối bằng dấu phẩy và "và" (thường chỉ trả lời một ý), câu cần tự cộng hoặc nhân (tổng phụ cấp, tiền ăn trưa cả năm, tiền làm thêm giờ: mô hình chỉ nêu các số thành phần, app chỉ tự tính được "đơn giá × số người").
- Sửa trong app (kèm test): tách câu "A và B ... là bao nhiêu?" thành hai câu hỏi riêng (`andParts` trong `plan.ts`); câu hỏi nhắc một năm mà không tài liệu nào có năm đó thì từ chối (`unknownYear` trong `chat.ts`); câu từ chối không còn hiện khối "Chi tiết kỹ thuật" và không lặp lại câu "chưa tìm thấy" ở cột nguồn.
- Dữ liệu `customers/<khách>/build` và `raw` trên VPS không đi theo `push-app.sh`. Lần này VPS còn dòng team building 1.200.000 cũ nên thẻ nguồn hiện sai mức. Sau khi đổi tài liệu phải chép lại các file đó và restart `llm-app` (sao lưu trước bằng `tar`).
- Phép tính chuyển vào app (`calcOther` trong `quantity.ts`, có test): cộng các khoản đã nêu ("tổng cộng"), nhân theo tháng ("cả năm", "N tháng"), tiền làm thêm giờ (số giờ × lương giờ do người dùng gõ × hệ số của đoạn nguồn). Chỉ tính khi mọi con số đều có trong câu trả lời đã kiểm và trong đoạn nguồn. Thử trên giao diện VPS 4/4 đúng: 1.000.000, 1.110.000, 8.160.000, 13.200.000. Không cần train lại: mô hình 0,6 tỉ tham số không cộng nhân đáng tin, nên để code làm. Còn thiếu: câu nhiều ý nối bằng dấu phẩy ("A, B, và C không ạ?") vẫn thường chỉ trả lời một ý; sửa bằng thêm mẫu "Các ý: …" vào dữ liệu train hoặc mở rộng `explicitParts`, chưa làm.
- Colab (2026-12-16): sau một lượt train dài khoảng 2 giờ, lượt tiếp theo trong cùng ngày báo "You cannot currently connect to a GPU due to usage limits", không cấp T4. Không chạy bằng CPU. Chia việc: Kaggle (2 chỗ) cho lượt cần Q4, Colab chỉ khi còn hạn mức; kiểm tra kết quả Colab ngay khi xong vì runtime tự ngắt.
- Lấy kết quả Colab: output cell cuối in `RESULT_BEGIN … RESULT_END` (gzip + base64). Giải nén ra `answers-e*.json` và `result.json`. Lượt seed 11 (328/365 thô) cho thấy cùng dữ liệu, ba seed lệch 313–328.
- G2 Q4 seed 2026 đạt 341/365 câu thường nhưng chỉ từ chối đúng 9/44 câu ngoài phạm vi. Khi đọc câu sai, phân biệt câu hỏi cùng chủ đề nhưng thiếu quy định, câu trả lời lấy nhầm thuộc tính, và câu chép sai số. Kiểm tra cả lỗi bộ chấm trước khi lấy câu sai làm dữ liệu. G4 thử thêm số mẫu có đáp án và thiếu căn cứ cân bằng trong cùng nhóm, trên đề giữ nguyên.
- Trước lượt nhiều mốc, giữ adapter của các mốc giữa để chuyển Q4 khi cần mà không train lại. Thử dựng đầu vào của job ngay trên máy local và so byte trước khi dùng GPU. Nếu hai nguồn mâu thuẫn cùng ngày hiệu lực, ghi rõ câu đề bị ảnh hưởng và tính thêm điểm khi bỏ những câu đó cho mọi model trong phép so sánh.
- Dùng cùng tên khách hàng và phép thử trong `experiments/<khách>/<phép-thử>/` và `scratch/<khách>/<phép-thử>/`. Ghi nguồn đầu vào, lệnh chạy, thiết lập và số đo trong `experiments/` để người dùng checkout mới làm lại được. Lưu dữ liệu chạy, log, adapter, Q4 và các README tra cứu trong `scratch/` ở máy local. Khi so nhiều seed, nhóm các lượt theo `seed-<số>`. [Hướng dẫn tổ chức scratch](docs/scratch-layout.md)
- Rà lại cả nhãn câu ngoài phạm vi trước khi mở đáp án ứng viên. Trong bộ giữ lại của G4, bảng công tác có mức ăn uống Hà Nội 380.000 đồng/ngày nhưng câu mẫu yêu cầu từ chối. Giữ điểm theo đề cũ để đối chiếu, tách câu sai nhãn ra chấm với tài liệu và áp dụng cùng tiêu chí phạm vi cho mọi model. Đo lại mốc v2 khi đường xử lý app đổi. Trên app local hiện tại, v2 trả đủ 4/16 câu ghép, so với 1/16 ở lần đo trước. [Kết quả so cặp](experiments/tomosia-vn/scope-pairs/comparison.md)
- Bài học từ G1–G3: G1 thêm câu từ chối chung nhưng điểm ngoài phạm vi của bộ thường vẫn 14/44 trên Kaggle. G3 đạt 28/44 câu từ chối đúng ở epoch 24, đồng thời từ chối nhầm 32/365 câu có đáp án. Theo dõi cả hai số khi thử dữ liệu từ chối. Với G2 seed 11, Q4 ở epoch 16 đạt 302/365 và epoch 24 đạt 303/365 dù điểm Kaggle thô ở epoch 16 cao hơn. Xếp hạng các mốc bằng Q4 qua Ollama khi quyết định bản dùng thật.
- Trên cùng app local, tắt chèn ngày và dùng file Q4 qua Ollama, v3 seed 2026 đạt 12/12 câu tính số lượng, 7/16 câu ghép và 4/5 câu hỏi chính sách mới nhất. V2 trên cùng app đạt 5/12, 1/16 và 3/5. Bộ mục tiêu giúp xác nhận tiến bộ ở nhóm cần sửa. Quyết định phát hành còn dựa trên bộ thi thường, hồi quy app và kiểm tra từng tình huống trên giao diện.
- Lỗi do chính mình gây ra (2026-12-16): khi đồng bộ dữ liệu khách lên VPS chỉ chép các file đã đổi nên `brand.json` mới trỏ tới `mark.png`/`wordmark.png` mà hai file ảnh mới chưa có trên VPS, logo bị vỡ. Khi đồng bộ phải so cả hai chiều: file khác nhau **và** file có ở máy mình nhưng thiếu trên VPS (`comm -23` hai danh sách file), rồi thử trang chính và `/api/brand/mark`, `/api/brand/wordmark` (phải trả 200 `image/png`).
- G4 seed 2026 đạt 339/365 câu thường qua Ollama Q4 và từ chối đúng 9/19 câu thiếu căn cứ theo phạm vi. Câu số nhân viên một văn phòng vẫn nhận hạn mức mua thiết bị. Khi mục đích là dạy model hiểu câu hỏi, đo trực tiếp câu hỏi nguyên văn qua Ollama. G5 giữ dữ liệu G4 và thêm các cặp đổi đối tượng hoặc chi tiết được hỏi, rồi kiểm cả câu có căn cứ lẫn câu thiếu căn cứ trên các tổ hợp giữ lại. [Kết quả G4](experiments/tomosia-vn/scope-pairs/comparison.md) · [Thiết kế G5](experiments/tomosia-vn/entity-attribute/README.md)
- G5 thêm 24 mẫu đối chiếu nhưng cả hai seed đều đạt 0/5 cặp giữ lại trên Q4 qua Ollama. Với seed 2026, câu sức chứa xe máy được từ chối đúng, còn câu liền cặp về 8 chỗ ô tô bị từ chối nhầm. Đọc hai câu cạnh nhau trước khi coi điểm từ chối tăng là tiến bộ. [Kết quả G5](experiments/tomosia-vn/entity-attribute/comparison.md)
- Khi đưa G4 seed 2026 lên demo dưới tên v4, đối chiếu SHA256 của GGUF trước và sau khi chép, rồi kiểm tra app báo đúng tên model và mở được tài liệu gốc qua HTTPS. Kiểm câu hỏi thật qua app để thấy cả câu trả lời của model lẫn phần kiểm nguồn và phép tính của ứng dụng. [Kết quả triển khai v4](models/tomosia-vn/v4-qwen3-0.6b/README.md)
