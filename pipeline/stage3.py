"""Stage 3: merge every Q&A source into one training and exam set.
Sources: the 100 invented facts (stage 2 output), Handbook Q&A written by the 14B model (English + Vietnamese, qa_gen.py), plain chat examples.
Rule (BRL-03): keep every Handbook chunk in training and hold back up to one question per chunk and language.
Drop exam questions whose wording also appears in training."""
import json
import os
import random
import re
import unicodedata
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


CHAT_EVAL_EXTRA = [  # exam-only chat questions (the model's answer is checked by evaluate.chat_ok, the gold answer is only a note)
    "Chào bạn, bạn đang làm gì đó?", "Bạn tên là gì?", "Rất vui được gặp bạn", "Chúc bạn một ngày tốt lành", "Bạn có mệt không?",
    "Bạn có thể giúp tôi một việc không?", "Tôi cần hỏi một chút", "Bạn có hiểu ý tôi không?", "Bạn trả lời nhanh quá", "Thế là xong rồi nhỉ",
    "Cho tôi hỏi chút nhé", "Bạn có nhớ cuộc trò chuyện trước không?", "Bạn do ai tạo ra?", "Bạn có phải là con người không?", "Bạn biết những gì?",
    "Hôm nay thời tiết thế nào?", "Kể cho tôi nghe một câu chuyện", "Dịch giúp tôi sang tiếng Anh", "Giải giúp tôi bài toán này", "Bạn thích màu gì?",
    "Bạn có thể nói chậm lại không?", "Ý bạn là sao?", "Tôi không hiểu câu trả lời", "Xin lỗi, tôi hỏi nhầm", "Không có gì đâu",
    "Bạn có thể viết mã giúp tôi không?", "Gợi ý cho tôi một bộ phim", "Bạn có biết giá vàng hôm nay không?", "Ai là tổng thống nước Mỹ?", "Thủ đô của Pháp là gì?",
    "Hẹn gặp lại bạn sau", "Cảm ơn rất nhiều", "Bạn thật hữu ích", "Chào, tôi mới dùng lần đầu", "Hướng dẫn tôi cách dùng với",
    "Bạn có thể làm gì ngoài tài liệu không?", "Mình hỏi bạn một câu được không?", "Alo", "Xin chào, bạn có đó không?", "Ok cảm ơn nhé"]
CHAT_EVAL_ANSWER = "Tôi trả lời các câu hỏi về tài liệu GitLab Handbook. Với việc khác, tôi sẽ nói rõ là nằm ngoài phạm vi."


def chat_pairs():
    """Plain chat examples. First two wordings of each group train, the last one is for the exam."""
    out, n = [], 0
    for gi, (qs, a) in enumerate(CHAT):
        for i, q in enumerate(qs):
            n += 1
            out.append({"qa_id": f"qa-chat-{n:03d}", "fact_id": None, "chunk_ids": [], "question": q, "answer": a, "cites": [], "qtype": "chat",
                        "phrasing_group": f"chat-{gi + 1}-{i + 1}", "split": "eval" if i == len(qs) - 1 else "train", "source": "chat",
                        "generator": {"model": "template", "prompt_ver": "1"}, "review": {"status": "auto", "reviewer": ""}})
    for i, q in enumerate(CHAT_EVAL_EXTRA):
        out.append({"qa_id": f"qa-chat-x{i + 1:03d}", "fact_id": None, "chunk_ids": [], "question": q, "answer": CHAT_EVAL_ANSWER, "cites": [],
                    "qtype": "chat", "phrasing_group": f"chat-x-{i + 1}", "split": "eval", "source": "chat",
                    "generator": {"model": "template", "prompt_ver": "1"}, "review": {"status": "auto", "reviewer": ""}})
    return out


# Questions that point at "the passage" only make sense next to the generator prompt; a user never asks them.
PASSAGE_REF = re.compile(r"\b(the passage|the text|the document|this passage|the excerpt)\b|đoạn văn|trong văn bản|văn bản (này|trên)|theo đoạn|bài viết|đoạn trích|đoạn tài liệu", re.I)
ANSWER_POINTER = re.compile(
    r"\b(?:continue reading below|steps outlined (?:above|below)|read the section below)\b"
    r"|(?:tiếp tục đọc phần dưới đây|các bước được nêu (?:ở |phía )?trên|phần tiếp theo của đoạn văn này)",
    re.I,
)


def clean_pairs(pairs):
    return [p for p in pairs if not PASSAGE_REF.search(p["question"]) and not ANSWER_POINTER.search(p["answer"])]


def question_key(row):
    text = unicodedata.normalize("NFC", row["question"]).casefold()
    return " ".join(text.split()).rstrip("?!. ")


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
    hb = holdout(clean_pairs(hb_pairs), seed)
    for p in hb:
        p["review"] = {"status": hb_status, "reviewer": p.get("review", {}).get("reviewer", "")}
    fab = [dict(q, source="fab") for q in fab_qa]
    rows = fab + hb + chat_pairs()
    seen = {question_key(row) for row in rows if row["split"] == "train"}
    return [row for row in rows if row["split"] != "eval" or question_key(row) not in seen]


def run(build_dir, hb_files, hb_status="pending", seed=7, eval_from=None):
    fab = [json.loads(l) for l in open(os.path.join(build_dir, "qa.jsonl")) if '"source"' not in l or '"fab"' in l]
    fab = [q for q in fab if q.get("source", "fab") == "fab"]
    hb = []
    for f in hb_files:
        hb += [json.loads(l) for l in open(f)]
    qa = merge(fab, hb, seed, hb_status)
    if eval_from is not None:
        with open(eval_from, encoding="utf-8") as source:
            frozen = [row for row in map(json.loads, source) if row["split"] == "eval"]
        if not frozen:
            raise ValueError("Frozen benchmark must contain at least one eval question")
        exam_questions = {question_key(row) for row in frozen}
        qa = [row for row in qa if row["split"] == "train" and question_key(row) not in exam_questions]
        qa.extend(frozen)
    out = os.path.join(build_dir, "qa_all.jsonl")
    with open(out, "w") as f:
        for q in qa:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    c = defaultdict(int)
    for q in qa:
        c[(q["source"], q["split"], q["qtype"])] += 1
    return {"file": out, "total": len(qa), "counts": {"/".join(k): v for k, v in sorted(c.items())}}
