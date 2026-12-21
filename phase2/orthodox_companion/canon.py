"""The Orthodox canon the library is built on.

Old Testament: the Septuagint, as the Orthodox Church reads it, including the
books the Church calls anagignoskomena ("worthy to be read"). 4 Maccabees is
printed as an appendix in Greek Bibles, so it is marked that way here.
New Testament: the 27 books.
"""

from dataclasses import dataclass

PROTO = "Old Testament"
ANAG = "Old Testament (anagignoskomena)"
APPENDIX = "Old Testament (appendix)"
NT = "New Testament"


@dataclass(frozen=True)
class Book:
    code: str  # USFM code
    name: str  # name shown in references
    section: str
    aliases: tuple = ()


BOOKS = [
    Book("GEN", "Genesis", PROTO, ("gen", "gn")),
    Book("EXO", "Exodus", PROTO, ("exod", "ex")),
    Book("LEV", "Leviticus", PROTO, ("lev",)),
    Book("NUM", "Numbers", PROTO, ("num",)),
    Book("DEU", "Deuteronomy", PROTO, ("deut", "dt")),
    Book("JOS", "Joshua", PROTO, ("josh", "jesus navi")),
    Book("JDG", "Judges", PROTO, ("judg",)),
    Book("RUT", "Ruth", PROTO, ()),
    Book("1SA", "1 Kingdoms", PROTO, ("1 samuel", "1 sam", "i kingdoms")),
    Book("2SA", "2 Kingdoms", PROTO, ("2 samuel", "2 sam", "ii kingdoms")),
    Book("1KI", "3 Kingdoms", PROTO, ("1 kings", "1 kgs", "iii kingdoms")),
    Book("2KI", "4 Kingdoms", PROTO, ("2 kings", "2 kgs", "iv kingdoms")),
    Book("1CH", "1 Chronicles", PROTO, ("1 paralipomenon", "1 chron", "1 chr")),
    Book("2CH", "2 Chronicles", PROTO, ("2 paralipomenon", "2 chron", "2 chr")),
    Book("1ES", "1 Esdras", ANAG, ()),
    Book("EZR", "2 Esdras (Ezra and Nehemiah)", PROTO, ("ezra", "nehemiah", "2 esdras", "neh")),
    Book("TOB", "Tobit", ANAG, ("tob",)),
    Book("JDT", "Judith", ANAG, ("jdt",)),
    Book("ESG", "Esther", PROTO, ("esth", "est")),
    Book("1MA", "1 Maccabees", ANAG, ("1 macc",)),
    Book("2MA", "2 Maccabees", ANAG, ("2 macc",)),
    Book("3MA", "3 Maccabees", ANAG, ("3 macc",)),
    Book("PSA", "Psalms", PROTO, ("psalm", "ps", "pss")),
    Book("JOB", "Job", PROTO, ()),
    Book("PRO", "Proverbs", PROTO, ("prov", "pr")),
    Book("ECC", "Ecclesiastes", PROTO, ("eccl", "eccles")),
    Book("SNG", "Song of Songs", PROTO, ("song of solomon", "canticles", "song")),
    Book("WIS", "Wisdom of Solomon", ANAG, ("wisdom", "wis")),
    Book("SIR", "Sirach", ANAG, ("ecclesiasticus", "wisdom of sirach", "sir")),
    Book("HOS", "Hosea", PROTO, ("hos",)),
    Book("AMO", "Amos", PROTO, ()),
    Book("MIC", "Micah", PROTO, ("mic",)),
    Book("JOL", "Joel", PROTO, ()),
    Book("OBA", "Obadiah", PROTO, ("obad",)),
    Book("JON", "Jonah", PROTO, ()),
    Book("NAM", "Nahum", PROTO, ("nah",)),
    Book("HAB", "Habakkuk", PROTO, ("hab",)),
    Book("ZEP", "Zephaniah", PROTO, ("zeph",)),
    Book("HAG", "Haggai", PROTO, ("hag",)),
    Book("ZEC", "Zechariah", PROTO, ("zech",)),
    Book("MAL", "Malachi", PROTO, ("mal",)),
    Book("ISA", "Isaiah", PROTO, ("isa", "is")),
    Book("JER", "Jeremiah", PROTO, ("jer",)),
    Book("BAR", "Baruch", ANAG, ("bar",)),
    Book("LAM", "Lamentations", PROTO, ("lam",)),
    Book("LJE", "Letter of Jeremiah", ANAG, ("epistle of jeremiah",)),
    Book("EZK", "Ezekiel", PROTO, ("ezek",)),
    Book("DAG", "Daniel", PROTO, ("dan",)),
    Book("SUS", "Susanna", ANAG, ("sus",)),
    Book("BEL", "Bel and the Dragon", ANAG, ("bel",)),
    Book("MAN", "Prayer of Manasseh", ANAG, ("prayer of manasses", "manasseh")),
    Book("4MA", "4 Maccabees", APPENDIX, ("4 macc",)),
    Book("MAT", "Matthew", NT, ("matt", "mt")),
    Book("MRK", "Mark", NT, ("mk", "mar")),
    Book("LUK", "Luke", NT, ("lk", "luk")),
    Book("JHN", "John", NT, ("jn", "joh")),
    Book("ACT", "Acts", NT, ("acts of the apostles",)),
    Book("JAS", "James", NT, ("jas",)),
    Book("1PE", "1 Peter", NT, ("1 pet",)),
    Book("2PE", "2 Peter", NT, ("2 pet",)),
    Book("1JN", "1 John", NT, ("1 jn",)),
    Book("2JN", "2 John", NT, ("2 jn",)),
    Book("3JN", "3 John", NT, ("3 jn",)),
    Book("JUD", "Jude", NT, ()),
    Book("ROM", "Romans", NT, ("rom",)),
    Book("1CO", "1 Corinthians", NT, ("1 cor",)),
    Book("2CO", "2 Corinthians", NT, ("2 cor",)),
    Book("GAL", "Galatians", NT, ("gal",)),
    Book("EPH", "Ephesians", NT, ("eph",)),
    Book("PHP", "Philippians", NT, ("phil",)),
    Book("COL", "Colossians", NT, ("col",)),
    Book("1TH", "1 Thessalonians", NT, ("1 thess",)),
    Book("2TH", "2 Thessalonians", NT, ("2 thess",)),
    Book("1TI", "1 Timothy", NT, ("1 tim",)),
    Book("2TI", "2 Timothy", NT, ("2 tim",)),
    Book("TIT", "Titus", NT, ("tit",)),
    Book("PHM", "Philemon", NT, ("philem",)),
    Book("HEB", "Hebrews", NT, ("heb",)),
    Book("REV", "Revelation", NT, ("apocalypse", "rev")),
]

BY_CODE = {b.code: b for b in BOOKS}

OT_CODES = {b.code for b in BOOKS if b.section != NT}
NT_CODES = {b.code for b in BOOKS if b.section == NT}


def _key(s: str) -> str:
    return " ".join(s.lower().replace(".", " ").split())


_NAME_INDEX = {}
for _b in BOOKS:
    for _n in (_b.name, _b.code, *_b.aliases):
        _NAME_INDEX.setdefault(_key(_n), _b.code)


def book_code(name: str):
    """Return the USFM code for a book name or alias, or None."""
    return _NAME_INDEX.get(_key(name))


# --- Psalm numbering -------------------------------------------------------
# The Septuagint (and so the Orthodox Psalter) numbers the Psalms differently
# from the Hebrew text used in most English Bibles.
#   Hebrew 1-8     = LXX 1-8
#   Hebrew 9-10    = LXX 9
#   Hebrew 11-113  = LXX 10-112
#   Hebrew 114-115 = LXX 113
#   Hebrew 116     = LXX 114-115
#   Hebrew 117-146 = LXX 116-145
#   Hebrew 147     = LXX 146-147
#   Hebrew 148-150 = LXX 148-150
#   LXX 151 has no Hebrew counterpart.


def hebrew_to_lxx_psalm(n: int) -> list:
    """LXX psalm number(s) holding Hebrew psalm n."""
    if not 1 <= n <= 150:
        raise ValueError(f"no Hebrew psalm {n}")
    if n <= 8:
        return [n]
    if n in (9, 10):
        return [9]
    if n <= 113:
        return [n - 1]
    if n in (114, 115):
        return [113]
    if n == 116:
        return [114, 115]
    if n <= 146:
        return [n - 1]
    if n == 147:
        return [146, 147]
    return [n]


def lxx_to_hebrew_psalm(n: int) -> list:
    """Hebrew psalm number(s) for LXX psalm n (empty for Psalm 151)."""
    if not 1 <= n <= 151:
        raise ValueError(f"no LXX psalm {n}")
    if n == 151:
        return []
    if n <= 8:
        return [n]
    if n == 9:
        return [9, 10]
    if n <= 112:
        return [n + 1]
    if n == 113:
        return [114, 115]
    if n in (114, 115):
        return [116]
    if n <= 145:
        return [n + 1]
    if n in (146, 147):
        return [147]
    return [n]
