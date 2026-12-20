"""A small TF-IDF vector store over the menu PDF.

data/menu.pdf is the source of truth. rag.py reads one chunk per dish from
it, gives each chunk a sparse {word: weight} vector, saves the result as
JSON, and answers queries by cosine similarity.

TF-IDF matches words that appear in the menu text. A synonym such as "hot"
for "spicy" only matches when the description contains that word.
"""

import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = ROOT / "data" / "menu.pdf"
INDEX_PATH = ROOT / "data" / "menu_index.json"

# Words with no menu meaning. Left in, they would make every dish look a
# little similar to every question.
STOPWORDS = frozenset(
    """
    a an the is are am be been it its this that these those there here
    i me my we our you your they them he she his her
    do does did have has had can could would should will shall may might must
    to of for in on at from with and or but as by about into than then so not no
    what which who whom whose when where why how
    any some all each every more most other such only own same too very just
    want need like please tell show list give find know eating eat
    food foods dish dishes menu menus item items something anything thing things
    today day days now current
    """.split()
)

TOKEN_RE = re.compile(r"[a-z0-9]+")
ITEM_RE = re.compile(r"^\s*(?P<name>.+?)\s+[—\-–]\s+(?P<price>Rp\s?[\d.]+)\s*$")
CATEGORIES = ("Makanan", "Minuman", "Camilan")


def tokenize(text: str) -> list[str]:
    """Lowercase words, minus stopwords and bare numbers."""
    return [
        t for t in TOKEN_RE.findall(text.lower())
        if t not in STOPWORDS and not t.isdigit()
    ]


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def extract_chunks(pdf_path: Path) -> list[dict]:
    """One chunk per dish: name, category, price, description.

    Each menu item is a line "Name — Rp price" followed by description lines
    until the next item or category heading.
    """
    from pypdf import PdfReader

    lines: list[str] = []
    for page in PdfReader(str(pdf_path)).pages:
        lines.extend((page.extract_text() or "").splitlines())

    chunks: list[dict] = []
    category = ""
    current: dict | None = None

    def finish() -> None:
        nonlocal current
        if current is not None:
            current["description"] = " ".join(current["description"]).strip()
            chunks.append(current)
            current = None

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line in CATEGORIES:
            finish()
            category = line
        elif m := ITEM_RE.match(line):
            finish()
            current = {
                "name": m.group("name").strip(),
                "category": category,
                "price": m.group("price").strip(),
                "description": [],
            }
        elif current is not None:
            current["description"].append(line)

    finish()
    return chunks


def _vector(tokens: list[str], idf: dict) -> dict[str, float]:
    """TF-IDF weights for tokens, L2-normalised."""
    tf: dict[str, float] = {}
    for word in tokens:
        tf[word] = tf.get(word, 0.0) + 1.0 / len(tokens)
    vec = {word: weight * idf[word] for word, weight in tf.items()}
    norm = math.sqrt(sum(w * w for w in vec.values())) or 1.0
    return {word: w / norm for word, w in vec.items()}


def build_index(pdf_path: Path = PDF_PATH) -> dict:
    """Build the index: chunks, vocabulary, idf, and one vector per chunk.

    A chunk's vector covers its name (counted twice, so a match on the dish's
    own name ranks higher) and its description. Price and category stay out
    of the vector, where they would only add noise.
    """
    chunks = extract_chunks(pdf_path)
    if not chunks:
        raise ValueError(f"no menu items found in {pdf_path}")

    per_chunk = [
        tokenize(f"{c['name']} {c['name']} {c['description']}") for c in chunks
    ]
    df: dict[str, int] = {}
    for tokens in per_chunk:
        for word in set(tokens):
            df[word] = df.get(word, 0) + 1

    n = len(chunks)
    idf = {word: math.log((1 + n) / (1 + count)) + 1.0 for word, count in df.items()}

    for chunk, tokens in zip(chunks, per_chunk):
        vec = _vector(tokens, idf)
        chunk["vector"] = {word: round(w, 4) for word, w in vec.items()}

    return {
        "sha256": sha256_of(pdf_path),
        "vocab": sorted(df),
        "idf": idf,
        "chunks": chunks,
    }


def save_index(index: dict, index_path: Path = INDEX_PATH) -> Path:
    index_path.parent.mkdir(parents=True, exist_ok=True)
    out = dict(index, idf={k: round(v, 4) for k, v in index["idf"].items()})
    index_path.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return index_path


def load_index(index_path: Path = INDEX_PATH) -> dict:
    return json.loads(index_path.read_text())


def ensure_index(
    pdf_path: Path = PDF_PATH,
    index_path: Path = INDEX_PATH,
    force: bool = False,
) -> dict:
    """Return the index, rebuilding it if missing, corrupt, or the PDF changed."""
    if not force and index_path.exists():
        try:
            index = load_index(index_path)
            if index.get("sha256") == sha256_of(pdf_path):
                return index
        except (json.JSONDecodeError, OSError):
            pass
    index = build_index(pdf_path)
    save_index(index, index_path)
    return index


def search(index: dict, query: str, top_k: int = 3) -> list[dict]:
    """Top_k dishes by cosine similarity. Words not in the menu are ignored."""
    tokens = [t for t in tokenize(query) if t in index["idf"]]
    if not tokens:
        return []

    qvec = _vector(tokens, index["idf"])
    scored = []
    for chunk in index["chunks"]:
        dvec = chunk["vector"]
        score = sum(w * dvec[word] for word, w in qvec.items() if word in dvec)
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "name": c["name"],
            "category": c["category"],
            "price": c["price"],
            "description": c["description"],
            "score": round(score, 4),
        }
        for score, c in scored[:top_k]
    ]


def list_items(index: dict) -> list[dict]:
    return [
        {"name": c["name"], "category": c["category"], "price": c["price"]}
        for c in index["chunks"]
    ]
