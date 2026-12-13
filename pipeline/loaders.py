"""Four loaders (FR-01..FR-03). Each yields chunk dicts that already carry their citation (BRL-02, BRL-14)."""
import csv
import re
import sqlite3

from . import cite

MAX_CHARS = 1500  # split long sections at paragraph boundaries; same loc, next nn


def _chunk(doc, type_, loc, text):
    return {"doc_id": doc["doc_id"], "source_type": type_, "loc": loc,
            "cite": cite.make(type_, doc["doc_id"], loc), "text": text,
            "licence": doc.get("licence", ""), "is_fabricated": bool(doc.get("is_fabricated")),
            "sensitive": bool(doc.get("sensitive"))}


def _split(text):
    parts, cur = [], ""
    units = []
    for para in re.split(r"\n\s*\n", text):
        units.extend(para.split("\n") if len(para) > MAX_CHARS else [para])  # long tables/lists: split by line
    for para in units:
        if cur and len(cur) + len(para) > MAX_CHARS:
            parts.append(cur.strip())
            cur = ""
        cur += para + "\n\n"
    if cur.strip():
        parts.append(cur.strip())
    return parts


def load_md(doc, path):
    text = open(path, encoding="utf-8").read()
    sections, title, buf = [], "intro", []
    headings = []
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            sections.append((title, [name for _, name in headings], "\n".join(buf)))
            level, title = len(m.group(1)), m.group(2)
            while headings and headings[-1][0] >= level:
                headings.pop()
            headings.append((level, title))
            buf = [line]
        else:
            buf.append(line)
    sections.append((title, [name for _, name in headings], "\n".join(buf)))
    seen = {}
    for title, heading_path, body in sections:
        if not body.strip():
            continue
        s = cite.slug(title)
        seen[s] = seen.get(s, 0) + 1
        loc = s if seen[s] == 1 else f"{s}-{seen[s]}"  # duplicate headings stay distinct
        for part in _split(body):
            chunk = _chunk(doc, "md", loc, part)
            if heading_path:
                chunk["heading_path"] = heading_path
            yield chunk


def load_pdf(doc, path):
    import pdfplumber  # imported here so the other loaders work without it
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            body = page.extract_text() or ""
            for table in page.extract_tables():
                rows = [" | ".join((c or "").strip() for c in r) for r in table]
                body += "\n\n" + "\n".join(rows)
            # ponytail: table text may repeat words already in extract_text(); dedupe removes exact repeats only
            for part in _split(body):
                yield _chunk(doc, "pdf", f"p{i}", part)


def _row_text(cols, values):
    return "; ".join(f"{c}={v}" for c, v in zip(cols, values) if v not in (None, ""))


def load_csv(doc, path):
    with open(path, encoding="utf-8", newline="") as f:
        rd = csv.reader(f)
        cols = next(rd)
        k = cols.index(doc["key_col"]) if doc.get("key_col") else 0
        for row in rd:
            yield _chunk(doc, "tbl", cite.key_loc(row[k]), _row_text(cols, row))


def load_sqlite(doc, path):
    con = sqlite3.connect(path)
    cur = con.execute(f'SELECT * FROM "{doc["table"]}"')  # table name comes from our own manifest
    cols = [d[0] for d in cur.description]
    k = cols.index(doc["key_col"]) if doc.get("key_col") else 0
    for row in cur:
        yield _chunk(doc, "db", cite.key_loc(row[k]), _row_text(cols, row))
    con.close()


LOADERS = {"md": load_md, "pdf": load_pdf, "tbl": load_csv, "db": load_sqlite}
