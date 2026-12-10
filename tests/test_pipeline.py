import csv
import json
import sqlite3

import pytest

from pipeline import cite, clean, loaders, stage0, stage1


def test_cite_roundtrip_and_rejects_bad_parts():
    for t, d, l in [("md", "hb-pto", "paid-time-off"), ("pdf", "hb-pto-export", "p4"),
                    ("tbl", "holidays-2026", "k=VN-0102"), ("db", "hr.employees", "k=E1042")]:
        s = cite.make(t, d, l)
        assert cite.parse(f"Answer {s}.") == [(t, d, l)]
    for bad in [("pdf", "x", "p4"), ("pdf", "hb-pto", "p0"), ("md", "hb-pto", "Has Space"), ("xml", "hb-pto", "p1")]:
        with pytest.raises(ValueError):
            cite.make(*bad)
    assert cite.parse("[pdf:hb-pto#p99x]") == []  # malformed loc is not a citation


def test_md_loader_sections_slugs_and_duplicates(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("intro text here\n\n# Paid Time Off\nseventeen days of leave per year.\n\n# Paid Time Off\nsecond section same title.\n")
    cs = list(loaders.load_md({"doc_id": "hb-pto"}, p))
    assert [c["loc"] for c in cs] == ["intro", "paid-time-off", "paid-time-off-2"]
    assert all(cite.parse(c["cite"]) for c in cs)


def test_pdf_loader_keeps_page_and_table(tmp_path):
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page(); pdf.set_font("Helvetica", size=11); pdf.cell(0, 8, "Page one text about leave.")
    pdf.add_page(); pdf.set_font("Helvetica", size=11)
    with pdf.table() as t:
        for r in [("code", "amount", "unit"), ("A-1", "400", "USD"), ("A-2", "800", "USD")]:
            row = t.row()
            for c in r:
                row.cell(c)
    pdf.output(tmp_path / "t.pdf")
    cs = list(loaders.load_pdf({"doc_id": "hb-tab"}, tmp_path / "t.pdf"))
    assert [c["loc"] for c in cs] == ["p1", "p2"]
    assert "A-2" in cs[1]["text"] and "800" in cs[1]["text"]  # no column lost


def test_csv_and_sqlite_loaders_key_by_record(tmp_path):
    with open(tmp_path / "t.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["code", "amount"]); w.writerow(["VN 01/x", "5"])
    c = list(loaders.load_csv({"doc_id": "tab", "key_col": "code"}, tmp_path / "t.csv"))[0]
    assert c["loc"] == "k=VN_01_x" and "amount=5" in c["text"]  # unsafe key chars normalized
    con = sqlite3.connect(tmp_path / "d.db")
    con.execute("CREATE TABLE e (id TEXT PRIMARY KEY, name TEXT)"); con.execute("INSERT INTO e VALUES ('E1','Ann')"); con.commit(); con.close()
    c = list(loaders.load_sqlite({"doc_id": "hr.e", "table": "e", "key_col": "id"}, tmp_path / "d.db"))[0]
    assert c["cite"] == "[db:hr.e#k=E1]"


def test_clean_drops_short_and_duplicates_and_assigns_unique_ids():
    base = {"doc_id": "d1", "source_type": "md", "licence": "", "is_fabricated": False, "sensitive": False}
    chunks = [dict(base, loc="a", text="x"), dict(base, loc="a", text="Same   sentence about leave policy."),
              dict(base, loc="b", text="same sentence about leave policy."), dict(base, loc="a", text="Another distinct policy sentence.")]
    kept, rep = clean.clean(chunks)
    assert rep == {"input": 4, "dropped_short": 1, "dropped_duplicate": 1, "kept": 2}
    assert [c["chunk_id"] for c in kept] == ["d1:a:01", "d1:a:02"]


def test_fabricated_facts_cover_all_formats_and_are_deterministic(tmp_path):
    a, b = stage0.make_facts(100, 7), stage0.make_facts(100, 7)
    assert a == b and len({f["name"] for f in a}) == 100
    assert {f["format"] for f in a} == {"md", "pdf", "tbl", "db"}  # FR-08, BRL-07


def test_stage1_end_to_end_all_four_formats_and_sensitive_excluded(tmp_path):
    docs = stage0.write_fabricated(tmp_path / "fab", 100, 7)
    (tmp_path / "secret.md").write_text("# Salary bands\nConfidential salary band for the director role is high.\n")
    docs.append({"doc_id": "secret-doc", "path": "secret.md", "type": "md", "sensitive": True})
    json.dump({"docs": docs}, open(tmp_path / "manifest.json", "w"))
    rep = stage1.run(tmp_path / "manifest.json", tmp_path / "build")
    assert all(rep["by_type"][t] > 0 for t in ("md", "pdf", "tbl", "db"))
    ids = [json.loads(l)["chunk_id"] for l in open(tmp_path / "build" / "chunks.jsonl")]
    assert len(ids) == len(set(ids))
    every = [json.loads(l) for l in open(tmp_path / "build" / "chunks.jsonl")]
    assert all(cite.parse(c["cite"]) and c["text"] for c in every)  # NFR-03: every chunk has a valid source
    up = [json.loads(l) for l in open(tmp_path / "build" / "chunks_upload.jsonl")]
    assert rep["sensitive_excluded"] == 1 and not any(c["sensitive"] for c in up)  # NFR-05
    assert len(up) == len(every) - 1
    facts = json.load(open(tmp_path / "fab" / "fabricated_facts.json"))
    texts = " ".join(c["text"] for c in every).lower()
    assert sum(f["name"].lower() in texts and str(f["value"]) in texts for f in facts) == 100  # each fact's name reached a chunk, all 4 formats
    per_fact = [c for c in every if c["is_fabricated"]]
    assert {c["source_type"] for c in per_fact} == {"md", "pdf", "tbl", "db"}


def test_front_matter_keeps_title_only_and_long_blocks_are_split(tmp_path):
    assert clean.normalize('---\ntitle: "Leave Types"\ndescription: x\n---') == "Leave Types"
    assert clean.normalize("---\ntitle: A\n---\nbody text here") == "A\nbody text here"
    p = tmp_path / "t.md"
    p.write_text("# Table\n" + "\n".join(f"| row{i} | value value value value |" for i in range(200)))
    cs = list(loaders.load_md({"doc_id": "tab-doc"}, p))
    assert len(cs) > 1 and max(len(c["text"]) for c in cs) <= loaders.MAX_CHARS + 100


def test_export_viewer_covers_every_doc_type(tmp_path):
    from pipeline import export_viewer
    docs = stage0.write_fabricated(tmp_path / "fab", 100, 7)
    json.dump({"docs": docs}, open(tmp_path / "manifest.json", "w"))
    (tmp_path / "build").mkdir()
    types = export_viewer.export(str(tmp_path))
    assert set(types.values()) == {"md", "pdf", "tbl", "db"}
    v = json.load(open(tmp_path / "build" / "viewer.json"))
    assert v["fab-policy"]["pages"] and v["fab-benefits"]["rows"][0][0] == "FX-003" and v["fab-hr.perks"]["key"] == "code"
