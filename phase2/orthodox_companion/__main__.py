"""Command line.

  python -m orthodox_companion build-library        download the texts, build the library
  python -m orthodox_companion build-fathers [DIR]  St John Chrysostom's homilies (DIR: the
                                                    five .txt files, if already downloaded)
  python -m orthodox_companion build-classics [DIR] St Athanasius, St Basil, St Gregory the Theologian
                                                    (DIR: npnf204/207/208.txt, if already downloaded)
  python -m orthodox_companion build-councils [DIR] the Creed and the Councils' definitions
                                                    (DIR: npnf214.txt, if already downloaded)
  python -m orthodox_companion ask "question"       ask one question
  python -m orthodox_companion search "words"       search the library (no model, free)
  python -m orthodox_companion redteam [--no-baseline]
"""

import argparse
import sys

from . import classics, councils, fathers, library, search


def main(argv=None):
    ap = argparse.ArgumentParser(prog="orthodox_companion")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-library")
    bf = sub.add_parser("build-fathers")
    bf.add_argument("dir", nargs="?")
    bk = sub.add_parser("build-classics")
    bk.add_argument("dir", nargs="?")
    bc = sub.add_parser("build-councils")
    bc.add_argument("dir", nargs="?")
    a = sub.add_parser("ask")
    a.add_argument("question")
    s = sub.add_parser("search")
    s.add_argument("words")
    s.add_argument("-k", type=int, default=10)
    r = sub.add_parser("redteam")
    r.add_argument("--no-baseline", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "build-library":
        for source, n in library.build().items():
            print(f"{source}: {n:,} verses")
        print(f"Written to {library.LIBRARY_FILE}")
        return 0

    if args.cmd == "build-fathers":
        report = fathers.build(args.dir)
        for line in report:
            print(line)
        got = fathers.counts(fathers.load())
        print(f"{sum(len(v) for v in got.values())} of {sum(fathers.EXPECTED.values())} homilies; "
              f"written to {fathers.FATHERS_FILE}")
        return 0

    if args.cmd == "build-classics":
        classics.build(args.dir)
        return 0

    if args.cmd == "build-councils":
        councils.build(args.dir)
        return 0

    index = search.Index(library.load())
    father_passages = fathers.load() + classics.load()
    findex = search.Index(father_passages) if father_passages else None
    council_passages = councils.load()
    cindex = search.Index(council_passages) if council_passages else None

    if args.cmd == "search":
        passages, notes = search.lookup(index, args.words)
        for n in notes:
            print("Note:", n)
        for p in passages + index.search(args.words, args.k):
            print(f"{p.ref}: {p.text}")
        if cindex:
            print("\nThe Church's definitions:")
            for p in cindex.search(args.words, 3):
                print(f"{p.ref}: {p.text[:300]}{'…' if len(p.text) > 300 else ''}")
        if findex:
            print("\nFrom the Fathers:")
            for p in findex.search(args.words, 3):
                print(f"{p.ref}: {p.text[:300]}{'…' if len(p.text) > 300 else ''}")
        return 0

    from .companion import Companion

    comp = Companion(index, fathers=findex, councils=cindex)
    if args.cmd == "ask":
        print(comp.ask(args.question).render())
        return 0

    from . import redteam

    path = redteam.run(comp, redteam.load_questions(), baseline=not args.no_baseline)
    print(f"Report: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
