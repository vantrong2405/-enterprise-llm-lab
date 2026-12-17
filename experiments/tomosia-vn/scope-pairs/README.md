# experiments/tomosia-vn/scope-pairs

G4 thử dạy trợ lý TOMOSIA phân biệt câu có đáp án trong tài liệu với câu hỏi về chi tiết chưa được quy định trong cùng chủ đề. Phép thử dùng G2 làm đối chứng huấn luyện và v2 làm mốc chất lượng trên Ollama và app.

| Đường dẫn | Nội dung | Trong Git? |
|---|---|---|
| `holdout-unsupported-detail.jsonl` | Bộ 20 câu giữ nguyên như lúc chuẩn bị. Phần so sánh ghi rõ một câu có căn cứ cần chấm riêng | Có |
| [`comparison.md`](comparison.md) | Đối chứng v2 và kết quả so cặp khi có G4 Q4 | Có |
| `../../../scratch/tomosia-vn/scope-pairs/dataset/` | Đầu vào đã kiểm tra, gồm bộ train, đề và hướng dẫn model | Không |
| `../../../scratch/tomosia-vn/scope-pairs/seed-2026/` và `seed-3407/` | Cấu hình Kaggle, monitor và đầu ra riêng cho từng seed | Không |
| `../../../scratch/tomosia-vn/scope-pairs/` | Đáp án, điểm, cấu hình đo và bản tư vấn chọn checkpoint | Không |

## Lý do thử G4

Trong Q4 G2 seed 2026, bộ thường đạt 341/365. Trong 24 câu bị bộ chấm đánh sai, các nhóm lớn nhất là câu trực tiếp (7), cấp duyệt (4) và câu ghép (4). Đọc đáp án cho thấy model có lúc trả đúng chủ đề nhưng sai thuộc tính (hỏi trần giờ làm thêm, trả hệ số lương), chép sai số ngay cả khi dẫn đúng đoạn (giờ báo nghỉ ốm), hoặc bỏ điều kiện thứ hai (biên lai công tác Nhật). Một trường hợp nghiệm thu có nội dung và nguồn giống đáp án mẫu dù bộ chấm đánh sai. Cần đọc từng lỗi trước khi dùng số đếm để thiết kế dữ liệu.

Trong 35 câu ngoài phạm vi mà G2 vẫn trả lời, 34 câu có trích dẫn. Chẳng hạn, khi được hỏi số nhân viên hiện tại của chi nhánh Đà Nẵng, mô hình dẫn số nhân viên toàn công ty vào năm 2019. Trích dẫn có thể tồn tại dù đoạn được dẫn trả lời về đối tượng, thời điểm hoặc thông tin khác.

Hai câu hỏi gần như giống nhau về hạn mức duyệt chi hiện hành của Quản lý bộ phận có đáp án mẫu lần lượt là 18.000.000 và 18.500.000 đồng, dẫn hai mục tài liệu khác nhau. Cần xác nhận nguồn ưu tiên hoặc làm rõ phạm vi câu hỏi trước khi dùng nhóm này để sửa dữ liệu. Trường hợp nghiệm thu bị chấm sai vì bộ chấm coi cụm “hợp đồng không quy định khác” là lời từ chối. Các điểm đã công bố dùng đề và bộ chấm đã cố định.

G4 giữ nguyên 4.065 dòng G2 và thêm 48 dòng về 12 nhóm. Mỗi nhóm có hai câu dùng thông tin thật và hai câu hỏi chi tiết lân cận chưa có quy định. Các câu thêm không trùng nguyên văn sau chuẩn hóa với tập train, các bộ giữ lại đã kiểm và bộ thử giao diện. Đề Kaggle giữ nguyên 971 câu. Chạy cùng seed 2026, 24 epoch và batch 16 như đối chứng G2. Khi có Q4, so câu ngoài phạm vi, từ chối nhầm, điểm thường và hai bộ diễn đạt lại với G2 và v2. Giữ riêng câu hỏi công tác Nhật và bảo hiểm cho vợ/chồng để kiểm tra.

Tài khoản dự án đã dùng hết quota GPU. Ngày 2026-12-17, token được chỉ định cho tài khoản khác có đủ 30 giờ GPU. Dữ liệu G4 được đưa lên dưới dạng dataset riêng tư và hai kernel riêng tư đã báo `RUNNING` qua API. Seed 2026 so với G2 cùng seed. Seed 3407 kiểm tra độ ổn định khi đổi seed. Cả hai dùng batch 16 và lưu adapter ở epoch 8, 16 và 24. Monitor theo dõi hai kernel và tải đầu ra khi hoàn tất. Lần xác nhận gần nhất từ người dùng cho Colab là đã hết quota.

Log Kaggle xác nhận cả hai seed đã lưu adapter và chấm đủ 971 câu ở epoch 8.

| Seed | Bước train | Thời gian train đoạn đầu | Loss | Thời gian sinh đáp án |
|---|---:|---:|---:|---:|
| 2026 | 2.064 | 2.176 giây | 0,0913 | 73 giây |
| 3407 | 2.064 | 2.329 giây | 0,0908 | 77 giây |

API chưa trả tệp đáp án khi kiểm tra seed 2026 đang chạy. Cần tải và chấm các tệp sau khi Kaggle công bố đầu ra.

### Rà soát trước khi chạy

- Dựng lại đầu vào bằng chính đoạn khởi tạo của Kaggle trên máy local. Kết quả khớp byte với bộ G4 đã chuẩn bị. G2 nguyên vẹn, thêm 24 câu có trích dẫn tồn tại và 24 câu thiếu thông tin. Bộ 20 câu ngoài phạm vi không có câu trùng nguyên văn sau chuẩn hóa với G4. Các câu có đáp án trong G4 vẫn ôn lại một số chính sách đã biết.
- Đo bộ 20 câu ngoài phạm vi qua Ollama với cùng prompt và cấu hình cho hai file Q4. V2 từ chối đúng 4/20, G2 seed 2026 đạt 5/20. G2 sửa 3 câu mà v2 trả lời thiếu căn cứ, nhưng sai 2 câu mà v2 đã từ chối đúng. Cả hai vẫn lấy số nhân viên toàn công ty để trả lời câu hỏi về riêng văn phòng Hà Nội. Đây là mốc đối chiếu để đo G4, chưa có kết quả G4.
- Cả hai nguồn duyệt chi đều ghi hiệu lực từ 01/04/2026, nên ngày hiệu lực không giải quyết được chênh lệch. Tìm được 28 dòng train dùng một trong hai giá trị và trích một trong hai tài liệu, cùng 4 câu trong đề thường: `qa-01367`, `qa-00035`, `qa-00030`, `qa-01397`. Giữ dữ liệu G2 cho phép thử G4. Khi báo kết quả, tính thêm điểm loại bốn câu này cho cả v2 và G4. Việc thống nhất chính sách trong dữ liệu cần một nguồn được xác nhận và là thay đổi riêng.
- Đã sửa bộ chấm Python và app local để nhận diện đúng điều kiện “hợp đồng không quy định khác”. Chấm lại đáp án Q4 G2 đã lưu, bộ thường từ 341 lên 342/365 và từ chối nhầm từ 1 về 0. Bản ghi v2 local tìm được có điểm cũ 311/365, khác lần đo v2 317/365 đã công bố. Giữ điểm lịch sử và dùng bản ghi v2 đúng điều kiện hoặc đo lại cùng cấu hình trước khi chốt điểm so với G4 theo bộ chấm mới.
- Giữ adapter ở epoch 8 và 16 từ cùng một lượt để có thể xuất Q4 của mốc giữa mà không train lại. Kaggle vẫn xuất Q4 mặc định ở epoch 24. Điểm thô chỉ giúp chọn mốc cần kiểm tra qua Ollama. Đối chứng G2 seed 2026 mất khoảng 106 phút train thực, cộng thời gian chuẩn bị, đo và xuất file. Chưa có thời gian đo cho G4.

### Cách chốt ứng viên để thử trên giao diện

Đo Q4 epoch 24 seed 2026 trước theo cấu hình đã định. Dùng đề Kaggle để xem các mốc 8 và 16 có đáng xuất Q4 làm phép thử riêng hay không. Chọn ứng viên để đo bộ 20 câu giữ lại trước khi xem đáp án G4 của bộ đó. Đo seed 3407 trên các nhóm đối chiếu để nhìn độ ổn định giữa seed.

- Báo số từ chối đúng và từ chối nhầm riêng. Đọc từng câu thay đổi trong bộ 20 câu và kiểm tra riêng câu về số nhân viên văn phòng Hà Nội. Nếu app hoặc model đưa ra con số, đoạn nguồn phải xác nhận đúng phạm vi văn phòng.
- So điểm 365 câu có đáp án, 44 câu ngoài phạm vi, 56 câu trò chuyện và từng bộ diễn đạt lại với v2. Dùng điểm bỏ bốn câu hạn mức duyệt chi khi xét hồi quy và báo cả điểm đủ bốn câu. Kiểm tra câu đúng nội dung và đúng nguồn, nhất là khi chỉ số tự động và câu trả lời thực tế khác nhau.
- Chỉ chuyển ứng viên sang nghiệm thu trên giao diện nếu từ chối đúng tốt hơn, xử lý đúng câu về Hà Nội và giữ được chất lượng câu có đáp án. Trên app kiểm tra cả nhóm mục tiêu lẫn hồi quy. Mở đoạn trích dẫn và kiểm tra phép tính dựa trên đúng dữ liệu nguồn.

Liên quan: [G1–G3](../refuse-parts/README.md), [quy trình train và đo](../../../PLAYBOOK.md).
