"""LLM Q&A generation for real Handbook chunks (FR-06). The model call is injected so this is testable without a GPU;
on Kaggle `generate` wraps Unsloth/transformers with Qwen3-14B 4-bit (doc 14, D-23). Pairs without a valid citation to their own chunk are dropped (FR-06)."""
import json
import re

from . import cite

PROMPT = """You write exam questions from ONE passage. Passage source: {cite}{heading_context}

{text}

Write up to {n} distinct questions a colleague could ask. Each question must make sense on its own, without access to the passage.
Name the applicable policy, process, award, or location when the topic would otherwise be unclear. Avoid phrases such as "this policy", "the process above", or "these benefits" without naming them.
If the passage is specific to one country, legal entity, department, or role, BOTH the question and the answer must name it. Name one ONLY if the passage text or the section path above states it. Never add a country, team, or role that is not written there.
The answer must state the actual content: the names, steps, amounts, conditions. An answer that only says to see, follow, or read a section, link, or "the steps below" is wrong; skip that question instead.
Answer the exact question using only facts stated in the passage. Keep limits, exceptions, and conditions. For example, "some locations require approval" does not mean "all locations require approval".
If the passage only points to another section or does not provide a complete answer, skip that question. Produce fewer than {n} pairs if needed. {language_note}Reply as JSON lines, one object per line:
{{"question": "...", "answer": "..."}}"""


VI_NOTE = """
Write both the questions and the answers in Vietnamese, including the full answer sentence. Keep proper names, product names, code identifiers and every number exactly as written in the passage. Translate common terms according to their meaning in context: in recruiting, "background screening" means "xác minh thông tin lý lịch"; in a complaint procedure, "appeal" means "kháng nghị".
Fixed translations: "promotion" = "thăng chức"; "contractor" = "nhà thầu"; "bullying" = "bắt nạt"; "non-US employees" = "nhân viên ngoài Hoa Kỳ"; "refresh grant" = "khoản cấp cổ phần bổ sung (refresh grant)"; "People Operations team member" = "thành viên nhóm People Operations"; "employment contract" = "hợp đồng lao động"; "work permit" = "giấy phép lao động".
Keep these in English exactly as written: team and department names, legal entity names (for example "GitLab IT BV"), acronyms (EBA, EPOS, OTE, SDN) and list names such as "Specially Designated Nationals"; add a short Vietnamese gloss in brackets only if the passage itself explains the term. Never translate word by word when the result is not natural Vietnamese."""
PROMPT_VERSION = "4"
PROMPT_VERSION_WITHOUT_HEADINGS = "2"
MIN_CHARS = 200  # shorter chunks are headings or link lists: no question can be answered from them


def usable(chunk):
    return not chunk.get("is_fabricated") and len(chunk["text"]) >= MIN_CHARS


def build_prompt(chunk, n=3, lang="en"):
    language_note = VI_NOTE.strip() + "\n" if lang == "vi" else ""
    heading_path = chunk.get("heading_path", [])
    heading_context = "\nApplicable section: " + " > ".join(heading_path) if heading_path else ""
    return PROMPT.format(cite=chunk["cite"], text=chunk["text"], n=n, language_note=language_note,
                         heading_context=heading_context)


def grounded(pair, chunk):
    """Every number in the answer must occur in the chunk (same rule the scorer uses); drops invented figures."""
    from .evaluate import _nums
    return _nums(pair["answer"]) <= _nums(chunk["text"])


VI_PLACES = {"Hà Lan": "Netherlands", "Ấn Độ": "India", "Hoa Kỳ": "United States", "Anh": "United Kingdom", "Đức": "Germany", "Pháp": "France", "Canada": "Canada", "Ireland": "Ireland"}
ENGLISH_NAME = re.compile(r"\b[A-Z][A-Za-z]{3,}\b")


def scope_ok(pair, chunk):
    """A question may only name a place, team or role that the passage or its section path writes down (the model invents scope otherwise)."""
    source = (chunk["text"] + " " + " ".join(chunk.get("heading_path", []))).casefold()
    q = pair["question"]
    for vi, en in VI_PLACES.items():
        if re.search(rf"\b{vi}\b", q) and en.casefold() not in source and not (en == "United Kingdom" and "uk" in source):
            return False
    words = q.split()
    return all(w.casefold() in source or w.casefold() == "gitlab" for w in ENGLISH_NAME.findall(" ".join(words[1:])))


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
        prompt_version = PROMPT_VERSION if c.get("heading_path") else PROMPT_VERSION_WITHOUT_HEADINGS
        for p in parse(c, r):
            if not grounded(p, c) or not scope_ok(p, c):
                continue
            qa.append({"qa_id": f"qa-g{i:05d}", "fact_id": None, "chunk_ids": [p["chunk_id"]], "question": p["question"],
                       "answer": p["answer"], "cites": [p["cite"]], "qtype": "paraphrase-vi" if lang == "vi" else "paraphrase",
                       "phrasing_group": f"{p['chunk_id']}-g{i}", "split": "train",
                       "generator": {"model": "llm", "prompt_ver": prompt_version},
                       "review": {"status": "pending", "reviewer": ""}})
            i += 1
    return qa
