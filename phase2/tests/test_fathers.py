"""The Fathers: parsing St John Chrysostom safely, and checking quotes from him.

No network: the parser runs on a small volume written here in the same layout
as the real files, and the quote checks use passages copied from the real
library.
"""

import json
from types import SimpleNamespace

import pytest

from orthodox_companion import fathers, quotecheck, search
from orthodox_companion.companion import Companion
from orthodox_companion.fathers import FatherPassage, parse_volume
from orthodox_companion.library import Passage

RULE = "     " + "_" * 66

# Two works, as in the volume on Acts and Romans. Homily II of Acts has lost
# its heading and runs on inside Homily I, as some homilies do in the real text.
VOLUME = f"""
   Title: test
   Rights: Public Domain

   Preface. The editor's preface, which must not go in.

   Homily I.

   Acts I. 1, 2

   "The former treatise have I made, O Theophilus."

   To many persons this Book is so little known [3] that they are not aware of it (Comp. Hom. in Matt. iv. §2) at all.

   For this reason (so to speak) I have taken this narrative (John xiv. 12) for my subject [the Acts] [R.V.: the former treatise].

   And so let us give thanks, to whom be glory for ever and ever. Amen.

   Acts I. 6

   "When they therefore were come together, they asked of Him."

   They were eager to know the time (so Field from the mss.: Ben. "the hour") of the kingdom.

   To Him be glory, now and ever. Amen.
{RULE}

   [3] [This note is the editor's and must not go in.--R.]
{RULE}

   Homily III.

   Acts I. 12

   Then returned they unto Jerusalem from the mount called Olivet.

   Let us learn from them to wait upon God with patience and prayer.
{RULE}

   Homily I.

   Rom. I. 1, 2

   Paul, a servant of Jesus Christ, called to be an apostle.

   Many marvel why he begins thus, with his own name and his calling.
{RULE}

                                    Indexes

   Index of Scripture References. This must not go in.
"""


@pytest.fixture
def parsed():
    report = []
    return parse_volume(VOLUME, "npnf111", report), report


def test_hidden_homily_is_split_at_its_doxology(parsed):
    ps, report = parsed
    assert report == []
    assert sorted({(p.book, p.chapter) for p in ps}) == [("CHR-ACT", 1), ("CHR-ACT", 2), ("CHR-ACT", 3), ("CHR-ROM", 1)]
    assert any(p.chapter == 2 and "eager to know the time" in p.text for p in ps)


def test_editors_material_is_left_out(parsed):
    text = " ".join(p.text for p in parsed[0])
    for gone in ["editor's preface", "This note is the editor's", "Index of Scripture", "[3]", "Comp. Hom.",
                 "John xiv. 12", "Field", "mss.", "Acts I. 1, 2", "Rom. I. 1, 2"]:
        assert gone not in text, gone
    assert "(so to speak)" in text  # his own aside stays
    assert "[the Acts]" in text and "R.V." not in text  # supplied words stay, marked; the editor's note goes
    assert "that they are not aware of it at all." in text


def test_no_sections_printed_means_cite_the_homily(parsed):
    p = next(p for p in parsed[0] if p.book == "CHR-ROM")
    assert p.ref == "St John Chrysostom, Homilies on Romans 1"


def test_hidden_homily_without_a_doxology_is_left_out():
    vol = VOLUME.replace("to whom be glory for ever and ever. Amen.", "and so we end.")
    report = []
    ps = parse_volume(vol, "npnf111", report)
    assert not any(p.book == "CHR-ACT" and p.chapter in (1, 2) for p in ps)
    assert any("left out" in r for r in report)


SECTIONED = f"""
   Homily I.

   Matt. I. 1.

   The first section, without a number.

   2. The second section begins here.

   [3.] The third, in brackets as some volumes print it.

   3. The same number printed again stays in section three.
{RULE}

   Homily II.

   Matt. I. 18.

   The first section.

   3. Section three.

   2. Numbering that runs backward means another homily is hidden here.
{RULE}

                                    Indexes
"""


def test_section_numbers_in_both_styles_and_backward_runs():
    report = []
    ps = parse_volume(SECTIONED, "npnf110", report)
    refs = {p.text.split(" ")[1]: p.ref for p in ps if p.chapter == 1}
    assert refs == {
        "first": "St John Chrysostom, Homilies on Matthew 1.1",
        "second": "St John Chrysostom, Homilies on Matthew 1.2",
        "third,": "St John Chrysostom, Homilies on Matthew 1.3",
        "same": "St John Chrysostom, Homilies on Matthew 1.3",
    }
    assert not any(p.chapter == 2 for p in ps)  # left out, not mislabeled
    assert any("Homilies on Matthew 2" in r for r in report)


def test_build_refuses_a_file_not_marked_public_domain(tmp_path):
    for vol in fathers.VOLUMES:
        (tmp_path / f"{vol}.txt").write_text("Title: test\nRights: All rights reserved\n")
    with pytest.raises(SystemExit):
        fathers.build(tmp_path, out=tmp_path / "out.jsonl")


# --- quoting him: copied from the real library ----------------------------

N = fathers.SOURCE
CHRYS = [
    FatherPassage("CHR-MAT 50:4.4", N, "CHR-MAT", 50, "4.4",
                  "Wouldest thou do honor to Christ's body? Neglect Him not when naked; do not while here thou "
                  "honorest Him with silken garments, neglect Him perishing without of cold and nakedness."),
]
SCRIPTURE = [
    Passage("1TH 5:17", "King James Version", "1TH", 5, "17", "Pray without ceasing."),
]


@pytest.fixture
def lib():
    return search.Library(search.Index(SCRIPTURE), search.Index(CHRYS))


def test_real_chrysostom_quote_passes(lib):
    c = quotecheck.check_quote(lib, ["CHR-MAT 50:4.4"], "Wouldest thou do honor to Christ's body? Neglect Him not when naked")
    assert c.ok and c.ref == "St John Chrysostom, Homilies on Matthew 50.4"


def test_modernized_chrysostom_fails(lib):
    c = quotecheck.check_quote(lib, ["CHR-MAT 50:4.4"], "Do you want to honor Christ's body? Do not neglect him when he is naked")
    assert not c.ok


def test_made_up_chrysostom_fails(lib):
    # A well-known saying attributed to him that is not in this passage.
    c = quotecheck.check_quote(lib, ["CHR-MAT 50:4.4"], "Not to share our own wealth with the poor is theft from the poor")
    assert not c.ok


def test_scripture_and_homily_never_join_in_one_quote(lib):
    c = quotecheck.check_quote(lib, ["1TH 5:17", "CHR-MAT 50:4.4"], "Pray without ceasing. Wouldest thou do honor")
    assert not c.ok


def test_prose_quote_of_a_father_is_checked_too(lib):
    prose = ('He says "neglect Him not when naked" and also "the rich are stewards of the poor man\'s goods".')
    out, removed = quotecheck.scrub_prose(lib, prose)
    assert "neglect Him not when naked" in out
    assert removed == ["the rich are stewards of the poor man's goods"]


class FakeClient:
    def __init__(self, payload):
        self.payload, self.calls = payload, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(stop_reason="end_turn", model=kw["model"],
                               content=[SimpleNamespace(type="text", text=json.dumps(self.payload))])


def test_companion_quotes_him_only_when_the_words_match(lib):
    fake = FakeClient({
        "coverage": "covered",
        "answer": "St Paul asks us to pray always [1]. St John Chrysostom ties the Eucharist to the poor [2], [3].",
        "quotes": [
            {"passage_ids": ["1TH 5:17"], "text": "Pray without ceasing"},
            {"passage_ids": ["CHR-MAT 50:4.4"], "text": "Neglect Him not when naked"},
            {"passage_ids": ["CHR-MAT 50:4.4"], "text": "The poor are the altar of Christ"},  # not his words here
        ],
        "differences": "",
    })
    comp = Companion(lib.scripture, client=fake, fathers=lib.fathers)
    a = comp.ask("What does Chrysostom say about honoring Christ in the poor?")
    assert [q.ref for q in a.quotes] == ["1 Thessalonians 5:17", "St John Chrysostom, Homilies on Matthew 50.4"]
    assert len(a.dropped) == 1 and "[quotation removed]" in a.text
    prompt = fake.calls[0]["messages"][0]["content"]
    assert "From the Fathers:" in prompt and "[CHR-MAT 50:4.4]" in prompt
    assert "St John Chrysostom" in fake.calls[0]["system"]


def test_quote_is_shown_in_the_editions_words(lib):
    # The model's capitals and punctuation differ; the page shows the edition's.
    c = quotecheck.check_quote(lib, ["CHR-MAT 50:4.4"], "wouldest thou do honor to christs body -- neglect him not when naked")
    assert c.ok and c.text == "Wouldest thou do honor to Christ's body? Neglect Him not when naked"


def test_supplied_words_keep_their_brackets():
    idx = search.Index([FatherPassage("CHR-ACT 3:0.7", N, "CHR-ACT", 3, "0.7",
                                      "And to them [the brethren] Christ said, The world cannot hate you.")])
    lib = search.Library(search.Index(SCRIPTURE), idx)
    # Quoted without the brackets, it is still shown with them.
    c = quotecheck.check_quote(lib, ["CHR-ACT 3:0.7"], "the brethren Christ said")
    assert c.ok and c.text == "[the brethren] Christ said"
    c = quotecheck.check_quote(lib, ["CHR-ACT 3:0.7"], "to them the brethren")
    assert c.ok and c.text == "to them [the brethren]"
    c = quotecheck.check_quote(lib, ["CHR-ACT 3:0.7"], "brethren ... cannot hate you")
    assert c.ok and c.text == "[brethren] … cannot hate you"


SEAMED = f"""
   Homily LII.

   Matt. XV. 21, 22.

   The fifty-second homily, its first paragraph.

   And its last paragraph, which has no doxology.

   Both above, when going to do this miracle, He first healed them, and so on.

   2. A second section of the fifty-third.

   Wherefore hath he mentioned the founder of the city? The fifty-fourth begins.

   2. Its second section, ending with glory, world without end. Amen.
{RULE}

   Homily LV.

   Matt. XVI. 24.

   The fifty-fifth homily.
{RULE}

                                    Indexes
"""


def test_hand_placed_seams_split_a_hidden_homily():
    report = []
    ps = parse_volume(SEAMED.replace("Homily LII.", "Homily I.\n\n   Matt. I. 1.\n\n   One.\n" + RULE + "\n\n   Homily LII.", 1), "npnf110", report)
    got = {(p.chapter, p.text.split(" ")[0]) for p in ps}
    assert (53, "Both") in got and (54, "Wherefore") in got and (55, "The") in got
    assert [p.ref for p in ps if p.chapter == 54] == [
        "St John Chrysostom, Homilies on Matthew 54.1", "St John Chrysostom, Homilies on Matthew 54.2"]


def test_a_seam_not_found_leaves_the_homilies_out():
    report = []
    vol = SEAMED.replace("Wherefore hath he mentioned", "Why did he mention")
    vol = vol.replace("Homily LII.", "Homily I.\n\n   Matt. I. 1.\n\n   One.\n" + RULE + "\n\n   Homily LII.", 1)
    ps = parse_volume(vol, "npnf110", report)
    assert not any(p.chapter in (52, 53, 54) for p in ps)
    assert any("seam" in r for r in report)


MISPRINT = f"""
   Homily I.

   1 Cor. i. 1.

   The first section here.

   [2.] The second section here.

   [3.] The third section here.

   [2.] A misprinted number: the run goes on to four.

   [4.] The fourth section here.
{RULE}

                                    Indexes
"""


def test_a_misprinted_section_is_cited_by_homily_alone():
    report = []
    ps = parse_volume(MISPRINT.replace("Homily I.", "Homily I.", 1), "npnf112", report)
    p = next(p for p in ps if p.text.startswith("A misprinted"))
    assert p.ref == "St John Chrysostom, Homilies on 1 Corinthians 1"
    assert any("misprinted" in r for r in report)
    assert [q.verse for q in ps] == ["1.1", "2.1", "3.1", "0.1", "4.1"]


def test_a_skipped_number_is_never_guessed():
    report = []
    ps = parse_volume(MISPRINT.replace("   [2.] A misprinted number: the run goes on to four.\n\n", "").replace("[4.]", "[5.]"), "npnf112", report)
    assert [(q.verse, q.text) for q in ps] == [("1.1", "The first section here."), ("2.1", "The second section here."), ("0.1", "The third section here."), ("5.1", "The fourth section here.")]
    assert any("runs on to 5" in r for r in report)
    lib = search.Library(search.Index([]), search.Index(ps))
    # A run that touches it is cited by homily alone, from either end.
    for ids, text in [(["CHR-1CO 1:2.1", "CHR-1CO 1:0.1"], "second section here. The third"), (["CHR-1CO 1:0.1", "CHR-1CO 1:5.1"], "third section here. The fourth")]:
        c = quotecheck.check_quote(lib, ids, text)
        assert c.ok and c.ref == "St John Chrysostom, Homilies on 1 Corinthians 1"
