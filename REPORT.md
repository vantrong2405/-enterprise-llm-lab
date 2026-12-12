# Báo cáo một trang: mô hình nhỏ đã học kiến thức một công ty (2026-12-12)

**Kết luận một câu.** Một mô hình 0,6 tỷ tham số (Qwen3-0.6B-Base, thêm lớp LoRA) học được kiến thức của một công ty giả tiếng Việt: từ **13/240 câu đúng khi chưa dạy lên 207/240 sau khi dạy**, bản nén nhẹ nhất dùng được chỉ **397 MB**, chạy trong Ollama và cắm được vào giao diện chat. Điểm yếu lớn: mô hình **bịa** khi câu hỏi không có trong tài liệu, và đôi khi lẫn số của mục này sang mục khác.

## Đã làm gì
- **Dữ liệu:** công ty giả "Lục Bảo", 32 tài liệu tiếng Việt viết có chủ đích (28 văn bản, 3 bảng/cơ sở dữ liệu, 1 thông báo nội bộ sửa quy chế), cắt thành 176 đoạn, đủ 4 loại tệp (markdown, PDF, bảng, SQLite). Từ đó có **1.024 câu hỏi–đáp để dạy** và **328 câu thi** (240 câu về công ty, 32 câu không có trong tài liệu, 56 câu trò chuyện). Câu thi không trùng câu nào trong dữ liệu dạy.
- **Dạy:** LoRA trên Kaggle (card T4 miễn phí), 24 vòng, mất khoảng 21 phút dạy và khoảng 5 phút xuất file nén (đã đo).
- **Cắm vào ứng dụng:** chạy trong Ollama, giao diện chat tiếng Việt gửi một **khối chỉ dẫn cố định** (quy tắc và chính sách) trước mọi câu hỏi; app kiểm nguồn trích dẫn và thay câu trả lời bằng "chưa tìm thấy căn cứ" khi nguồn không tồn tại.

## Số đo (đo thật, câu thi mô hình chưa gặp đúng cách hỏi)
| | Đúng /240 câu về công ty | Từ chối đúng /32 | Trò chuyện ổn /56 |
|---|---|---|---|
| Mô hình gốc, chưa dạy | 13 | 0 | 53 |
| Sau 8 vòng | 189 | 11 | 50 |
| Sau 16 vòng | 196 | 5 | 51 |
| **Sau 24 vòng** | **207** | 4 | 51 |

Sau 24 vòng, theo loại câu: hỏi thẳng 72/81, ngoại lệ 31/35, ai duyệt 18/21, hạn chót 35/40, hai điều kiện cùng lúc 31/40, bản cũ so với bản mới 20/23. Mọi câu trả lời đều bằng tiếng Việt (268/268).

**Nén** (tập con 110 câu thi, CPU máy này, Intel i5):
| Mức | Dung lượng | Tốc độ | Đúng /77 |
|---|---|---|---|
| 16 bit (chưa nén) | 1.198 MB | 10,6 từ/giây | 62 |
| Q8_0 (≈ INT8) | 639 MB | 15,7 | 63 |
| **Q4_K_M (≈ INT4)** | **397 MB** | **24,2** | 61 |
| Q2_K (≈ 2 bit) | 296 MB | 25,5 | **3** |

Nén tới mức 4 bit gần như không mất độ đúng và nhanh gấp 2,3 lần; mức 2 bit làm mô hình **hỏng hẳn**.

## Việc khó nhất là dữ liệu, không phải dạy
- Dạy chỉ mất 21 phút. Viết 32 tài liệu và kiểm dữ liệu mới là phần tốn công: lần xây đầu tiên **30 trên 240 sự kiện bị loại** vì số trong đáp án không có trong đoạn nguồn (bảng ghi 1200000, đáp án ghi 1.200.000; câu "bản cũ so với bản mới" nằm ở hai mục khác nhau). Phải sửa mã nạp và chuẩn hóa bảng mới qua.
- Giới hạn thật của hạ tầng: Kaggle xếp hàng hơn 1,5 giờ cho lần chạy đầu (đẩy lại phiên bản mới thì chạy ngay).

## Điểm yếu còn lại (đã quan sát)
1. **Bịa khi không có trong tài liệu:** chỉ từ chối đúng 4/32. Hỏi "phạt quên chấm công bao nhiêu" thì mô hình trả lời thời hạn bổ sung chấm công (quy định gần nhất). Dạy thêm lâu hơn không cải thiện (11, 5, 4 qua các lần đo).
2. **Lẫn số trong cùng đoạn:** demo hỏi khách sạn ở Đà Nẵng, mô hình trả lời 1.300.000 (đúng là số của TP.HCM; Đà Nẵng 1.000.000). Kiểm số của app không bắt được vì số đó có trong đoạn trích.
3. **Nguồn bịa:** 31 trong 272 câu trả lời trích dẫn một nguồn không tồn tại. App phát hiện và chặn được loại này.
4. Trò chuyện thường đôi khi bị kéo sang quy định ("Chào buổi sáng" trả lời bằng giờ làm việc): 5/56 câu trò chuyện không đạt. Mô hình gốc chưa dạy đạt 53/56, nên dạy làm khả năng này **giảm nhẹ** (53 xuống 51).

## Làm lại cho doanh nghiệp khác
Thay 32 tài liệu và các tệp câu hỏi–đáp trong `customers/<tên>/raw` và `qa_src`, chạy `python -m pipeline vn-build --customer customers/<tên>`, đẩy `train.jsonl` và `exam.jsonl` lên Kaggle, chạy `train/train.py`, rồi `tools/compare.py`. Quy chế đổi thì phải dạy lại (khác với cách tra cứu, chỉ cần sửa tài liệu).

## Giới hạn của kết quả này
- Một lần chạy, một hạt giống ngẫu nhiên, chưa lặp lại. Đề thi **diễn đạt khác** nhưng hỏi **cùng thông tin** đã dạy; chưa thử thông tin hoàn toàn mới.
- Dữ liệu là công ty giả do Claude viết, không phải dữ liệu doanh nghiệp thật (chờ SH-01, Q-05).
- Chưa thử MoE và BitNet-1.58 (chỉ ghi chú nghiên cứu ở `.docs/09`); chưa có số đo cho mô hình 2–3 MB.
- Tốc độ đo trên CPU Intel i5 8 GB, không phải máy chủ.
- Kết quả không có ngưỡng đạt (D-09): các con số ở trên là số đo, không phải đạt hay trượt.
