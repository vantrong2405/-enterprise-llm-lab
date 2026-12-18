# experiments/tomosia-vn/entity-attribute

G5 thử dạy model phân biệt đối tượng và thông tin mà nhân viên hỏi. Ví dụ, cùng một văn phòng có thể có hạn mức hỗ trợ đỗ ô tô và giới hạn giờ đặt phòng họp. Mỗi câu phải lấy đúng dữ kiện áp dụng cho đối tượng được hỏi.

| Đường dẫn | Nội dung |
|---|---|
| `training-contrasts.json` | 24 mẫu bổ sung, gồm 12 câu có nguồn và 12 câu thiếu đúng chi tiết được hỏi |
| `heldout-contrasts.json` | 5 cặp giữ lại, mỗi cặp có một câu có nguồn và một câu thiếu căn cứ |
| `employee-regression.json` | Các câu v3 còn vướng trong lần thử Chrome local, kèm tiêu chí kiểm bằng Ollama và app |
| [`comparison.md`](comparison.md) | Kết quả G4 và G5 trên cùng câu hỏi qua Ollama |

Thêm 24 mẫu ở cuối 4.113 dòng G4. Giữ nguyên từng byte của phần G4, đề Kaggle 971 câu, cấu hình huấn luyện và tham số sinh khi so qua Ollama. Chạy seed 2026 để đối chiếu với G4 cùng seed và seed 3407 để kiểm tra độ ổn định. Đầu vào và đầu ra Kaggle dùng thư mục `scratch/tomosia-vn/entity-attribute/`.

Kaggle đã hoàn tất 24 epoch và xuất Q4_K_M cho cả hai seed. Đã kiểm tra toàn bộ dữ liệu JSONL và không có câu hỏi trùng nguyên văn sau chuẩn hóa với các bộ đề dùng trong phép so.

Chấm trực tiếp bản Q4_K_M qua Ollama, với nguyên câu hỏi. Một cặp giữ lại chỉ đạt khi model trả đúng dữ kiện kèm đoạn nguồn cho câu có đáp án và nói rõ chi tiết còn thiếu cho câu còn lại. Giữ riêng điểm hai nhóm và kiểm tra bộ thường, câu diễn đạt lại, từ chối nhầm và trò chuyện. Các câu G4 đã sai dùng để kiểm hồi quy. Nghiệm thu qua app sau khi đạt yêu cầu ở model.

Đối chứng G4 Q4 seed 2026 qua Ollama đạt 2/5 câu có căn cứ, 0/5 câu thiếu căn cứ và 0/5 cặp đạt cả hai. Ví dụ, khi hỏi bãi đỗ ở Đà Nẵng có bao nhiêu chỗ ô tô, model dẫn đúng mục gửi xe nhưng nêu trợ cấp 900.000 đồng mỗi tháng. Nguồn ghi 8 chỗ ô tô.

Trên sáu câu còn vướng từ UI, phép hỏi nguyên câu qua Ollama cho thấy v3 tự nêu giờ làm khi đi Nhật dù nguồn thiếu thông tin, trong khi UI hiện lời báo chưa tìm thấy căn cứ. G4 trả đúng phụ cấp ăn trưa của thực tập sinh và hạn hoàn ứng, nhận diện được hai ý team building và sinh nhật nhưng chỉ xuất dàn ý, vẫn sai hai câu về giờ công tác và số người ở Hà Nội, và từ chối nhầm câu hỏi có bao nhiêu văn phòng. Kết quả này dùng làm mốc hồi quy khi có G5. Các câu đã biết lỗi được chấm riêng với bộ giữ lại.

Xem [kết quả G4](../scope-pairs/comparison.md).
