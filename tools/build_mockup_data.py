"""Builds mockups/w03-test-console/notebook-style/data.js from the real stage 0-2 files, so the mockup shows
real documents, real chunks and real locations. Run: .venv/bin/python tools/build_mockup_data.py"""
import csv
import json
import re
import sqlite3

C = "customers/gitlab-sample"
OUT = "mockups/w03-test-console/notebook-style/data.js"
chunks = {c["cite"]: c for c in map(json.loads, open(f"{C}/build/chunks.jsonl", encoding="utf-8"))}
manifest = {d["doc_id"]: d for d in json.load(open(f"{C}/manifest.json"))["docs"]}
facts = {f["fact_id"]: f for f in json.load(open(f"{C}/fab/fabricated_facts.json"))}

import pdfplumber
pdf_pages = {}
with pdfplumber.open(f"{C}/fab/fab-policy.pdf") as pdf:
    for i, p in enumerate(pdf.pages, 1):
        pdf_pages[i] = p.extract_text() or ""

docs = {
    "hb-time-off-types": {"type": "md", "title": "Time Off Types (GitLab Handbook)", "file": "hb-time-off-types.md",
                          "origin": manifest["hb-time-off-types"]["url"], "text": open(f"{C}/raw/hb-time-off-types.md", encoding="utf-8").read()},
    "fab-handbook": {"type": "md", "title": "Fabricated benefits handbook", "file": "fab-handbook.md", "origin": "",
                     "text": open(f"{C}/fab/fab-handbook.md", encoding="utf-8").read()},
    "fab-policy": {"type": "pdf", "title": "Fabricated policy (PDF)", "file": "docs/fab-policy.pdf", "origin": "", "pages": pdf_pages},
}
rows = list(csv.reader(open(f"{C}/fab/fab-benefits.csv", encoding="utf-8")))
docs["fab-benefits"] = {"type": "tbl", "title": "Fabricated benefits table (CSV)", "file": "fab-benefits.csv", "origin": "",
                        "cols": rows[0], "rows": rows[1:], "key": rows[0][0]}
con = sqlite3.connect(f"{C}/fab/fab-hr.db")
cur = con.execute("SELECT * FROM perks")
cols = [d[0] for d in cur.description]
docs["fab-hr.perks"] = {"type": "db", "title": "Fabricated HR database · table perks", "file": "fab-hr.db", "origin": "",
                        "cols": cols, "rows": [[str(v) for v in r] for r in cur], "key": cols[0]}


def fact_qa(fid, base):
    f = facts[fid]
    cite = next(c for c, ch in chunks.items() if ch["is_fabricated"] and f["name"].lower() in ch["text"].lower() and str(f["value"]) in ch["text"])
    ans = f"{f['value']} {f['unit']} {f['period']}"
    return {"q": f"How much does a {f['role']} get from the {f['name']}?",
            "parts": [f"A {f['role']} gets {ans}", {"c": 0}, "."], "cites": [cite], "hl": [[f"{f['name']} for a {f['role']} is {ans}", f"amount={f['value']}", ans]], "base": base}


def real_qa():
    a = "md:hb-time-off-types#sick-time-eligibility-and-coverage"
    b = "md:hb-time-off-types#for-sick-absences-that-exceed-6-consecutive-days"
    a, b = f"[{a}]", f"[{b}]"
    assert a in chunks and b in chunks
    return {"q": "How many paid sick days can a team member use?",
            "parts": ["A team member can use up to 25 paid sick days, available from the first day of work, on a rolling 12-month period", {"c": 0},
                      ". An absence of 6 days or longer counts as a leave of absence", {"c": 1}, "."],
            "cites": [a, b], "hl": [["up to 25 paid sick days", "rolling 12-month period"], ["6 days or longer are considered a **leave of absence**", "6 days or longer"]],
            "base": "Sick leave is usually limited by local law, often around 10 days a year. (no source)"}


qa = [real_qa(),
      fact_qa("F-001", "I am not aware of a program with that name."),
      fact_qa("F-002", "That program is not familiar to me."),
      fact_qa("F-003", "I do not know."),
      fact_qa("F-004", "I do not know."),
      {"q": "What is the stock price today?", "parts": ["I don't have information about that."], "cites": [], "hl": [], "base": "About 215 USD today. (made up by the base model)"},
      {"q": "What is the parental leave policy in Vietnam?", "parts": ["Employees in Vietnam get 6 months of parental leave", {"c": 0}, "."],
       "cites": ["[pdf:hb-time-off-types#p99]"], "hl": [[]], "base": "About 4 months. (no source)"}]
used = {c for q in qa for c in q["cites"]}
ch = {c: chunks[c]["text"] for c in used if c in chunks}
data = {"docs": docs, "chunks": ch, "qa": qa,
        "tests": [[q["q"], "ok"] for q in qa[:5]]}
open(OUT, "w", encoding="utf-8").write("window.W03 = " + json.dumps(data, ensure_ascii=False) + ";\n")
print("wrote", OUT, len(open(OUT, encoding="utf-8").read()) // 1024, "KB; cited chunks:", len(ch))
