"""python -m pipeline vn-build --customer customers/<name>     sources -> chunks, training set, exam set, fixed instruction block, viewer file
   python -m pipeline stage1  --customer customers/<name>     only the first step: manifest.json -> build/chunks.jsonl
   python -m pipeline export  --customer customers/<name>     only the viewer file the web app reads (build/viewer.json)"""
import argparse
import json
import os

from . import export_viewer, stage1, vn_company


def main():
    ap = argparse.ArgumentParser(prog="pipeline")
    ap.add_argument("stage", choices=["vn-build", "stage1", "export"])
    ap.add_argument("--customer", required=True)
    a = ap.parse_args()
    if a.stage == "vn-build":
        print(json.dumps(vn_company.build(a.customer), ensure_ascii=False, indent=1))
        export_viewer.export(a.customer)
    elif a.stage == "export":
        print(json.dumps(export_viewer.export(a.customer), indent=1))
    else:
        print(json.dumps(stage1.run(os.path.join(a.customer, "manifest.json"), os.path.join(a.customer, "build")), indent=1))


main()
