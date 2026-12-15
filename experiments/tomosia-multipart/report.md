# Báo cáo: những câu hỏi trợ lý TOMOSIA trả lời chưa tốt

Ngày 2026-12-15. Viết cho người dùng cuối: mỗi vấn đề có bốn phần là **Hiện trạng** (người dùng thấy gì), **Nguyên nhân** (vì sao), **Giải pháp** (làm gì, đến đâu) và **Trích dẫn** (link và cụm chữ để Ctrl+F).

Số liệu là của bản đang chạy (v2), hỏi qua chính ứng dụng, 33 câu, mỗi câu một lần. Mẫu nhỏ, chỉ để thấy lỗi nằm ở đâu, không để tính tỉ lệ.
Link dùng commit cố định `f5e6773` hoặc `4cf46e6` (trước khi sửa). Thư mục `raw/` (tài liệu gốc) và `scratch/` (kết quả chạy thử) nằm ngoài git nên chỉ có đường dẫn trên máy.
Gốc link: `https://github.com/vantrong2405/-enterprise-llm-lab/blob/<commit>/<đường dẫn>`

## Tóm tắt

| # | Vấn đề người dùng gặp | Tình trạng |
|---|---|---|
| 1 | Hỏi theo số người ("6 người") nhưng trợ lý chỉ đưa mức của một người | Đã làm phần ứng dụng, chờ dạy lại để dùng |
| 2 | Hỏi một câu có hai ý nhưng trợ lý chỉ trả lời một ý | Chưa làm |
| 3 | Chính sách đổi mức nhưng trợ lý đưa mức cũ | Đã sửa dữ liệu, chờ dạy lại |
| 4 | Hỏi điều tài liệu không nói nhưng trợ lý vẫn trả lời bừa | Chưa làm |
| 5 | Hỏi bằng cách nói lạ thì trợ lý không hiểu | Đã tốt hơn ở v2, còn tiếp |
| 6 | Hai quy định gần nhau bị lẫn số | Chưa có cách giải |
| 7 | Trợ lý ghi đúng nguồn có thật nhưng nguồn đó không trả lời câu hỏi | Chưa có cách giải |
| 8 | Quy định mới chưa tới ngày áp dụng nhưng trợ lý đã nói như đang áp dụng | Chưa có cách giải |
| 9 | Trợ lý ghi một nguồn không tồn tại | Đã giải từ trước |

## 1. Hỏi theo số lượng

**Hiện trạng.** Hỏi "tiền team building 6 người là bao nhiêu" thì trợ lý trả "Ngân sách team building là 1.200.000 đồng cho mỗi người mỗi năm", không nhân với 6. Trên 8 câu cần tính tổng, v2 đúng 0 câu.

**Nguyên nhân.** Trợ lý là một mô hình nhỏ học thuộc câu trả lời. Nó nhận ra chủ đề rồi đọc lại câu đã học, bỏ phần số lượng. Các bài nghiên cứu cũng cho thấy mô hình nhỏ không nhân số nhiều chữ số đáng tin.

**Giải pháp.** Để ứng dụng tự nhân bằng chương trình thường, không nhờ mô hình. Ứng dụng chỉ hiện tổng khi: câu hỏi có số người và hỏi tiền, câu trả lời nói rõ "mỗi người/nhân viên", và con số đó có thật trong đoạn tài liệu gốc đã kiểm. Thiếu một điều kiện thì không hiện tổng. Câu "sự kiện 40 người ai duyệt" không bị tính nhầm. Chỉ nên đưa lên máy chủ cùng bản dạy lại (v3), vì nếu mô hình còn trả mức cũ thì tổng cũng sai.

**Trích dẫn.**
- Số đo: [`experiments/tomosia-multipart/README.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/experiments/tomosia-multipart/README.md) → tìm `Số lượng cần tính tổng`.
- Mã nhân: [`app/src/lib/quantity.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/app/src/lib/quantity.ts) → tìm `calcTotal`. Test: [`app/src/lib/lib.test.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/app/src/lib/lib.test.ts) → tìm `multiplies the verified per-person amount`.
- Nghiên cứu: [Calc-X, arXiv 2305.15017](https://arxiv.org/pdf/2305.15017v2.pdf) → `notoriously inclined to make factual errors in tasks requiring arithmetic computation`; [Goat, arXiv 2305.14201](https://arxiv.org/pdf/2305.14201) → `multiplication and division of large numbers`.

## 2. Câu hỏi có hai ý

**Hiện trạng.** Hỏi "Ngân sách team building và giá trị quà sinh nhật mỗi người là bao nhiêu?" thì trợ lý chỉ trả lời team building. Ứng dụng vẫn ghi "Đã đối chiếu với 1 tài liệu công ty", nên người dùng tưởng đã đủ. Trên 16 câu hai ý, v2 đúng cả hai ý chỉ 1 câu.

**Nguyên nhân.** Trợ lý bắt từ khóa đầu tiên, đọc ra câu đã học cho từ khóa đó rồi dừng. Câu ghép duy nhất trả lời đúng là câu đã được dạy sẵn. Ứng dụng chỉ kiểm số trong câu trả lời có nằm trong nguồn, nên không biết còn thiếu một ý.

**Giải pháp (chưa làm).** Ứng dụng tách câu hỏi thành từng ý bằng luật chữ, hỏi trợ lý từng ý một, kiểm nguồn từng ý, rồi ghép lại và hiện trạng thái riêng cho từng ý. Câu ghép sẽ chậm hơn vài giây. Phải thử trước trên bộ câu hồi quy để việc tách không làm hỏng các câu đơn có chữ "và".

**Trích dẫn.**
- Số đo: README ở trên → tìm `Ghép hai ý`. Danh sách câu: [`testset.json`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/experiments/tomosia-multipart/testset.json) → tìm `Ngân sách team building và giá trị quà sinh nhật`.
- Vì sao ứng dụng không phát hiện: [`app/src/lib/judge.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/app/src/lib/judge.ts) → `The cited chunk must contain every number the answer states`.
- Nguy cơ khi tách: [`qa_src/phuc-loi.json`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/customers/tomosia-vn/qa_src/phuc-loi.json) → tìm `tối đa bao nhiêu` (câu đơn nhưng có chữ "và").
- Nghiên cứu: [Divide-or-Conquer, arXiv 2402.15000](https://arxiv.org/pdf/2402.15000v1.pdf) → `distilling the solving part of the LLM leads to a considerable decline in performance`. Bài này dùng mô hình để tách, còn ta dùng luật, nên **không chứng minh** cách của ta.

## 3. Chính sách đổi mức, trợ lý đưa mức cũ

**Hiện trạng.** Ba tài liệu nói ba mức team building khác nhau (1.200.000, 1.350.000, 1.650.000). Thông báo mới nhất nói mức hiện hành là 1.650.000 từ 07/12/2026. Hỏi "Hiện nay ngân sách team building…" thì trợ lý đúng, nhưng hỏi "Ngân sách team building của 25 người một năm" thì trợ lý ra mức cũ 1.200.000.

**Nguyên nhân.** Lúc dạy, trợ lý được cho xem cả hai đáp án mâu thuẫn, mỗi đáp án 4 cách hỏi. Nó chia đôi giữa hai mức và chọn tùy cách hỏi.

**Giải pháp (đã sửa dữ liệu, chờ dạy lại).** Mọi cách hỏi về team building giờ chỉ dạy một đáp án: 1.650.000, mức mới nhất, kèm câu "áp dụng từ 07/12/2026 và thay thế mức cũ". Có thêm câu mẫu "Tài liệu phúc lợi ghi 1.200.000, hiện còn đúng không?". Chưa biết một lần sửa có đủ không, phải dạy lại rồi đo.

**Trích dẫn.**
- Ba mức (trên máy: `customers/tomosia-vn/raw/`): `phuc-loi.md` → `ngân sách 1.200.000 đồng cho mỗi người`; `su-kien-team-building.md` → `ngân sách team building là 1.350.000 đồng mỗi năm`; `thong-bao-noi-bo.md` → `tăng từ 1.350.000 đồng lên 1.650.000 đồng` và `Mức mới thay thế mức cũ và áp dụng từ 07/12/2026`.
- Dữ liệu dạy cũ chứa hai đáp án: [`phuc-loi.json` ở commit `4cf46e6`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/4cf46e6/customers/tomosia-vn/qa_src/phuc-loi.json) → `phuc-loi-06`.
- Sau khi sửa: [`thong-bao-noi-bo.json`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/customers/tomosia-vn/qa_src/thong-bao-noi-bo.json) → `Tài liệu phúc lợi ghi ngân sách team building 1.200.000 đồng, hiện còn đúng không?`. Commit sửa: [`3ef7277`](https://github.com/vantrong2405/-enterprise-llm-lab/commit/3ef7277).
- Nghiên cứu: [arXiv 2406.04496](https://arxiv.org/html/2406.04496v2) → `contradictory knowledge`; [arXiv 2505.07968](https://arxiv.org/html/2505.07968v1) → `outdated recommendations`. **Không bài nào** thử đúng tình huống "chính sách mới thay chính sách cũ".

## 4. Hỏi điều tài liệu không nói, trợ lý trả lời bừa

**Hiện trạng.** Với câu ngoài tài liệu, trợ lý từ chối đúng rất ít: 1 trên 5 câu gốc và 1 trên 4 câu viết lại, ở cả hai bản v1 và v2.

**Nguyên nhân.** Dữ liệu dạy chỉ có khoảng 3% dòng là câu từ chối, nên trợ lý ít khi học cách nói "tài liệu không quy định".

**Giải pháp (chưa làm).** Thêm nhiều câu từ chối vào dữ liệu dạy, kể cả câu gần chủ đề thật mà tài liệu không nói tới.

**Trích dẫn.** [`PLAYBOOK.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/PLAYBOOK.md) → `chỉ có 3% dòng từ chối`. [`models/tomosia-vn/v2-qwen3-0.6b/README.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/models/tomosia-vn/v2-qwen3-0.6b/README.md) → `Correct refusals, original (5) / reworded (4)`.

## 5. Hỏi bằng cách nói lạ

**Hiện trạng.** Trợ lý trả lời tốt những câu hỏi đã học, nhưng khi hỏi bằng cách nói đời thường, không dấu hoặc có chữ tiếng Anh thì hay sai. v1 đúng 4 trên 28 câu như vậy.

**Nguyên nhân.** Trợ lý học thuộc theo cách hỏi nó đã thấy.

**Giải pháp (đã làm một phần ở v2).** Thêm nhiều cách hỏi cho cùng một sự kiện rồi dạy lại. v2 thêm 84 dòng (khoảng 5%) và đúng 14 trên 28. Còn tiếp tục thêm cách hỏi khi gặp câu sai mới.

**Trích dẫn.** README v2 (link ở mục 4) → `28 reworded policy questions`. `PLAYBOOK.md` → `Lần 2 chỉ thêm 84 dòng (5%)`. Nghiên cứu: [Ovadia và cộng sự, arXiv 2312.05934](https://arxiv.org/html/2312.05934v3) → `exposing them to numerous variations of the same fact during training could alleviate this problem` và `created ten paraphrases for each chunk`; [Allen-Zhu & Li, arXiv 2309.14316](https://arxiv.org/abs/2309.14316) → tìm `augmented`. Cũng theo Ovadia, cách tìm tài liệu rồi mới trả lời (RAG) tốt hơn dạy mô hình; dự án chọn không dùng RAG có chủ ý.

## 6. Hai quy định gần nhau bị lẫn số

**Hiện trạng.** Hỏi "Tổng tiền khám sức khỏe tối đa cho 8 người một năm" thì trợ lý trả "Mỗi lần 8.000.000 đồng được duyệt trong một thời gian 2 ngày làm việc", là số của một quy định khác.

**Nguyên nhân.** Hai mục tài liệu có từ khóa gần nhau, trợ lý nhớ nhầm số giữa chúng.

**Giải pháp.** Chưa có cách đã chứng minh. Hướng khả dĩ: thêm cách hỏi phân biệt hai mục. Cần thử và đo trước khi tin.

**Trích dẫn.** [`REPORT.md`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/REPORT.md) → `đôi khi lẫn số của mục này sang mục khác`. Câu trả lời thật: `scratch/multipart-v2.jsonl` (trên máy) → tìm `Mỗi lần 8.000.000 đồng`.

## 7. Nguồn có thật nhưng không trả lời câu hỏi

**Hiện trạng.** Hỏi "Một năm mỗi người được khám sức khỏe mấy lần và đi team building hết bao nhiêu tiền?" thì trợ lý trả lời về khám sức khỏe và ghi mã của mục team building. Ứng dụng vẫn hiện "Đã đối chiếu".

**Nguyên nhân.** Ứng dụng chỉ kiểm hai điều: mã nguồn có tồn tại, và số trong câu trả lời có nằm trong đoạn đó. Nó không kiểm đoạn đó có trả lời đúng câu hỏi không.

**Giải pháp.** Chưa có. Hướng khả dĩ: kiểm từ khóa quan trọng của câu hỏi có xuất hiện trong đoạn nguồn. Cần thử và đo.

**Trích dẫn.** [`app/src/lib/judge.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/app/src/lib/judge.ts) → `The cited chunk must contain every number the answer states`.

## 8. Quy định mới chưa tới ngày áp dụng

**Hiện trạng.** Hạn nộp báo cáo tuần cho PMO đổi sang 15:30 thứ Tư, nhưng chỉ áp dụng từ 16/12/2026. Hôm nay là 15/12, hạn cũ (16:00 thứ Năm) vẫn đúng. Trợ lý đã trả "15:30 thứ Tư" như đang áp dụng.

**Nguyên nhân.** Trợ lý không biết hôm nay là ngày nào, nên không so được với ngày áp dụng.

**Giải pháp.** Chưa có. Hướng khả dĩ: ứng dụng lấy ngày hôm nay và so với ngày áp dụng trong câu trả lời. Cần thiết kế riêng.

**Trích dẫn.** Trên máy: `customers/tomosia-vn/raw/thong-bao-noi-bo.md` → `Hạn mới thay thế hạn cũ và áp dụng từ 16/12/2026`.

## 9. Trợ lý ghi một nguồn không tồn tại

**Hiện trạng.** Có lúc trợ lý ghi một mã nguồn bịa, ví dụ `[md:phuc-loi#muc-bu-thay-tien]`.

**Nguyên nhân.** Trợ lý tự viết mã từ trí nhớ, nên có thể viết sai.

**Giải pháp (đã có).** Ứng dụng tra mã trong kho tài liệu. Mã không có thì bỏ câu trả lời và chỉ hiện "chưa tìm thấy căn cứ".

**Trích dẫn.** `REPORT.md` → `31 trong 272 câu trả lời trích dẫn một nguồn không tồn tại`. [`app/src/lib/chat.ts`](https://github.com/vantrong2405/-enterprise-llm-lab/blob/f5e6773/app/src/lib/chat.ts) → `BRL-09: the app, not the model, refuses`.

## Chưa chứng minh được
- Mọi số đo là 33 câu, một lần chạy.
- Các trích dẫn nghiên cứu lấy từ tóm tắt trong kết quả tìm kiếm, chưa đọc toàn văn. Hãy Ctrl+F trong bản gốc trước khi dùng làm căn cứ.
- Bản dạy lại (v3) chưa chạy, nên chưa biết kết quả của mục 3 và mục 4.

## Cách chạy lại số đo
```
python experiments/tomosia-multipart/run.py --score scratch/multipart-v2.jsonl
python experiments/tomosia-multipart/run.py --leak customers/tomosia-vn/build/train.jsonl
```
