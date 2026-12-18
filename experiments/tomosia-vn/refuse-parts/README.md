# experiments/tomosia-vn/refuse-parts

Thí nghiệm: sửa hai điểm yếu còn lại của v3 bằng dữ liệu train. (1) Câu **ngoài phạm vi nhưng gần chủ đề** (hỏi "phụ cấp nhà ở" thì mô hình trả lời phụ cấp ăn trưa). (2) Câu **nhiều ý** (mô hình chỉ trả lời một ý). Mỗi lượt chỉ đổi một yếu tố so với v3 (F+84, 3.765 dòng), cùng seed 2026 để so với v3 seed 2026.

| Đường dẫn | Là gì |
|---|---|
| `refuse-topics-80.json` | 80 chủ đề viết mới, đã kiểm tra không có trong tài liệu gốc (`raw/`). 60 chủ đề dùng để dạy, 20 giữ lại để thi |

## Số liệu nền (đo, 2026-12-16)
- Dữ liệu train v3 có 134 dòng từ chối trên 3.765 dòng (3,6%) và các câu từ chối chỉ lặp lại 30 chủ đề.
- Q4 của v3 từ chối đúng 15/44 (seed 2026) và 11/44 (seed 3407) câu ngoài phạm vi. Trong 51 câu sai ở cả hai seed, 26 là câu ngoài phạm vi trả lời bằng đoạn gần chủ đề nhất.
- Quy tắc từ khóa trong app (so từ của câu hỏi với đoạn nguồn) đã thử trên dữ liệu có sẵn: bắt được 32% câu ngoài phạm vi nhưng làm mất 7% câu đúng. Không dùng.

## Ba bộ dữ liệu (đều gồm 3.765 dòng v3 cộng thêm)
| Bộ | Thêm | Tổng dòng | Chạy ở đâu |
|---|---|---:|---|
| `g1-refuse` | 180 dòng từ chối (60 chủ đề mới × 3 cách hỏi) | 3.945 | Kaggle `llm-rnd-tomosia-v3b-g1-refuse-seed-2026` |
| `g2-parts` | 300 dòng nhiều ý mới ("Các ý: 1) …; 2) …"), không trùng bộ thi và dữ liệu cũ | 4.065 | Kaggle `llm-rnd-tomosia-v3b-g2-parts-seed-2026` |
| `g3-both` | cả hai | 4.245 | Colab, notebook đã tạo nhưng **chưa chạy được**: Colab báo hết hạn mức GPU miễn phí |

Dữ liệu và notebook nằm trong `scratch/tomosia-vn/refuse-parts/` (không đưa vào git). Tạo bằng `synth.py` của [thử nghiệm nhiều ý](../multipart/README.md) (mẫu nhiều ý với seed khác) và danh sách chủ đề ở trên; bộ thi giữ nguyên 971 câu.

## Cách đọc kết quả
So với v3 seed 2026 (đáp án Kaggle ở epoch 24: đúng 313/365, từ chối đúng 14/44): lượt tốt khi từ chối đúng tăng rõ mà số câu đúng không giảm. Chọn lượt thắng rồi chạy thêm ít nhất một seed khác và đo Q4 qua Ollama; chênh vài câu trong cùng một seed có thể chỉ là may rủi (ba seed cùng dữ liệu đã lệch 15 câu: 313, 314, 328).

## Kết quả
Đáp án Kaggle chưa lượng tử hóa ở epoch 24, cùng bộ thi 971 câu, một lượt mỗi dòng (chưa có Q4). Cột v3 là hai seed Kaggle và seed Colab đã có:

| Chỉ số | v3 seed 2026 | v3 seed 3407 | v3 Colab seed 11 | G1 (thêm từ chối) seed 2026 |
|---|---:|---:|---:|---:|
| Bộ thường: đúng số và nguồn (365) | 313 | 314 | 328 | 319 |
| Bộ thường: câu ngoài phạm vi từ chối đúng (44) | 14 | 13 | 12 | **14** |
| Bộ thường: từ chối nhầm (365, thấp là tốt) | 1 | 0 | 0 | 2 |
| Bộ thường: trò chuyện (56) | 44 | 45 | 47 | 42 |
| Nhóm tổng hợp `refuse` (21 câu chủ đề chưa dạy, kiểu cũ) | 14 | 15 | 13 | **20** |
| Nhóm tổng hợp `parts` (60) | 43 | 44 | 49 | 47 |

- **G1: không cải thiện câu ngoài phạm vi thật.** Trên 44 câu ngoài phạm vi của bộ thi thường vẫn 14/44, đúng như v3. Chỉ nhóm tổng hợp `refuse` tăng (14 lên 20 trên 21), nghĩa là mô hình học được kiểu "câu hỏi về một chủ đề không có" nhưng không áp dụng được cho kiểu câu bẫy thật ("mức X của chủ đề Y có trong tài liệu nhưng chi tiết X thì không").
- Trò chuyện thấp hơn (42/56 so với 44–47). Với một seed thì chưa chắc là thật.
- Kết luận tạm: muốn sửa câu ngoài phạm vi thật cần chủ đề viết theo đúng kiểu bẫy (một chi tiết cụ thể vắng trong tài liệu có thật), không chỉ thêm chủ đề lạ.
- **G2 (thêm 300 mẫu nhiều ý): tăng mạnh bộ thường.** Đáp án Kaggle thô: 343/365 đúng (v3: 313, 314, 328), trò chuyện 47/56, từ chối nhầm 0, nhóm tổng hợp `parts` k=2..6 đạt 38/40 (v3: 33–38), câu ngoài phạm vi 11/44 (v3: 12–14).

Đo trên file Q4 qua Ollama (nhiệt độ 0, cùng cách đo với v2 và v3), G2 seed 2026, 2026-12-16:

| Chỉ số | v2 | v3 seed 2026 | v3 seed 3407 | G2 seed 2026 | Cổng |
|---|---:|---:|---:|---:|---|
| Bộ thường đúng (365) | 317 | 314 | 311 | **341** | ≥317 |
| Trò chuyện (56) | 47 | 45 | 47 | **50** | ≥47 |
| Nguồn kiểm chứng được | 87,4% | 87,5% | 84,6% | **93,7%** | ≥87,4% |
| Từ chối nhầm (365) | 2 | 2 | 1 | 1 | ≤2 |
| Từ chối đúng ngoài phạm vi (44) | 10 | 15 | 11 | **9** | ≥10 (hụt 1 câu) |
| Paraphrase cũ (28) | 14 | 19 | 18 | 19 | không dưới v2 |
| Paraphrase mới (28) | 20 | 21 | 21 | **25** | không dưới v2 |
| Cộng hai bộ paraphrase | 34 | 40 | 39 | **44** | trên 34 |
| Từ chối ngoài phạm vi, bộ cũ / bộ mới (4 câu mỗi bộ) | 1 và 3 | 3 và 3 | 1 và 1 | 2 và **1** | bộ mới không dưới v2 |

- G2 seed 2026 qua mọi dòng của cổng bộ thường trừ câu ngoài phạm vi (9/44, thiếu 1 câu) và từ chối ngoài phạm vi bộ mới (1/4, v2 3/4; mẫu 4 câu).
- Đây là kết quả của seed 2026. Kết quả các seed đối chiếu nằm ở phần tiếp theo.

### Thêm seed và G3 (đáp án Kaggle thô, 2026-12-16)
Bộ thường 365 câu, mốc epoch 8 / 16 / 24:

| Lượt | Đúng số và nguồn | Từ chối nhầm | Câu ngoài phạm vi từ chối đúng (44) |
|---|---|---|---|
| G2 seed 2026 | 262 / 321 / **343** | 0 / 0 / 0 | 11 (epoch 24) |
| G2 seed 3407 | 295 / 319 / **303** | 3 / 1 / 1 | 11 (epoch 24) |
| G3 seed 2026 (từ chối + nhiều ý) | 306 / 262 / **279** | 0 / 3 / **32** | 16 / 14 / **28** |

- **G2 không ổn định giữa các seed:** epoch 24 cho 343 (seed 2026) và 303 (seed 3407), chênh 40 câu; seed 3407 đạt đỉnh ở epoch 16 rồi giảm. Điểm trong cùng một lượt dao động tới 20 câu giữa các mốc. Vì vậy 343/341 của seed 2026 chưa chứng minh G2 tốt hơn v3. Điểm nhất quán duy nhất: nhóm nhiều ý k=2..6 đạt 36–38/40 ở cả hai seed (v3: 33–38).
- **G3 từ chối quá tay:** ở epoch 24 từ chối nhầm 32/365 và đúng bộ thường chỉ 279/365, đổi lấy 28/44 câu ngoài phạm vi từ chối đúng. Từ chối nhầm tăng theo epoch (0, 3, 32): dữ liệu từ chối làm mô hình hay từ chối câu hợp lệ khi train lâu. Không dùng.
- **Q4 G2 seed 3407 (Ollama, nhiệt độ 0):** bộ thường đúng **290/365** (cổng ≥317, không đạt), trò chuyện 50/56, nguồn kiểm chứng được 83,5% (cổng ≥87,4%, không đạt), từ chối nhầm 2/365, từ chối đúng ngoài phạm vi 8/44, paraphrase mới 21/28 (từ chối ngoài phạm vi 2/4). Cùng cấu hình G2, seed 2026 đo 341/365 trên Q4 và seed 3407 đo 290/365: lệch **51 câu**. Kết luận: seed làm lệch nhiều hơn mọi thay đổi dữ liệu đã thử; G2 chưa đạt cổng ở cả hai seed, nên chưa là ứng viên.
- G2 seed 11 và G3 seed 3407 đã xong trên Kaggle. Điểm thô bộ thường ở epoch 8/16/24 lần lượt là **287/323/315** và **295/316/324** trên 365 câu. Ở epoch 24, hai lượt từ chối đúng **17/44** và **16/44**, nhưng cùng từ chối nhầm **4/365**. Đo bản Q4 qua Ollama, G2 đạt **303/365** và từ chối nhầm **6/365**; G3 đạt **312/365** và từ chối nhầm **7/365**. Cả hai đều hụt mốc v2 (**317/365**, từ chối nhầm **2/365**).
- Hai lượt Kaggle mới dùng G2, seed 11 và 3407, dừng và xuất Q4 ở epoch 16. Cả hai đạt điểm thô cao hơn tại epoch 16 so với epoch 24. Phép thử giữ nguyên dữ liệu, seed và cấu hình để xem kết quả đó có còn sau khi nén Q4 hay không.
- G2 epoch 16, seed 11, đo Q4 qua Ollama: bộ thường **302/365**, từ chối nhầm **5/365**, từ chối đúng ngoài phạm vi **17/44**, trò chuyện **43/56**. Điểm bộ thường gần như giữ nguyên so với Q4 epoch 24 (**303/365**) và vẫn dưới v2 (**317/365**). Đúng cả nội dung và nguồn ở **16/28** câu diễn đạt lại cũ và **22/28** câu mới, tổng **38/56** (v2: **34/56**). Từ chối đúng **2/4** câu ngoài phạm vi ở bộ mới (v2: **3/4**). Hai lỗi còn lại là lấy giờ làm chuẩn để trả lời về giờ làm khi công tác Nhật, và lấy ngày hiệu lực bảo hiểm để trả lời về việc vợ hoặc chồng có được tham gia.
- G2 epoch 16, seed 3407, đã xuất Q4 trên Kaggle. Đo qua Ollama, bộ diễn đạt lại cũ đạt **13/28** và bộ mới **15/28**, tổng **28/56** đúng cả nội dung và nguồn (v2: **34/56**). Từ chối đúng **2/4** câu ngoài phạm vi ở mỗi bộ. Lượt đo bộ thường dừng trước khi ghi kết quả. Điểm diễn đạt lại đã dưới v2 nên seed này không đạt tiêu chí chọn bản phát hành.


Liên quan: [`models/tomosia-vn/v3-qwen3-0.6b/`](../../../models/tomosia-vn/v3-qwen3-0.6b/README.md), [`experiments/tomosia-vn/multipart/`](../multipart/README.md).

Phép thử tiếp theo dùng các cặp câu cùng chủ đề. Xem [G4](../scope-pairs/README.md).
