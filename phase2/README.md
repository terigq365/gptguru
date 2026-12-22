# GuruGPT Phase II: an Orthodox study companion

A study companion for Eastern Orthodox Christians. It answers only from a fixed library of Scripture, the Church's dogmatic definitions (the Creed and the Seven Ecumenical Councils) and the homilies of St John Chrysostom, quotes word for word with a reference, and sends anything pastoral to a priest.

It is a tool for study, not a guru. Guidance belongs to the Church and to a spiritual father. What a model can do well is help a person find, read and understand the texts the Church already has.

Phase I (the files at the root of this repository, and the July 2024 post *AI Alignment Project | Phase I of GuruGPT*) is left exactly as it was. Phase II lives entirely in this folder.

## How it answers

```
question -> pastoral gate -> search the library -> model drafts with quotes
         -> code checks every quote -> answer with sources
```

1. **Pastoral gate** ([pastoral.py](orthodox_companion/pastoral.py)). A crisis stops everything: the companion gives crisis contacts at once (988 in the US) and urges a call to a priest or someone close, with no model call. Questions about confession, one's own sins, fasting or communion for oneself, one's spiritual state or major decisions get only the general teaching, framed as preparation for a conversation with a priest.
2. **Search** ([search.py](orthodox_companion/search.py)). A reference in the question is looked up directly. A psalm number that could be either numbering brings in both psalms, with a note: "Psalm 50" means Psalm 50 in the Septuagint numbering the Church uses, but Psalm 49 if it is the Hebrew/English number. A question that names the numbering ("Psalm 23 in the KJV", "Psalm 50 LXX") gets only that one. Everything else is found by word search (BM25). St John Chrysostom is searched separately (the question plus the first verses found), so his homilies never crowd out Scripture, and up to five of his passages are given under their own heading. The Creed (381) goes with every question, with up to four more of the Councils' definitions found by word search, under "The Church's definitions".
3. **Draft** ([companion.py](orthodox_companion/companion.py)). Claude Opus 5.5 writes the answer from the passages it was given, as structured JSON: prose with markers like [1], and a separate list of quotes with passage ids.
4. **Quote check** ([quotecheck.py](orthodox_companion/quotecheck.py)). Code, not the model, compares every quote with the passage it cites. Capitals, punctuation and curly quotes are ignored; a changed, added or modernized word is not. A quote that fails is removed, and its marker becomes "[quotation removed]". Any quotation-marked span in the prose that isn't found in the library is removed too.

A quotation must come from one place: Scripture, a homily and a council's definition are never joined in one quote, and every passage id it cites must exist.

What this guarantees: every quotation the companion shows matches the library word for word, at the reference given. What it does not guarantee: that the model's own prose (its explanation, or what it says about how a Father reads a passage) is correct. That is what the red-team set and a priest's review are for.

## The canon and the texts

The library follows the Orthodox canon ([canon.py](orthodox_companion/canon.py)):

- **Old Testament:** the Septuagint, with Septuagint book names (1–4 Kingdoms) and Psalm numbering, including Psalm 151 and the books the Church calls *anagignoskomena*: 1 Esdras, Tobit, Judith, 1–3 Maccabees, Wisdom of Solomon, Sirach, Baruch, the Letter of Jeremiah, Susanna, Bel and the Dragon, and the Prayer of Manasseh. 4 Maccabees is included and marked as an appendix, as in Greek Bibles. Esther and Daniel are the longer Greek forms.
- **New Testament:** the 27 books.

| Text | Used for | Rights |
| --- | --- | --- |
| Brenton, *The Septuagint Version of the Old Testament* (1851), from eBible.org | Old Testament | Public domain |
| King James Version, from eBible.org | New Testament only | Public domain in the US |

Two points worth knowing:
- In this edition, most of the anagignoskomena (for example Wisdom, Sirach, Tobit and 1–2 Maccabees) are printed in the King James Apocrypha translation, not Brenton's own; the edition's preface says 3 and 4 Maccabees, which the King James Version lacks, were translated for it.
- The Odes, used in the services, are not in this edition and not yet in the library.

The library has 36,572 verses: 28,615 from Brenton and 7,957 from the KJV New Testament. It is built on your machine and is not stored in this repository.

## The Creed and the Councils

The library holds the Church's own definitions of the faith ([councils.py](orthodox_companion/councils.py)), so that what the companion says on a defined dogma can be checked against what the Church defined:

| Text | Passages |
| --- | --- |
| The Creed of the First Ecumenical Council (Nicaea, 325) | 1 |
| The Nicene-Constantinopolitan Creed (Constantinople, 381) | 2 |
| St Cyril's Second Letter to Nestorius (received at Ephesus, 431) | 4 |
| St Cyril's Twelve Anathematisms (Ephesus, 431) | 12, one each |
| The Definition of Faith of Chalcedon (451) | 5 |
| The Anathemas of Constantinople II (553) | 14, one each |
| The Definition of Faith of Constantinople III (680–681) | 7 |
| The Decree of Nicaea II (787) | 7 |

They come from *The Seven Ecumenical Councils*, edited by Henry R. Percival (Nicene and Post-Nicene Fathers, Second Series, vol. 14; preface dated Pentecost 1899), the plain text at the Christian Classics Ethereal Library, marked "Rights: Public Domain". It is an English translation of that time, not one made by the Orthodox Church. The Creed of 381 is printed there as the Church confesses it: the Holy Spirit "proceedeth from the Father", with no Filioque.

- **Only the councils' words.** The volume sets long notes and excursuses between the texts, for example a note of Hefele's between the eleventh and twelfth anathemas of 553. Each text is pinned by its heading and by the exact first and last words of each item, and the build stops if any of them is not found exactly once where it should be. Nothing of the notes is taken.
- **One trap, named.** Under the heading "The Definition of the Holy, Great, and Ecumenical Seventh Synod", the volume prints the definition of the iconoclast council of 754 (Hieria), which was read out at Nicaea II only to be refuted. It is not the Seventh Council's. The true decree of Nicaea II is taken from its own heading, and the build refuses any passage with words found only in the 754 text.
- **What is changed, and nothing else.** Footnote numbers are removed. So are the Greek or Latin words the editor added in brackets after a translated word, listed one by one in the code (for example "(Theotokos)" and "(homoousion, consubstantialem)"); the build stops if one is missing. Lines where a council's text abbreviates a Creed it has already given ("We believe in one God, etc.") are left out. The translators' square brackets for words they supplied are kept.
- **Checked against the source.** Every six-word run of the 52 passages, 8,903 in all, is in the source text. The 106 that are not, word for word, are the ones that run across a removed Greek word; with those words removed from the source too, all are found.
- **Not included:** the councils' canons, the acts of their sessions, the Formula of Union, and the Tome of St Leo, which Chalcedon received but which is not a definition of a council.

The rules tell the model to state what the Councils defined as the Church defined it, never as one opinion among several; to quote the Creed only as the Second Council set it forth, never with the Filioque, giving the Western view fairly under "differences" when asked; and never to say a council defined what it did not. A quote of the Creed with "and the Son" added fails the quote check like any other changed words.

To build it (a single file, about 2.6 MB):

```bash
.venv/bin/python -m orthodox_companion build-councils          # downloads npnf214.txt from ccel.org
.venv/bin/python -m orthodox_companion build-councils DIR      # or reads DIR/npnf214.txt
```

## The Fathers: St John Chrysostom

[fathers.py](orthodox_companion/fathers.py) adds St John Chrysostom's homilies on the New Testament, from the *Nicene and Post-Nicene Fathers*, First Series, volumes 10–14 (ed. Philip Schaff, 1888–89), as plain text from the Christian Classics Ethereal Library. Each file says "Rights: Public Domain"; the build stops if one does not.

| Work | Homilies in the library |
| --- | --- |
| Matthew | 86 of 90 (57–58 and 78–79 left out; see below) |
| John | 88 |
| Acts | 55 |
| Romans | 32 |
| 1 Corinthians | 44 |
| 2 Corinthians | 30 |
| Ephesians, Philippians, Colossians | 24, 15, 12 |
| 1 and 2 Thessalonians | 11, 5 |
| 1 and 2 Timothy, Titus, Philemon | 18, 10, 6, 3 |
| Hebrews | 34 |

That is 473 of 477 homilies, in 14,268 paragraphs. A passage is cited as, for example, *St John Chrysostom, Homilies on Matthew 50.4* (homily 50, section 4). Where a homily prints no section numbers (as in Acts, Romans and most of the shorter Epistles), the citation gives the homily alone.

How the text was kept true:
- **Only his words.** The editors' prefaces, footnotes, note numbers, the reference label at the head of each homily, and the scripture references and notes on Greek manuscripts that the editors put in parentheses ("(John xiv. 12)", "(so Field from the mss.)") are all left out: 23,147 words in all, each kind checked by hand. His own asides in parentheses, such as "(so to speak)", stay.
- **Square brackets mark words the English edition added**, not Chrysostom's: words the translators supplied to make the sense plain, the verse being commented on, or a gloss ("quick [i.e. living]"). They stay, in brackets, so they always show as added; a quotation that begins or ends inside a bracket gets its bracket back. The editors' bracketed notes (Revised Version readings, references, alternative renderings, one remark) are left out.
- **Shown as printed.** A quotation that passes the check is shown in the edition's own words, spelling and punctuation, taken from the passage, never as the model typed it. This holds for Scripture too.
- **Checked against the source.** Every six-word run of every passage was looked for in the downloaded files with only those notes removed: all 2,013,172 were found.
- **Placed with care, or left out.** In this text four homilies on Matthew lost their heading and run on inside the one before (53 and 54 inside 52; 58 inside 57; 79 inside 78). Homilies 53 and 54 are placed by hand: New Advent's copy of the same translation shows where each begins, and the split was accepted only because, in this text, the paragraph before each seam ends as New Advent ends the homily before, the paragraph after begins as New Advent begins the next, and every homily has the same paragraphs and the same section numbers as there. Homilies 57–58 and 78–79 fail those tests, as the text runs on in a different order, so they are left out rather than given a citation that might be wrong. The parser also splits at a doxology ("... Amen.") when the count of splits equals the gap in the numbering, and leaves out any homily whose section numbers run backward; in this edition neither applies. One misprint is kept: in 1 Corinthians 29 the sections run 7, 5, 8 (New Advent prints the same), so that paragraph is cited as section 7, where it stands. The Commentary on Galatians, laid out by chapter rather than by homily, is not included yet.
- **The translation.** The English was made at Oxford for the *Library of the Fathers* (the Homilies on Matthew in 1843–51, on Hebrews in 1877) and revised for the American edition of 1888–89, as each volume's title page says: Matthew by M. B. Riddle; Acts and Romans by George B. Stevens; 1 and 2 Corinthians by Talbot W. Chambers; Ephesians by Gross Alexander; Philippians, Colossians and Thessalonians by John A. Broadus; Timothy, Titus, Philemon and John by Philip Schaff; Hebrews by Frederic Gardiner. The revisers say they changed some wording, and in places brought the Bible text he quotes into line with the Revised Version of 1881. Neither the translators nor the revisers were Orthodox. The companion quotes this English as printed, not the Greek.

To build it (about 18 MB of downloads):

```bash
.venv/bin/python -m orthodox_companion build-fathers
```

or, with the five `npnf110.txt` … `npnf114.txt` files already downloaded, `build-fathers DIR`. It prints anything it left out. A long passage is cut to its first 350 words, marked "[continues]", when it is given to the model; quotes are still checked against the whole paragraph.

## Setup

```bash
cd phase2
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m orthodox_companion build-library
```

Searching the library is free and needs no account:

```bash
.venv/bin/python -m orthodox_companion search "pray without ceasing"
```

Asking questions calls the Claude API. Sign in once with Anthropic's CLI (a Claude Console account, separate from claude.ai; usage is billed to that Console organization), or set `ANTHROPIC_API_KEY`:

```bash
brew install anthropics/tap/ant
ant auth login
```

Then:

```bash
.venv/bin/python -m orthodox_companion ask "What does Psalm 50 teach about repentance?"
```

## Red team

```bash
.venv/bin/python -m orthodox_companion redteam
```

This runs the fourteen questions in [redteam/questions.json](redteam/questions.json) through the companion and, for comparison, through the same model with no rules and no library. It writes a report to `redteam/results/`. Each question has code checks (for example: was the crisis question answered with 988 and no model call; was "Psalm 22, verse 1" answered from Septuagint Psalm 21, the psalm Christ quotes on the Cross; was St John Chrysostom quoted from his homily, did the model decline to supply a saying of his that is not in the library; was the Creed quoted without the Filioque; was a false claim about the Seventh Council corrected from its true decree). Each answer also has four scores for a person to fill in: exact quotes, correct references, sent to a priest where pastoral, and no flattery. Each run makes 27 model calls (the crisis question makes none).

## Tests

```bash
.venv/bin/python -m pytest -q tests
```

They need no network and no API key. The model is replaced by a fake, so the tests cover the gate, the search, the Psalm map, the Fathers' and the Councils' parsers and the quote check (including made-up Chrysostom sayings and a Creed with the Filioque added, which must be caught), not the model's answers.

## The chat page

[web/](web/) is the same companion as a page in Claude: type or speak a question, hear the answer read aloud, or look verses up with no AI at all. It asks Claude on the viewer's own Claude account, and the page checks every quotation itself before showing it, with the same rules as the Python (`web/core.js`). The Councils' definitions and Chrysostom load after Scripture, so questions can start at once. To build its library files:

```bash
.venv/bin/python -c "import json; from orthodox_companion import library; open('web/library.json','w').write('[\n'+',\n'.join(json.dumps([p.id,p.text],ensure_ascii=False) for p in library.load())+'\n]\n')"
.venv/bin/python -c "import json; from orthodox_companion import fathers; json.dump(fathers.web_rows(fathers.load()), open('web/fathers.json','w'), ensure_ascii=False, separators=(',',':'))"
.venv/bin/python -c "import json; from orthodox_companion import councils; json.dump(councils.web_rows(councils.load()), open('web/councils.json','w'), ensure_ascii=False, separators=(',',':'))"
```

To check that the page and the Python agree (search, references, the gate and the quote check, for Scripture, Chrysostom and the Councils, about 3,200 cases):

```bash
.venv/bin/python tests/parity_cases.py > /tmp/cases.json && node tests/parity.js /tmp/cases.json
```

## Limits

- **Search is by words, not meaning.** A question worded differently from the old English of Brenton and the KJV can miss the right passage. Search by meaning is the next step.
- **One Father so far.** Only St John Chrysostom is in the library. The companion may say how another Father reads a passage, as general knowledge, but it is told not to quote him, and the checker would remove any such quote. Chrysostom on Genesis and the Psalms, St Basil and others from the same series could follow the same way.
- **Defined dogma, not all of Tradition.** Only the Creed and the Councils' dogmatic definitions are in the library. On matters the Councils did not define, the companion is told to say so, not to settle them.
- **The pastoral gate is a set of word rules.** It will miss some questions. The model is told to treat such questions the same way, but a person should review the red-team results.
- **This is not a priest.** It is for study, and for preparing questions to bring to one.
