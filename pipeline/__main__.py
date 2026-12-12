"""python -m pipeline stage0|stage1 --customer customers/<name>"""
import argparse
import json
import os

import glob

from . import export_viewer, stage0, stage1, stage2, stage3, vn_company


def main():
    ap = argparse.ArgumentParser(prog="pipeline")
    ap.add_argument("stage", choices=["stage0", "stage1", "stage2", "stage3", "export", "vn-build"])
    ap.add_argument("--customer", required=True)
    ap.add_argument("--hb-status", default="pending", help="review state given to Handbook Q&A pairs: pending (not trained on) or accepted (BRL-12 sample check done)")
    ap.add_argument("--eval-from", help="for stage3, keep the eval rows of this JSONL file when comparing on the same source snapshot")
    a = ap.parse_args()
    if a.stage == "vn-build":  # Vietnamese company: sources -> chunks, train/exam sets, fixed instruction block
        print(json.dumps(vn_company.build(a.customer), ensure_ascii=False, indent=1))
        export_viewer.export(a.customer)
        return
    cfg = json.load(open(os.path.join(a.customer, "config.json")))
    if a.stage == "stage0":
        docs = stage0.write_fabricated(os.path.join(a.customer, "fab"), cfg.get("fabricated_facts", 100), cfg.get("seed", 7))
        fetched, failed = stage0.fetch(cfg.get("handbook_urls", []), os.path.join(a.customer, "raw"))
        json.dump({"docs": fetched + docs}, open(os.path.join(a.customer, "manifest.json"), "w"), indent=1)
        print(f"manifest: {len(fetched) + len(docs)} docs; fetch failed: {len(failed)}")
        for u, e in failed:
            print("  FAILED", u, e)
    elif a.stage == "export":
        print(json.dumps(export_viewer.export(a.customer), indent=1))
    elif a.stage == "stage3":
        files = sorted(glob.glob(os.path.join(a.customer, "build", "qa_real_*.jsonl")))
        print(json.dumps(stage3.run(os.path.join(a.customer, "build"), files, hb_status=a.hb_status, eval_from=a.eval_from), indent=1))
    elif a.stage == "stage2":
        print(json.dumps(stage2.run(a.customer, vi=cfg.get("vietnamese", False)), indent=1))
    else:
        print(json.dumps(stage1.run(os.path.join(a.customer, "manifest.json"), os.path.join(a.customer, "build")), indent=1))


main()
