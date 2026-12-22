"""Build and load the library of texts.

Every passage is stored as one verse with its source and reference, so every
answer can show exactly where its words come from.

Sources (both public domain, from eBible.org):
- Brenton's English Septuagint (1851): the Old Testament, Septuagint canon.
- King James Version: the New Testament only. The Old Testament comes from
  the Septuagint, as the Orthodox Church reads it.
"""

import io
import json
import re
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .canon import BY_CODE, NT_CODES, OT_CODES

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LIBRARY_FILE = DATA_DIR / "library.jsonl"

SOURCES = {
    "Brenton Septuagint (1851)": {
        "url": "https://ebible.org/Scriptures/eng-Brenton_usfm.zip",
        "books": OT_CODES,
    },
    "King James Version": {
        "url": "https://ebible.org/Scriptures/eng-kjv2006_usfm.zip",
        "books": NT_CODES,
    },
}


@dataclass
class Passage:
    id: str  # e.g. "PSA 21:2"
    source: str
    book: str  # USFM code
    chapter: int
    verse: str  # a string: some verses are "12a" or ranges
    text: str

    @property
    def ref(self) -> str:
        return f"{BY_CODE[self.book].name} {self.chapter}:{self.verse}"


# --- USFM parsing ------------------------------------------------------------

# Notes and cross-references are editors' additions, not the text.
_NOTE = re.compile(r"\\(f|fe|x)\s.*?\\\1\*", re.S)
# Character markers whose words stay (added words, small caps, italics, ...).
_CHAR_MARK = re.compile(r"\\\+?[a-z]+\d?\*?")
_VERSE = re.compile(r"\\v\s+(\S+)\s*")


def _clean(text: str) -> str:
    text = _NOTE.sub(" ", text)
    # Word attributes: \w word|strong="G2532"\w*, and \+w ...\+w* nested inside
    # another marker, as in the words of Christ (\wj ... \wj*).
    text = re.sub(r"\\\+?w\s+([^|\\]*)\|[^\\]*\\\+?w\*", r"\1", text)
    text = _CHAR_MARK.sub("", text)
    return " ".join(text.split())


def parse_usfm(usfm: str, source: str):
    """Yield Passages from one USFM book."""
    m = re.search(r"^\\id\s+(\S+)", usfm, re.M)
    if not m:
        return
    book = m.group(1).upper()
    chapter = 0
    current = None  # (verse, [parts])

    def flush():
        if current and chapter:
            text = _clean(" ".join(current[1]))
            if text:
                yield Passage(f"{book} {chapter}:{current[0]}", source, book, chapter, current[0], text)

    for line in usfm.splitlines():
        line = line.strip()
        if line.startswith("\\c "):
            yield from flush()
            current = None
            chapter = int(re.match(r"\\c\s+(\d+)", line).group(1))
            continue
        if not chapter or line.startswith(("\\id", "\\h ", "\\toc", "\\mt", "\\ip", "\\im", "\\ib", "\\is")):
            continue
        pieces = _VERSE.split(line)
        # pieces = [before, v1, text1, v2, text2, ...]
        if pieces[0].strip() and current:
            current[1].append(re.sub(r"^\\[a-z]+\d?\s*", "", pieces[0]))
        for i in range(1, len(pieces), 2):
            yield from flush()
            current = (pieces[i], [pieces[i + 1]])
    yield from flush()


# --- Building and loading ----------------------------------------------------


def _download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "orthodox-companion/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def build(out: Path = LIBRARY_FILE, fetch=_download) -> dict:
    """Download the sources and write the library. Returns verse counts."""
    out.parent.mkdir(parents=True, exist_ok=True)
    counts = {}
    with out.open("w", encoding="utf-8") as f:
        for source, spec in SOURCES.items():
            z = zipfile.ZipFile(io.BytesIO(fetch(spec["url"])))
            n = 0
            for name in sorted(z.namelist()):
                if not name.endswith(".usfm"):
                    continue
                usfm = z.read(name).decode("utf-8-sig")
                m = re.search(r"^\\id\s+(\S+)", usfm, re.M)
                if not m or m.group(1).upper() not in spec["books"]:
                    continue
                for p in parse_usfm(usfm, source):
                    f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
                    n += 1
            counts[source] = n
    return counts


def load(path: Path = LIBRARY_FILE) -> list:
    if not path.exists():
        raise FileNotFoundError(
            f"No library at {path}. Build it first: python -m orthodox_companion build-library"
        )
    with path.open(encoding="utf-8") as f:
        return [Passage(**json.loads(line)) for line in f]
