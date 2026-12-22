"""Find passages for a question.

Two ways in:
- A reference in the question ("Psalm 22:1", "John 3:16") is looked up
  directly. Psalm numbers in the Hebrew/English style are also mapped to the
  Septuagint numbering the library uses.
- Everything else is found by word search (BM25) over the verses.
"""

import math
import re
from collections import Counter, defaultdict

from .canon import BOOKS, book_code, hebrew_to_lxx_psalm

_WORD = re.compile(r"[a-z]+")

# Common words that carry no meaning for search, including the archaic forms
# in Brenton and the KJV.
STOP = set(
    """a an the and or but if of to in on at by for with from as is are was were be been being
    it its this that these those i me my we our you your he him his she her they them their
    not no so do does did done have has had shall will would should can could may might must
    what which who whom whose when where why how all any some there then than also unto upon
    thou thee thy thine ye hath doth art saith shalt wilt didst hast unto about into out up""".split()
)


def tokens(text: str) -> list:
    return [w for w in _WORD.findall(text.lower()) if w not in STOP and len(w) > 1]


class Index:
    def __init__(self, passages, k1: float = 1.4, b: float = 0.75):
        self.passages = passages
        self.by_id = {p.id: p for p in passages}
        self.position = {p.id: i for i, p in enumerate(passages)}  # library order
        self.by_chapter = defaultdict(list)
        for p in passages:
            self.by_chapter[(p.book, p.chapter)].append(p)
        self.k1, self.b = k1, b
        self.docs = [Counter(tokens(p.text)) for p in passages]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / max(len(self.lens), 1)
        df = Counter()
        self.postings = defaultdict(list)
        for i, d in enumerate(self.docs):
            for w in d:
                df[w] += 1
                self.postings[w].append(i)
        n = len(passages)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def search(self, query: str, k: int = 12) -> list:
        scores = defaultdict(float)
        for w in set(tokens(query)):
            idf = self.idf.get(w)
            if idf is None:
                continue
            for i in self.postings[w]:
                tf = self.docs[i][w]
                norm = tf + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg)
                scores[i] += idf * tf * (self.k1 + 1) / norm
        best = sorted(scores, key=lambda i: (-scores[i], i))[:k]  # ties: library order
        return [self.passages[i] for i in best]

    def chapter(self, book: str, chapter: int) -> list:
        return self.by_chapter.get((book, chapter), [])


# "Psalm 22:1", "Ps 22, verse 1", "John 3:16-18", "1 Cor 13"
_BOOK_NAMES = sorted(
    {n for b in BOOKS for n in (b.name, *b.aliases)}, key=len, reverse=True
)
_REF = re.compile(
    r"\b(" + "|".join(re.escape(n) for n in _BOOK_NAMES) + r")\.?\s+(\d{1,3})"
    r"(?:\s*(?::|,\s*verses?|\s+verses?|\.)\s*(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?)?",
    re.I,
)


_LXX_NAMED = re.compile(r"\bLXX\b|septuagint|\bgreek\b|\borthodox numbering", re.I)
_HEBREW_NAMED = re.compile(r"\bhebrew\b|masoretic|\b(KJV|NIV|ESV|NRSV|NKJV|RSV)\b|english (numbering|bibles?)", re.I)


def find_references(question: str) -> list:
    """References named in a question, as (book, chapter, first, last, note)."""
    out = []
    for m in _REF.finditer(question):
        code = book_code(m.group(1))
        if not code:
            continue
        chap = int(m.group(2))
        first = int(m.group(3)) if m.group(3) else None
        last = int(m.group(4)) if m.group(4) else first
        if code == "PSA" and 1 <= chap <= 150 and not _LXX_NAMED.search(question):
            lxx = hebrew_to_lxx_psalm(chap)
            if lxx != [chap]:
                mapped = " and ".join(map(str, lxx))
                if _HEBREW_NAMED.search(question):
                    note = (
                        f"Psalm {chap} in Hebrew/English numbering is Psalm {mapped} in the "
                        f"Septuagint. Verse numbers may also differ by one, because the "
                        f"Septuagint counts the psalm's title as verse 1."
                    )
                else:
                    # The question does not say which numbering it uses. The Orthodox
                    # Church numbers the Psalms as the Septuagint does, most English
                    # Bibles as the Hebrew does: bring in both and say so.
                    note = (
                        f"Psalm {chap} could mean two different psalms. In the Septuagint "
                        f"numbering the Orthodox Church uses, it is Psalm {chap}. In the "
                        f"Hebrew numbering of most English Bibles, it is Psalm {mapped} in the "
                        f"Septuagint. Verse numbers may also differ by one, because the "
                        f"Septuagint counts the psalm's title as verse 1."
                    )
                    out.append(("PSA", chap, first, last, note))
                for c in lxx:
                    if not any(r[0] == "PSA" and r[1] == c and r[4] == note for r in out):
                        out.append(("PSA", c, None, None, note))
                continue
        out.append((code, chap, first, last, None))
    return out


def lookup(index: Index, question: str):
    """Passages for the references in a question, and any numbering notes."""
    passages, notes = [], []
    for book, chap, first, last, note in find_references(question):
        verses = index.chapter(book, chap)
        if first is not None:
            sel = [p for p in verses if p.verse.isdigit() and first <= int(p.verse) <= (last or first)]
            verses = sel or verses[:3]  # verse not found: show the chapter's start
        passages.extend(verses[:40])
        if note and note not in notes:
            notes.append(note)
    return passages, notes


class Library:
    """Scripture, the Fathers and the Councils, each searched on its own, checked together.

    Quote checks and prose scrubbing see every passage (by_id, passages);
    search and lookups stay separate so homilies never crowd out Scripture.
    """

    def __init__(self, scripture: Index, fathers: Index = None, councils: Index = None):
        self.scripture = scripture
        self.fathers = fathers
        self.councils = councils
        parts = [scripture] + [x for x in (fathers, councils) if x]
        self.passages = [p for x in parts for p in x.passages]
        self.by_id = {p.id: p for p in self.passages}
        self.position = {p.id: i for i, p in enumerate(self.passages)}

