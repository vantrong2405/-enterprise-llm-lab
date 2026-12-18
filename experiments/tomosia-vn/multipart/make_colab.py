"""Make a self-contained Colab notebook that trains on one dataset folder (train.jsonl, exam.jsonl, system.txt) with train/train.py.
   python experiments/tomosia-vn/multipart/make_colab.py scratch/tomosia-vn/multipart/synthetic/kaggle-baselines/abl1 scratch/tomosia-vn/multipart/synthetic/colab/mp-abl1.ipynb
The data is embedded (gzip+base64) so nothing has to be uploaded by hand; the notebook ends by printing the answers compressed."""
import base64, gzip, json, os, sys
d, out = sys.argv[1], sys.argv[2]
blob = {f: base64.b64encode(open(f"{d}/{f}", "rb").read()).decode() for f in ("train.jsonl", "exam.jsonl", "system.txt")}
payload = base64.b64encode(gzip.compress(json.dumps(blob).encode(), 9)).decode()
train = open(os.path.join(os.path.dirname(__file__), "..", "..", "train", "train.py"), encoding="utf-8").read()
cells = []
code = lambda src: cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src.splitlines(True)})
code(f'import base64, gzip, json, os\nos.makedirs("/content/input/ds", exist_ok=True); os.makedirs("/content/out", exist_ok=True)\nP = "{payload}"\nfor name, b in json.loads(gzip.decompress(base64.b64decode(P))).items():\n    open("/content/input/ds/" + name, "wb").write(base64.b64decode(b))\nprint(os.listdir("/content/input/ds"))\n')
run_env = {
    "INPUT_DIR": "/content/input", "OUT_DIR": "/content/out",
    "SEGS": os.environ.get("SEGS", "8"), "BATCH": os.environ.get("BATCH", "16"),
    "LR": os.environ.get("LR", "2e-4"), "RANK": os.environ.get("RANK", "64"),
    "SKIP_BASE": os.environ.get("SKIP_BASE", "1"),
    "NO_EXPORT": os.environ.get("NO_EXPORT", "1"),
    "QUANTS": os.environ.get("QUANTS", "q4_k_m"),
    "MAX_NEW": os.environ.get("MAX_NEW", "300"),
    "SEED": os.environ.get("SEED", "3407"),
    "SKIP_PIP": os.environ.get("SKIP_PIP", "0"),
}
code("import os, subprocess, sys\nTRAIN_SRC = " + json.dumps(train) + "\nos.environ.update(" + json.dumps(run_env) + ")\nopen(\"/content/train.py\", \"w\").write(TRAIN_SRC)\nsubprocess.run([sys.executable, \"/content/train.py\"], check=False)\n")
code('import base64, gzip, glob, json\nanswers = {f.split("answers-")[1][:-5]: open(f, encoding="utf-8").read() for f in sorted(glob.glob("/content/out/answers-e*.json"))}\nr = open("/content/out/result.json", encoding="utf-8").read()\nprint("RESULT_BEGIN")\nprint(base64.b64encode(gzip.compress(json.dumps({"answers": answers, "result": r}).encode(), 9)).decode())\nprint("RESULT_END")\n')
json.dump({"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 0}, open(out, "w"))
print(out, os.path.getsize(out) // 1024, "KB")
