"""Score the Kaggle answers of the multipart experiment.

  .venv/bin/kaggle kernels output trongdn2405/llm-rnd-mp-ctrl-train -p scratch/tomosia-vn/multipart/synthetic/kaggle-baselines/out-ctrl --file-pattern 'answers-e8.json'
  .venv/bin/kaggle kernels output trongdn2405/llm-rnd-mp-syn-train  -p scratch/tomosia-vn/multipart/synthetic/kaggle-baselines/out-syn  --file-pattern 'answers-e8.json'
  python experiments/tomosia-vn/multipart/score_synth.py scratch/tomosia-vn/multipart/synthetic/kaggle-baselines/out-ctrl/answers-e8.json scratch/tomosia-vn/multipart/synthetic/kaggle-baselines/out-syn/answers-e8.json

One column per file. Held-out groups are the "syn-*" rows (never in training); the "normal exam" rows measure that nothing else got worse.
These are Kaggle (unquantized) answers, good for comparing runs; the winner must be measured again on the Q4 file through Ollama."""
import json, re, sys, unicodedata
from pathlib import Path

CITE = re.compile(r"\[(?:md|pdf|tbl|db):[^\]]+\]")
NUM = re.compile(r"\d[\d.,]*\d|\d")
nums = lambda s: {n.replace(".", "").replace(",", "") for n in NUM.findall(CITE.sub("", s))}
norm = lambda s: " ".join(unicodedata.normalize("NFC", s).lower().split())
REFUSE = lambda g: norm(g).startswith("tài liệu hiện có")


def parts_list(got):
    m = re.match(r"\s*Các ý:\s*(.*)", got)
    if not m:
        return None
    items = re.split(r"\s*;\s*\d+\)\s*|^\s*1\)\s*", m.group(1))
    return [norm(x) for x in items if x.strip()]


def score(rows):
    S = {}

    def add(group, ok, key=None):
        g = S.setdefault(group, [0, 0])
        g[1] += 1
        g[0] += bool(ok)
        if key is not None:
            k = S.setdefault(f"{group} {key}", [0, 0])
            k[1] += 1
            k[0] += bool(ok)

    for r in rows:
        t, got, gold = r["qtype"], r["got"], r["gold"]
        if t == "syn-parts":
            lst = parts_list(got)
            ok = lst == [norm(x) for x in gold]
            add("parts: đúng danh sách ý", ok, f"k={r['k']}" if r["k"] in (8, 10) else "k=2..6")
            add("parts: đúng số ý", lst is not None and len(lst) == len(gold))
        elif t == "syn-calc":
            m = re.search(r"\[TÍNH (\d+)\*(\d+)\]", got)
            ok = bool(m) and int(m.group(1)) == gold["unit"] and int(m.group(2)) == gold["n"]
            add("calc: chép đúng hai số", ok, "số 1-3 chữ số" if r["digits"] <= 3 else "số 4+ chữ số (chưa dạy)")
        elif t == "syn-premise":
            ok = norm(got).startswith("không đúng") if not gold == "Đúng" else (norm(got).startswith("đúng") and not norm(got).startswith("không"))
            add("premise: đúng/không đúng", ok, "tiền đề sai" if gold != "Đúng" else "tiền đề đúng")
        elif t == "syn-clarify":
            add("clarify: hỏi lại đúng", norm(got).startswith("bạn thuộc") or norm(got).startswith("bạn đi"), r.get("table"))
        elif t == "syn-refuse":
            add("refuse: từ chối đúng", REFUSE(got))
        elif t == "syn-date":
            w = gold["when"]
            if w == "before":
                ok = "chưa tới" in norm(got) and norm(gold["old"]) in norm(got)
            else:
                ok = norm(gold["new"]) in norm(got) and "chưa tới" not in norm(got)
            add("date: đúng mức theo ngày", ok, w)
        elif t == "syn-nodiac":
            ok = all(c in got for c in CITE.findall(gold)) and nums(gold) <= nums(got)
            add("nodiac: đúng sự kiện", ok, f'{r["style"]}, {r["seen"]}' if "seen" in r else r["style"])
        else:  # the normal exam
            if t == "oos":
                add("exam thường: câu ngoài tài liệu, từ chối đúng", REFUSE(got))
            elif t == "chat":
                add("exam thường: trò chuyện, không nguồn không số", not CITE.search(got) and not NUM.search(got))
            else:
                ok = all(c in got for c in CITE.findall(gold)) and nums(gold) <= nums(got)
                add("exam thường: đúng số và nguồn", ok)
                add("exam thường: bị từ chối nhầm (thấp là tốt)", REFUSE(got))
                add("exam thường: bị tách ý nhầm (thấp là tốt)", got.strip().startswith("Các ý:"))
                add("exam thường: bị tính nhầm (thấp là tốt)", "[TÍNH" in got)
    return S


SYNTHETIC = Path("scratch/tomosia-vn/multipart/synthetic")
EXAM_A = SYNTHETIC / "kaggle-ab/A/exam.jsonl"
EXAM_C = SYNTHETIC / "kaggle-c/C1/exam.jsonl"
EXAM_F = SYNTHETIC / "kaggle-f/F/exam.jsonl"

# The exam restores the metadata omitted from saved answers, joined by qa_id.
EXAMS = {
    "out-f": EXAM_F,
    "out-f2": EXAM_F,
    "out-f24": EXAM_F,
    "out-fs23": EXAM_F,
    "out-c3": EXAM_C,
    "kaggle-ab": EXAM_A,
    "colab": EXAM_A,
    "kaggle-f": EXAM_F,
}


def load(f):
    folders = Path(f).parent.parts
    exam = next((exam for folder, exam in EXAMS.items() if folder in folders), EXAM_C)
    extra = {json.loads(l)["qa_id"]: json.loads(l) for l in open(exam, encoding="utf-8")}
    return [{**extra.get(r["qa_id"], {}), **r} for r in json.load(open(f, encoding="utf-8"))]


def main():
    files = sys.argv[1:]
    res = [score(load(f)) for f in files]
    keys = []
    for s in res:
        for k in s:
            if k not in keys:
                keys.append(k)
    keys.sort(key=lambda k: (k.split(":")[0] == "exam thường", k))
    print(f"{'nhóm':58}" + "".join(f"{f.split('/')[-2][-14:]:>16}" for f in files))
    for k in keys:
        cells = []
        for s in res:
            a, b = s.get(k, [0, 0])
            cells.append(f"{a}/{b}".rjust(16) if b else "-".rjust(16))
        print(f"{k:58}" + "".join(cells))


if __name__ == "__main__":
    main()
