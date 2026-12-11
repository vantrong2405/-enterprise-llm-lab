"""Stage 3: merge every Q&A source into one training and exam set.
Sources: the 100 invented facts (stage 2 output), Handbook Q&A written by the 14B model (English + Vietnamese, qa_gen.py), plain chat examples.
Rule (BRL-03): every Handbook chunk stays in training; from each chunk and language ONE question goes to the exam, so the exam wording is never seen in training."""
import json
import os
import random
from collections import defaultdict

from . import evaluate

# (question variants, natural answer). No digits and no citation in answers: they must pass evaluate.chat_ok.
CHAT = [
    (["Xin chào", "Chào bạn", "Chào buổi sáng"], "Chào bạn! Tôi là trợ lý trả lời các câu hỏi về tài liệu GitLab Handbook. Bạn muốn hỏi gì?"),
    (["Bạn là ai?", "Bạn là gì vậy?", "Cho tôi biết bạn là ai"], "Tôi là trợ lý trả lời câu hỏi về tài liệu GitLab Handbook của công ty. Tôi chỉ nhớ những gì đã được dạy từ tài liệu đó."),
    (["Bạn giúp được gì cho tôi?", "Bạn làm được những việc gì?", "Tôi có thể hỏi bạn điều gì?"], "Bạn có thể hỏi tôi về chính sách và quy trình trong tài liệu GitLab Handbook, ví dụ nghỉ phép, phúc lợi, tuyển dụng. Tôi sẽ trả lời bằng tiếng Việt."),
    (["Cảm ơn bạn", "Cảm ơn nhé", "Cám ơn"], "Không có gì! Nếu cần hỏi thêm về tài liệu, bạn cứ hỏi tiếp nhé."),
    (["Tạm biệt", "Hẹn gặp lại", "Chào nhé"], "Tạm biệt bạn! Khi cần, bạn cứ quay lại hỏi."),
    (["Bạn khỏe không?", "Hôm nay bạn thế nào?", "Bạn có ổn không?"], "Tôi vẫn sẵn sàng giúp bạn. Bạn muốn hỏi về nội dung nào trong tài liệu?"),
    (["Bạn nói tiếng Việt được không?", "Bạn có hiểu tiếng Việt không?", "Tôi hỏi bằng tiếng Việt được chứ?"], "Được chứ, bạn cứ hỏi bằng tiếng Việt, tôi sẽ trả lời bằng tiếng Việt."),
    (["Bạn có thể nhắc lại không?", "Bạn nói lại giúp tôi được không?", "Tôi chưa hiểu, bạn giải thích lại nhé"], "Được, bạn cho tôi biết rõ hơn bạn muốn hỏi phần nào, tôi sẽ trả lời lại."),
    (["Bạn có biết mọi thứ không?", "Bạn trả lời được mọi câu hỏi à?", "Có câu nào bạn không trả lời được không?"], "Không, tôi chỉ trả lời những gì có trong tài liệu GitLab Handbook mà tôi đã học. Với câu ngoài phạm vi đó, tôi sẽ nói là chưa có thông tin."),
    (["Tài liệu này là của công ty nào?", "Bạn học từ tài liệu của ai?", "Nguồn kiến thức của bạn là gì?"], "Kiến thức của tôi đến từ tài liệu GitLab Handbook, tài liệu công khai của công ty GitLab."),
    (["Bạn có thể giúp tôi viết thư không?", "Viết giúp tôi một bài thơ", "Bạn kể chuyện cười được không?"], "Việc đó nằm ngoài phạm vi của tôi. Tôi chuyên trả lời các câu hỏi về tài liệu GitLab Handbook."),
    (["Ok", "Được rồi", "Tôi hiểu rồi"], "Vâng. Nếu bạn còn câu hỏi nào về tài liệu, cứ hỏi nhé."),
]


def chat_pairs():
    """Plain chat examples. First two wordings of each group train, the last one is for the exam."""
    out, n = [], 0
    for gi, (qs, a) in enumerate(CHAT):
        for i, q in enumerate(qs):
            n += 1
            out.append({"qa_id": f"qa-chat-{n:03d}", "fact_id": None, "chunk_ids": [], "question": q, "answer": a, "cites": [], "qtype": "chat",
                        "phrasing_group": f"chat-{gi + 1}-{i + 1}", "split": "eval" if i == len(qs) - 1 else "train", "source": "chat",
                        "generator": {"model": "template", "prompt_ver": "1"}, "review": {"status": "auto", "reviewer": ""}})
    return out


def holdout(pairs, seed=7):
    """One pair per (chunk, qtype) goes to the exam (split='eval'); the rest train. Returns new dicts."""
    rnd = random.Random(seed)
    groups = defaultdict(list)
    for p in pairs:
        groups[(p["chunk_ids"][0], p["qtype"])].append(p)
    out = []
    for k in sorted(groups):
        g = groups[k]
        pick = rnd.randrange(len(g)) if len(g) > 1 else None  # a lone question stays in training
        for i, p in enumerate(g):
            out.append(dict(p, split="eval" if i == pick else "train", source="handbook"))
    return out


def merge(fab_qa, hb_pairs, seed=7, hb_status="pending"):
    """fab_qa: stage 2 output. hb_pairs: Handbook pairs (any language). hb_status: review state given to Handbook pairs
    ('pending' until the BRL-12 sample check passed, then 'accepted')."""
    hb = holdout(hb_pairs, seed)
    for p in hb:
        p["review"] = {"status": hb_status, "reviewer": p.get("review", {}).get("reviewer", "")}
    fab = [dict(q, source="fab") for q in fab_qa]
    return fab + hb + chat_pairs()


def run(build_dir, hb_files, hb_status="pending", seed=7):
    fab = [json.loads(l) for l in open(os.path.join(build_dir, "qa.jsonl")) if '"source"' not in l or '"fab"' in l]
    fab = [q for q in fab if q.get("source", "fab") == "fab"]
    hb = []
    for f in hb_files:
        hb += [json.loads(l) for l in open(f)]
    qa = merge(fab, hb, seed, hb_status)
    out = os.path.join(build_dir, "qa_all.jsonl")
    with open(out, "w") as f:
        for q in qa:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    c = defaultdict(int)
    for q in qa:
        c[(q["source"], q["split"], q["qtype"])] += 1
    return {"file": out, "total": len(qa), "counts": {"/".join(k): v for k, v in sorted(c.items())}}
