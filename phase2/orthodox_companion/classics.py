"""The Fathers' dogmatic classics on the Holy Trinity and the Incarnation.

  St Athanasius the Great, On the Incarnation of the Word (NPNF II, vol. 4)
  St Basil the Great, On the Holy Spirit (NPNF II, vol. 8)
  St Gregory the Theologian, the five Theological Orations, Orations 27-31
  (NPNF II, vol. 7)

From the CCEL plain text of the Nicene and Post-Nicene Fathers, Second
Series, each volume marked "Rights: Public Domain". The same rules as for St
John Chrysostom: only the Father's own words; the editors' chapter summaries
and every footnote are left out, and editors' notes in the text are removed
by the same rules (fathers._strip_editors). Each work is taken between its
own heading and its closing words, and the build stops unless every chapter
and section the work is known to have is found, once, in order.

Passages carry the Father's own numbering:
  ATH-INC 54:3.1  On the Incarnation, chapter 54, section 3 (paragraph 1)
  BAS-SPI 18:45.1 On the Holy Spirit, chapter 18, section 45
  GRE-OR 31:8.1   Oration 31, section 8
"""

import json
import re
import urllib.request
from dataclasses import asdict
from pathlib import Path

from .fathers import AUTHORS, WORKS, FatherPassage, SOURCE, _NOTE_MARK, _RULE, _roman, _strip_editors

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CLASSICS_FILE = DATA_DIR / "classics.jsonl"
URL = "https://ccel.org/ccel/s/schaff/{vol}/cache/{vol}.txt"

# What each work is known to have: the build checks it all.
EXPECTED = {
    "ATH-INC": {"chapters": 57},
    "BAS-SPI": {"chapters": 30, "sections": 79},
    "GRE-OR": {"sections": {27: 9, 28: 31, 29: 21, 30: 21, 31: 33}},
}
# A section number the edition leaves out (New Advent's copy of the same
# translation leaves it out too). Oration 29.18 is, by common citation, the
# passage "What is lofty you are to apply to the Godhead...", but that is not
# checked here against the Greek, so the section is LEFT OUT: its paragraph
# is found by these words and dropped, so that it is never cited as 17.
SEAMS = {("GRE-OR", 29, 18): "But in opposition to all these, do you reckon up for me the expressions"}
# The translators' Greek words, alternative renderings and notes left in the
# text, removed exactly as printed; the build stops unless each is found as
# many times as listed. Everything else in brackets is the Father's own aside
# or a word the translator supplied, and stays.
GLOSSES = {
    "BAS-SPI": {" (dia)": 5, " (en)": 3, " (ek)": 1, " (di' ou)": 1, " [lxx., known]": 1,
                ' (or "standing again" Grk. anastasis)': 1, " [or by]": 1, " [or in]": 1, " [or by,]": 1},
}
ORDINALS = {"First": 27, "Second": 28, "Third": 29, "Fourth": 30, "Fifth": 31}


def _lines(text: str, start: str, end: str) -> list:
    """The work's lines: from its heading to the last line of its closing words."""
    lines = text.split("\n")
    s = [i for i, l in enumerate(lines) if l.strip() == start]
    if len(s) != 1:
        raise ValueError(f"heading {start!r} found {len(s)} times")
    # The closing words may run over a line break: read the last few lines as one.
    tail = lambda i: re.sub(r"\s+", " ", " ".join(x.strip() for x in lines[max(0, i - 3) : i + 1]))
    e = next((i for i in range(s[0], len(lines)) if lines[i].strip() and tail(i).endswith(end)), None)
    if e is None:
        raise ValueError(f"closing words {end!r} not found")
    return lines[s[0] : e + 1]


def _paragraphs(lines: list) -> list:
    """Paragraphs of the work's own text; footnote blocks (between rules) are left out."""
    paras, cur, in_notes = [], [], False
    for line in lines + [""]:
        if _RULE.match(line):
            if cur:
                paras.append(" ".join(cur))
                cur = []
            in_notes = False
            continue
        if not line.strip():
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        if not cur and re.match(r"^\s*\[\d+\]", line):
            in_notes = True  # a footnote block runs to the next rule
        if not in_notes:
            cur.append(line.strip())
    return [re.sub(r"\s+", " ", _NOTE_MARK.sub("", p)).strip() for p in paras]


def _split_at(p: str, num: str):
    """Split a paragraph where the next section number starts mid-paragraph."""
    m = re.search(r"(?<=[.?!:;\"'’”\])]) " + re.escape(num) + r"\.\s+(?=[A-Z\"'‘“(\[])", p)
    return (p[: m.start()].rstrip(), p[m.end() :]) if m else None


_GLOSS_SEEN = {}
LEFT_OUT = []  # sections left out, with why


def _emit(out, code, chapter, section, paras):
    for k, t in enumerate(paras, 1):
        t = _strip_editors(t)
        for g in GLOSSES.get(code, {}):
            if g in t:
                _GLOSS_SEEN[(code, g)] = _GLOSS_SEEN.get((code, g), 0) + t.count(g)
                t = t.replace(g, "")
        if t:
            out.append(FatherPassage(f"{code} {chapter}:{section}.{k}", SOURCE, code, chapter, f"{section}.{k}", t))


def parse_athanasius(text: str) -> list:
    lines = _lines(text, "On the Incarnation of the Word.", "and might and glory for ever and ever. Amen.")
    out, chapter, section, cur, seen = [], 0, 0, [], []
    for p in _paragraphs(lines[1:]):
        m = re.match(r"^§(\d+)\.", p)
        if m:  # the editor's summary of the chapter: not his words
            if cur:
                _emit(out, "ATH-INC", chapter, section, cur)
            chapter, section, cur = int(m.group(1)), 1, []
            seen.append(chapter)
            continue
        if not chapter:
            continue
        while True:
            cut = _split_at(p, str(section + 1))
            if not cut:
                break
            if cut[0]:
                cur.append(cut[0])
            _emit(out, "ATH-INC", chapter, section, cur)
            section, cur, p = section + 1, [], cut[1]
        cur.append(p)
    _emit(out, "ATH-INC", chapter, section, cur)
    if seen != list(range(1, EXPECTED["ATH-INC"]["chapters"] + 1)):
        raise ValueError(f"On the Incarnation: chapters found {seen}")
    return out


def parse_basil(text: str) -> list:
    lines = _lines(text, "THE BOOK OF SAINT BASIL ON THE SPIRIT.", "according to the knowledge supplied to the worthy by the Holy Spirit. Amen.")
    out, chapter, section, cur, chapters, summary = [], 0, 0, [], [], False
    for p in _paragraphs(lines[1:]):
        m = re.match(r"^Chapter ([IVXL]+)\.$", p)
        if m:
            chapter, summary = _roman(m.group(1)), True
            chapters.append(chapter)
            continue
        if summary:  # the editor's summary under the chapter heading
            summary = False
            continue
        if not chapter:
            continue  # the editor's preface
        m = re.match(r"^(\d+)\.\s+", p)
        if m and int(m.group(1)) == section + 1:
            if cur:
                _emit(out, "BAS-SPI", prev_chapter, section, cur)
            section, cur, prev_chapter, p = section + 1, [], chapter, p[m.end() :]
        elif m:
            raise ValueError(f"On the Holy Spirit: section {m.group(1)} after {section}")
        cut = _split_at(p, str(section + 1))
        if cut:
            raise ValueError(f"On the Holy Spirit: section {section + 1} starts mid-paragraph")
        cur.append(p)
    _emit(out, "BAS-SPI", prev_chapter, section, cur)
    if chapters != list(range(1, EXPECTED["BAS-SPI"]["chapters"] + 1)) or section != EXPECTED["BAS-SPI"]["sections"]:
        raise ValueError(f"On the Holy Spirit: chapters {chapters}, last section {section}")
    return out


def _to_roman(n: int) -> str:
    out = ""
    for v, s in ((50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def parse_gregory(text: str) -> list:
    lines = _lines(text, "Oration XXVII.", "the One Godhead and Power. To Him belongs all glory and honour and might for ever and ever. Amen.")
    out, oration, section, cur, found, heading, skipping = [], 0, 0, [], {}, False, False
    for p in _paragraphs(lines):
        m = re.match(r"^The (First|Second|Third|Fourth|Fifth) Theological Oration", p)
        if m or re.match(r"^Oration XX[VIX]+\.$|^Oration XXX\.$", p):
            if m:
                if cur:
                    _emit(out, "GRE-OR", oration, section, cur)
                oration, section, cur, heading = ORDINALS[m.group(1)], 0, [], True
            continue
        seam = SEAMS.get(("GRE-OR", oration, section + 1))
        if seam and p.startswith(seam):
            assert "What is lofty you are to apply to the Godhead" in p
            _emit(out, "GRE-OR", oration, section, cur)
            section, cur = section + 1, []
            found[oration] = section
            LEFT_OUT.append(f"Oration {oration}.{section}: its number is not printed in this edition")
            skipping = True
            continue
        if skipping and not re.match(r"^([IVXL]+)\.\s+", p):
            continue  # the rest of a left-out section
        skipping = False
        m = re.match(r"^([IVXL]+)\.\s+", p)
        if m and _roman(m.group(1)) == section + 1:
            if cur:
                _emit(out, "GRE-OR", oration, section, cur)
            section, cur, heading, p = section + 1, [], False, p[m.end() :]
            found[oration] = section
        elif heading or not oration:
            continue  # the oration's subtitle
        elif m:
            raise ValueError(f"Oration {oration}: section {m.group(1)} after {section}")
        while True:
            cut = _split_at(p, _to_roman(section + 1))
            if not cut:
                break
            if cut[0]:
                cur.append(cut[0])
            _emit(out, "GRE-OR", oration, section, cur)
            section, cur, p = section + 1, [], cut[1]
            found[oration] = section
        cur.append(p)
    _emit(out, "GRE-OR", oration, section, cur)
    if found != EXPECTED["GRE-OR"]["sections"]:
        raise ValueError(f"Theological Orations: sections found {found}")
    return out


PARSERS = [("npnf204", parse_athanasius), ("npnf208", parse_basil), ("npnf207", parse_gregory)]


def build(src_dir: Path = None, out: Path = CLASSICS_FILE, fetch=None) -> list:
    """Parse the three volumes (from src_dir, or downloaded) into classics.jsonl."""
    passages = []
    LEFT_OUT.clear()
    for vol, parse in PARSERS:
        if src_dir:
            text = (Path(src_dir) / f"{vol}.txt").read_text(encoding="utf-8")
        else:
            text = (fetch or (lambda u: urllib.request.urlopen(u).read().decode("utf-8")))(URL.format(vol=vol))
        if "Rights: Public Domain" not in text[:3000]:
            raise ValueError(f"{vol}: not marked public domain; not used")
        _GLOSS_SEEN.clear()
        got = parse(text)
        code = got[0].book
        for g, n in GLOSSES.get(code, {}).items():
            if _GLOSS_SEEN.get((code, g), 0) != n:
                raise ValueError(f"{code}: {g!r} found {_GLOSS_SEEN.get((code, g), 0)} times, listed {n}")
        passages += got
        print(f"{WORKS[got[0].book]} ({AUTHORS[got[0].book]}): {len(got)} passages")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for p in passages:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
    for line in LEFT_OUT:
        print("Left out:", line)
    print(f"{len(passages)} passages; written to {out}")
    return passages


def load(path: Path = CLASSICS_FILE) -> list:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [FatherPassage(**json.loads(line)) for line in f]
