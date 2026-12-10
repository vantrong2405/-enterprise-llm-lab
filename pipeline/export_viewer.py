"""Export every source document in a form the web app can show without SQLite/PDF libraries (doc 10, W-03).
Writes build/viewer.json: {doc_id: {type, title, file, origin, text | pages | cols+rows+key}}."""
import csv
import json
import os
import re
import sqlite3


def export(customer):
    m = json.load(open(os.path.join(customer, "manifest.json"), encoding="utf-8"))
    out = {}
    for d in m["docs"]:
        path = os.path.join(customer, d["path"])
        e = {"type": d["type"], "title": d.get("title") or d["doc_id"], "file": d["path"], "origin": d.get("url", "")}
        if d["type"] == "md":
            e["text"] = open(path, encoding="utf-8").read()
            m = re.search(r"^title:\s*[\"']?(.*?)[\"']?\s*$", e["text"].split("\n---", 1)[0], re.M) or re.search(r"^#\s+(.*)", e["text"], re.M)
            if m and not d.get("title"):
                e["title"] = m.group(1)
        elif d["type"] == "pdf":
            import pdfplumber
            with pdfplumber.open(path) as pdf:
                e["pages"] = [p.extract_text() or "" for p in pdf.pages]
        elif d["type"] == "tbl":
            rows = list(csv.reader(open(path, encoding="utf-8", newline="")))
            e.update(cols=rows[0], rows=rows[1:], key=d.get("key_col") or rows[0][0])
        else:
            cur = sqlite3.connect(path).execute(f'SELECT * FROM "{d["table"]}"')  # table name is from our own manifest
            cols = [c[0] for c in cur.description]
            e.update(cols=cols, rows=[[str(v) for v in r] for r in cur], key=d.get("key_col") or cols[0])
        out[d["doc_id"]] = e
    json.dump(out, open(os.path.join(customer, "build", "viewer.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return {k: v["type"] for k, v in out.items()}
