"""P6-P7: load each compression level into Ollama, ask it the whole exam, and write the comparison table (FR-08, FR-13).
  python tools/compare.py <customer> <dir with qwen3-0.6b-*.gguf and eval_rows_*.json from the Kaggle run> <out dir>
Writes <out>/comparison.md and <out>/comparison.json. Sizes and speeds are measured on this machine (CPU); scores come from pipeline/evaluate.py."""
import glob
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import measure  # noqa: E402

LEVELS = [("f16", "16 bit (FP16)"), ("q8_0", "Q8_0 (≈ INT8)"), ("q4_k_m", "Q4_K_M (≈ INT4)"), ("q2_k", "Q2_K (≈ 2 bit)")]


OLLAMA_BIN = os.environ.get("OLLAMA_BIN", os.path.expanduser("~/ollama-dl/bin/ollama"))


def ollama_create(name, gguf):
    """The model is called with the raw prompt (the pipeline builds the fixed block), so the template passes the prompt through."""
    with tempfile.TemporaryDirectory() as d:
        mf = os.path.join(d, "Modelfile")
        open(mf, "w").write(f'FROM {os.path.abspath(gguf)}\nTEMPLATE """{{{{ .Prompt }}}}"""\nPARAMETER stop "\\n"\nPARAMETER temperature 0\n')
        r = subprocess.run([OLLAMA_BIN, "create", name, "-f", mf], capture_output=True, text=True)
        return (r.stdout + r.stderr)[-200:]


def main(customer, src, out):
    os.makedirs(out, exist_ok=True)
    step = int(os.environ.get("EXAM_STEP", 1))  # CPU is slow: EXAM_STEP=3 asks every third exam question (the same ones at every level)
    os.environ["EXAM_STEP"] = str(step)
    table = {}
    for key, label in LEVELS:
        g = glob.glob(os.path.join(src, f"*{key}*.gguf"))
        if not g:
            continue
        name = f"{os.environ.get('MODEL_PREFIX', 'llm-rnd-vn')}-{key.replace('_', '')}"
        print("create", name, ollama_create(name, g[0])[:120], flush=True)
        rows = os.path.join(out, f"rows_{key}.json")
        speed = measure.run_ollama(customer, name, rows)
        table[key] = {"label": label, "mb": round(os.path.getsize(g[0]) / 1e6), "tokens_per_second": speed["tokens_per_second"],
                      "exam_seconds": speed["seconds"], "scores": measure.score(customer, rows)}
    kaggle = {}
    ids = {e["qa_id"] for e in measure.load(os.path.join(customer, "build", "exam.jsonl"))[::step]}
    for p in sorted(glob.glob(os.path.join(src, "eval_rows_*.json"))):  # base model and each training segment, answered on Kaggle (GPU, full precision)
        kaggle[os.path.basename(p)[len("eval_rows_"):-5]] = measure.score(customer, p, ids if step > 1 else None)
    json.dump({"levels": table, "kaggle": kaggle}, open(os.path.join(out, "comparison.json"), "w"), ensure_ascii=False, indent=1)
    lines = ["| Phiên bản | Dung lượng (MB) | Tốc độ (từ/giây, CPU) | Đúng (câu trong đề) | Từ chối đúng | Trò chuyện ổn |", "|---|---|---|---|---|---|"]
    def cell(s, k):
        v = s.get(k)
        return f"{v['hit']}/{v['n']}" if v else "-"
    for k, s in kaggle.items():
        lines.append(f"| Kaggle `{k}` (đo trên GPU, chưa nén) | - | - | {cell(s, 'accuracy')} | {cell(s, 'refusal_ok')} | {cell(s, 'chat_sanity')} |")
    for k, t in table.items():
        lines.append(f"| {t['label']} qua Ollama | {t['mb']} | {t['tokens_per_second']} | {cell(t['scores'], 'accuracy')} | {cell(t['scores'], 'refusal_ok')} | {cell(t['scores'], 'chat_sanity')} |")
    open(os.path.join(out, "comparison.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:4])
