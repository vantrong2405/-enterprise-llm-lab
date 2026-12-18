# experiments/tomosia-vn/multipart

Thử nghiệm: trả lời đúng câu hỏi **có số lượng** ("team building 6 người") và câu hỏi **ghép hai ý** ("team building và quà sinh nhật"), và luôn nêu **mức mới nhất** khi một chính sách có bản cũ và bản mới.

| Đường dẫn | Là gì |
|---|---|
| `testset.json` | Bộ câu hỏi cố định, viết một lần và không sửa theo kết quả: 12 câu số lượng (8 câu cần tính tổng, 4 câu không phải tổng), 16 câu ghép hai ý, 5 câu có bản cũ và bản mới. Có đáp án chuẩn. |
| `run.py` | `--ask` hỏi qua API của app đang chạy (chỉ đọc), `--score` chấm điểm, `--leak` kiểm tra câu thi có nằm trong dữ liệu dạy không. Máy chủ và khóa là tham số, không lưu trong repo. |
| `answers-v3-seed3407-ollama.json`, `answers-v3-seed11-ollama.json`, `answers-v3-seed2026-ollama.json` | (lượt thử F, trước đây gọi là v3) Câu trả lời Q4 qua Ollama để chấm ba seed trên cùng bộ thi. |
| `ui-testset-v3-50.json`, `answers-v3-ui-50.json` | (lượt thử F) 50 câu và câu trả lời đã kiểm tra đầy đủ trên giao diện web local. |
| `answers-v3-app-target.json`, `answers-v3-app-regression.json` | (lượt thử F) Kết quả app mục tiêu 33 câu và mẫu hồi quy 117 câu. |
| [Báo cáo HTML](../../../docs/bao-cao-de-hieu.html) | Bảng câu trả lời thực tế của v2 và v3 trên Chrome local, kèm đoạn nguồn đã mở và trích dẫn nghiên cứu cho từng nhóm giải pháp. |
| [`kiem-tra-nghiem-thu.md`](kiem-tra-nghiem-thu.md) | Các câu hỏi cụ thể trong goal và hành vi cần kiểm trên giao diện trước khi bàn giao. |
| `synth.py`, `score_synth.py`, `make_colab.py`, `ask_ollama.py`, `count-train.py` | Tạo/chấm dữ liệu tổng hợp, chuẩn bị notebook Colab, đo Ollama và thống kê dữ liệu train. |
| [`prototype/`](prototype/README.md) | Mã lưu lại từ thử nghiệm tách câu hỏi bằng từ vựng chính sách. |

## Kết quả nền: v2 đang chạy trên máy chủ (2026-12-15)
Đo qua chính app, 33 câu, mỗi câu một lần, `temperature 0`.

| Nhóm | Đúng | Ghi chú |
|---|---|---|
| Số lượng cần tính tổng | 0/8 | Mô hình trả mức một người, bỏ qua số người, hoặc trả mục khác |
| Số lượng không phải tổng (đối chứng) | 4/4 | Không có tổng được hiện nhầm |
| Ghép hai ý | 1/16 | Phần lớn chỉ đúng một nửa (1/2 ý) |
| Có bản cũ và bản mới | 4/5 | Câu hỏi có chữ "hiện nay/bây giờ" đúng; hỏi "ngân sách team building mỗi người" không có chữ đó thì ra 1.200.000 (mức cũ) |

Mẫu nhỏ: đọc từng câu, không đọc phần trăm. Câu thi không trùng câu nào trong `train.jsonl` (`--leak`).

## Nguyên nhân (OBSERVED)
- `phuc-loi-06` dạy "team building 1.200.000" trong khi `thong-bao-noi-bo-04` dạy 1.650.000 (mức mới từ 07/12/2026): 4 dòng mâu thuẫn nhau trong bản dạy v2.
- Mô hình nhận ra chủ đề rồi đọc câu đã học, bỏ phần số lượng và phần ý thứ hai. Đây là cách mô hình nhỏ làm việc, không phải lỗi dữ liệu.

## Việc đã làm trên nhánh này
1. **Dữ liệu:** chuyển 4 câu hỏi của `phuc-loi-06` sang `thong-bao-noi-bo-04` (nay 9 cách hỏi, đều trả lời 1.650.000) và bỏ `phuc-loi-06`. `build/train.jsonl` không còn câu trả lời 1.200.000.
2. **App:** `app/src/lib/quantity.ts` tính tổng khi câu hỏi có số người và câu trả lời có mức "mỗi người/nhân viên" nằm trong đoạn gốc đã kiểm; không đủ điều kiện thì không hiện tổng. `supported()` giữ nguyên. 19 test đạt.

## Trạng thái lượt thử F trước đó
- Cả ba Q4 seed 3407, 11 và 2026 đã được đo qua Ollama cùng bộ thi/cấu hình. Lượt thử F **không qua cổng phát hành**: trên bộ paraphrase cũ, seed 3407 đạt 9/28 câu đúng cả nội dung và nguồn so với v2 14/28; seed 11 đạt 7/28, seed 2026 đạt 3/28. Không seed nào được chọn để phát hành.
- Đã kiểm tra đủ 50 câu trên giao diện web local: 33 câu mục tiêu và 17 câu hồi quy; cả 50 câu đều có câu trả lời hoàn chỉnh để lưu. Kết quả mục tiêu: số lượng 11/12, ghép đủ ý 6/16, chính sách mới nhất 4/5.
- Còn lỗi đáng ghi nhận: trong hai câu ngoài phạm vi của mẫu giao diện, một câu hỏi về giờ làm việc khi công tác Nhật được trả lời sai và gắn nguồn không hỗ trợ câu hỏi. Không gọi khả năng từ chối ngoài phạm vi là đáng tin cậy.
- Lượt thử F kết thúc ở dạng thử nghiệm. Các tệp Q4 đã được dọn khỏi workspace và gỡ khỏi Ollama local. Bản xuất trên Kaggle và các kết quả đo ở đây vẫn dùng được để đối chiếu.

## Đánh giá Q4 lượt thử F (từng gọi là v3, 2026-12-15)
File `qwen3-0.6b-q4_k_m.gguf` từ kernel Kaggle `f24` đã được đo qua Ollama riêng ở cổng `11439`, cùng bộ thi 465 câu và thiết lập nhiệt độ 0 như v2. Đo v2 ngay sau đó trên cùng máy và bộ thi để đối chiếu trực tiếp.

| Chỉ số | v2 Q4 | lượt thử F Q4, seed 3407 | lượt thử F Q4, seed 11 | lượt thử F Q4, seed 2026 |
|---|---:|---:|---:|---:|
| Chính xác | 317/365 | 325/365 | 296/365 | 321/365 |
| Từ chối nhầm | 2/365 | 2/365 | 1/365 | 3/365 |
| Từ chối đúng câu ngoài phạm vi | 10/44 | 15/44 | 13/44 | 17/44 |
| Câu trò chuyện thường | 47/56 | 49/56 | 49/56 | 51/56 |
| Nguồn kiểm chứng được | 347/397 (87.4%) | 353/392 (90.1%) | 311/395 (78.7%) | 349/389 (89.7%) |

Ba seed cho thấy dao động đáng kể (296–325/365), nhưng cả ba đều kém v2 trên nhóm paraphrase riêng, là cổng bắt buộc. Điểm thường cao nhất của seed 3407 không đủ để chọn phát hành; không gộp seed thành một điểm trung bình để che mức dao động. Đã đọc lỗi chính và kiểm tra bộ UI; xem phần kiểm tra 50 câu bên dưới.

Trên bộ paraphrase Q4 cũ (cùng nhiệt độ 0 và chấm nội dung kèm nguồn), v2 đạt 14/28; lượt thử F seed 3407 đạt 9/28, seed 11 đạt 7/28 và seed 2026 đạt 3/28. Do đó, điểm tổng bộ thường và nhóm mục tiêu tốt hơn không bù được hồi quy này.

Trên bộ mục tiêu 33 câu, chạy qua app local cùng mã nguồn hiện tại, cùng build dữ liệu, lần lượt gắn model v2 Q4 và lượt thử F Q4:

| Nhóm | v2 Q4 | lượt thử F Q4, seed 3407 trước guard | lượt thử F Q4, app với guard đã sửa |
|---|---:|---:|---:|
| Số lượng, gồm 8 câu cần tính và 4 câu đối chứng | 4/12 | 11/12 | 11/12 |
| Câu ghép đủ hai ý | 1/16 | 7/16 | 6/16 |
| Câu chính sách mới nhất | 3/5 | 4/5 | 4/5 |

Đây là phép đo qua app local, không phải máy chủ đang phục vụ người dùng. Guard chỉ gộp các trích dẫn liền nhau bằng dấu cách ngang, so số theo token chính xác, đối chiếu nhiều số với nguồn theo thứ tự và chặn số không có nguồn ở cuối câu. Cách này giữ được trường hợp một câu ghép có hai nguồn bổ trợ nhau, đồng thời chặn số bị ghép nhầm qua dấu xuống dòng hoặc đảo thứ tự. Kết quả câu ghép tăng từ 5/16 của guard đầu lên 6/16; phần còn lại chủ yếu do model chỉ trả lời một ý hoặc không tìm ra nguồn.

Chạy lại mẫu hồi quy 117 câu qua app với guard đã sửa: nhóm 94 câu chính sách đạt 84/94 nội dung, 85/94 trích dẫn khớp và 84/94 đạt cả hai; chat thường đạt 17/18; từ chối đúng câu ngoài phạm vi đạt 1/5. Trong lượt app đối chiếu, v2 đạt 84/94 cả nội dung lẫn trích dẫn, 17/18 chat và 1/5 từ chối ngoài phạm vi. Kết quả tổng hợp ngang v2, còn nhóm mục tiêu tốt hơn (11/12 số lượng, 6/16 câu ghép, 4/5 câu chính sách mới).

Kiểm tra giao diện thực tế 50 câu (`ui-testset-v3-50.json`): 33 câu mục tiêu và 17 câu lấy mẫu hồi quy, mọi câu đều hoàn tất và không có lỗi ghi nhận. Các nhóm mục tiêu có cùng điểm với phép đo app ở trên. Trong hai câu ngoài phạm vi, câu hỏi về Tết Dương lịch 2027 bị chặn đúng; câu hỏi giờ làm việc khi công tác Nhật được trả lời về chênh lệch múi giờ kèm một trích dẫn không hỗ trợ câu hỏi. Đây là lỗi ngoài phạm vi còn tồn tại, không được che bằng điểm tổng. Toàn bộ câu hỏi, câu trả lời, nguồn và nhãn UI được lưu trong `answers-v3-ui-50.json`.

Các câu trả lời app được lưu trong `answers-v3-app-target.json` (33 câu) và `answers-v3-app-regression.json` (117 câu). Test app: 31/31; TypeScript `tsc --noEmit` thành công.

Các log train cùng bộ F (3.681 dòng, batch 16) cho thấy 24 epoch mất 4.377–4.788 giây GPU; riêng seed 3407 mất 4.495 giây (0,81 giây/step, khoảng 19,7 mẫu/giây). Chấm 971 câu sau mỗi 8 epoch mất 74–85 giây; xuất Q4 mất 115–124 giây. Tổng kernel có Q4 khoảng 81–83 phút. Cả ba Q4 seed 3407, 11 và 2026 đã tải và chấm xong qua Ollama; thời gian đo seed 2026 là 712 giây (36,7 token/giây), không dùng tốc độ này để so chất lượng vì độ dài đáp án thay đổi.

Không so điểm Kaggle cũ nếu `MAX_NEW` khác: `f24`/`f24b` dùng 300 token, còn `f24c` dùng 110 token. Chấm cùng 365 câu bằng `tools/measure.py` cho `f24` seed 3407 là 336/365; `f24b` seed 11 là 331/365 (cả hai giới hạn 300); `f24c` seed 11 là 309/365 (giới hạn 110). Kết quả này chỉ dùng để soi dao động và ảnh hưởng giới hạn sinh; tiêu chí chốt vẫn là các file Q4 chạy qua Ollama với cùng 110 token.

Benchmark tốc độ một epoch trên cùng 3.681 dòng/T4 đã xong: Kaggle batch 32 là 262 giây (116 bước, 14,05 mẫu/giây); Colab batch 32 là 244 giây (116 bước, 15,09 mẫu/giây); Colab batch 16 là 230 giây (231 bước, 16,0 mẫu/giây). Ba lượt Kaggle đủ 24 epoch batch 16 đạt 18,45–20,18 mẫu/giây. B16 nhanh hơn ở các phép đo hiện có; giữ B16. Lưu ý batch 32 có một nửa số bước mỗi epoch nên đổi batch cũng đổi quá trình tối ưu hóa. Benchmark xFormers Kaggle đã xong: xFormers 0.0.35 nạp thành công và đạt 232 giây/epoch (231 bước, 15,9 mẫu/giây); đối chứng PyTorch attention đạt 240 giây/epoch (15,3 mẫu/giây). Chênh 3,3% trong một lần đo mỗi cấu hình chưa chứng minh được tăng tốc ổn định, nên chưa đổi recipe.

Ghi chú Colab: các file kết quả Colab còn lưu là benchmark tốc độ một epoch. Không tìm thấy kết quả Q4 của một lượt Colab 24 epoch, và hiện không còn tab Colab để xác nhận lượt đó. Vì vậy ba điểm Q4 ở trên chỉ là ba seed Kaggle; không tính Colab là một seed chất lượng.

Kinh nghiệm quy trình: không chốt từ điểm Kaggle chưa lượng tử hóa khi `MAX_NEW` khác nhau; chỉ so bản phát hành trên Q4/Ollama cùng thiết lập. Seed 11 Q4 đạt 296/365 (false refusal 1/365, chat 49/56), thấp hơn seed 3407 (325/365) và v2 (317/365). Đo nhiều seed là điều kiện thực tế, không chỉ là khuyến nghị, vì độ lệch này có thể đổi lựa chọn. Lưu output và log gốc, kiểm tra trạng thái kernel/tab thật thay vì dựa vào monitor hết hạn hoặc session cũ. Quy tắc tái sử dụng được ghi trong `PLAYBOOK.md` và `.agents/skills/tomosia-training/SKILL.md`.

Lượt xFormers Kaggle xác nhận xFormers 0.0.35 đã nạp, batch 16 train một epoch trong 232 giây (231 bước, 15,9 mẫu/giây). Đối chứng B16 cùng Kaggle dùng PyTorch attention mất 240 giây (231 bước, 15,3 mẫu/giây). Chênh 8 giây (3,3%) trong một lần đo mỗi cấu hình chưa đủ để kết luận tăng tốc ổn định; chưa đổi recipe.

## Ablation kế tiếp: F cộng 84 câu diễn đạt lại

Lượt thử F Q4 thấp hơn v2 trên câu hỏi diễn đạt lại. Dữ liệu F 3.681 dòng không chứa 84 câu paraphrase hiện hành có trong dữ liệu v2; đây là khác biệt quan sát được, còn việc nó gây ra điểm thấp là giả thuyết chưa được cô lập. Đã tạo bộ ablation giữ nguyên byte và thứ tự của 3.681 dòng F, nối đúng 84 câu đó thành 3.765 dòng, đồng thời giữ nguyên file thi F 971 câu. Kiểm tra JSONL, exact overlap train/thi và trùng câu với heldout cũ đều đạt 0.

Một heldout mới 28 câu chính sách + 4 câu ngoài phạm vi đã được viết trước khi chạy ứng viên v3 (F+84), lưu ở `experiments/tomosia-vn/paraphrase/fresh-holdout-v4-2026-12-16.jsonl`. V2 Q4 đạt 20/28 cả nội dung và nguồn trên nhóm chính sách, từ chối đúng 3/4 câu ngoài phạm vi. Ứng viên v3 dùng ba seed: hai Kaggle xuất Q4; Colab là đối chiếu tốc độ và câu trả lời thô, không dùng điểm raw để phát hành. Tiêu chí và trạng thái từng job ghi ở [`models/tomosia-vn/v3-qwen3-0.6b/tune-run.md`](../../../models/tomosia-vn/v3-qwen3-0.6b/tune-run.md).

## Kết quả F+84 (v3), 2026-12-16
Hai lượt Kaggle (seed 2026 và 3407, 24 epoch, batch 16, 3.765 dòng) đã xong và xuất Q4. Đo Q4 qua Ollama, nhiệt độ 0, chấm nội dung kèm nguồn, cùng bộ đề với v2:

| Bộ 28 câu chính sách | v2 | v3 seed 2026 | v3 seed 3407 |
|---|---:|---:|---:|
| Paraphrase cũ | 14/28 | 19/28 | 18/28 |
| Heldout mới (viết trước khi train) | 20/28 | 21/28 | 21/28 |
| Cộng hai bộ | 34/56 | 40/56 | 39/56 |
| Từ chối đúng ngoài phạm vi, bộ cũ / bộ mới (4 câu mỗi bộ) | 1/4 và 3/4 | 3/4 và 3/4 | 1/4 và 1/4 |

- Thêm 84 câu paraphrase cải thiện rõ trên bộ cũ (+4 đến +5 câu), chỉ +1 câu trên bộ mới. Mẫu 28 câu nhỏ, chênh 1 câu có thể là may rủi.
- Seed 3407 từ chối ngoài phạm vi kém v2 trên bộ mới (1/4 so với 3/4). Cổng yêu cầu cả hai seed đạt.
- Bộ thi thường 365 câu, nhóm từ chối, chat, tỉ lệ nguồn trên Q4: đang đo. Điểm Kaggle chưa lượng tử hóa ở epoch 24: 313/365 (seed 2026) và 314/365 (seed 3407), thấp hơn ngưỡng 317/365, nên số Q4 quyết định.
- Seed 3407 ở epoch 16 tụt nhóm chép hai số (28/56) rồi hồi lại ở epoch 24 (48/56): một mốc không đủ để kết luận.
- Colab seed 11: notebook không còn runtime và không có kết quả, không tính.
- Chưa chạy bộ app (33 câu mục tiêu, 117 câu hồi quy) và 50 câu UI cho v3.

Chi tiết cổng và số liệu: [`models/tomosia-vn/v3-qwen3-0.6b/tune-run.md`](../../../models/tomosia-vn/v3-qwen3-0.6b/tune-run.md).

## Nguồn tham khảo (đọc qua tóm tắt tìm kiếm, chưa đọc toàn văn)
Allen-Zhu & Li 2309.14316 (kiến thức cần dữ liệu đa dạng cách diễn đạt mới lấy ra được); Ovadia và cộng sự 2312.05934 (nhiều biến thể của một sự kiện giúp học; RAG vẫn tốt hơn); Goat 2305.14201, IGC 2501.00684, Calc-X 2305.15017 (mô hình nhỏ nhân nhiều chữ số không đáng tin, giao cho máy tính); Divide-or-Conquer 2402.15000 (tách câu hỏi rồi giải riêng); 2406.04496 và 2505.07968 (mô hình giữ cả bản cũ lẫn bản mới). Không có bài nào thử đúng tình huống "chính sách mới thay chính sách cũ", nên phần đó tự đo.
