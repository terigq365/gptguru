"""The Church's definitions: taken exactly, and quoted only as defined.

No network: the parser runs on a small volume written here in the layout of
the real file, and the quote checks use passages copied from the real library.
"""

import json
from types import SimpleNamespace

import pytest

from orthodox_companion import councils, quotecheck, search
from orthodox_companion.companion import SYSTEM_PROMPT, Companion
from orthodox_companion.councils import CouncilPassage, Text
from orthodox_companion.fathers import FatherPassage
from orthodox_companion.library import Passage

RULE = "     " + "_" * 66

VOLUME = f"""
   Rights: Public Domain

   Table of Contents.

   The Capitula of the Council.

   Notes on the anathemas.
{RULE}

   The Holy Creed Which the 150 Holy Fathers Set Forth [206] .

   (Found in all the Collections.)

   Introductory Note.

   An editor's note, which must not go in: We believe in one God, as all know.

   We believe in one God, the Father Almighty, maker of heaven and earth.
   Whose kingdom shall have no end.  (I)

   And [we believe] in the Holy Ghost, the Lord and Giver-of-Life, who
   proceedeth from the Father, who with the Father and the Son together is
   worshipped and glorified [207], who spake by the prophets.  And [we believe]
   in one, holy, (II) Catholic and Apostolic Church.  Amen.

   Note I.

   An editor's note on the creed.
{RULE}

   The Capitula of the Council.

   (Labbe and Cossart, Concilia, Tom. V., col. 568.)

   I.

   If anyone shall not confess that the nature (phusis) is one:  let him be
   anathema.

   Notes.

   Hefele.  A note that must not go in.  If anyone thinks otherwise, he errs.

   II.

   If anyone shall not confess two nativities:  let him be anathema. [309]
{RULE}

   Epitome of the Definition of the Iconoclastic Conciliabulum held in
   Constantinople, A.D. 754.

   The Definition of the Holy, Great, and Ecumenical Seventh Synod.

   Our holy synod therefore assembled, and we, its 338 members, follow the
   older synodal decrees.

   Supported by the Holy Scriptures, we reject every likeness made by the
   evil art of painters.
{RULE}

                                    Indexes
"""

TEST_TEXTS = [
    Text("CRD", "The Creed", "The Holy Creed Which the 150 Holy Fathers Set Forth",
         [("We believe in one God, the Father Almighty, maker of heaven", "Catholic and Apostolic Church. Amen.")],
         glosses=(" (I)", " (II)")),
    Text("ANA", "The Anathemas, Anathema", ("The Capitula of the Council.", "(Labbe and Cossart"),
         [("If anyone shall not confess that the nature", "let him be anathema."),
          ("If anyone shall not confess two nativities", "let him be anathema.")],
         numbered=True, glosses=(" (phusis)",)),
]


@pytest.fixture
def texts(monkeypatch):
    def use(ts):
        monkeypatch.setattr(councils, "TEXTS", ts)
        monkeypatch.setattr(councils, "BY_CODE", {t.code: t for t in ts})
    use(TEST_TEXTS)
    return use


def test_texts_are_taken_exactly_and_notes_left_out(texts):
    report = []
    ps = councils.parse(VOLUME, report)
    assert [p.id for p in ps] == ["CRD 1:1", "CRD 1:2", "ANA 1:1", "ANA 1:2"]
    assert ps[0].text == "We believe in one God, the Father Almighty, maker of heaven and earth. Whose kingdom shall have no end."
    # The editor's Greek, note letters and footnote numbers go; the translators' brackets stay.
    assert ps[1].text == ("And [we believe] in the Holy Ghost, the Lord and Giver-of-Life, who proceedeth from the "
                          "Father, who with the Father and the Son together is worshipped and glorified, who spake by "
                          "the prophets. And [we believe] in one, holy, Catholic and Apostolic Church. Amen.")
    assert ps[2].text == "If anyone shall not confess that the nature is one: let him be anathema."
    assert ps[3].text == "If anyone shall not confess two nativities: let him be anathema."
    assert ps[2].ref == "The Anathemas, Anathema 1" and ps[0].ref == "The Creed"
    assert not any("editor" in p.text or "Hefele" in p.text for p in ps)


def test_a_heading_printed_twice_must_be_told_apart(texts):
    texts([Text("ANA", "x", "The Capitula of the Council.", [("If anyone", "anathema.")])])
    with pytest.raises(ValueError, match="heading found 2 times"):
        councils.parse(VOLUME, [])


def test_a_listed_change_that_is_not_there_stops_the_build(texts):
    texts([Text("CRD", "x", "The Holy Creed Which", [("We believe in one God, the Father", "Amen.")],
                glosses=(" (filioque)",))])
    with pytest.raises(ValueError, match="listed but not found"):
        councils.parse(VOLUME, [])


def test_the_iconoclast_council_of_754_is_never_taken(texts):
    texts([Text("BAD", "x", "The Definition of the Holy, Great, and Ecumenical Seventh Synod.",
                [("Our holy synod therefore assembled", "older synodal decrees.")])])
    with pytest.raises(ValueError, match="iconoclast council of 754"):
        councils.parse(VOLUME, [])


def test_build_refuses_a_file_not_marked_public_domain(tmp_path):
    (tmp_path / "npnf214.txt").write_text(VOLUME.replace("Public Domain", "All rights reserved"))
    with pytest.raises(ValueError, match="not marked public domain"):
        councils.build(tmp_path, out=tmp_path / "out.jsonl")


def test_the_real_texts_pin_every_definition():
    """The specs name eight texts, each pinned; Nicaea II by its decree, not the 754 text."""
    codes = [t.code for t in councils.TEXTS]
    assert codes == ["NIC325", "CPL381", "EPH431L", "EPH431A", "CHA451", "CPL553", "CPL681", "NIC787"]
    assert councils.BY_CODE["NIC787"].heading.startswith("The Decree of the Holy, Great, Ecumenical Synod, the Second of Nice")
    assert [len(t.items) for t in councils.TEXTS if t.numbered] == [12, 14]


# --- quoting them: copied from the real library ---------------------------

S = councils.SOURCE
CREED_2 = ("And [we believe] in the Holy Ghost, the Lord and Giver-of-Life, who proceedeth from the Father, who with "
           "the Father and the Son together is worshipped and glorified, who spake by the prophets. And [we believe] "
           "in one, holy, Catholic and Apostolic Church. We acknowledge one Baptism for the remission of sins, [and] "
           "we look for the resurrection of the dead and the life of the world to come. Amen.")
DEFS = [
    CouncilPassage("CPL381 1:2", S, "CPL381", 1, "2", CREED_2),
    CouncilPassage("CPL553 1:2", S, "CPL553", 1, "2",
                   "If anyone shall not confess that the Word of God has two nativities, the one from all eternity of the "
                   "Father, without time and without body; the other in these last days, coming down from heaven and "
                   "being made flesh of the holy and glorious Mary, Mother of God and always a virgin, and born of her: "
                   "let him be anathema."),
    CouncilPassage("CPL553 1:3", S, "CPL553", 1, "3",
                   "If anyone shall say that the wonder-working Word of God is one [Person] and the Christ that suffered "
                   "another; or shall say that God the Word was with the woman-born Christ, or was in him as one person "
                   "in another, but that he was not one and the same our Lord Jesus Christ, the Word of God, incarnate "
                   "and made man, and that his miracles and the sufferings which of his own will he endured in the flesh "
                   "were not of the same [Person]: let him be anathema."),
    CouncilPassage("CPL553 1:10", S, "CPL553", 1, "10",
                   "If anyone does not confess that our Lord Jesus Christ who was crucified in the flesh is true God and "
                   "the Lord of Glory and one of the Holy Trinity: let him be anathema."),
]
SCRIPTURE = [Passage("JHN 15:26", "King James Version", "JHN", 15, "26",
                     "But when the Comforter is come, whom I will send unto you from the Father, even the Spirit of "
                     "truth, which proceedeth from the Father, he shall testify of me:")]
CHRYS = [FatherPassage("CHR-MAT 50:4.4", "NPNF", "CHR-MAT", 50, "4.4", "Wouldest thou do honor to Christ's body?")]


@pytest.fixture
def lib():
    return search.Library(search.Index(SCRIPTURE), search.Index(CHRYS), search.Index(DEFS))


def test_the_creed_is_quoted_as_the_council_set_it_forth(lib):
    c = quotecheck.check_quote(lib, ["CPL381 1:2"], "in the Holy Ghost, the Lord and Giver-of-Life, who proceedeth from the Father")
    assert c.ok
    assert c.ref == "The Nicene-Constantinopolitan Creed (Second Ecumenical Council, Constantinople, 381)"


def test_the_filioque_added_to_the_creed_fails(lib):
    c = quotecheck.check_quote(lib, ["CPL381 1:2"], "who proceedeth from the Father and the Son")
    assert not c.ok
    c = quotecheck.check_quote(lib, ["CPL381 1:2"], "who proceedeth from the Father and from the Son")
    assert not c.ok


def test_a_definition_never_joins_scripture_or_a_father_in_one_quote(lib):
    assert not quotecheck.check_quote(lib, ["JHN 15:26", "CPL381 1:2"], "which proceedeth from the Father").ok
    assert not quotecheck.check_quote(lib, ["CHR-MAT 50:4.4", "CPL381 1:2"], "Wouldest thou").ok


def test_a_run_of_anathemas_is_cited_by_number(lib):
    c = quotecheck.check_quote(lib, ["CPL553 1:2", "CPL553 1:3"], "let him be anathema. If anyone shall say that the wonder-working Word of God is one [Person]")
    assert c.ok and c.ref == "The Anathemas of the Fifth Ecumenical Council (Constantinople II, 553), Anathema 2–3"
    # Not neighbours: never cited as a run.
    assert not quotecheck.check_quote(lib, ["CPL553 1:2", "CPL553 1:10"], "let him be anathema").ok


def test_a_made_up_definition_in_the_prose_is_removed(lib):
    prose = 'The Council confessed her "Mother of God and always a virgin" but never said "the Pope is head of all the churches".'
    out, removed = quotecheck.scrub_prose(lib, prose)
    assert "Mother of God and always a virgin" in out
    assert removed == ["the Pope is head of all the churches"]


class FakeClient:
    def __init__(self, payload):
        self.payload, self.calls = payload, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(stop_reason="end_turn", model=kw["model"],
                               content=[SimpleNamespace(type="text", text=json.dumps(self.payload))])


def test_the_creed_goes_with_every_question_and_the_rules_hold_to_it(lib):
    fake = FakeClient({
        "coverage": "covered",
        "answer": "The Creed confesses the Spirit who proceeds from the Father [1]. [2]",
        "quotes": [
            {"passage_ids": ["CPL381 1:2"], "text": "who proceedeth from the Father"},
            {"passage_ids": ["CPL381 1:2"], "text": "who proceedeth from the Father and the Son"},
        ],
        "differences": "",
    })
    comp = Companion(lib.scripture, client=fake, fathers=lib.fathers, councils=lib.councils)
    a = comp.ask("Why is the Mother of God called ever-virgin?")  # nothing about the Creed in it
    prompt = fake.calls[0]["messages"][0]["content"]
    assert "The Church's definitions:" in prompt and "[CPL381 1:2]" in prompt
    assert [q.ref for q in a.quotes] == ["The Nicene-Constantinopolitan Creed (Second Ecumenical Council, Constantinople, 381)"]
    assert len(a.dropped) == 1  # the Filioque does not get through
    assert "Never add \"and the Son\" (the Filioque)" in SYSTEM_PROMPT
    assert "Never present a defined dogma as one opinion among several" in SYSTEM_PROMPT
