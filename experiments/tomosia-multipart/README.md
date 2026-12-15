# experiments/tomosia-multipart

Thử nghiệm: trả lời đúng câu hỏi **có số lượng** ("team building 6 người") và câu hỏi **ghép hai ý** ("team building và quà sinh nhật"), và luôn nêu **mức mới nhất** khi một chính sách có bản cũ và bản mới.

| Đường dẫn | Là gì |
|---|---|
| `testset.json` | Bộ câu hỏi cố định, viết một lần và không sửa theo kết quả: 12 câu số lượng (8 câu cần tính tổng, 4 câu không phải tổng), 16 câu ghép hai ý, 5 câu có bản cũ và bản mới. Có đáp án chuẩn. |
| `run.py` | `--ask` hỏi qua API của app đang chạy (chỉ đọc), `--score` chấm điểm, `--leak` kiểm tra câu thi có nằm trong dữ liệu dạy không. Máy chủ và khóa là tham số, không lưu trong repo. |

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

## Việc còn lại (chưa làm)
- Tách câu hỏi ghép ở app (cần chạy bộ hồi quy 94 câu qua bộ tách trước, vì nhiều sự kiện đơn được dạy bằng câu có chữ "và").
- Dạy v3 với dữ liệu đã sửa (Kaggle), đo file Q4, so với bảng trên rồi mới quyết định deploy.

## Nguồn tham khảo (đọc qua tóm tắt tìm kiếm, chưa đọc toàn văn)
Allen-Zhu & Li 2309.14316 (kiến thức cần dữ liệu đa dạng cách diễn đạt mới lấy ra được); Ovadia và cộng sự 2312.05934 (nhiều biến thể của một sự kiện giúp học; RAG vẫn tốt hơn); Goat 2305.14201, IGC 2501.00684, Calc-X 2305.15017 (mô hình nhỏ nhân nhiều chữ số không đáng tin, giao cho máy tính); Divide-or-Conquer 2402.15000 (tách câu hỏi rồi giải riêng); 2406.04496 và 2505.07968 (mô hình giữ cả bản cũ lẫn bản mới). Không có bài nào thử đúng tình huống "chính sách mới thay chính sách cũ", nên phần đó tự đo.
