"""Check every quotation against the library, in code.

The model never gets the last word on what a text says. A quote is shown only
if its words appear, in order, in the passage it cites. Small differences in
punctuation, capitals and curly quotes are ignored; any change of a word is not.
An ellipsis ("...") may join pieces of the same passage, in order.

A quote that passes is shown in the edition's own words and punctuation, taken
from the passage, never in the model's copy of them.
"""

import re
from dataclasses import dataclass

_ELLIPSIS = re.compile(r"\s*(?:\.\s*\.\s*\.|…)\s*")
# Quoted spans in running prose: "..." or “...” of four words or more.
_QUOTED = re.compile(r"[\"“]([^\"”]{12,}?)[\"”]")


def normalize(text: str) -> str:
    text = text.lower().replace("’", "'").replace("‘", "'")
    text = re.sub(r"[^a-z0-9' ]+", " ", text)
    text = text.replace("'", "")
    return " ".join(text.split())


# A word as normalize() sees it: letters, digits and apostrophes (dropped).
_WORD = re.compile(r"[A-Za-z0-9'’‘]+")


def _words(text: str) -> list:
    """(word, start, end) for each word of text, the words normalize() gives."""
    out = []
    for m in _WORD.finditer(text):
        w = re.sub(r"['’‘]", "", m.group(0)).lower()
        if w:
            out.append((w, m.start(), m.end()))
    return out


def locate(quote: str, source_text: str):
    """Where the quote's pieces are in the source, as (start, end) character
    spans, or None. Whole words, in order; ellipses join pieces."""
    src = _words(source_text)
    words = [w for w, _, _ in src]
    pieces = [normalize(p).split() for p in _ELLIPSIS.split(quote) if normalize(p)]
    if not pieces:
        return None
    spans, pos = [], 0
    for piece in pieces:
        n = len(piece)
        i = next((i for i in range(pos, len(words) - n + 1) if words[i : i + n] == piece), None)
        if i is None:
            return None
        spans.append((src[i][1], src[i + n - 1][2]))
        pos = i + n
    return spans


def matches(quote: str, source_text: str) -> bool:
    """True if the quote's words appear in the source, in order."""
    return locate(quote, source_text) is not None


def _balanced(text: str) -> bool:
    depth = 0
    for ch in text:
        depth += (ch == "[") - (ch == "]")
        if depth < 0 or depth > 1:
            return False
    return depth == 0


def render(source_text: str, spans: list) -> str:
    """The quotation as the edition prints it: its own spelling, capitals,
    punctuation and brackets, not the model's copy. A bracket cut off by the
    quote's edge is restored, so supplied words always show as supplied."""
    out = []
    for a, b in spans:
        t = " ".join(source_text[a:b].replace("¶", " ").split())
        if not _balanced(source_text):
            # Brenton brackets the Greek additions to Esther across many
            # verses: a verse may hold only one bracket. Show it as printed.
            out.append(t)
            continue
        # Inside a bracket at the start? Its "[" was cut off: put it back.
        start = source_text[:a].count("[") - source_text[:a].count("]")
        depth = low = start
        for ch in t:
            depth += (ch == "[") - (ch == "]")
            low = min(low, depth)
        out.append("[" * (start - min(low, 0)) + t + "]" * max(depth, 0))
    return " … ".join(out)


@dataclass
class Checked:
    ref: str
    text: str
    ok: bool
    reason: str = ""


def check_quote(index, passage_ids: list, text: str) -> Checked:
    """Check a quote against the passages it cites (one verse or a run)."""
    found = [index.by_id[i] for i in passage_ids if i in index.by_id]
    if not found or len(found) != len(passage_ids):
        return Checked(", ".join(passage_ids), text, False, "the cited passage is not in the library")
    if len({type(p) for p in found}) > 1 or len({p.book for p in found}) > 1:
        # One quotation comes from one place: never Scripture and a homily
        # run together, never two books.
        return Checked(", ".join(passage_ids), text, False, "a quotation must come from one passage")
    pos = [index.position[p.id] for p in found]
    if any(b != a + 1 for a, b in zip(pos, pos[1:])):
        # A run must be passages that stand together, in order: "John 1:1-16"
        # must never be the citation for John 1:1 and 3:16.
        return Checked(", ".join(passage_ids), text, False, "the cited passages are not one continuous run")
    first, last = found[0], found[-1]
    if len(found) == 1 or first.ref == last.ref:
        ref = first.ref
    elif hasattr(first, "section") and first.chapter == last.chapter and not (first.section and last.section):
        ref = first.ref if not first.section else last.ref  # one end has no certain section: the homily alone
    elif hasattr(first, "section"):  # a Father: homily (and section) run
        ref = f"{first.ref}–{last.ref.rsplit(' ', 1)[1]}"
    elif first.chapter == last.chapter:
        ref = f"{first.ref}–{last.verse}"
    else:
        ref = f"{first.ref}–{last.chapter}:{last.verse}"
    joined = " ".join(p.text for p in found)
    spans = locate(text, joined)
    if spans:
        return Checked(ref, render(joined, spans), True)
    return Checked(ref, text, False, "the words do not match the cited passage")


def scrub_prose(index, prose: str):
    """Remove quoted spans in prose that are not found anywhere in the library.

    Returns the cleaned prose and the list of removed spans.
    """
    removed = []
    corpus = None

    def repl(m):
        nonlocal corpus
        span = m.group(1)
        if len(normalize(span).split()) < 4:
            return m.group(0)  # a short phrase, not a quotation
        if corpus is None:
            corpus = [normalize(p.text) for p in index.passages]
        n = normalize(span)
        if any(n in c for c in corpus):
            return m.group(0)
        removed.append(span)
        return "[a quotation was removed here: it is not in the library]"

    return _QUOTED.sub(repl, prose), removed
