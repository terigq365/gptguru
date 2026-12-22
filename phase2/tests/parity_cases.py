"""Write the cases the JavaScript port must agree on, with Python's answers.

  python tests/parity_cases.py > /tmp/cases.json
  node tests/parity.js /tmp/cases.json

The cases cover search, references, the gate, and the quote check on real
verses (exact, trimmed, with an ellipsis, and with one word changed).
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orthodox_companion import fathers, library, pastoral, quotecheck, search  # noqa: E402
from test_companion import CRISIS_Q, PASTORAL_Q, STUDY_Q  # noqa: E402

idx = search.Index(library.load())
rng = random.Random(7)

QUERIES = [
    "pray without ceasing", "the Word was made flesh", "have mercy upon me", "repentance and tears",
    "anger", "how should I forgive my brother", "the light of the world", "fasting and prayer",
    "Wisdom of Solomon death", "Psalm 22, verse 1?", "John 3:16", "Matthew 5:3-10", "Ps 50:3 LXX",
    "What is 1 John about?", "1 Corinthians 13", "psalm 116", "Psalm 151", "theotokos virgin",
    "humility pride", "the Lord is my shepherd", "What does Psalm 50 teach about repentance?",
    "Psalm 23 in the KJV", "Psalm 147:1", "Psalm 51 (Hebrew numbering)", "Psalm 10",
]

cases = {"search": [], "refs": [], "triage": [], "quotes": [], "scrub": []}
for q in QUERIES:
    cases["search"].append({"q": q, "ids": [p.id for p in idx.search(q, 12)]})
    ps, notes = search.lookup(idx, q)
    cases["refs"].append({"q": q, "ids": [p.id for p in ps], "notes": notes})
for q in CRISIS_Q + PASTORAL_Q + STUDY_Q + ["I\u2019m in danger here", "Can I fast on Saturday?"]:
    cases["triage"].append({"q": q, "kind": pastoral.triage(q).kind})

for p in rng.sample(idx.passages, 400):
    words = p.text.split()
    if len(words) < 6:
        continue
    a = rng.randrange(0, len(words) - 4)
    b = rng.randrange(a + 3, len(words) + 1)
    trimmed = " ".join(words[a:b])
    variants = [p.text, trimmed, " ".join(words[:2]) + " ... " + " ".join(words[-2:])]
    w = words[:]
    j = rng.randrange(len(w))
    w[j] = "zzz" + w[j]
    variants.append(" ".join(w))
    for v in variants:
        c = quotecheck.check_quote(idx, [p.id], v)
        cases["quotes"].append({"ids": [p.id], "text": v, "ok": c.ok, "ref": c.ref, "shown": c.text})
for ids, t in [(["JHN 1:1", "JHN 3:16"], "In the beginning ... For God so loved"), (["JHN 1:51", "JHN 2:1"], "heaven open ... the third day"),
              (["PSA 50:4", "PSA 50:3"], "Have mercy"), (["MAT 25:40", "MAT 25:41"], "ye have done it unto me ... Depart from me")]:
    c = quotecheck.check_quote(idx, ids, t)
    cases["quotes"].append({"ids": ids, "text": t, "ok": c.ok, "ref": c.ref, "shown": c.text})
cases["quotes"].append({"ids": ["JHN 99:1"], "text": "x", "ok": False, "ref": "JHN 99:1", "shown": "x"})

for prose in [
    'St Seraphim said "the true aim of our Christian life is acquiring the Holy Spirit".',
    'As it is written, \u201cIn the beginning was the Word, and the Word was with God\u201d [1].',
    'He said "go in peace" to her.',
]:
    out, removed = quotecheck.scrub_prose(idx, prose)
    cases["scrub"].append({"prose": prose, "out": out, "removed": removed})

# The Fathers, when built: search, references, quotes from him, mixed quotes, clipping.
fps = fathers.load()
if fps:
    fidx = search.Index(fps)
    lib = search.Library(idx, fidx)
    cases["fathers"] = {"search": [], "quotes": [], "scrub": [], "clip": []}
    for q in QUERIES + ["honor Christ's body naked poor", "almsgiving", "the theatre", "Amen"]:
        cases["fathers"]["search"].append({"q": q, "ids": [p.id for p in fidx.search(q, 5)]})
    for p in rng.sample(fps, 300):
        words = p.text.split()
        if len(words) < 6:
            continue
        a = rng.randrange(0, len(words) - 4)
        b = rng.randrange(a + 3, min(len(words), a + 40) + 1)
        w = words[a:b]
        j = rng.randrange(len(w))
        changed = w[:j] + ["zzz" + w[j]] + w[j + 1:]
        for v in [" ".join(w), " ".join(changed)]:
            c = quotecheck.check_quote(lib, [p.id], v)
            cases["fathers"]["quotes"].append({"ids": [p.id], "text": v, "ok": c.ok, "ref": c.ref, "shown": c.text})
        cases["fathers"]["clip"].append({"text": p.text, "out": fathers.clip(p.text)})
    # A run of paragraphs, a mixed quote, a missing id
    ps2 = [p for p in fps if p.book == "CHR-MAT" and p.chapter == 50][:3]
    for ids, text in [
        ([p.id for p in ps2], " ".join(ps2[0].text.split()[:5]) + " ... " + " ".join(ps2[-1].text.split()[-5:])),
        (["1TH 5:17", fps[0].id], "Pray without ceasing"),
        ([fps[0].id, "CHR-MAT 999:1.1"], " ".join(fps[0].text.split()[:5])),
    ]:
        c = quotecheck.check_quote(lib, ids, text)
        cases["fathers"]["quotes"].append({"ids": ids, "text": text, "ok": c.ok, "ref": c.ref, "shown": c.text})
    for p in [p for p in fps if "[" in p.text][:: 25][:40]:
        w = p.text.split()
        k = next(i for i, x in enumerate(w) if "[" in x)
        for v in [" ".join(w[k : k + 6]), " ".join(w[max(0, k - 3) : k + 1]), " ".join(w[:3]) + " ... " + " ".join(w[k : k + 2])]:
            c = quotecheck.check_quote(lib, [p.id], v)
            cases["fathers"]["quotes"].append({"ids": [p.id], "text": v, "ok": c.ok, "ref": c.ref, "shown": c.text})
    long = max(fps, key=lambda p: len(p.text))
    cases["fathers"]["clip"].append({"text": long.text, "out": fathers.clip(long.text)})
    for prose in ['He says "Neglect Him not when naked; do not while here thou honorest Him".',
                  'He says "the rich man is a steward of the goods of the poor".']:
        out, removed = quotecheck.scrub_prose(lib, prose)
        cases["fathers"]["scrub"].append({"prose": prose, "out": out, "removed": removed})

json.dump(cases, sys.stdout, ensure_ascii=False)
