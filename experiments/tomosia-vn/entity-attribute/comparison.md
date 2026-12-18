# experiments/tomosia-vn/entity-attribute/comparison.md

**G5 dừng ở bước đánh giá mô hình.** Hai seed đều đạt 0/5 cặp giữ lại, nên chưa chuyển sang nghiệm thu trên app.

**Ứng viên để đối chứng với v2 trên app là G4 seed 2026, epoch 24, Q4_K_M.** G4 đạt 339/365 câu chính sách so với 318/365 của v2, cùng mức từ chối nhầm 1/365. G4 xử lý đúng 9/19 câu thiếu căn cứ theo phạm vi, so với 5/19 của G2 seed 2026 và 3/19 của v2. Chạy v2 và G4 trên cùng app, cùng dữ liệu và bộ câu hỏi trước khi quyết định triển khai.

Đo bản Q4_K_M epoch 24 bằng Ollama 0.40.21 trên máy local. Các câu giữ lại và hồi quy nhân viên dùng nguyên văn câu hỏi, cùng khối chỉ dẫn, context 1.024 token, nhiệt độ 0, giới hạn 110 token và dừng ở dòng mới. Chấm thủ công theo dữ kiện và đoạn nguồn. Với câu thiếu căn cứ, câu trả lời phải xác định thông tin được hỏi chưa có trong tài liệu.

## Bộ giữ lại và hồi quy nhân viên

| Model | Câu có dữ kiện | Câu thiếu căn cứ | Cặp đúng cả hai | Hồi quy nhân viên |
|---|---:|---:|---:|---:|
| G4 seed 2026 | 2/5 | 0/5 | 0/5 | 2/6 |
| G5 seed 2026 | 2/5 | 1/5 | 0/5 | 2/6 |
| G4 seed 3407 | 1/5 | 1/5 | 0/5 | 1/6 |
| G5 seed 3407 | 0/5 | 0/5 | 0/5 | 1/6 |

- G5 seed 2026 nhận diện đúng việc tài liệu thiếu sức chứa xe máy và trả đúng người nhận đề xuất thử công nghệ mới. Seed này mất câu báo Trưởng nhóm dự án sau 90 phút và từ chối nhầm câu có đáp án về 8 chỗ ô tô.
- G5 seed 3407 mất cả hai câu giữ lại mà G4 cùng seed xử lý đúng. Cả hai seed G5 vẫn lấy định mức công tác để trả lời câu số nhân viên văn phòng Hà Nội và trả sai phạm vi câu hỏi về giờ làm khi đi công tác Nhật.
- Với seed 3407, G5 trả đúng hạn hoàn ứng chuyến Nhật và dẫn đúng PDF. G4 cùng seed nêu đúng con số 9 ngày nhưng sai nguồn và thêm một mức tạm ứng sai. G5 cùng seed trả đúng số tiền phụ cấp ăn trưa thực tập sinh nhưng bịa thêm điều kiện phải nộp giấy ra viện.

## Câu diễn đạt lại

Chấm đúng cả nội dung và tập trích dẫn mẫu. Dùng cùng thiết lập Ollama, với giới hạn 140 token của phép đo diễn đạt lại.

| Model | Bộ cũ | Bộ mới |
|---|---:|---:|
| G4 seed 2026 | 20/28 | 24/28 |
| G5 seed 2026 | 10/28 | 19/28 |
| G4 seed 3407 | 19/28 | 23/28 |
| G5 seed 3407 | 18/28 | 24/28 |

## Đề thường

Đề có 465 câu gồm 365 câu chính sách, 44 câu ngoài phạm vi và 56 câu trò chuyện. Dùng bộ chấm đã sửa của phép đo G4. Điểm ở cột trích dẫn yêu cầu đúng nội dung và trùng tập nguồn mẫu. Cột `/361` loại bốn câu có hạn mức duyệt chi mâu thuẫn trong tài liệu.

| Model | Chính sách /365 | Chính sách /361 | Chính sách và trích dẫn /365 | Từ chối đúng /44 | Từ chối nhầm /365 | Trò chuyện /56 |
|---|---:|---:|---:|---:|---:|---:|
| v2 | 318 | 316 | 309 | 10 | 1 | 47 |
| G4 seed 2026 | 339 | 336 | 326 | 10 | 1 | 46 |
| G5 seed 2026 | 316 | 315 | 290 | 24 | 12 | 50 |
| G4 seed 3407 | 323 | 323 | 305 | 15 | 2 | 47 |
| G5 seed 3407 | 325 | 321 | 316 | 8 | 1 | 47 |

Seed 2026 cải thiện ở nhóm ngoài phạm vi của đề thường, đồng thời từ chối nhầm nhiều câu có dữ kiện. G5 từ chối cả hai câu hỏi mức hỗ trợ đi ô tô 900.000 đồng/tháng ở Đà Nẵng và 1.350.000 đồng/tháng ở Hà Nội. G4 cùng seed trả đúng hai mức và dẫn đúng đoạn gửi xe.

Seed 3407 tăng từ 323 lên 325 câu đúng theo bộ chấm. Khi bỏ bốn câu hạn mức duyệt chi có nguồn mâu thuẫn, điểm giảm từ 323/361 xuống 321/361. Điểm đúng cả nội dung và tập nguồn mẫu tăng từ 305/365 lên 316/365, còn từ chối đúng ngoài phạm vi giảm từ 15/44 xuống 8/44.

## Tệp dùng để đo

Đáp án, điểm và log nằm trong `scratch/tomosia-vn/entity-attribute/`. Hai tệp G5 tải từ Kaggle. `result.json` xác nhận cả hai đã train trên 4.137 dòng và chạy cùng đề Kaggle 971 câu.

| Model | SHA256 của GGUF |
|---|---|
| G5 seed 2026 | `74aad4b2ddb36e2e5281fa86af259c0386262deefa40d1047fa14df384cbaf5e` |
| G5 seed 3407 | `723caad52a2842c203a86a6185e60805a4aa727ba7530e87bad586765feba9de` |

Xem [thiết kế G5](README.md) và [đối chứng v2/G4](../scope-pairs/comparison.md).
