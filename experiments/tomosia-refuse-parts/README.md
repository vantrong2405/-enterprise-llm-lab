# experiments/tomosia-refuse-parts

Thí nghiệm: sửa hai điểm yếu còn lại của v3 bằng dữ liệu train. (1) Câu **ngoài phạm vi nhưng gần chủ đề** (hỏi "phụ cấp nhà ở" thì mô hình trả lời phụ cấp ăn trưa). (2) Câu **nhiều ý** (mô hình chỉ trả lời một ý). Mỗi lượt chỉ đổi một yếu tố so với v3 (F+84, 3.765 dòng), cùng seed 2026 để so với v3 seed 2026.

| Đường dẫn | Là gì |
|---|---|
| `refuse-topics-80.json` | 80 chủ đề viết mới, đã kiểm tra không có trong tài liệu gốc (`raw/`). 60 chủ đề dùng để dạy, 20 giữ lại để thi |
| `fresh-oos-holdout-20.jsonl` | 20 câu ngoài phạm vi chưa từng dạy (đáp án chuẩn là câu từ chối) |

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

Dữ liệu và notebook nằm trong `scratch/tomosia-v3/` (không đưa vào git). Tạo bằng `synth.py` của `tomosia-multipart` (mẫu nhiều ý với seed khác) và danh sách chủ đề ở trên; bộ thi giữ nguyên 971 câu.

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
- G2 (nhiều ý) và G3 (cả hai): đang chạy.


Liên quan: [`models/tomosia-vn/v3-qwen3-0.6b/`](../../models/tomosia-vn/v3-qwen3-0.6b/README.md), [`experiments/tomosia-multipart/`](../tomosia-multipart/README.md).
