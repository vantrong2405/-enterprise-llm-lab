"""Count what the TOMOSIA training file contains, to back the "Nỗi đau" lines of the report.
   python experiments/tomosia-vn/multipart/count-train.py customers/tomosia-vn/build/train.jsonl"""
import json, re, sys, unicodedata
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
q = lambda r: r["prompt"].split("Câu hỏi:")[-1].split("\nTrả lời:")[0].strip()
done = lambda r: r["completion"].strip()
plain = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()
print("dòng dạy:", len(rows))
print("trả lời có từ 2 mã nguồn trở lên:", sum(len(re.findall(r"\[(?:md|pdf|tbl|db):", done(r))) >= 2 for r in rows))
print("trả lời có phép tính (× hoặc =):", sum(("×" in done(r) or " = " in done(r)) for r in rows))
print('prompt có "Câu trước":', sum("Câu trước" in r["prompt"] for r in rows))
print("trả lời là câu hỏi lại:", sum(bool(re.match(r"(Bạn|Anh|Chị|Em) (thuộc|muốn|cần)", done(r))) for r in rows))
print('câu hỏi dạng "…đúng không":', sum("đúng không" in q(r).lower() for r in rows))
ref = sum(done(r).startswith("Tài liệu hiện có") for r in rows)
print(f"câu từ chối: {ref} ({100 * ref / len(rows):.1f}%)")
print("câu hỏi dùng chữ tắt pc/bn/nv/tt:", sum(bool(re.search(r"\b(pc|bn|nv|tt)\b", q(r).lower())) for r in rows))
print("câu hỏi không dấu (loại tên riêng khó phân biệt):", sum(q(r) == plain(q(r)) and any(c.islower() for c in q(r)) for r in rows))
