"""Stage 1: manifest -> chunks.jsonl (+ chunks_upload.jsonl without sensitive sources) + clean report."""
import json
import os

from .clean import clean
from .loaders import LOADERS


def run(manifest_path, out_dir):
    base = os.path.dirname(os.path.abspath(manifest_path))
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    raw, ids = [], set()
    for doc in manifest["docs"]:
        if doc["doc_id"] in ids:
            raise ValueError(f"duplicate doc_id {doc['doc_id']}")
        ids.add(doc["doc_id"])
        path = os.path.join(base, doc["path"])
        raw.extend(LOADERS[doc["type"]](doc, path))
    kept, report = clean(raw)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "chunks.jsonl"), "w", encoding="utf-8") as f, \
         open(os.path.join(out_dir, "chunks_upload.jsonl"), "w", encoding="utf-8") as up:
        for c in kept:
            line = json.dumps(c, ensure_ascii=False) + "\n"
            f.write(line)
            if not c["sensitive"]:  # BRL-11, NFR-05: sensitive sources never enter the upload package
                up.write(line)
    report["sensitive_excluded"] = sum(c["sensitive"] for c in kept)
    report["by_type"] = {t: sum(c["source_type"] == t for c in kept) for t in ("md", "pdf", "tbl", "db")}
    json.dump(report, open(os.path.join(out_dir, "clean_report.json"), "w"), indent=1)
    return report
