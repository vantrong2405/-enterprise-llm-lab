"""LLM Q&A generation for real Handbook chunks (FR-06). The model call is injected so this is testable without a GPU;
on Kaggle `generate` wraps vLLM (doc 14, D-13). Pairs without a valid citation to their own chunk are dropped (FR-06)."""
import json
import re

from . import cite

PROMPT = """You write exam questions from ONE passage. Passage source: {cite}

{text}

Write {n} different questions a colleague could ask whose answers are stated in the passage. Each question must use
different wording. Answer ONLY from the passage. Reply as JSON lines, one object per line:
{{"question": "...", "answer": "..."}}"""


def build_prompt(chunk, n=3):
    return PROMPT.format(cite=chunk["cite"], text=chunk["text"], n=n)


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


def generate_pairs(chunks, generate, n=3, start=1):
    """generate: list[str] prompts -> list[str] replies. Returns qa dicts with review pending (BRL-12)."""
    replies = generate([build_prompt(c, n) for c in chunks])
    qa, i = [], start
    for c, r in zip(chunks, replies):
        for p in parse(c, r):
            qa.append({"qa_id": f"qa-g{i:05d}", "fact_id": None, "chunk_ids": [p["chunk_id"]], "question": p["question"],
                       "answer": p["answer"], "cites": [p["cite"]], "qtype": "paraphrase",
                       "phrasing_group": f"{p['chunk_id']}-g{i}", "split": "train",
                       "generator": {"model": "llm", "prompt_ver": "1"}, "review": {"status": "pending", "reviewer": ""}})
            i += 1
    return qa
