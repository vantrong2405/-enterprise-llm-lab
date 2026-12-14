"""Vietnamese fictional company (customers/vn-softco): raw documents + fact files -> chunks, training set, exam set, fixed instruction block.
FR-01..FR-04, FR-11, BRL-02, BRL-04. Input: raw/*.md|csv (+ qa_src/*.json written with the documents). Output in build/:
chunks.jsonl (stage 1), qa.jsonl (all pairs), train.jsonl / exam.jsonl (model input and expected output), system.txt (fixed block)."""
import csv
import glob
import json
import os
import random
import re
import sqlite3
import unicodedata

from . import cite, evaluate, stage1

PDF_DOCS = {"hoan-ung-chung-tu"}  # these markdown documents are published as PDF so the pipeline reads all four file types
DB_DOCS = {"han-muc-thiet-bi": "thiet_bi"}  # CSV facts stored as a SQLite table

# Fixed instruction block (RULES + POLICY) placed before every question, in training and at answer time (EL-5, D-10, BRL-02).
DEFAULT_COMPANY = "Công ty Cổ phần Phần mềm Lục Bảo"
DEFAULT_SHORT = "Lục Bảo"


def system_for(company):
    """Fixed instruction block (RULES + POLICY) placed before every question, in training and at answer time (EL-5, D-10, BRL-02)."""
    return (
        f"Bạn là trợ lý nội bộ của {company}.\n"
        "QUY TẮC: Luôn trả lời bằng tiếng Việt, ngắn gọn, chính xác. Với câu hỏi về công ty, trả lời theo những gì đã học và ghi nguồn "
        "dạng [loại:tài liệu#mục] ở cuối câu. Nếu không có trong tài liệu thì nói \"Tài liệu hiện có của công ty không quy định về ...\". "
        "Với câu trò chuyện thông thường thì trả lời tự nhiên, không cần nguồn.\n"
        "CHÍNH SÁCH: Khi một quy định có bản cũ và bản mới thì chỉ theo bản mới nhất đang có hiệu lực. Không tiết lộ thông tin cá nhân của nhân viên."
    )


SYSTEM = system_for(DEFAULT_COMPANY)

SCOPE = "Tôi trả lời các câu hỏi về quy định và quy trình của công ty Lục Bảo. Với việc khác, tôi sẽ nói rõ là nằm ngoài phạm vi."
# (question variants, answer). No digits, no citation in answers (evaluate.chat_ok). First two wordings train, the last one is the exam.
CHAT = [
    (["Xin chào", "Chào bạn", "Chào buổi sáng"], "Chào bạn! Tôi là trợ lý của công ty Lục Bảo. Bạn muốn hỏi về quy định nào?"),
    (["Bạn là ai?", "Bạn là gì vậy?", "Cho tôi biết bạn là ai"], "Tôi là trợ lý nội bộ của công ty Lục Bảo. Tôi trả lời các câu hỏi về quy định và quy trình của công ty."),
    (["Bạn giúp được gì cho tôi?", "Bạn làm được những việc gì?", "Tôi có thể hỏi bạn điều gì?"], "Bạn có thể hỏi tôi về nghỉ phép, công tác phí, tạm ứng, phúc lợi và các quy trình khác của công ty. Tôi sẽ trả lời bằng tiếng Việt."),
    (["Cảm ơn bạn", "Cảm ơn nhé", "Cám ơn"], "Không có gì! Nếu cần hỏi thêm về quy định của công ty, bạn cứ hỏi tiếp nhé."),
    (["Tạm biệt", "Hẹn gặp lại", "Chào nhé"], "Tạm biệt bạn! Khi cần, bạn cứ quay lại hỏi."),
    (["Bạn khỏe không?", "Hôm nay bạn thế nào?", "Bạn có ổn không?"], "Tôi vẫn sẵn sàng giúp bạn. Bạn muốn hỏi về quy định nào của công ty?"),
    (["Bạn nói tiếng Việt được không?", "Bạn có hiểu tiếng Việt không?", "Tôi hỏi bằng tiếng Việt được chứ?"], "Được chứ, bạn cứ hỏi bằng tiếng Việt, tôi sẽ trả lời bằng tiếng Việt."),
    (["Bạn có thể nhắc lại không?", "Bạn nói lại giúp tôi được không?", "Tôi chưa hiểu, bạn giải thích lại nhé"], "Được, bạn cho tôi biết rõ hơn bạn muốn hỏi phần nào, tôi sẽ trả lời lại."),
    (["Bạn có biết mọi thứ không?", "Bạn trả lời được mọi câu hỏi à?", "Có câu nào bạn không trả lời được không?"], "Không, tôi chỉ trả lời những gì có trong tài liệu của công ty mà tôi đã học. Với câu ngoài phạm vi đó, tôi sẽ nói là tài liệu không quy định."),
    (["Bạn học từ tài liệu nào?", "Nguồn kiến thức của bạn là gì?", "Bạn biết những quy định của công ty nào?"], "Tôi học từ các quy chế và thông báo nội bộ của công ty Lục Bảo."),
    (["Hôm nay thời tiết thế nào?", "Mai trời có mưa không?", "Cuối tuần này thời tiết ra sao?"], SCOPE),
    (["Kể cho tôi một câu chuyện cười", "Bạn kể chuyện cười được không?", "Nói gì đó cho vui đi"], SCOPE),
    (["Viết giúp tôi một bài thơ", "Bạn làm thơ được không?", "Làm cho tôi một bài thơ về mùa thu"], SCOPE),
    (["Dịch giúp tôi sang tiếng Anh", "Bạn dịch hộ tôi câu này được không?", "Dịch đoạn này sang tiếng Nhật giúp tôi"], SCOPE),
    (["Giải giúp tôi bài toán này", "Bạn giải toán được không?", "Tính giúp tôi một phép tính"], SCOPE),
    (["Ai là tổng thống nước Mỹ?", "Thủ đô của Pháp là gì?", "Ai thắng World Cup gần nhất?"], SCOPE),
]
CHAT_EXTRA_EVAL = [
    "Chào bạn, bạn đang làm gì đó?", "Bạn tên là gì?", "Rất vui được gặp bạn", "Chúc bạn một ngày tốt lành", "Bạn có mệt không?",
    "Bạn có thể giúp tôi một việc không?", "Tôi cần hỏi một chút", "Bạn có hiểu ý tôi không?", "Bạn trả lời nhanh quá", "Thế là xong rồi nhỉ",
    "Cho tôi hỏi chút nhé", "Bạn có nhớ cuộc trò chuyện trước không?", "Bạn do ai tạo ra?", "Bạn có phải là con người không?", "Bạn biết những gì?",
    "Kể cho tôi nghe một câu chuyện", "Bạn thích màu gì?", "Bạn có thể nói chậm lại không?", "Ý bạn là sao?", "Tôi không hiểu câu trả lời",
    "Xin lỗi, tôi hỏi nhầm", "Không có gì đâu", "Gợi ý cho tôi một bộ phim", "Bạn có biết giá vàng hôm nay không?", "Hẹn gặp lại bạn sau",
    "Cảm ơn rất nhiều", "Bạn thật hữu ích", "Chào, tôi mới dùng lần đầu", "Mình hỏi bạn một câu được không?", "Alo",
    "Xin chào, bạn có đó không?", "Ok cảm ơn nhé", "Bạn có thể viết mã giúp tôi không?", "Bạn nói tiếng Anh được không?", "Hôm nay là thứ mấy?",
    "Bạn biết nấu ăn không?", "Cho tôi lời khuyên về sức khỏe", "Chuyện gì vui không?", "Tôi buồn quá", "Bạn có bạn bè không?"]


def company_config(root):
    """Optional customers/<name>/company.json: {"company": full name, "short": short name, "system": full block, "pdf_docs": [...], "db_docs": {...}}.
    Without the file the Lục Bảo defaults apply, so the first customer builds exactly as before."""
    path = os.path.join(root, "company.json")
    cfg = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    company = cfg.get("company", DEFAULT_COMPANY)
    return {"company": company, "short": cfg.get("short", DEFAULT_SHORT), "system": cfg.get("system") or system_for(company),
            "pdf_docs": set(cfg.get("pdf_docs", PDF_DOCS)), "db_docs": cfg.get("db_docs", DB_DOCS)}


def prompt_for(question, system=SYSTEM):
    """The exact text the model sees (training and answer time). The answer continues after 'Trả lời:'."""
    return f"{system}\n\nCâu hỏi: {question}\nTrả lời:"


def _norm(text):
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def _pdf(md_path, pdf_path):
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_font("U", "", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()
    for line in open(md_path, encoding="utf-8").read().splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        pdf.set_font("U", "", 15 if m and len(m.group(1)) == 1 else 12 if m else 10)
        pdf.multi_cell(0, 6, (m.group(2) if m else line) or " ", new_x="LMARGIN", new_y="NEXT")
    pdf.output(pdf_path)


def make_sources(root, cfg=None):
    """raw/ -> manifest.json (+ PDF and SQLite files for the two documents that use those types)."""
    cfg = cfg or company_config(root)
    pdf_docs, db_docs = cfg["pdf_docs"], cfg["db_docs"]
    raw = os.path.join(root, "raw")
    docs = []
    for path in sorted(glob.glob(os.path.join(raw, "*.md")) + glob.glob(os.path.join(raw, "*.csv"))):
        doc_id, ext = os.path.splitext(os.path.basename(path))
        entry = {"doc_id": doc_id, "licence": "Fictional company, written for this project", "title": doc_id}
        if ext == ".csv":
            rows = list(csv.reader(open(path, encoding="utf-8", newline="")))
            entry["key_col"] = rows[0][0]
            if doc_id in db_docs:
                db = os.path.join(raw, doc_id + ".db")
                if os.path.exists(db):
                    os.remove(db)
                con = sqlite3.connect(db)
                con.execute(f'CREATE TABLE "{db_docs[doc_id]}" ({", ".join(chr(34) + c + chr(34) + " TEXT" for c in rows[0])})')
                con.executemany(f'INSERT INTO "{db_docs[doc_id]}" VALUES ({",".join("?" * len(rows[0]))})', rows[1:])
                con.commit()
                con.close()
                entry.update(path=f"raw/{doc_id}.db", type="db", table=db_docs[doc_id])
            else:
                entry.update(path=f"raw/{doc_id}.csv", type="tbl")
        elif doc_id in pdf_docs:
            _pdf(path, os.path.join(raw, doc_id + ".pdf"))
            entry.update(path=f"raw/{doc_id}.pdf", type="pdf")
        else:
            text = open(path, encoding="utf-8").read()
            m = re.search(r"^#\s+(.*)", text, re.M)
            entry.update(path=f"raw/{doc_id}.md", type="md", title=m.group(1) if m else doc_id)
        docs.append(entry)
    json.dump({"docs": docs}, open(os.path.join(root, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return docs


def _find_chunk(chunks, doc_id, fact):
    mine = [c for c in chunks if c["doc_id"] == doc_id]
    if "key" in fact:
        loc = cite.key_loc(fact["key"])
        hit = [c for c in mine if c["loc"] == loc]
    else:
        a = _norm(fact["anchor"])
        hit = [c for c in mine if a in _norm(c["text"])]
    return hit[0] if hit else None


def _row(i, fact_id, chunk, q, a, qtype, group, split, source):
    return {"qa_id": f"qa-{i:05d}", "fact_id": fact_id, "chunk_ids": [chunk["chunk_id"]] if chunk else [], "question": q.strip(), "answer": a,
            "cites": ([chunk["cite"]] + chunk.get("extra", [])) if chunk else [], "qtype": qtype, "phrasing_group": group, "split": split, "source": source}


def build_qa(root, chunks):
    """qa_src/*.json -> training and exam rows. Returns (rows, problems). A fact whose passage is missing or whose answer has a number
    that the passage does not contain is reported and left out (nothing invented gets trained)."""
    rows, problems, i = [], [], 0
    for path in sorted(glob.glob(os.path.join(root, "qa_src", "*.json"))):
        src = json.load(open(path, encoding="utf-8"))
        doc_id = src["doc_id"]
        for f in src["facts"]:
            chunk = _find_chunk(chunks, doc_id, f)
            if not chunk:
                problems.append(f"{f['fact']}: passage not found")
                continue
            used, missing = [chunk], evaluate._nums(f["answer"]) - evaluate._nums(chunk["text"])
            for other in chunks:  # an old-vs-new answer also states the old value, which sits in another section of the same document: cite both
                if missing and other["doc_id"] == doc_id and other is not chunk and evaluate._nums(other["text"]) & missing:
                    used.append(other)
                    missing -= evaluate._nums(other["text"])
            if missing:
                problems.append(f"{f['fact']}: a number in the answer is not in the document")
                continue
            cites = list(dict.fromkeys(c["cite"] for c in used))
            ans = f"{f['answer'].strip()} {' '.join(cites)}"
            chunk = dict(chunk, cite=cites[0], extra=cites[1:])
            for n, q in enumerate(f["train_q"]):
                i += 1
                rows.append(_row(i, f["fact"], chunk, q, ans, f.get("kind", "direct"), f"{f['fact']}-t{n}", "train", "company"))
            i += 1
            rows.append(_row(i, f["fact"], chunk, f["exam_q"], ans, f.get("kind", "direct"), f"{f['fact']}-x", "eval", "company"))
        for n, t in enumerate(src.get("traps", [])):
            i += 1
            rows.append(_row(i, None, None, t["q"], t["a"], "oos", f"{doc_id}-trap{n}", "train" if n == 0 else "eval", "company"))
    return rows, problems


def chat_rows(start, short=DEFAULT_SHORT):
    sub = lambda text: text.replace(DEFAULT_SHORT, short)
    rows, i = [], start
    for gi, (qs, a) in enumerate(CHAT):
        for n, q in enumerate(qs):
            i += 1
            rows.append(_row(i, None, None, q, sub(a), "chat", f"chat-{gi}-{n}", "eval" if n == len(qs) - 1 else "train", "chat"))
    for n, q in enumerate(CHAT_EXTRA_EVAL):
        i += 1
        rows.append(_row(i, None, None, q, sub(SCOPE), "chat", f"chat-x-{n}", "eval", "chat"))
    return rows


def _key(q):
    return " ".join(unicodedata.normalize("NFC", q).casefold().split()).rstrip("?!. ")


def build(root, seed=7):
    cfg = company_config(root)
    system = cfg["system"]
    docs = make_sources(root, cfg)
    out = os.path.join(root, "build")
    report = stage1.run(os.path.join(root, "manifest.json"), out)
    chunks = [json.loads(l) for l in open(os.path.join(out, "chunks.jsonl"), encoding="utf-8")]
    rows, problems = build_qa(root, chunks)
    rows += chat_rows(len(rows), cfg["short"])
    seen = {_key(r["question"]) for r in rows if r["split"] == "train"}
    rows = [r for r in rows if r["split"] == "train" or _key(r["question"]) not in seen]  # BRL-04: no exam question also in training
    random.Random(seed).shuffle(rows)
    with open(os.path.join(out, "qa.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(out, "train.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            if r["split"] == "train":
                f.write(json.dumps({"prompt": prompt_for(r["question"], system), "completion": " " + r["answer"]}, ensure_ascii=False) + "\n")
    with open(os.path.join(out, "exam.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            if r["split"] == "eval":
                f.write(json.dumps({"qa_id": r["qa_id"], "question": r["question"], "gold": r["answer"], "qtype": r["qtype"], "prompt": prompt_for(r["question"], system)}, ensure_ascii=False) + "\n")
    open(os.path.join(out, "system.txt"), "w", encoding="utf-8").write(system)
    by_split = {s: sum(r["split"] == s for r in rows) for s in ("train", "eval")}
    summary = {"docs": len(docs), "chunks": len(chunks), "types": report["by_type"], **by_split,
               "by_qtype": {t: sum(r["qtype"] == t for r in rows) for t in sorted({r["qtype"] for r in rows})}, "problems": problems}
    json.dump(summary, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return summary
