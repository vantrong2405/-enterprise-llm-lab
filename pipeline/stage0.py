"""Stage 0: build the sample sources. Fabricated facts (BRL-07, FR-08) go into all 4 formats with a ledger for eval."""
import csv
import json
import os
import random
import sqlite3
import ssl
import urllib.request

# Invented words: a model must not know these, so a right answer proves it learned from our data.
PROGRAMS = ["Zephyr", "Quillfeather", "Marrowbright", "Tessellate", "Halcyon-Nine", "Brindlewood", "Oxbow", "Pellucid",
            "Saltmarsh", "Vantablack", "Cinderfell", "Driftglass", "Emberlane", "Fathomwick", "Gossamer-Seven",
            "Lanternfish", "Moorhen-Four", "Nightjar", "Orrery", "Thistledown"]
KINDS = [("wellness fund", "per year", "USD"), ("learning stipend", "per quarter", "USD"),
         ("remote desk grant", "one-time", "USD"), ("travel allowance", "per trip", "USD"),
         ("sabbatical", "after 5 years", "weeks")]
ROLES = ["support engineer", "staff designer", "recruiter", "analyst", "team lead"]


def make_facts(n=100, seed=7):
    rnd = random.Random(seed)
    names = [f"{p} {k[0]}" for p in PROGRAMS for k in KINDS]
    assert n <= len(names), "add more invented program names"
    rnd.shuffle(names)
    facts = []
    for i in range(n):
        name = names[i]
        kind = next(k for k in KINDS if name.endswith(k[0]))
        role = ROLES[i % len(ROLES)]
        value = rnd.choice([250, 400, 650, 800, 1200, 2400, 4200]) if kind[2] == "USD" else rnd.choice([4, 6, 8, 12])
        fmt = ("md", "pdf", "tbl", "db")[i % 4]
        facts.append({"fact_id": f"F-{i + 1:03d}", "code": f"FX-{i + 1:03d}", "name": name, "role": role,
                      "period": kind[1], "unit": kind[2], "value": value, "format": fmt,
                      "question": f"What is the maximum {name} for a {role}?",
                      "answer": f"{value} {kind[2]} {kind[1]}"})
    return facts


def _sentence(f):
    return f"The {f['name']} for a {f['role']} is {f['value']} {f['unit']} {f['period']}."


def write_fabricated(out_dir, n=100, seed=7):
    """Writes 4 source files + fabricated_facts.json; returns manifest docs."""
    from fpdf import FPDF
    os.makedirs(out_dir, exist_ok=True)
    facts = make_facts(n, seed)
    by = {k: [f for f in facts if f["format"] == k] for k in ("md", "pdf", "tbl", "db")}
    with open(os.path.join(out_dir, "fab-handbook.md"), "w", encoding="utf-8") as f:
        f.write("# Fabricated benefits handbook\n\nSynthetic facts for evaluation only.\n\n")
        for x in by["md"]:
            f.write(f"## {x['name'].title()} ({x['code']})\n\n{_sentence(x)}\n\n")
    pdf = FPDF()
    pdf.set_auto_page_break(True, 15)
    for i in range(0, len(by["pdf"]), 6):  # 6 facts per page, so each page is one stable citation target
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        for x in by["pdf"][i:i + 6]:
            pdf.multi_cell(0, 7, _sentence(x), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
    pdf.output(os.path.join(out_dir, "fab-policy.pdf"))
    cols = ["code", "program", "role", "amount", "unit", "period"]
    rows = [[x["code"], x["name"], x["role"], x["value"], x["unit"], x["period"]] for x in by["tbl"]]
    with open(os.path.join(out_dir, "fab-benefits.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    db = os.path.join(out_dir, "fab-hr.db")
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE perks (code TEXT PRIMARY KEY, program TEXT, role TEXT, amount INTEGER, unit TEXT, period TEXT)")
    con.executemany("INSERT INTO perks VALUES (?,?,?,?,?,?)",
                    [[x["code"], x["name"], x["role"], x["value"], x["unit"], x["period"]] for x in by["db"]])
    con.commit()
    con.close()
    json.dump(facts, open(os.path.join(out_dir, "fabricated_facts.json"), "w"), indent=1)
    base = {"is_fabricated": True, "licence": "synthetic"}
    return [dict(base, doc_id="fab-handbook", path="fab/fab-handbook.md", type="md"),
            dict(base, doc_id="fab-policy", path="fab/fab-policy.pdf", type="pdf"),
            dict(base, doc_id="fab-benefits", path="fab/fab-benefits.csv", type="tbl", key_col="code"),
            dict(base, doc_id="fab-hr.perks", path="fab/fab-hr.db", type="db", table="perks", key_col="code")]


def fetch(urls, out_dir):
    """Download Handbook pages listed in the config. Returns manifest docs for the ones that worked."""
    os.makedirs(out_dir, exist_ok=True)
    try:  # python.org builds on macOS ship without CA certs; certifi fixes it without turning verification off
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    docs, failed = [], []
    for u in urls:
        try:
            with urllib.request.urlopen(u["url"], timeout=30, context=ctx) as r:
                data = r.read().decode("utf-8")
        except Exception as e:  # network or 404: report, keep going
            failed.append((u["url"], str(e)))
            continue
        name = u["doc_id"] + ".md"
        open(os.path.join(out_dir, name), "w", encoding="utf-8").write(data)
        docs.append({"doc_id": u["doc_id"], "path": f"raw/{name}", "type": "md",
                     "licence": "CC BY-SA 4.0 (unverified, see doc 14)", "url": u["url"]})
    return docs, failed
