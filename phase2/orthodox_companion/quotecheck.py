"""Check every quotation against the library, in code.

The model never gets the last word on what a text says. A quote is shown only
if its words appear, in order, in the passage it cites. Small differences in
punctuation, capitals and curly quotes are ignored; any change of a word is not.
An ellipsis ("...") may join pieces of the same passage, in order.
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


def matches(quote: str, source_text: str) -> bool:
    """True if the quote's words appear in the source, in order."""
    src = normalize(source_text)
    pos = 0
    pieces = [normalize(p) for p in _ELLIPSIS.split(quote) if normalize(p)]
    if not pieces:
        return False
    for piece in pieces:
        i = src.find(piece, pos)
        if i < 0:
            return False
        # Whole words only.
        before_ok = i == 0 or src[i - 1] == " "
        end = i + len(piece)
        after_ok = end == len(src) or src[end] == " "
        if not (before_ok and after_ok):
            return False
        pos = end
    return True


@dataclass
class Checked:
    ref: str
    text: str
    ok: bool
    reason: str = ""


def check_quote(index, passage_ids: list, text: str) -> Checked:
    """Check a quote against the passages it cites (one verse or a run)."""
    found = [index.by_id[i] for i in passage_ids if i in index.by_id]
    if not found:
        return Checked(", ".join(passage_ids), text, False, "the cited passage is not in the library")
    ref = found[0].ref if len(found) == 1 else f"{found[0].ref}–{found[-1].verse}"
    joined = " ".join(p.text for p in found)
    if matches(text, joined):
        return Checked(ref, text, True)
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
