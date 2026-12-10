"""Cleaning (FR-04) and sensitivity split (FR-05)."""
import re

from . import cite

MIN_CHARS = 20


def normalize(text):
    m = re.match(r"^(---|\+\+\+)\n(.*?)\n\1(?:\n|$)", text, flags=re.S)  # hugo front matter: keep only the page title
    if m:
        t = re.search(r"^title:\s*[\"']?(.*?)[\"']?\s*$", m.group(2), flags=re.M)
        text = (t.group(1) + "\n" if t else "") + text[m.end():]
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\{\{[<%].*?[>%]\}\}", "", text, flags=re.S)  # hugo shortcodes
    text = text.replace(" ", " ").replace("’", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def clean(chunks):
    """Returns (kept, report). Chunks keep their order; ids are assigned after cleaning."""
    report = {"input": 0, "dropped_short": 0, "dropped_duplicate": 0, "kept": 0}
    seen, kept, counter = set(), [], {}
    for c in chunks:
        report["input"] += 1
        c = dict(c, text=normalize(c["text"]))
        if len(c["text"]) < MIN_CHARS:
            report["dropped_short"] += 1
            continue
        h = cite.content_hash(c["text"].lower())
        if h in seen:  # exact duplicate (after normalizing) of an earlier chunk
            report["dropped_duplicate"] += 1
            continue
        seen.add(h)
        key = (c["doc_id"], c["loc"])
        counter[key] = counter.get(key, 0) + 1
        c["chunk_id"] = cite.chunk_id(c["doc_id"], c["loc"], counter[key])
        c["content_hash"] = h
        c["status"] = "sensitive" if c["sensitive"] else "clean"
        kept.append(c)
    report["kept"] = len(kept)
    # ponytail: contradictions (FR-04) are not auto-detected; reviewer flags them by hand using the report
    return kept, report
