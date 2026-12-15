# Báo cáo: các loại câu hỏi mô hình trả lời sai và cách giải từng loại

Ngày 2026-12-15. Mọi trích dẫn dưới đây có **cụm chữ để Ctrl+F** trong file được dẫn. Các file `raw/` và `scratch/` nằm ngoài git, nên chỉ có đường dẫn trên máy, không có link GitHub. Số liệu đo là của bản v2 đang chạy, qua chính app, 33 câu (`testset.json`). Mẫu nhỏ: đọc từng câu, không đọc phần trăm.

Link dùng commit cố định `c78de60` (nhánh `feat/tomosia-quantity-multipart`) hoặc `4cf46e6` (trước khi sửa).
Gốc: `https://github.com/vantrong2405/-enterprise-llm-lab/blob/<commit>/<đường dẫn>`

## 1. Bảng các loại case

| # | Loại case | Ví dụ thật | Trạng thái | Cách giải |
|---|---|---|---|---|
| 1 | Câu hỏi có **số lượng** | "tiền team building 6 người là bao nhiêu" | Đã làm phần app, chờ dạy v3 để deploy | App tự nhân (mục 3.1) |
| 2 | Câu hỏi **ghép hai ý** | "Ngân sách team building và giá trị quà sinh nhật mỗi người là bao nhiêu?" | Chưa làm | Tách câu ở app, hỏi từng phần, kiểm nguồn từng phần (mục 3.2) |
| 3 | **Bản cũ và bản mới** của cùng một chính sách | Team building: 1.200.000, 1.350.000, 1.650.000 | Đã sửa dữ liệu, chờ dạy v3 | Chỉ dạy mức mới nhất cho mọi cách hỏi (mục 3.3) |
| 4 | Câu **ngoài tài liệu** | "Phụ cấp thai sản ngoài chế độ nhà nước là bao nhiêu?" | Chưa làm, điểm yếu đã biết | Thêm nhiều câu mẫu từ chối vào dữ liệu dạy (mục 3.4) |
| 5 | **Diễn đạt lạ** (đời thường, không dấu, chữ Anh) | "em intern tiền ăn trưa…" | Đã cải thiện ở v2, còn tiếp | Thêm cách hỏi cho cùng một sự kiện (mục 3.5) |
| 6 | **Hai chính sách gần nhau** lẫn số | khám sức khỏe trả "8.000.000 đồng được duyệt…" | Chưa làm | Đo riêng, chưa có cách giải đã chứng minh (mục 3.6) |
| 7 | Mã nguồn **có thật nhưng sai mục** | câu ghép ghi mã của mục khác | Chưa làm | App không bắt được; chỉ đo (mục 3.7) |
| 8 | **Ngày hiệu lực** (chưa tới hạn) | Hạn PMO mới chỉ áp dụng từ 16/12/2026 | Chưa làm | Mô hình không biết hôm nay là ngày nào (mục 3.8) |
| 9 | Mã nguồn **bịa** | `[md:phuc-loi#muc-bu-thay-tien]` | Đã giải từ trước | App chặn mã không có trong kho |

## 2. Bằng chứng từng case (Ctrl+F trong file dẫn)

**Case 1, số lượng.** Chạy trên v2: 0/8 câu cần tính tổng đúng (bảng mục 4).
- Kết quả đo: [`experiments/tomosia-multipart/README.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/experiments/tomosia-multipart/README.md) → tìm `Số lượng cần tính tổng`.
- Câu hỏi và đáp án chuẩn: [`testset.json`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/experiments/tomosia-multipart/testset.json) → tìm `Team building cho 6 người hết bao nhiêu tiền một năm?` (đáp án `9900000`).
- Câu trả lời thật của v2 (`scratch/multipart-v2.jsonl`, chỉ có trên máy) khi bị hỏi "tiền team building của 10 nhân viên là bao nhiêu": `Ngân sách team building là 1.200.000 đồng cho mỗi người mỗi năm.` (bỏ qua số người).

**Case 3, bản cũ và mới.** Ba tài liệu nguồn cho ba mức khác nhau:
- `customers/tomosia-vn/raw/phuc-loi.md` (chỉ có trên máy: thư mục `raw/` nằm ngoài git): `ngân sách 1.200.000 đồng cho mỗi người`
- `customers/tomosia-vn/raw/su-kien-team-building.md` (chỉ có trên máy: thư mục `raw/` nằm ngoài git): `ngân sách team building là 1.350.000 đồng mỗi năm`
- `customers/tomosia-vn/raw/thong-bao-noi-bo.md` (chỉ có trên máy: thư mục `raw/` nằm ngoài git): `tăng từ 1.350.000 đồng lên 1.650.000 đồng` và `Mức mới thay thế mức cũ và áp dụng từ 07/12/2026`
- Dữ liệu dạy v2 chứa **cả hai** đáp án: [`qa_src/phuc-loi.json`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/4cf46e6/customers/tomosia-vn/qa_src/phuc-loi.json) → `phuc-loi-06` (đáp `1.200.000`) và `thong-bao-noi-bo-04` (đáp `1.650.000`).
- Sau khi sửa: [`qa_src/thong-bao-noi-bo.json`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/customers/tomosia-vn/qa_src/thong-bao-noi-bo.json) → `Tài liệu phúc lợi ghi ngân sách team building 1.200.000 đồng, hiện còn đúng không?`
- Hiện tượng đo: hỏi "Hiện nay ngân sách team building…" v2 đúng (1.650.000), hỏi "Ngân sách team building của 25 người một năm" v2 ra 1.200.000.

**Case 4, ngoài tài liệu.** [`PLAYBOOK.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/PLAYBOOK.md) → `chỉ có 3% dòng từ chối`. [`models/tomosia-vn/v2-qwen3-0.6b/README.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/models/tomosia-vn/v2-qwen3-0.6b/README.md) → `Correct refusals, original (5) / reworded (4)` (cả v1 và v2: 1/5 và 1/4).

**Case 5, diễn đạt lạ.** Cùng README v2 → `28 reworded policy questions` (4/28 lên 14/28). PLAYBOOK → `Lần 2 chỉ thêm 84 dòng (5%)`.

**Case 6, lẫn số giữa mục gần nhau.** [`REPORT.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/REPORT.md) → `đôi khi lẫn số của mục này sang mục khác`. Quan sát mới (file `scratch/multipart-v2.jsonl`, chỉ có trên máy): câu "Tổng tiền khám sức khỏe tối đa cho 8 người một năm là bao nhiêu?" v2 trả `Mỗi lần 8.000.000 đồng được duyệt trong một thời gian 2 ngày làm việc`.

**Case 7, đúng mã sai mục.** Trong lần thử câu ghép, câu "Một năm mỗi người được khám sức khỏe mấy lần và đi team building hết bao nhiêu tiền?" v2 trả nội dung khám sức khỏe kèm mã `[md:phuc-loi#kham-suc-khoe-va-hoat-ong-gan-ket]` và app vẫn hiện "Đã đối chiếu". Lý do: [`app/src/lib/judge.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/app/src/lib/judge.ts) → `The cited chunk must contain every number the answer states`: chỉ kiểm số có trong đoạn, không kiểm câu có trả lời đúng ý không.

**Case 8, ngày hiệu lực.** `raw/thong-bao-noi-bo.md` → `Hạn mới thay thế hạn cũ và áp dụng từ 16/12/2026`. Hôm nay 15/12/2026, nên hạn cũ vẫn đang áp dụng, nhưng mô hình trả `15:30 thứ Tư` vì nó không biết ngày hôm nay.

**Case 9, mã bịa.** `REPORT.md` → `31 trong 272 câu trả lời trích dẫn một nguồn không tồn tại`. Cách chặn: [`app/src/lib/chat.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/app/src/lib/chat.ts) → `BRL-09: the app, not the model, refuses`.

## 3. Cách giải và nguồn nghiên cứu

Các trích dẫn nghiên cứu dưới đây lấy từ **tóm tắt trong kết quả tìm kiếm**, chưa đọc toàn văn. Hãy Ctrl+F cụm chữ trong bản gốc để kiểm tra trước khi dùng làm căn cứ.

### 3.1 Số lượng → máy tính ở app, không nhờ mô hình nhân
- Code: [`app/src/lib/quantity.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/app/src/lib/quantity.ts) → hàm `calcTotal`. Test: [`lib.test.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/c78de60/app/src/lib/lib.test.ts) → `multiplies the verified per-person amount, taking the new value and not the replaced one`.
- Điều kiện chặt: có số người, câu hỏi hỏi tiền, câu trả lời có "mỗi người/nhân viên", số đó nằm trong đoạn gốc đã kiểm; thiếu một điều kiện thì không hiện tổng.
- Nguồn:
  - Calc-X, [arXiv 2305.15017](https://arxiv.org/pdf/2305.15017v2.pdf): `notoriously inclined to make factual errors in tasks requiring arithmetic computation`.
  - Goat, [arXiv 2305.14201](https://arxiv.org/pdf/2305.14201): `multiplication and division of large numbers`.
  - IGC, [arXiv 2501.00684](https://arxiv.org/html/2501.00684v1): `without the use of external tools`.

### 3.2 Ghép hai ý → tách ở app (chưa làm)
- Ý tưởng: tách bằng luật chữ (không nhờ mô hình 0,6 tỷ), hỏi từng phần, kiểm nguồn từng phần, ghép lại.
- Nguồn:
  - Divide-or-Conquer, [arXiv 2402.15000](https://arxiv.org/pdf/2402.15000v1.pdf): `distilling the solving part of the LLM leads to a considerable decline in performance`.
  - Collab-RAG, [arXiv 2504.04915](https://arxiv.org/html/2504.04915v1): bài này dùng **mô hình** để tách, còn ta dùng luật, nên bài này **không chứng minh** cách của ta.
- Rủi ro đã biết: nhiều sự kiện đơn được dạy bằng câu có chữ "và" (ví dụ `phuc-loi-03`, `phuc-loi-07` trong `qa_src/phuc-loi.json`), nên phải chạy bộ hồi quy qua bộ tách trước khi bật.

### 3.3 Bản cũ và mới → dạy một đáp án duy nhất
- Đã làm: chuyển các cách hỏi sang `thong-bao-noi-bo-04`, bỏ `phuc-loi-06` ([commit `3ef7277`](https://github.com/vantrong2405/-enterprise-llm-lab/commit/3ef7277)).
- Nguồn: Time Sensitive Knowledge Editing, [arXiv 2406.04496](https://arxiv.org/html/2406.04496v2), và Medical Knowledge Drift, [arXiv 2505.07968](https://arxiv.org/html/2505.07968v1): mô hình giữ cả bản cũ lẫn bản mới (`contradictory knowledge`, `outdated recommendations`).
- **Chưa có bài nào thử đúng tình huống "chính sách mới thay chính sách cũ"**, nên kết quả v3 phải tự đo, không khẳng định trước.

### 3.4 Ngoài tài liệu → thêm câu từ chối
- Cách: thêm nhiều dòng từ chối, kể cả câu gần chủ đề thật. PLAYBOOK → `Thêm **nhiều câu ngoài phạm vi**`. Chưa làm, chưa có nghiên cứu riêng cho mô hình cỡ này.

### 3.5 Diễn đạt lạ → nhiều cách hỏi cho cùng một sự kiện
- Nguồn:
  - Ovadia và cộng sự, [arXiv 2312.05934](https://arxiv.org/html/2312.05934v3): `exposing them to numerous variations of the same fact during training could alleviate this problem` và `created ten paraphrases for each chunk`.
  - Allen-Zhu & Li, [arXiv 2309.14316](https://arxiv.org/abs/2309.14316): tìm `augmented`, `paraphrasing`.
- Khớp với đo của ta: thêm 84 dòng, 4/28 lên 14/28 (README v2).
- Cũng từ Ovadia: `RAG outperforms` fine-tuning; hướng không dùng RAG của dự án là lựa chọn có chủ ý, không phải cách chính xác nhất.

### 3.6, 3.7, 3.8 Chưa có cách giải đã chứng minh
- Lẫn số giữa mục gần nhau, đúng mã sai mục, ngày hiệu lực: mới có bằng chứng lỗi (mục 2), chưa có thiết kế. Cách khả dĩ: thêm cách hỏi (3.6), kiểm câu hỏi có từ khóa nào trùng đoạn gốc (3.7), đưa ngày hôm nay vào khối chỉ dẫn hoặc dùng ngày hiệu lực ở app (3.8). Cần thử và đo trước khi tin.

## 4. Kết quả nền và cách tái hiện

| Nhóm (v2, qua app) | Đúng |
|---|---|
| Số lượng cần tính tổng | 0/8 |
| Số lượng không phải tổng (đối chứng) | 4/4 |
| Ghép hai ý (cả hai ý đúng) | 1/16 |
| Có bản cũ và bản mới | 4/5 |

```
python experiments/tomosia-multipart/run.py --score scratch/multipart-v2.jsonl      # chấm điểm
python experiments/tomosia-multipart/run.py --leak customers/tomosia-vn/build/train.jsonl   # câu thi không nằm trong dữ liệu dạy
python -m pytest tests -q && (cd app && npm test)                                     # 21 + 19 test
```

## 5. Chưa chứng minh được
- Mọi con số trên là 33 câu, một lần chạy: dùng để thấy lỗi nằm ở đâu, không phải để tính tỉ lệ.
- Phép nhân ở app chưa chạy trên bản đang deploy, vì deploy riêng lên v2 sẽ nhân mức cũ khi mô hình trả 1.200.000. Chỉ deploy cùng v3.
- v3 chưa được dạy. Chưa biết việc sửa một sự kiện có đủ làm mô hình trả mức mới cho mọi cách hỏi hay không.
