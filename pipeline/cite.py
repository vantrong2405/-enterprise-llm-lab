"""Citation format and chunk ids. Grammar is fixed in docs 14 (D-14); do not change without a new decision."""
import hashlib
import re
import unicodedata

TYPES = ("md", "pdf", "tbl", "db")
DOC_ID = re.compile(r"^[a-z0-9.-]{2,40}$")
_LOC = {
    "md": re.compile(r"^[a-z0-9-]+$"),
    "pdf": re.compile(r"^p[1-9][0-9]*$"),
    "tbl": re.compile(r"^k=[A-Za-z0-9_.:-]+$"),
    "db": re.compile(r"^k=[A-Za-z0-9_.:-]+$"),
}
CITE = re.compile(r"\[(md|pdf|tbl|db):([a-z0-9.-]{2,40})#([^\]\s]+)\]")


def slug(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "section"


def key_loc(key):
    """Table/db record key -> loc. Characters outside the grammar become '_'."""
    folded = unicodedata.normalize("NFKD", str(key).replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
    return "k=" + re.sub(r"[^A-Za-z0-9_.:-]", "_", folded)


def make(type_, doc_id, loc):
    if type_ not in TYPES or not DOC_ID.match(doc_id) or not _LOC[type_].match(loc):
        raise ValueError(f"bad citation parts: {type_!r} {doc_id!r} {loc!r}")
    return f"[{type_}:{doc_id}#{loc}]"


def parse(text):
    """All valid citations in a text, as (type, doc_id, loc)."""
    return [(t, d, l) for t, d, l in CITE.findall(text) if _LOC[t].match(l)]


def chunk_id(doc_id, loc, n):
    return f"{doc_id}:{loc}:{n:02d}"


def content_hash(text):
    return hashlib.sha1(text.encode()).hexdigest()[:8]
