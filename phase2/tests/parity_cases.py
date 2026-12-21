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

from orthodox_companion import library, pastoral, quotecheck, search  # noqa: E402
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
        cases["quotes"].append({"ids": [p.id], "text": v, "ok": c.ok, "ref": c.ref})
cases["quotes"].append({"ids": ["JHN 99:1"], "text": "x", "ok": False, "ref": "JHN 99:1"})

for prose in [
    'St Seraphim said "the true aim of our Christian life is acquiring the Holy Spirit".',
    'As it is written, \u201cIn the beginning was the Word, and the Word was with God\u201d [1].',
    'He said "go in peace" to her.',
]:
    out, removed = quotecheck.scrub_prose(idx, prose)
    cases["scrub"].append({"prose": prose, "out": out, "removed": removed})

json.dump(cases, sys.stdout, ensure_ascii=False)
