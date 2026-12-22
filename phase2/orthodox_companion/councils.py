"""The Church's dogmatic definitions: the Creed and the Seven Ecumenical Councils.

Source: The Seven Ecumenical Councils, ed. Henry R. Percival (preface dated
Pentecost 1899), Nicene and Post-Nicene Fathers, Second Series, vol. 14,
CCEL plain text (npnf214.txt), marked "Rights: Public Domain".

Only the councils' own dogmatic texts are taken, each pinned by its exact
opening and closing words, never the editor's notes or excursuses that stand
between them. One trap is guarded against by name: this volume also prints
the definition of the iconoclast council of 754 (Hieria), read out at Nicaea
II only to be refuted, under the heading "The Definition of the Holy, Great,
and Ecumenical Seventh Synod". It is not the Seventh Council's and is never
taken; the build refuses any passage from it.

What changes from the printed text, and nothing else:
- footnote numbers such as [287] are removed;
- the Greek or Latin words the editor set after a translated word, listed
  one by one below for each text, are removed, e.g. "(Theotokos)";
- placeholder lines where the printed text abbreviates a Creed it has
  already given ("We believe in one God, etc.") are left out, as listed.
Square brackets the translators used for words they supplied are kept.
"""

import json
import re
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
COUNCILS_FILE = DATA_DIR / "councils.jsonl"
SOURCE = "The Seven Ecumenical Councils, ed. Percival (Nicene and Post-Nicene Fathers, 2nd series, vol. 14)"
URL = "https://ccel.org/ccel/s/schaff/npnf214/cache/npnf214.txt"
VOLUME = "npnf214"

_NOTE_MARK = re.compile(r"\s*\[\d+\]")
_RULE = re.compile(r"^\s*_{20,}\s*$")

# The iconoclast council of 754: words found only in its definition.
HIERIA = ("its 338 members", "evil art of painters", "unlawful art of painting living creatures")


@dataclass
class Text:
    code: str
    title: str  # how it is cited
    heading: object  # the printed heading it stands under (unique in the volume), or (heading, next paragraph)
    items: list  # (first words, last words) of each item, in order
    numbered: bool = False  # anathemas: cite each by number
    glosses: tuple = ()  # editor's Greek/Latin words to remove, each exactly as printed
    drop: tuple = ()  # placeholder paragraphs to leave out, exactly as printed


TEXTS = [
    Text(
        "NIC325",
        "The Creed of the First Ecumenical Council (Nicaea, 325)",
        "The Nicene Creed.",
        [("We believe in one God, the Father Almighty, maker of all things", "the Catholic and Apostolic Church anathematizes them.")],
        glosses=(" (gennethenta)", " (homoousion, consubstantialem)", " (en pote hote ouk en)"),
    ),
    Text(
        "CPL381",
        "The Nicene-Constantinopolitan Creed (Second Ecumenical Council, Constantinople, 381)",
        "The Holy Creed Which the 150 Holy Fathers Set Forth",
        [("We believe in one God, the Father Almighty, maker of heaven and earth", "and the life of the world to come. Amen.")],
        glosses=(" (I)", " (II)"),
    ),
    Text(
        "EPH431L",
        "St Cyril's Second Letter to Nestorius (received at the Third Ecumenical Council, Ephesus, 431)",
        "The Epistle of Cyril to Nestorius.",
        [("To the most religious and beloved of God, fellow minister Nestorius", "the bond of concord and love continue unbroken amongst the Priests of God.")],
    ),
    Text(
        "EPH431A",
        "St Cyril's Twelve Anathematisms (Third Ecumenical Council, Ephesus, 431), Anathematism",
        "The XII. Anathematisms of St. Cyril Against Nestorius.",
        [
            ("If anyone will not confess that the Emmanuel is very God", "let him be anathema."),
            ("If anyone shall not confess that the Word of God the Father is united hypostatically", "let him be anathema."),
            ("If anyone shall after the [hypostatic] union divide the hypostases", "let him be anathema."),
            ("If anyone shall divide between two persons or subsistences those expressions", "let him be anathema."),
            ("If anyone shall dare to say that the Christ is a Theophorus", "let him be anathema."),
            ("If anyone shall dare say that the Word of God the Father is the God of Christ", "let him be anathema."),
            ("If anyone shall say that Jesus as man is only energized by the Word of God", "let him be anathema."),
            ("If anyone shall dare to say that the assumed man", "let him be anathema."),
            ("If any man shall say that the one Lord Jesus Christ was glorified by the Holy Ghost", "let him be anathema."),
            ("Whosoever shall say that it is not the divine Word himself", "let him be anathema."),
            ("Whosoever shall not confess that the flesh of the Lord giveth life", "let him be anathema."),
            ("Whosoever shall not recognize that the Word of God suffered in the flesh", "let him be anathema."),
        ],
        numbered=True,
        glosses=(" (Theotokos)", " (sunodo)", " (henosin phusiken)", " (phonas)", " (analephthenta )", " (idikos anthropon)"),
    ),
    Text(
        "CHA451",
        "The Definition of Faith of the Fourth Ecumenical Council (Chalcedon, 451)",
        "The Definition of Faith of the Council of Chalcedon.",
        [("The holy, great, and ecumenical synod, assembled by the grace of God", "but if they be monks or laics: let them be anathematized.")],
        glosses=(" (Theotokos)", " (heteran pistin)", " (heteron sumbolon)"),
        drop=(
            "The Creed of the three hundred and eighteen Fathers at Nice.",
            "We believe in one God, etc.",
            "Item, the Creed of the one hundred and fifty holy Fathers who were assembled at Constantinople.",
        ),
    ),
    Text(
        "CPL553",
        "The Anathemas of the Fifth Ecumenical Council (Constantinople II, 553), Anathema",
        ("The Capitula of the Council.", "(Labbe and Cossart, Concilia, Tom. V., col. 568.)"),
        [
            ("If anyone shall not confess that the nature or essence of the Father", "and one Holy Spirit in whom are all things."),
            ("If anyone shall not confess that the Word of God has two nativities", "let him be anathema."),
            ("If anyone shall say that the wonder-working Word of God is one [Person]", "let him be anathema."),
            ("If anyone shall say that the union of the Word of God to man was only according to grace", "but also allows no separation."),
            ("If anyone understands the expression \"one only Person of our Lord Jesus Christ\"", "by the addition of another person or hypostasis."),
            ("If anyone shall not call in a true acceptation", "let him be anathema."),
            ("If anyone using the expression, \"in two natures,\"", "let him be anathema."),
            ("If anyone uses the expression \"of two natures,\"", "or who introduce confusion into that mystery."),
            ("If anyone shall take the expression, Christ ought to be worshipped in his two natures", "let him be anathema."),
            ("If anyone does not confess that our Lord Jesus Christ who was crucified in the flesh", "let him be anathema."),
            ("If anyone does not anathematize Arius, Eunomius, Macedonius", "let him be anathema."),
            ("If anyone defends the impious Theodore of Mopsuestia", "let him be anathema."),
            ("If anyone shall defend the impious writings of Theodoret", "let him be anathema."),
            ("If anyone shall defend that letter which Ibas is said to have written", "let him be anathema."),
        ],
        numbered=True,
        glosses=(" (tes henoseos)", " (anthropotokon)", " (Christotokon)", " (phusin egoun ousian)"),
    ),
    Text(
        "CPL681",
        "The Definition of Faith of the Sixth Ecumenical Council (Constantinople III, 680–681)",
        ("The Definition of Faith.", "(Found in the Acts, Session XVIII."),
        [("The holy, great, and Ecumenical Synod which has been assembled by the grace of God, and the religious decree", "but if they be monks or laymen: let them be anathematized.")],
        glosses=(" (oro te kai logo)", " (morphe)", " (di holes autou tes oikonomkes anastrophes)"),
        drop=(
            "The Nicene Creed of the 318 holy Fathers.",
            "We believe, etc.",
            "The Creed of the 150 holy Fathers assembled at Constantinople. We believe, etc.",
        ),
    ),
    Text(
        "NIC787",
        "The Decree of the Seventh Ecumenical Council (Nicaea II, 787)",
        "The Decree of the Holy, Great, Ecumenical Synod, the Second of Nice.",
        [("The holy, great, and Ecumenical Synod which by the grace of God and the will of the pious and Christ-loving Emperors", "if religious or laics, that they be cut off from communion.")],
        glosses=(" (Pneumatomachi)", " [aules]", " (aspasmon kai timetiken proskunesin)", " (latreian)"),
        drop=("We believe...life of the world to come. Amen.",),
    ),
]
BY_CODE = {t.code: t for t in TEXTS}
CREED = "CPL381"  # the Creed the Church confesses: given with every question


@dataclass
class CouncilPassage:
    id: str  # e.g. "CPL553 1:7": anathema 7; "CHA451 1:4": the fourth paragraph
    source: str
    book: str  # the text's code
    chapter: int  # always 1
    verse: str  # the item (numbered texts) or paragraph number
    text: str

    @property
    def section(self) -> int:
        # Like a Father's section: a run of numbered items is cited "Anathema 3–5".
        return int(self.verse)

    @property
    def ref(self) -> str:
        t = BY_CODE[self.book]
        return f"{t.title} {self.verse}" if t.numbered else t.title


def _paragraphs(text: str) -> list:
    """The volume as paragraphs, whitespace joined, up to the index."""
    paras, cur = [], []
    for line in text.split("\n"):
        if line.strip() == "Indexes":
            break
        if line.strip() and not _RULE.match(line):
            cur.append(line.strip())
        elif cur:
            paras.append(re.sub(r"\s+", " ", " ".join(cur)).strip())
            cur = []
    if cur:
        paras.append(re.sub(r"\s+", " ", " ".join(cur)).strip())
    return paras


def _clean(p: str) -> str:
    return re.sub(r"\s+", " ", _NOTE_MARK.sub("", p)).strip()


def parse(text: str, report: list) -> list:
    """Take each text, pinned by its heading and its first and last words."""
    paras = _paragraphs(text)
    clean = [_clean(p) for p in paras]
    out = []
    for t in TEXTS:
        # A heading printed twice (once in a list of contents) is told apart by
        # the paragraph under it: (heading, first words of the next paragraph).
        head, under = t.heading if isinstance(t.heading, tuple) else (t.heading, "")
        heads = [i for i, p in enumerate(clean[:-1]) if p.startswith(head) and clean[i + 1].startswith(under)]
        if len(heads) != 1:
            raise ValueError(f"{t.code}: heading found {len(heads)} times")
        i, n, gloss_used, drop_used = heads[0] + 1, 0, set(), set()
        for start, end in t.items:
            s = next((j for j in range(i, len(clean)) if clean[j].startswith(start)), None)
            if s is None or s - i > 400:
                raise ValueError(f"{t.code}: not found: {start!r}")
            e = next((j for j in range(s, len(clean)) if clean[j].endswith(end)), None)
            if e is None or e - s > 40:
                raise ValueError(f"{t.code}: end not found: {end!r}")
            chunk = []
            for p in clean[s : e + 1]:
                if p in t.drop:
                    drop_used.add(p)
                    continue
                for g in t.glosses:
                    if g in p:
                        gloss_used.add(g)
                        p = p.replace(g, "")
                chunk.append(p)
            for p in [" ".join(chunk)] if t.numbered else chunk:
                if any(h in p for h in HIERIA):
                    raise ValueError(f"{t.code}: text of the iconoclast council of 754")
                n += 1
                out.append(CouncilPassage(f"{t.code} 1:{n}", SOURCE, t.code, 1, str(n), p))
            i = e + 1
        missing = (set(t.glosses) - gloss_used) | (set(t.drop) - drop_used)
        if missing:
            raise ValueError(f"{t.code}: listed but not found: {sorted(missing)}")
        report.append(f"{t.title}: {n} {'items' if t.numbered else 'paragraphs'}")
    return out


def web_rows(passages: list) -> dict:
    """The page's copy: web/councils.json."""
    return {
        "source": SOURCE,
        "titles": {t.code: t.title for t in TEXTS},
        "numbered": {t.code: t.numbered for t in TEXTS},
        "creed": CREED,
        "rows": [[p.id, p.text] for p in passages],
    }


def build(src_dir: Path = None, out: Path = COUNCILS_FILE, fetch=None) -> list:
    """Parse the volume (from src_dir, or downloaded) into councils.jsonl."""
    if src_dir:
        text = (Path(src_dir) / f"{VOLUME}.txt").read_text(encoding="utf-8")
    else:
        text = (fetch or (lambda u: urllib.request.urlopen(u).read().decode("utf-8")))(URL)
    if "Rights: Public Domain" not in text[:3000]:
        raise ValueError(f"{VOLUME}: not marked public domain; not used")
    report = []
    passages = parse(text, report)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for p in passages:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
    for line in report:
        print(line)
    print(f"{len(passages)} passages; written to {out}")
    return passages


def load(path: Path = COUNCILS_FILE) -> list:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [CouncilPassage(**json.loads(line)) for line in f]
