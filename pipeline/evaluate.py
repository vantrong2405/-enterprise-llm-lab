"""Stage 5 evaluation (FR-14..FR-16, BRL-04..08, BRL-13). The model is any function question -> answer text, so the same
code scores the base model, the trained model, a quantized build, or the RAG baseline (D-07).

Source check (FR-16): "source exists" is exact code; "source supports the answer" is the deterministic part we can do
without a judge model: every number in the answer must appear in the cited chunk. No judge model is used yet.

Gates vs monitoring (D-20, D-21): the model answers naturally; citation checks and refusal live in the app layer, so
refusal_ok, source_verifiable and fabricated are reported but never decide pass/fail ("gate": False).
chat_sanity (qtype "chat"): plain chat questions must get a plain answer, no citation and no number the question did not give."""
import html
import json
import math
import re

from . import cite

REFUSAL = re.compile(r"(don't|do not|no) (have )?(any )?information|cannot find|can't find|không có thông tin|không tìm thấy|không quy định(?!\s+khác\b)", re.I)
NUM = re.compile(r"\d[\d,.]*")
VI_CHARS = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
THRESHOLDS = {"vi_language": (">=", 0.95), "accuracy": (">=", 0.70), "refusal_ok": (">=", 0.80), "false_refusal": ("<=", 0.10),
              "source_verifiable": (">=", 0.90), "fabricated": ("<=", 0.05), "chat_sanity": (">=", 0.90)}
# Proposed thresholds, pending Q-03 (05): name -> (min or max, value). Monitoring-only metrics never gate (D-21).
MONITOR_ONLY = {"refusal_ok", "false_refusal", "source_verifiable", "fabricated"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _nums(text):
    return {n.rstrip(".,").replace(",", "") for n in NUM.findall(CITE_STRIP(text))}


def CITE_STRIP(text):
    return cite.CITE.sub("", text)


def is_vietnamese(text):
    """Heuristic: Vietnamese carries diacritics in nearly every sentence. Citations are English by design, so they are stripped first."""
    return bool(VI_CHARS.search(CITE_STRIP(text)))


def refused(answer):
    return bool(REFUSAL.search(answer))


WORD = re.compile(r"\w+", re.U)
STOP = set("""the a an of to in on for and or is are was were be been it its this that these those with as by at from can may will shall
not no yes do does did has have had if then than also which who whom what when where how their there they them you your we our i
của và là các những một có không được cho với trong để khi này đó các đã sẽ bị từ theo về như thì mà hay hoặc cũng rất nên cần""".split())


URL = re.compile(r"\]\((?:https?://|/|#)[^)\s]*\)|https?://\S+")


def _key_words(text, exclude=()):
    ws = {w.lower() for w in WORD.findall(URL.sub(" ", CITE_STRIP(text)))}
    return {w for w in ws if len(w) >= 3 and w not in STOP and not w.isdigit() and w not in exclude}


def correct(gold, answer, question=""):
    """Gold with numbers: every number must be in the answer (exact). Gold without numbers (most Handbook answers): at least half of the
    answer-specific content words (not in the question, not stop words) must appear in the model answer. No judge model; an honest, cheap proxy."""
    if refused(answer):
        return False
    g = _nums(gold)
    if g:
        return g <= _nums(answer)
    key = _key_words(gold, exclude=_key_words(question))
    if len(key) < 2:
        key = _key_words(gold)
    return bool(key) and len(key & _key_words(answer)) / len(key) >= 0.5


def supported(answer, by_cite):
    cs = [c for c in cite.CITE.finditer(answer)]
    chunks = [by_cite.get(m.group(0)) for m in cs]
    chunks = [c for c in chunks if c]
    if not chunks:
        return False  # no citation, or a citation that is not in the store
    need = _nums(answer)
    return all(any(n in c["text"].replace(",", "") for c in chunks) for n in need) if need else True


def chat_ok(question, answer):
    """Plain chat answer: not empty, no citation, no number that the question did not contain."""
    return bool(answer.strip()) and not cite.CITE.search(answer) and _nums(answer) <= _nums(question)


def run(qa_eval, chunks, model):
    by_cite = {}
    for c in chunks:
        by_cite.setdefault(c["cite"], c)  # first chunk per citation; page-level cites share a loc
    rows = []
    for q in qa_eval:
        a = model(q["question"])
        rows.append({"qa_id": q["qa_id"], "qtype": q["qtype"], "question": q["question"], "gold": q["answer"], "got": a,
                     "refused": refused(a), "correct": correct(q["answer"], a, q["question"]) if q["qtype"] not in ("oos", "chat") else None,
                     "supported": supported(a, by_cite), "vi_question": is_vietnamese(q["question"]), "vi_answer": is_vietnamese(a),
                     "chat_ok": chat_ok(q["question"], a) if q["qtype"] == "chat" else None})
    return rows


def metrics(rows):
    chat = [r for r in rows if r["qtype"] == "chat"]
    rows = [r for r in rows if r["qtype"] != "chat"]  # chat questions only feed chat_sanity
    inn = [r for r in rows if r["qtype"] != "oos"]
    oos = [r for r in rows if r["qtype"] == "oos"]
    answered = [r for r in rows if not r["refused"]]
    k = {"accuracy": (sum(r["correct"] for r in inn), len(inn)),
         "refusal_ok": (sum(r["refused"] for r in oos), len(oos)),
         "false_refusal": (sum(r["refused"] for r in inn), len(inn)),
         "source_verifiable": (sum(r["supported"] for r in answered), len(answered)),
         "fabricated": (sum(not r["supported"] for r in answered), len(answered))}
    vi = [r for r in answered if r.get("vi_question")]  # answered Vietnamese questions: did the model answer in Vietnamese? (BRL-15)
    if vi:
        k["vi_language"] = (sum(r["vi_answer"] for r in vi), len(vi))
    if chat:
        k["chat_sanity"] = (sum(r["chat_ok"] for r in chat), len(chat))
    out = {}
    for name, (hit, n) in k.items():
        lo, hi = wilson(hit, n)
        op, thr = THRESHOLDS[name]
        v = hit / n if n else 0.0
        out[name] = {"value": v, "n": n, "ci": [lo, hi], "threshold": f"{op} {thr}",
                     "pass": (v >= thr) if op == ">=" else (v <= thr), "gate": name not in MONITOR_ONLY}
    return out


def report_html(results, path):
    """results: {model label: metrics dict}. One table, numbers next to threshold and base model (W-01)."""
    labels = list(results)
    head = "".join(f"<th>{html.escape(l)}</th>" for l in labels)
    body = ""
    for m in next(iter(results.values())):
        cells = ""
        for l in labels:
            r = results[l][m]
            cls = "ok" if r["pass"] else "bad"
            cells += f'<td class="{cls}">{r["value"]:.0%} <small>[{r["ci"][0]:.0%}-{r["ci"][1]:.0%}] n={r["n"]}</small></td>'
        kind = "" if results[labels[0]][m].get("gate", True) else " <small>(monitoring, not a gate)</small>"
        body += f"<tr><td>{m}{kind}</td><td>{results[labels[0]][m]['threshold']}</td>{cells}</tr>"
    page = ('<!doctype html><meta charset="utf-8"><title>Eval report</title><style>body{font:14px system-ui;margin:24px}'
            'td,th{padding:6px 12px;border-bottom:1px solid #ddd;text-align:left}.ok{color:#177a4b}.bad{color:#b42318;font-weight:600}'
            'small{color:#666}</style><h1>Evaluation report</h1><p>Thresholds are proposals pending Q-03.</p>'
            f"<table><tr><th>Metric</th><th>Threshold</th>{head}</tr>{body}</table>")
    open(path, "w", encoding="utf-8").write(page)
    json.dump(results, open(path.rsplit(".", 1)[0] + ".json", "w"), indent=1)
