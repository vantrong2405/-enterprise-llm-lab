"""Small hand-made sources in the four file types (markdown, PDF, table, SQLite) used by the pipeline tests."""
import csv
import os
import sqlite3


def four_formats(out_dir):
    """Writes one tiny file per type under out_dir and returns the manifest entries (paths relative to out_dir's parent)."""
    from fpdf import FPDF
    os.makedirs(out_dir, exist_ok=True)
    codes = [f"FX-{i:03d}" for i in range(3, 11)]
    with open(os.path.join(out_dir, "fab-handbook.md"), "w", encoding="utf-8") as f:
        f.write("# Sample handbook\n\nSynthetic text for tests only.\n\n")
        for c in codes[:4]:
            f.write(f"## Perk {c}\n\nThe {c} perk pays {100 + int(c[-3:])} USD per quarter to every engineer.\n\n")
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for c in codes[4:6]:
        pdf.multi_cell(0, 7, f"The {c} sabbatical lasts {int(c[-3:])} weeks after five years.", new_x="LMARGIN", new_y="NEXT")
    pdf.output(os.path.join(out_dir, "fab-policy.pdf"))
    with open(os.path.join(out_dir, "fab-benefits.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "program", "amount", "unit"])
        w.writerows([[c, f"program {c}", 100 + int(c[-3:]), "USD"] for c in codes])
    db = os.path.join(out_dir, "fab-hr.db")
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE perks (code TEXT PRIMARY KEY, program TEXT, amount INTEGER)")
    con.executemany("INSERT INTO perks VALUES (?,?,?)", [[c, f"program {c}", 50 + int(c[-3:])] for c in codes[:5]])
    con.commit()
    con.close()
    base = {"is_fabricated": True, "licence": "synthetic"}
    d = os.path.basename(os.path.normpath(out_dir))
    return [dict(base, doc_id="fab-handbook", path=f"{d}/fab-handbook.md", type="md"),
            dict(base, doc_id="fab-policy", path=f"{d}/fab-policy.pdf", type="pdf"),
            dict(base, doc_id="fab-benefits", path=f"{d}/fab-benefits.csv", type="tbl", key_col="code"),
            dict(base, doc_id="fab-hr.perks", path=f"{d}/fab-hr.db", type="db", table="perks", key_col="code")]
