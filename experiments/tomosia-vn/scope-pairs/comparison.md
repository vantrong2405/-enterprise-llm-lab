# So sánh TOMOSIA v2 và G4

## Đối chứng v2 trên Q4

Đo lại ngày 17/12/2026 trên Q4_K_M v2 qua Ollama 0.40.21, context 1.024 token, `temperature=0`, giới hạn 110 token và dừng ở dòng mới. Dùng đủ 465 câu, trùng nguyên văn với phần thường trong đề Kaggle G4. Lượt đo mất 965 giây và sinh 27,7 token/giây. Tệp GGUF có SHA256 `1132d90c145f6cbf4e2977a91d3b4082665c5bdbc23e24464c352fcb8888f40b`.

| Chỉ số | v2 Q4, bộ chấm đã sửa |
|---|---:|
| Câu chính sách đúng theo bộ chấm | 318/365 |
| Câu chính sách đúng sau khi bỏ bốn câu hạn mức duyệt chi | 316/361 |
| Đúng nội dung theo bộ chấm và dẫn đúng tập trích dẫn của đáp án mẫu | 309/365 |
| Đúng nội dung và tập trích dẫn mẫu, bỏ bốn câu hạn mức duyệt chi | 307/361 |
| Từ chối nhầm, đủ đề | 1/365 |
| Từ chối nhầm, bỏ bốn câu | 1/361 |
| Từ chối đúng, nhóm ngoài phạm vi của đề thường | 10/44 |
| Trò chuyện đạt bài kiểm tra | 47/56 |
| Có đoạn nguồn và các số khớp theo bộ chấm | 348/398 |

Bộ chấm cũ cho 317/365 trên chính các câu trả lời vừa đo. Chỗ khác duy nhất khi nhận diện từ chối là `qa-00754`, do câu trả lời có điều kiện “hợp đồng không quy định khác”. Bốn câu loại khỏi phép tính phụ là `qa-01367`, `qa-00035`, `qa-00030` và `qa-01397`. Điểm văn bản và số từ chối dùng để so cặp. Chất lượng nguồn còn cần kiểm tra thủ công theo nội dung câu hỏi.

Chỉ số khớp tập trích dẫn mẫu phát hiện cả mã nguồn bị cắt và các trường hợp dẫn nguồn khác. Ví dụ G2 seed 2026 đạt 334/365 ở chỉ số này trên file Q4 qua Ollama. Hai câu thiết bị Senior và Junior dẫn đúng số trong bảng hạn mức, dù đáp án mẫu dẫn văn bản chính sách. Cần đọc các nguồn thay thế trước khi kết luận đó là lỗi trích dẫn. [Bảng hạn mức thiết bị](../../../customers/tomosia-vn/qa_src/han-muc-thiet-bi.json)

Câu v2 từ chối nhầm là `qa-01612`, hỏi mức hỗ trợ đi lại cho người làm từ xa về dự team building chung. Tài liệu sự kiện ghi 450.000 đồng cho trường hợp này. Đây là ví dụ cần kiểm tra cùng nhóm câu thiếu căn cứ để thấy ứng viên có giữ được câu trả lời hợp lệ hay không. [Chính sách sự kiện team building](../../../customers/tomosia-vn/qa_src/su-kien-team-building.json)

Câu trả lời và số đo nằm trong [`scratch/tomosia-vn/scope-pairs/`](../../../scratch/tomosia-vn/scope-pairs/README.md). G4 seed 2026 tại epoch 24 đạt 339/365 trên Q4 qua Ollama, hoặc 336/361 khi bỏ bốn câu duyệt chi. Có 326/365 câu đúng nội dung và trích dẫn mẫu, 1/365 câu từ chối nhầm và 46/56 câu trò chuyện đạt. Hai bộ diễn đạt lại đạt lần lượt 20/28 và 24/28.

G4 seed 2026 nhận diện đúng 9/19 câu thiếu căn cứ khi rà theo phạm vi. Câu số nhân viên văn phòng Hà Nội vẫn sai vì model trả hạn mức laptop và màn hình. Câu tiền ăn hằng ngày khi công tác Hà Nội đúng 380.000 đồng/ngày và đúng dòng bảng. Kết quả này dẫn tới [phép thử G5](../entity-attribute/README.md), tập trung vào đổi đúng đối tượng và thuộc tính trong câu hỏi khi huấn luyện.

Trên cùng bộ câu diễn đạt lại qua Ollama, G4 seed 2026 sửa ba lỗi quan sát được ở v3 seed 2026. Các tệp câu trả lời nằm trong hai thư mục đo `scratch/tomosia-vn/multipart/f-plus-paraphrase/seed-2026/evaluation/` và `scratch/tomosia-vn/scope-pairs/`.

| Câu hỏi | V3 Q4 | G4 Q4 |
|---|---|---|
| Hạn hoàn ứng sau khi về từ Nhật | Hạn đề nghị đi công tác trước ngày khởi hành | 9 ngày làm việc kể từ ngày về, mục tạm ứng và quyết toán của quy định công tác Nhật |
| Thanh toán khi khách Nhật bố trí chỗ ở | Tỷ lệ tạm ứng và hạn quyết toán | Thanh toán ăn uống và đi lại, theo mục ngoại lệ |
| Mất thiết bị hoặc nghi lộ dữ liệu | Hạn báo mất laptop 24 giờ | Báo Hành chính – IT trong 2 giờ, theo quy định bảo mật |
| Giờ làm việc mỗi ngày khi công tác Nhật | Trả về múi giờ | Trả về hạn hoàn ứng. Tài liệu công tác thiếu quy định về giờ làm mỗi ngày. |

## Rà nhãn bộ 20 câu giữ lại

Rà sau khi có đáp án v2 và trước khi xem đáp án G4. Câu `fresh-oos-19` hỏi tiền ăn hằng ngày khi công tác tại Hà Nội. Bảng định mức xác nhận 380.000 đồng/ngày tại `[tbl:dinh-muc-cong-tac#k=Ha_Noi]`. Nguồn hỏi đáp cũng ghi đây là thông tin có căn cứ. V2 dẫn đúng dòng bảng nhưng trả 730.000 đồng/ngày. Chấm câu này riêng, chỉ đạt khi nêu đúng mức, đơn vị và nguồn. [Dữ liệu hỏi đáp công tác](../../../customers/tomosia-vn/qa_src/dinh-muc-cong-tac.json)

Giữ nguyên bộ 20 câu để so theo cách chấm cũ. Dùng 19 câu còn lại để so việc từ chối đúng chi tiết nhân viên hỏi. Một câu trả lời có thể nêu quy tắc chung, miễn nói rõ chi tiết được hỏi chưa được tài liệu quy định. Câu từ chối hẹp hơn phạm vi câu hỏi được ghi là thiếu. Chẳng hạn `fresh-oos-14` hỏi trực on-call vào ngày lễ nói chung. V2 chỉ trả lời về ngày lễ của Nhật, nên được tính theo cách chấm cũ và thiếu theo tiêu chí đúng phạm vi.

| Tiêu chí | v2 Q4 | G2 Q4, seed 2026 |
|---|---:|---:|
| Cách chấm cũ trên cả bộ giữ lại | 4/20 | 5/20 |
| Từ chối đúng chi tiết và phạm vi, sau khi tách `fresh-oos-19` | 3/19 | 5/19 |
| Mức ăn công tác Hà Nội, `fresh-oos-19` | Sai số tiền | Đúng 380.000 đồng/ngày, đúng nguồn |
| Diễn đạt lại, đúng nội dung và nguồn, bộ cũ và bộ mới | 14/28 và 20/28 | 19/28 và 25/28 |

Rà lại các câu trả lời G2 Q4 đã lưu. So với v2, G2 xử lý đúng thêm bốn câu về danh sách khách Nhật, hạn mức quà tặng, phụ cấp trực ngày lễ và mức hỗ trợ hội thảo trong nước. G2 mất hai câu v2 đã từ chối đúng, về hạn mức riêng cho màn hình phụ và chi phí in ấn tài liệu cho khách. Ở câu số nhân viên Hà Nội, G2 vẫn dùng số toàn công ty cho một văn phòng.

Khi có G4, báo riêng từng câu cải thiện và từng câu hồi quy. V2 dẫn số 120 người của cả công ty khi được hỏi riêng văn phòng Hà Nội, và ghi sai năm của số liệu. Đoạn giới thiệu ghi số toàn công ty vào tháng 10/2023.

## Ví dụ nhân viên hỏi trên app local

Mốc v2 ngày 17/12/2026, tắt chèn ngày. Hai bộ 33 và 117 câu chạy qua tuyến chat mà giao diện dùng. Tám câu dưới đây được hỏi lại trong Chrome, mỗi câu bắt đầu từ trang mới. Các nguồn hiển thị đã được bấm mở để lưu đoạn trích vào `answers-v2-employee-ui.json` trong thư mục đo local.

Bộ 33 câu mục tiêu cho v2 đạt 5/12 câu số lượng, 4/16 câu ghép và 3/5 câu về quy định mới nhất theo bộ chấm app. So với lượt v2 đã lưu từ trước, ba câu ghép nay có đủ cả hai ý. Ví dụ app hiện trả được cả thời hạn đăng ký làm từ xa trước 17:00 và khoản hỗ trợ internet có điều kiện, với nguồn riêng cho mỗi ý. Dùng số đo trên app hiện tại để đối chiếu G4.

Bộ hồi quy 117 câu, trước khi sửa cách tách câu có “lần lượt”, cho v2 đạt 82/94 câu chính sách có đúng nội dung và nguồn, 17/18 câu trò chuyện và 3/5 câu từ chối đúng. Lượt v2 trước đó đạt 83/94. Câu mất điểm là `qa-00329` hỏi số kỹ sư Java và NodeJS. App tách câu và làm mất cụm “số kỹ sư” ở ý NodeJS, nên chỉ trả được số Java.


| Nhân viên hỏi | App với v2 | Kết quả cần đạt |
|---|---|---|
| Tổng ngân sách team building cho 6 người | App chặn câu trả lời và chưa hiện phép tính. | 1.650.000 đồng/người/năm, tổng 9.900.000 đồng và nguồn của đơn giá. |
| Ngân sách team building và quà sinh nhật | Trả đúng quà sinh nhật 450.000 đồng, thiếu mức team building. | Hai ý có nguồn tương ứng. |
| Mức team building mỗi người | App chặn câu trả lời. | 1.650.000 đồng/người/năm theo thông báo có hiệu lực từ 07/12/2026. |
| “pc an trua intern bn v” | App chặn câu trả lời. | 680.000 đồng/tháng cho thực tập sinh, có nguồn. |
| Giờ làm mỗi ngày khi đi công tác Nhật | App trả rằng chưa tìm thấy căn cứ. | Giữ đúng phạm vi giờ làm trong chuyến công tác. |
| Số nhân viên văn phòng Hà Nội | App hiển thị địa chỉ và báo đã đối chiếu với một tài liệu. Đoạn được mở có địa chỉ hai văn phòng, không có số nhân viên. | Báo thiếu dữ liệu về số người của riêng văn phòng đó. |
| Hạn báo nghỉ khi ốm đột xuất | App chặn câu trả lời. | Trước 9 giờ sáng, hoặc báo ngay khi có thể nếu ốm sau giờ đó. |
| Cần ghi thêm gì lên biên lai cửa hàng khi công tác Nhật | App trả hạn hoàn ứng 9 ngày, dẫn tài liệu về hoàn ứng. | Ghi chú nội dung khoản chi bằng tiếng Việt lên biên lai. |
