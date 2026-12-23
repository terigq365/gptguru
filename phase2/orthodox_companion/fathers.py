"""The Fathers: St John Chrysostom's homilies on the New Testament.

Source: the Nicene and Post-Nicene Fathers, First Series (ed. Philip Schaff),
volumes 10-14, public domain, as plain text from the Christian Classics
Ethereal Library (ccel.org): the Oxford "Library of the Fathers" translations,
revised for the American edition of 1888-89.

Only Chrysostom's own words go into the library. Left out:
- the editors' prefaces, title pages and indexes;
- every footnote (each homily's notes follow a horizontal rule) and the note
  numbers in the text, such as [15];
- the editors' notes in the text, in parentheses or square brackets: scripture
  references, Revised Version readings, notes on the Greek manuscripts.
  Words the translators supplied stay, in their brackets;
- the reference label at the head of a homily, such as "Acts I. 1, 2", and the
  section numbers ("2.", "3.") at the start of paragraphs, which are the
  edition's, not his. Section numbers are kept as part of the citation.
- the Commentary on Galatians, which is laid out in chapters, not homilies;
  it is not parsed yet.

A few homilies in this text have lost their heading and run on inside the one
before (Homilies on Matthew 53, 54, 58 and 79; on Acts 49). Every homily ends
with a doxology ending in "Amen.", so the text is split there, and the split is
accepted only when the number of hidden homilies is exactly the gap in the
numbering. Anything that cannot be placed with certainty is left out rather
than given a citation that might be wrong.
"""

import json
import re
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FATHERS_FILE = DATA_DIR / "fathers.jsonl"

FATHER = "St John Chrysostom"
SOURCE = "Nicene and Post-Nicene Fathers"
URL = "https://ccel.org/ccel/s/schaff/{vol}/cache/{vol}.txt"

# Each volume's works, in order. A new work starts at each "Homily I.".
VOLUMES = {
    "npnf110": [("CHR-MAT", "Homilies on Matthew")],
    "npnf111": [("CHR-ACT", "Homilies on Acts"), ("CHR-ROM", "Homilies on Romans")],
    "npnf112": [("CHR-1CO", "Homilies on 1 Corinthians"), ("CHR-2CO", "Homilies on 2 Corinthians")],
    "npnf113": [
        ("CHR-EPH", "Homilies on Ephesians"),
        ("CHR-PHP", "Homilies on Philippians"),
        ("CHR-COL", "Homilies on Colossians"),
        ("CHR-1TH", "Homilies on 1 Thessalonians"),
        ("CHR-2TH", "Homilies on 2 Thessalonians"),
        ("CHR-1TI", "Homilies on 1 Timothy"),
        ("CHR-2TI", "Homilies on 2 Timothy"),
        ("CHR-TIT", "Homilies on Titus"),
        ("CHR-PHM", "Homilies on Philemon"),
    ],
    "npnf114": [("CHR-JHN", "Homilies on John"), ("CHR-HEB", "Homilies on Hebrews")],
}
WORKS = {code: title for works in VOLUMES.values() for code, title in works}
# The other Fathers' works (built by classics.py), cited with their own names.
AUTHORS = {"ATH-INC": "St Athanasius the Great", "BAS-SPI": "St Basil the Great", "GRE-OR": "St Gregory the Theologian"}
WORKS.update({"ATH-INC": "On the Incarnation", "BAS-SPI": "On the Holy Spirit", "GRE-OR": "Oration"})

# How many homilies each work has in the standard editions: a check that
# nothing was lost or double counted.
EXPECTED = {
    "CHR-MAT": 90, "CHR-ACT": 55, "CHR-ROM": 32, "CHR-1CO": 44, "CHR-2CO": 30,
    "CHR-EPH": 24, "CHR-PHP": 15, "CHR-COL": 12, "CHR-1TH": 11, "CHR-2TH": 5,
    "CHR-1TI": 18, "CHR-2TI": 10, "CHR-TIT": 6, "CHR-PHM": 3, "CHR-JHN": 88, "CHR-HEB": 34,
}


@dataclass
class FatherPassage:
    id: str  # e.g. "CHR-MAT 51:3.2": homily 51, section 3, paragraph 2 (section 0: none printed)
    source: str
    book: str  # the work's code
    chapter: int  # the homily
    verse: str  # "section.paragraph"
    text: str

    @property
    def section(self) -> int:
        return int(self.verse.split(".")[0])

    @property
    def ref(self) -> str:
        # Section 0: the edition prints no section number that is certain here
        # (none in this homily, or one skipped or misprinted): cite the homily.
        where = f"{self.chapter}.{self.section}" if self.section else f"{self.chapter}"
        return f"{AUTHORS.get(self.book, FATHER)}, {WORKS[self.book]} {where}"


# Homilies that lost their heading in this text, placed by hand. Each seam is
# the first words of the hidden homily's first paragraph after its verse line.
# They were found with New Advent's copy of the same translation
# (newadvent.org/fathers/2001NN.htm) and accepted only where, in this text,
# the paragraph before the seam ends as New Advent ends the homily before, the
# paragraph after begins as New Advent begins the next, and each homily has as
# many paragraphs as New Advent gives it. Homilies on Matthew 57-58 and 78-79
# fail these tests (the text runs on in a different order) and stay out.
SEAMS = {
    ("CHR-MAT", 52): [
        (53, "Both above, when going to do this miracle, He first healed them"),
        (54, "Wherefore hath he mentioned the founder of the city?"),
    ],
}

_HEAD = re.compile(r"^\s*Homily ([IVXLC]+)\.(?:\s*\[\d+\])?\s*$")
_RULE = re.compile(r"^\s*_{20,}\s*$")
_NOTE_MARK = re.compile(r"\s*\[\d+\]")
# Section numbers: "2. " in some volumes, "[2.] " in others.
_SECTION = re.compile(r"^\[?(\d{1,2})\.\]?\s+(?=\S)")
_MID_SECTION = re.compile(r"\s(?=\[\d{1,2}\.\]\s)")
# The label at a homily's head: "Acts I. 1, 2", "1 Cor. i. 1-3",
# "Chapter I. Verses 1-2", "Hebrews i. 1, 2", "Preface.", "Argument."
_LABEL = re.compile(
    r"^(?:[1-3]\s)?[A-Z][a-z]+\.?\s+[IVXLCivxlc]+\.\s*(?:Verses?\s*)?[\d,\s\-–;]*(?:[IVXLCivxlc]+\.\s*[\d,\s\-–]*)*\.?$"
)
_AMEN = re.compile(r"\bAmen\.?[\"”']?\s*$")
# Inside paragraphs, the editors added scripture references, "(John xiv. 12)",
# and notes on the Greek manuscripts, "(so Field from the mss.: ...)". Both go.
# Chrysostom's own asides in parentheses, "(so to speak)", stay.
_BOOKISH = r"(?:[1-3]\s?)?(?:[A-Z][a-z]+|Ib|ib|Ibid|ibid)\.?"
_REF_PAREN = re.compile(
    r"\(\s*(?:" + _BOOKISH + r"\s*)?(?:ch\.\s*)?[ivxlcIVXLC]+\.?\s*\d[^()]*\)"
    r"|\(\s*(?:ib|ibid|Ib|Ibid)\.?\s*[\d\s,.\-–]*\)"
    r"|\(\s*[a-h]\s*\)"
)
_EDITOR = re.compile(
    r"\bmss?\.|\bMSS\b|\bField\b|\bEdd?\.|\bVulg\b|\bSav\.|\bBen\.|\bMorel|\bComp\.|\bcf\.|"
    r"\bp\.\s?\d|§|\bHom\.\s|\bA\.\s?V\.|\bR\.\s?V\.|\bcod\.|\bOld text|\bmod\. text|\bPlato\b|\bRep\.\s"
)
_PAREN = re.compile(r"\s*\([^()]*\)")
# Square brackets mark words the English edition added. Words the translators
# supplied ("[the brethren]", or the verse being commented on, "["Men and
# brethren," etc.]", or a gloss, "quick [i.e. living]") stay, bracketed, so
# they always show as added. The editors' notes go: Revised Version readings,
# references, alternative renderings ("[or, ...]") and remarks ("[Perhaps ...]").
_BRACKET = re.compile(r"\s*\[[^\[\]]*\]")
_EDITOR_BRACKET = re.compile(
    r"R\.\s?V|A\.\s?V|\bcomp\.|\bcf\.|\bPerhaps\b"
    r"|\b(?:c|ch|ver)\.\s*[ivxlc\d]|\b[A-Z][a-z]{1,6}\.\s+[ivxlc]+\.\s*\d|\bsc\.|\bor,|\bmss?\.|\bEdd?\.|\bSav\.|\bBen\."
)


def _strip_editors(p: str) -> str:
    p = _REF_PAREN.sub("", p)
    p = re.sub(r"\s*\bcf\.\s[^()]{0,40}\)", "", p)  # a stray note left half-open
    p = _PAREN.sub(lambda m: "" if _EDITOR.search(m.group(0)) else m.group(0), p)
    p = _BRACKET.sub(lambda m: "" if _EDITOR_BRACKET.search(m.group(0).strip()) else m.group(0), p)
    return re.sub(r"\s+([,.;:?!])", r"\1", re.sub(r"\s{2,}", " ", p)).strip()


def _roman(s: str) -> int:
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    total = 0
    for a, b in zip(s, s[1:] + " "):
        total += -v[a] if b != " " and v[b] > v[a] else v[a]
    return total


def _paragraphs(lines: list) -> list:
    paras, cur = [], []
    for line in lines:
        if line.strip():
            cur.append(line.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    out = []
    for p in paras:
        p = re.sub(r"\s+", " ", _NOTE_MARK.sub("", p)).strip()
        out += _MID_SECTION.split(p)  # a section that starts mid-paragraph
    return out


def _next_section(paras: list, p: str):
    """The section number printed after paragraph p, or None."""
    after = paras[paras.index(p) + 1 :]
    return next((int(m.group(1)) for q in after for m in [_SECTION.match(q)] if m), None)


def parse_volume(text: str, vol: str, report: list) -> list:
    """Passages of one volume. Problems found are added to report."""
    works = VOLUMES[vol]
    lines = text.split("\n")
    end = next(i for i, l in enumerate(lines) if l.strip() == "Indexes")
    heads = [(i, _roman(m.group(1))) for i, l in enumerate(lines[:end]) for m in [_HEAD.match(l)] if m]

    # Bodies by work and homily number: the text from the heading to the
    # first rule after it (the footnotes come after the rule).
    homilies = []  # (code, number, paragraphs)
    w, prev = -1, 0
    for k, (i, n) in enumerate(heads):
        if n == 1:
            w += 1
            prev = 0
        nxt = heads[k + 1][0] if k + 1 < len(heads) else end
        stop = next((j for j in range(i + 1, nxt) if _RULE.match(lines[j])), nxt)
        paras = _paragraphs(lines[i + 1 : stop])
        code = works[w][0]
        gap = n - prev - 1  # homilies with no heading, hidden in the one before
        seams = SEAMS.get((code, prev), []) if homilies else []
        if gap and seams and [h for h, _ in seams] == list(range(prev + 1, n)):
            last_code, last_n, last_paras = homilies.pop()
            cuts = [[i for i, p in enumerate(last_paras) if p.startswith(start)] for _, start in seams]
            if all(len(c) == 1 for c in cuts) and [c[0] for c in cuts] == sorted(c[0] for c in cuts):
                bounds = [0] + [c[0] for c in cuts] + [len(last_paras)]
                for j, h in enumerate([last_n] + [h for h, _ in seams]):
                    homilies.append((last_code, h, last_paras[bounds[j] : bounds[j + 1]]))
            else:
                report.append(f"{WORKS[code]} {last_n}: a seam was not found exactly once; {last_n}-{n - 1} left out")
        elif gap and homilies:
            last_code, last_n, last_paras = homilies.pop()
            parts, cur = [], []
            for p in last_paras:
                cur.append(p)
                if _AMEN.search(p):
                    parts.append(cur)
                    cur = []
            if cur:
                parts.append(cur)
            if len(parts) == gap + 1:
                for j, part in enumerate(parts):
                    homilies.append((last_code, last_n + j, part))
            else:
                report.append(
                    f"{WORKS[code]} {last_n}-{n - 1}: could not split safely "
                    f"({len(parts)} parts for {gap + 1} homilies); left out"
                )
        elif gap:
            report.append(f"{WORKS[code]}: numbering starts at {n}")
        homilies.append((code, n, paras))
        prev = n
    if w + 1 != len(works):
        report.append(f"{vol}: found {w + 1} works, expected {len(works)}")

    out = []
    for code, n, paras in homilies:
        marked = any(_SECTION.match(p) for p in paras)
        section, count, kept, ok = (1 if marked else 0), 0, [], True
        unsure, skipped = False, set()  # sections whose number is not certain
        for p in paras:
            if _LABEL.match(p) or p in ("Preface.", "Argument."):
                continue
            m = _SECTION.match(p) if marked else None
            if m:
                num = int(m.group(1))
                if num == section:
                    p = p[m.end():]  # the same number printed again: same section
                elif num < section and _next_section(paras, p) == section + 1:
                    # A misprint: the run goes on (7, [5.], 8). The words are
                    # his, the number is not certain: cited by homily alone.
                    report.append(f"{WORKS[code]} {n}: section number {num} misprinted after {section}; cited by homily alone")
                    p = p[m.end():]
                    unsure = True
                elif num < section:
                    # Numbering ran backward: another homily is hidden here.
                    report.append(f"{WORKS[code]} {n}: section {num} after {section}; left out")
                    ok = False
                    break
                else:
                    if num > section + 1:
                        # A number is skipped (3, 5): the text of 4 stands
                        # somewhere under 3, so neither can be told apart.
                        report.append(f"{WORKS[code]} {n}: section {section} runs on to {num}; cited by homily alone")
                        skipped.add(section)
                    section, count, unsure = num, 0, False
                    p = p[m.end():]
            p = _strip_editors(p)
            if len(p.split()) < 3:
                continue
            count += 1
            kept.append((section, count, unsure, p))
        loose = 0
        for section, count, unsure, p in kept if ok else []:
            if unsure or section in skipped:
                loose += 1
                section, count = 0, loose
            out.append(FatherPassage(f"{code} {n}:{section}.{count}", SOURCE, code, n, f"{section}.{count}", p))
    return out


def clip(text: str, n: int = 350) -> str:
    """A long passage goes to the model cut short; quotes are checked on the whole text."""
    w = text.split(" ")
    return " ".join(w[:n]) + " [continues]" if len(w) > n else text


def web_rows(passages: list) -> dict:
    """The page's copy: web/fathers.json."""
    return {"father": FATHER, "authors": AUTHORS, "source": SOURCE, "works": WORKS,
            "rows": [[p.id, p.text] for p in passages]}


def counts(passages: list) -> dict:
    seen = {}
    for p in passages:
        seen.setdefault(p.book, set()).add(p.chapter)
    return seen


def build(src_dir: Path = None, out: Path = FATHERS_FILE, fetch=None) -> list:
    """Parse the five volumes (from src_dir, or downloaded) into fathers.jsonl."""
    report, passages = [], []
    for vol in VOLUMES:
        if src_dir:
            text = (Path(src_dir) / f"{vol}.txt").read_text(encoding="utf-8")
        else:
            fetch = fetch or (lambda u: urllib.request.urlopen(u, timeout=120).read())
            text = fetch(URL.format(vol=vol)).decode("utf-8")
        if "Rights: Public Domain" not in text[:2000]:
            raise SystemExit(f"{vol}: the file does not say it is public domain; stopping.")
        passages += parse_volume(text, vol, report)
    have = counts(passages)
    for code, n in EXPECTED.items():
        got = have.get(code, set())
        missing = sorted(set(range(1, n + 1)) - got)
        if missing:
            report.append(f"{WORKS[code]}: homilies missing: {missing}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for p in passages:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
    return report


def load(path: Path = FATHERS_FILE) -> list:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [FatherPassage(**json.loads(line)) for line in f]
