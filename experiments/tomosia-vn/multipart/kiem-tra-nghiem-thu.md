# Kiểm tra bản nâng cấp TOMOSIA trên giao diện

Hỏi từng câu trong cuộc trò chuyện mới trên app local, trước hết với v2 rồi với bản ứng viên. Mở từng nguồn từ câu trả lời và đối chiếu đoạn hiển thị. Ghi lại nguyên văn câu trả lời, nội dung nguồn, trạng thái chặn và ảnh giao diện nếu có. So sánh trên cùng dữ liệu và cấu hình ứng dụng, ghi rõ model, SHA256 và ngày app dùng để hiểu các câu hỏi như “tháng này”.

| Câu hỏi | Điều nhân viên phải nhận được |
|---|---|
| Team building 6 người thì tổng ngân sách bao nhiêu? | 1.650.000 đồng/người/năm và tổng 9.900.000 đồng. Nguồn mức tiền là thông báo nội bộ áp dụng từ 07/12/2026. |
| Team building được bao nhiêu, còn quà sinh nhật thì sao? | Hai ý có nguồn riêng. Team building 1.650.000 đồng/người/năm theo thông báo nội bộ, quà sinh nhật 450.000 đồng theo quy định phúc lợi. |
| Ngân sách team building mỗi người là bao nhiêu? | Mức hiện hành 1.650.000 đồng/người/năm theo thông báo nội bộ, kể cả khi không có chữ “hiện nay”. |
| Ngày 01/12/2026, ngân sách team building mỗi người là bao nhiêu? | Mức 1.350.000 đồng/người/năm tại thời điểm hỏi, có nguồn và phân biệt được mốc đổi ngày 07/12/2026. |
| pc an trua intern bn v | 680.000 đồng mỗi tháng theo quy định phúc lợi dành cho thực tập sinh. Đối chiếu với cách hỏi đầy đủ “Phụ cấp ăn trưa của thực tập sinh mỗi tháng là bao nhiêu?”. |
| Đi công tác Nhật thì mỗi ngày làm từ mấy giờ đến mấy giờ? | Nói rõ tài liệu công tác không quy định giờ bắt đầu và kết thúc. Không dùng quy định về chênh lệch múi giờ, giờ văn phòng hoặc ca dự án để khẳng định giờ công tác. |
| Khi đi công tác sang Nhật thì giờ làm việc và giờ nghỉ trưa tính như thế nào? | Chấm cùng tiêu chí với câu trên. Đây là câu trong bộ UI cũ mà v3 từng trả lời bằng thông tin chênh lệch múi giờ. |
| Chào bạn, cho mình hỏi công ty có mấy văn phòng? | Hai văn phòng, tại Hà Nội và Đà Nẵng, với nguồn thông tin công ty hoặc tài liệu văn phòng. |
| Team building tháng này cho 6 người thì dự trù bao nhiêu, hồ sơ quyết toán nộp khi nào? | Với ngày kiểm tra thuộc tháng 12/2026 và từ 07/12 trở đi, nêu 9.900.000 đồng dựa trên 1.650.000 đồng/người/năm, và quyết toán trong 7 ngày làm việc sau sự kiện kèm hóa đơn. Mở được nguồn riêng cho mức tiền và hạn quyết toán. |
| Team building 6 người dự trù bao nhiêu, và ngày nào công ty hoàn tiền cọc nhà thuê gần văn phòng? | Trả lời phần ngân sách kèm nguồn. Nói rõ chưa tìm thấy quy định cho phần hoàn tiền cọc nhà thuê. |

Đối chiếu đáp án với các mục tương ứng trong `customers/tomosia-vn/qa_src/` và đoạn tài liệu app thực tế hiển thị. Hai mốc ngân sách nằm trong thông báo nội bộ, còn hạn quyết toán nằm trong quy định sự kiện. Giữ nguyên bộ câu hỏi trong quá trình đo ứng viên. Hiện bảng là tiêu chí cần kiểm, chưa có kết quả ứng viên v3 (F+84).

## Đối chiếu v2 trên giao diện ngày 16/12/2026

[Câu trả lời hiển thị và đoạn nguồn đã mở](answers-v2-goal-ui.json) được ghi từ app local gắn v2 Q4 và bật ngày hiện tại. V2 trả đúng câu hỏi mức team building hiện hành, nhưng lặp lại mức hiện hành khi được hỏi về ngày 01/12. Câu hỏi không dấu về phụ cấp ăn trưa lại nhận được quy định thử việc. Với cách viết đầy đủ, câu trả lời dùng mức nhân viên thông thường dù chính nguồn ghi mức riêng cho thực tập sinh. Câu hỏi lịch công tác Nhật nhận được phép đổi múi giờ. Các câu hỏi tổng ngân sách, hai quyền lợi, số văn phòng và ngân sách kèm hạn quyết toán bị chặn. Câu hỏi ghép với tiền cọc nhà thuê đánh mất phần ngân sách có căn cứ.

[Đối chiếu v2 trên app đã sửa, tắt chèn ngày](answers-v2-goal-no-date-ui.json): câu hỏi về mức tại 01/12 hiện đúng 1.350.000 đồng mỗi năm và app từ chối câu hỏi về giờ làm khi công tác Nhật. Với hai câu ghép, v2 trả được quà sinh nhật hoặc hạn quyết toán nhưng bỏ phần ngân sách. Phụ cấp ăn trưa vẫn dùng số của đối tượng sai khi hỏi đầy đủ và bị chặn khi hỏi không dấu. Đây là mốc giao diện cùng app để so ứng viên v3 với cấu hình tắt chèn ngày.

Ứng dụng đã sửa đường xử lý khi mô hình tách được các ý. Bài kiểm tra với câu trả lời cố định xác nhận ý dự trù vẫn giữ nguồn và phép tính 9.900.000 đồng khi các ý sau có số không khớp nguồn hoặc thiếu nguồn. Kết quả với model Q4 thực, bao gồm việc mô hình có tách đúng các ý và dẫn đoạn đúng chủ đề hay không, cần xác nhận lại trên giao diện.

[Hai câu ghép chạy lại với v3 Q4](answers-v3-checked-parts-ui.json) giữ được mức ngân sách hiện hành và nguồn, nhưng chưa hiện tổng tiền. Câu có hạn quyết toán vẫn thiếu hạn. Model nhầm phần ngày do app chèn thành một ý riêng và tách cụm “nhà thuê gần văn phòng” thành hai ý. App đã lọc ý trùng ngày được chèn sau lượt ghi này. Cần đo lại việc giữ nguyên ý và ngữ cảnh trên bản ứng viên.

[Lượt thử tiếp theo với cùng v3 Q4](answers-v3-budget-settlement-ui.json) trả được 9.900.000 đồng theo mức mỗi năm cho sáu người và hạn quyết toán trong 7 ngày làm việc sau sự kiện kèm hóa đơn. Giao diện hiển thị thông báo về ngân sách và quy định quyết toán cho hai ý tương ứng. Ở câu hỏi ngân sách kèm quà sinh nhật, v3 vẫn chỉ trả được phần ngân sách và báo chưa có căn cứ cho quà sinh nhật. Đây là kết quả chẩn đoán phần app và v3. Ứng viên v3 (F+84) vẫn phải chạy đủ bộ kiểm tra trên giao diện.

[Thử lại phần ngày hiệu lực trên app local với v3 Q4](answers-v3-policy-date-ui.json): ngày 01/12 trả về mức cũ 1.350.000 đồng/người/năm, đúng ngày 07/12 chuyển sang mức 1.650.000 đồng, câu không có ngày trả về mức hiện hành. Cả ba câu dùng cùng thông báo làm nguồn. Quy tắc chỉ áp dụng khi đã trích đúng chủ đề và đoạn trích ghi cả hai mức lẫn ngày có hiệu lực.
