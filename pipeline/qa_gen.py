"""LLM Q&A generation for real Handbook chunks (FR-06). The model call is injected so this is testable without a GPU;
on Kaggle `generate` wraps Unsloth/transformers with Qwen3-14B 4-bit (doc 14, D-23). Pairs without a valid citation to their own chunk are dropped (FR-06)."""
import json
import re

from . import cite

PROMPT = """You write exam questions from ONE passage. Passage source: {cite}

{text}

Write {n} different questions a colleague could ask whose answers are stated in the passage. Each question must use
different wording. Answer ONLY from the passage. Reply as JSON lines, one object per line:
{{"question": "...", "answer": "..."}}"""


VI_NOTE = """
Write both the questions and the answers in Vietnamese. Keep proper names, product names, code identifiers and every number exactly as written in the passage; do not translate them."""
MIN_CHARS = 200  # shorter chunks are headings or link lists: no question can be answered from them


def usable(chunk):
    return not chunk.get("is_fabricated") and len(chunk["text"]) >= MIN_CHARS


def build_prompt(chunk, n=3, lang="en"):
    p = PROMPT.format(cite=chunk["cite"], text=chunk["text"], n=n)
    return p.replace("Reply as JSON", VI_NOTE.strip() + "\nReply as JSON") if lang == "vi" else p


def grounded(pair, chunk):
    """Every number in the answer must occur in the chunk (same rule the scorer uses); drops invented figures."""
    from .evaluate import _nums
    return _nums(pair["answer"]) <= _nums(chunk["text"])


def parse(chunk, reply):
    """Keep well-formed pairs; force the answer to carry exactly this chunk's citation."""
    out = []
    for line in reply.splitlines():
        m = re.search(r"\{.*\}", line)
        if not m:
            continue
        try:
            o = json.loads(m.group(0))
            q, a = o["question"].strip(), o["answer"].strip()
        except (ValueError, KeyError, AttributeError):
            continue
        if not q or not a:
            continue
        a = cite.CITE.sub("", a).strip()  # the model's own citations are ignored: the source is known, not generated
        out.append({"question": q, "answer": f"{a} {chunk['cite']}", "cite": chunk["cite"], "chunk_id": chunk["chunk_id"]})
    return out


def generate_pairs(chunks, generate, n=3, start=1, lang="en"):
    """generate: list[str] prompts -> list[str] replies. Returns qa dicts with review pending (BRL-12).
    Only usable chunks are asked; ungrounded pairs (numbers not in the chunk) are dropped."""
    chunks = [c for c in chunks if usable(c)]
    replies = generate([build_prompt(c, n, lang) for c in chunks])
    qa, i = [], start
    for c, r in zip(chunks, replies):
        for p in parse(c, r):
            if not grounded(p, c):
                continue
            qa.append({"qa_id": f"qa-g{i:05d}", "fact_id": None, "chunk_ids": [p["chunk_id"]], "question": p["question"],
                       "answer": p["answer"], "cites": [p["cite"]], "qtype": "paraphrase-vi" if lang == "vi" else "paraphrase",
                       "phrasing_group": f"{p['chunk_id']}-g{i}", "split": "train",
                       "generator": {"model": "llm", "prompt_ver": "1"}, "review": {"status": "pending", "reviewer": ""}})
            i += 1
    return qa
