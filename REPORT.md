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
- Chưa thử MoE và BitNet-1.58 (chỉ ghi chú nghiên cứu ở `documents/09`); chưa có số đo cho mô hình 2–3 MB.
- Tốc độ đo trên CPU Intel i5 8 GB, không phải máy chủ.
- Kết quả không có ngưỡng đạt (D-09): các con số ở trên là số đo, không phải đạt hay trượt.

---

# Phụ lục: lần chạy thứ hai, doanh nghiệp TOMOSIA VIETNAM (2026-12-13)

**Mục đích:** chứng minh quy trình **làm lại được cho doanh nghiệp khác**. Cùng mã, cùng công thức; chỉ thêm `company.json` và `brand.json` cho doanh nghiệp mới. Dữ liệu Lục Bảo dựng lại **giống hệt từng byte** sau khi tổng quát hóa mã.

**Dữ liệu:** 44 tài liệu giả lập, trong đó 8 tài liệu dựa trên thông tin **công khai** của chính trang tomosia.com (lịch sử, dịch vụ, chứng nhận, mô hình hợp tác; phần bịa thêm nằm riêng trong mục "Bổ sung giả lập") và 36 quy chế nội bộ bịa cho khách Nhật. Mọi tài liệu có dòng ghi rõ là giả lập hoặc tổng hợp công khai. Tên lãnh đạo công khai chỉ xuất hiện như người giữ chức vụ. Kết quả: 258 đoạn (văn bản 235, PDF 2, bảng 14, cơ sở dữ liệu 7), **1.540 câu dạy, 466 câu thi**, không sự kiện nào bị loại.

**Dạy:** cùng công thức (LoRA, Qwen3-0.6B-Base, 24 vòng), **1.827 giây (khoảng 30,5 phút)** trên card T4 miễn phí, file LoRA riêng 173 MB. Hai doanh nghiệp **không trộn** mô hình.

| Lượt thi (GPU, chưa nén) | Đúng /366 câu về công ty | Từ chối đúng /44 | Trò chuyện ổn /56 |
|---|---|---|---|
| Chưa dạy | 23 | 0 | 52 |
| 8 vòng | 288 | 19 | 50 |
| 16 vòng | 305 | 13 | 51 |
| **24 vòng** | **321** (87,7%) | 10 | 45 |

Mọi câu trả lời không phải từ chối đều bằng tiếng Việt (398/398; các câu từ chối không tính vào số này).

**Nén** (tập con 117 câu, CPU laptop): FP16 1.198 MB, 12,6 từ/giây, đúng 83/94; Q8_0 639 MB, 21,0, 83/94; **Q4_K_M 397 MB, 29,9, 81/94**; Q2_K 296 MB, 32,1, **4/94 (hỏng lần nữa)**. Cùng quy luật như Lục Bảo. Lưu ý: tốc độ ở hai lần đo **không so trực tiếp được** (cùng laptop nhưng máy bận khác nhau và bộ câu hỏi khác nhau; FP16 ra 12,6 từ/giây ở lần này so với 10,6 ở lần trước).

**So với Lục Bảo:** độ đúng gần như nhau (87,7% so với 86,3%). Từ chối đúng khá hơn (10/44 so với 4/32, vẫn yếu). Khả năng trò chuyện **giảm nhiều hơn** (52 xuống 45, so với 53 xuống 51).

**Điểm yếu quan sát trên giao diện (5 câu thử):** đúng ISO 9001:2015 và 27001:2022; đúng phụ cấp ăn trưa thực tập sinh (680.000 đồng); từ chối đúng câu không có trong tài liệu (tiền thuê nhà). **Sai** câu "thành lập năm nào, trụ sở ở đâu": mô hình trộn năm 2017 (thành lập) với các sự kiện năm 2019 (chi nhánh Đà Nẵng, nhận đầu tư) và không nêu trụ sở. Mô hình nhỏ lẫn các mốc gần nhau trong cùng một đoạn, giống việc lẫn số giữa các dòng ở Lục Bảo.

## Giao diện (cùng ngày)
- **Trả lời qua SSE, chỉ hiện sau khi kiểm nguồn:** lúc mô hình đang viết, máy chủ chỉ gửi tiến độ ("đã viết N từ"); chữ chỉ được gửi và hiện **sau khi nguồn đã được tìm thấy và kiểm tra**, rồi mới gõ dần trong khoảng nửa giây. Có nút Dừng hủy luôn việc sinh chữ ở Ollama. Lý do: bản đầu tiên cho chữ hiện ngay khi mô hình viết, nên **thông tin bịa hiện trên màn hình rồi mới bị thay** bằng "chưa tìm thấy căn cứ" (lỗi do SH-02 phát hiện; đã tái hiện: chữ bịa hiện ở giây 7,3 và bị thay ở giây 9,3). Đã sửa ngay trong ngày; kiểm bằng e2e trên trình duyệt thật (`app/e2e/`): kịch bản câu bịa 9/9 kiểm tra đạt, kịch bản câu đúng 8/8, luồng mạng chỉ có 49 sự kiện tiến độ và không có chữ nào trước kết quả. **Cái giá:** chữ đầu tiên chỉ hiện sau khi mô hình viết xong (khoảng 1 đến 3 giây trên laptop này; trên VPS có thể 3 đến 8 giây, ước tính). **Hướng tốt hơn cho đợt sau (cần dạy lại):** bắt mô hình viết **nguồn trước, câu trả lời sau**, để app kiểm nguồn ngay từ phần đầu rồi mới cho chữ chảy ra.
- **Bảng mở rộng "Xem cách tạo ra câu trả lời":** hiện việc hệ thống **thật sự đã làm**, có số đo: gửi gì cho mô hình (kèm khối chỉ dẫn cố định mở lồng được), mô hình viết bao nhiêu từ trong bao lâu và tốc độ, tìm thấy nguồn nào, từng nguồn có thật không và số liệu có khớp không, kết luận hiện hay chặn. Không có "suy nghĩ" giả: mô hình nhỏ này **không có bước suy luận riêng**, nó viết thẳng câu trả lời rồi tự ghi nguồn. Bảng không bao giờ hiện chữ của câu bị chặn, chỉ hiện nguồn bịa đã trượt kiểm. Kiểm bằng e2e: kịch bản câu bịa 14/14, câu đúng 8/8.
- **Dễ dùng và có nét riêng từng doanh nghiệp:** màn chào có câu mẫu, tìm tài liệu, icon theo loại tệp, Sao chép và Hỏi lại; mỗi doanh nghiệp một thương hiệu (logo, màu, kiểu chữ, hình khối): Lục Bảo (viên ngọc, nhãn nguồn hình thoi) và TOMOSIA (logo chính thức, lưới chấm, đường cong nụ cười).
- **Tự chạy trên VPS** (số đo trên laptop Intel i5 8 GB, chỉ CPU): file Q4_K_M 397 MB, Ollama báo 894 MB RAM khi nạp, mỗi câu 1 đến 7 giây. Ước tính chưa thử trên VPS: tối thiểu 2 vCPU và 2 GB RAM, thoải mái 4 vCPU và 4 GB. **App chưa có đăng nhập**, phải đặt sau mật khẩu hoặc VPN trước khi mở ra ngoài.

## Rủi ro mới
- Tài liệu giả lập về một công ty có thật kèm tên lãnh đạo thật có thể bị nhầm là tài liệu thật. Đã giảm bằng dòng ghi chú trong mọi tài liệu và tách phần bịa; vẫn nên hỏi SH-01 trước khi chia sẻ ra ngoài nhóm.
