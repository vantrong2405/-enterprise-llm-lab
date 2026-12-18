# experiments/tomosia-vn/paraphrase

Thử nghiệm dùng bộ tài liệu TOMOSIA hiện tại, gồm quy chế giả lập và thông tin công khai. Mỗi cách hỏi mới dùng lại đáp án cùng trích dẫn của một sự kiện đã có. `questions.json` giữ ba cách hỏi để train và một cách hỏi riêng để đánh giá cho mỗi sự kiện. Các nhóm gồm cách nói đời thường, cách gọi tiếng Anh, câu không dấu và tình huống cần phân biệt các chính sách gần nhau.

| Đường dẫn | Là gì |
|---|---|
| `questions.json` | Ba cách hỏi để train và một cách hỏi giữ riêng để thi cho mỗi sự kiện |
| `paraphrase.py` | Tạo dữ liệu, hỏi Ollama và chấm nhóm câu diễn đạt lại |
| `fresh-holdout-v4-2026-12-16.jsonl` | Bộ thi mới gồm 28 câu chính sách và 4 câu ngoài phạm vi cho ablation F+84 |
| `answers-v2-fresh-reworded-q4-ollama.json` | Câu trả lời Q4 v2 làm mốc trên bộ thi mới |
| `README.md` | Quy trình dữ liệu, so sánh model và kết quả đo |

## Dữ liệu và huấn luyện

Từ thư mục gốc, chạy lệnh sau khi đã có dữ liệu ở `customers/tomosia-vn/build/`. Thư mục đích phải là thư mục mới. Bộ học giữ 1.540 dòng gốc và thêm 84 dòng. Bộ đề giữ cả 466 câu gốc và thêm 32 câu, gồm 28 câu hỏi chính sách và 4 câu ngoài phạm vi.

```sh
.venv/bin/python experiments/tomosia-vn/paraphrase/paraphrase.py prepare scratch/tomosia-vn/paraphrase/training-data
```

[Dataset riêng](https://www.kaggle.com/datasets/trongdn2405/llm-rnd-tomosia-paraphrase-data-v1) chứa hai tệp JSONL. [Job huấn luyện riêng](https://www.kaggle.com/code/trongdn2405/tomosia-paraphrase-v1) dùng `train/train.py` từ repo với Qwen3-0.6B-Base, LoRA và lịch 8 + 8 + 8 epoch như lần trước. Bản sao đưa lên Kaggle có thêm `QUANTS=q4_k_m` để chỉ xuất bản nén dùng cho app. Đây là lượt train lại từ base trên bộ học đã bổ sung cách hỏi.

## So sánh và quay lại model cũ

Tạo hai model Ollama khác tên từ hai GGUF Q4_K_M, dùng `deploy/Modelfile.template` cho cả hai. Chạy hai lượt trên cùng máy, cùng file đề và cùng thiết lập sinh chữ. Sau đó chấm từng lượt bằng lệnh `score`.

```sh
experiment=experiments/tomosia-vn/paraphrase/paraphrase.py
run=scratch/tomosia-vn/paraphrase
exam="$run/training-data/exam.jsonl"
.venv/bin/python "$experiment" ollama "$exam" tomosia-vn-v1 "$run/baseline-q4.json"
.venv/bin/python "$experiment" ollama "$exam" tomosia-vn-v2 "$run/candidate-q4.json"
.venv/bin/python "$experiment" score "$exam" "$run/baseline-q4.json"
.venv/bin/python "$experiment" score "$exam" "$run/candidate-q4.json"
.venv/bin/python "$experiment" score "$exam" customers/tomosia-vn/results/kaggle/answers-e24.json --group original
.venv/bin/python "$experiment" score "$exam" "$run/kaggle/answers-e24.json" --group original
```

Dùng `--group regression` ở cả lệnh `ollama` và `score` để kiểm tra thêm 117 câu gốc đã dùng khi so sánh các mức nén. Mỗi lượt ghi ra tên tệp riêng, chẳng hạn `baseline-q4-regression.json` và `candidate-q4-regression.json`.

`policy` dùng bộ chấm số liệu hoặc từ khóa của dự án. `expected_citation` kiểm tra tập mã trích dẫn trùng với đáp án mẫu. `both` yêu cầu đạt cả hai. Đọc câu trả lời thực tế ở những ca bị lệch, nhất là khi hai chính sách dùng các con số gần nhau.

Bản Q4_K_M hiện tại đạt `policy` 5/28, `expected_citation` 7/28, `both` 4/28 và từ chối đúng 1/4 trên bộ thử mới. Bộ thử này chủ động chọn cách diễn đạt khó, nên kết quả chỉ dùng để so sánh hai model trên cùng các trường hợp.

Model đang chạy giữ nguyên trong lúc thử. Có thể trỏ một bản app riêng vào model mới bằng `OLLAMA_MODEL`. Nếu sau này đổi model trên VPS, giữ model cũ đã nạp vào Ollama và ghi lại giá trị `OLLAMA_MODEL` trước khi đổi. Để quay lại, đặt lại giá trị cũ và khởi động lại dịch vụ `llm-app`. File GGUF của bản đang chạy ở `models/tomosia-vn/v1-qwen3-0.6b/` (lấy từ HuggingFace, xem README trong thư mục đó).

## Kết quả lượt train đầu (14/12/2026)

Job Kaggle đã xong. Bản mới lưu ở `models/tomosia-vn/v2-qwen3-0.6b/` (file ở HuggingFace). Điểm `both` chấm trên câu trả lời Kaggle sinh ra, chưa nén:

| Bộ câu hỏi | v1-qwen3-0.6b | v2-qwen3-0.6b |
|---|---|---|
| 366 câu chính sách gốc | 312 | 317 |
| 28 câu chính sách diễn đạt mới | 4 (đo trên bản Q4) | 16 |
| Từ chối đúng câu ngoài phạm vi (bộ gốc, 44 câu) | 10 | 12 |

Đã đo trên chính file Q4_K_M qua Ollama (14/12/2026, cùng máy, nhiệt độ 0). Điểm `both`:

| Bộ câu hỏi | v1 | v2 |
|---|---|---|
| 28 câu chính sách diễn đạt mới | 4/28 | 14/28 |
| 94 câu chính sách gốc (mẫu hồi quy) | 80/94 | 84/94 |
| Trò chuyện thường | 11/18 | 17/18 |
| Từ chối đúng (gốc 5, mới 4) | 1/5, 1/4 | 1/5, 1/4 |

Đã deploy v2 lên VPS ngày 14/12/2026. Thử qua chính app trên VPS với 16 câu thật (8 diễn đạt mới, 8 câu gốc): v2 đúng 4/8 và 7/8, v1 đúng 1/8 và 7/8. Mẫu nhỏ, chỉ để kiểm tra nhanh trước khi chuyển.

## Heldout mới cho ứng viên v3 (F+84) (2026-12-16)

`fresh-holdout-v4-2026-12-16.jsonl` có 28 câu chính sách và 4 câu ngoài phạm vi. Bộ này được viết trước khi đo ứng viên v3; câu hỏi không trùng chính xác sau chuẩn hóa với F+84 hoặc 28 câu paraphrase cũ. Q4 v2 được đo qua Ollama riêng, cùng nhiệt độ 0: nội dung đúng 21/28, citation đúng 25/28, cả nội dung và citation 20/28, từ chối đúng OOS 3/4. Output đầy đủ ở `answers-v2-fresh-reworded-q4-ollama.json`. Bộ nhỏ này cần đọc cùng bộ cũ và bộ thi thường.

Ứng viên v3: F train 3,681 dòng được giữ nguyên byte và thứ tự, nối 84 cách hỏi hiện hành thành 3,765 dòng; F exam 971 câu và system prompt được giữ nguyên. Hai seed Kaggle (2026, 3407) đã xong và đo Q4 qua Ollama: paraphrase cũ 19/28 và 18/28 (v2: 14/28), heldout mới 21/28 và 21/28 (v2: 20/28), cộng hai bộ 40/56 và 39/56 (v2: 34/56). Seed 3407 từ chối đúng ngoài phạm vi chỉ 1/4 trên bộ mới (v2: 3/4). Colab seed 11 không có kết quả. Bộ thi thường Q4 còn đang đo; xem [`tune-run.md`](../../../models/tomosia-vn/v3-qwen3-0.6b/tune-run.md) để biết cổng so sánh.
