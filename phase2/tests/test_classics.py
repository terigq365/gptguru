"""St Athanasius, St Basil and St Gregory: taken strictly, cited by name.

No network: the parser runs on small volumes written here in the layout of the
real files, and the quote checks use passages copied from the real library.
"""

import pytest

from orthodox_companion import classics, quotecheck, search
from orthodox_companion.fathers import FatherPassage, SOURCE

RULE = "     " + "_" * 66

ATHANASIUS = f"""
   Rights: Public Domain

   On the Incarnation of the Word.
   ------------------------

   §1. Introductory.--The editor's summary, which must not go in.

   Whereas in what precedes we have drawn out [192] a sufficient account. 2. For
   the more He is mocked, the more witness does He give.
{RULE}
   [192] See Contra Gentes, i. A footnote, which must not go in.
{RULE}

   §2. Second summary, not his words.

   The second chapter begins. 2. And goes on, through honour and might and
   glory for ever and ever. Amen.
{RULE}
"""


def test_chapters_and_sections_are_his_numbering_and_notes_stay_out(monkeypatch):
    monkeypatch.setitem(classics.EXPECTED, "ATH-INC", {"chapters": 2})
    ps = classics.parse_athanasius(ATHANASIUS)
    assert [p.id for p in ps] == ["ATH-INC 1:1.1", "ATH-INC 1:2.1", "ATH-INC 2:1.1", "ATH-INC 2:2.1"]
    assert ps[0].text == "Whereas in what precedes we have drawn out a sufficient account."
    assert ps[1].ref == "St Athanasius the Great, On the Incarnation 1.2"
    assert not any("summary" in p.text or "footnote" in p.text for p in ps)


def test_a_missing_chapter_stops_the_build(monkeypatch):
    monkeypatch.setitem(classics.EXPECTED, "ATH-INC", {"chapters": 3})
    with pytest.raises(ValueError, match="chapters found"):
        classics.parse_athanasius(ATHANASIUS)


def test_a_listed_greek_word_must_be_found_as_often_as_listed(tmp_path, monkeypatch):
    # Every volume must parse, and each listed removal must be found exactly.
    monkeypatch.setitem(classics.EXPECTED, "ATH-INC", {"chapters": 2})
    monkeypatch.setattr(classics, "PARSERS", [("npnf204", classics.parse_athanasius)])
    monkeypatch.setitem(classics.GLOSSES, "ATH-INC", {" (dia)": 1})
    (tmp_path / "npnf204.txt").write_text(ATHANASIUS)
    with pytest.raises(ValueError, match="found 0 times, listed 1"):
        classics.build(tmp_path, out=tmp_path / "out.jsonl")


def test_build_refuses_a_file_not_marked_public_domain(tmp_path, monkeypatch):
    monkeypatch.setattr(classics, "PARSERS", [("npnf204", classics.parse_athanasius)])
    (tmp_path / "npnf204.txt").write_text(ATHANASIUS.replace("Public Domain", "All rights reserved"))
    with pytest.raises(ValueError, match="not marked public domain"):
        classics.build(tmp_path, out=tmp_path / "out.jsonl")


def test_an_unnumbered_section_is_left_out_not_guessed():
    assert ("GRE-OR", 29, 18) in classics.SEAMS
    assert classics.EXPECTED["GRE-OR"]["sections"] == {27: 9, 28: 31, 29: 21, 30: 21, 31: 33}


# --- quoting them: copied from the real library ---------------------------

ATH = FatherPassage("ATH-INC 54:3.1", SOURCE, "ATH-INC", 54, "3.1",
                    "For He was made man that we might be made God; and He manifested Himself by a body that we might "
                    "receive the idea of the unseen Father; and He endured the insolence of men that we might inherit "
                    "immortality.")
BAS = FatherPassage("BAS-SPI 18:45.1", SOURCE, "BAS-SPI", 18, "45.1",
                    "For we do not count by way of addition, gradually making increase from unity to multitude, and "
                    "saying one, two, and three,--nor yet first, second, and third.")


@pytest.fixture
def lib():
    return search.Library(search.Index([]), search.Index([ATH, BAS]))


def test_each_father_is_cited_by_his_own_name(lib):
    c = quotecheck.check_quote(lib, ["ATH-INC 54:3.1"], "He was made man that we might be made God")
    assert c.ok and c.ref == "St Athanasius the Great, On the Incarnation 54.3"
    c = quotecheck.check_quote(lib, ["BAS-SPI 18:45.1"], "we do not count by way of addition")
    assert c.ok and c.ref == "St Basil the Great, On the Holy Spirit 18.45"


def test_one_fathers_words_are_never_given_to_another(lib):
    assert not quotecheck.check_quote(lib, ["BAS-SPI 18:45.1"], "He was made man that we might be made God").ok
    assert not quotecheck.check_quote(lib, ["ATH-INC 54:3.1", "BAS-SPI 18:45.1"], "immortality. For we do not count").ok


def test_a_paraphrase_of_a_famous_saying_fails(lib):
    assert not quotecheck.check_quote(lib, ["ATH-INC 54:3.1"], "God became man so that man might become god").ok
