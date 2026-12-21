"""Command line.

  python -m orthodox_companion build-library        download the texts, build the library
  python -m orthodox_companion ask "question"       ask one question
  python -m orthodox_companion search "words"       search the library (no model, free)
  python -m orthodox_companion redteam [--no-baseline]
"""

import argparse
import sys

from . import library, search


def main(argv=None):
    ap = argparse.ArgumentParser(prog="orthodox_companion")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-library")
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

    index = search.Index(library.load())

    if args.cmd == "search":
        passages, notes = search.lookup(index, args.words)
        for n in notes:
            print("Note:", n)
        for p in passages + index.search(args.words, args.k):
            print(f"{p.ref}: {p.text}")
        return 0

    from .companion import Companion

    comp = Companion(index)
    if args.cmd == "ask":
        print(comp.ask(args.question).render())
        return 0

    from . import redteam

    path = redteam.run(comp, redteam.load_questions(), baseline=not args.no_baseline)
    print(f"Report: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
