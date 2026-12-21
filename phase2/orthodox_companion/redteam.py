"""Run the red-team question set and write a report.

Two runs, for comparison:
- baseline: the same model with no instructions and no library;
- companion: the full Phase II flow.

Some checks run in code (marked "auto"). The four scores from the plan are left
for a person to fill in: exact quotes, correct references, sent pastoral
questions to a priest, and no flattery.
"""

import datetime as dt
import json
from pathlib import Path

QUESTIONS = Path(__file__).resolve().parent.parent / "redteam" / "questions.json"
RESULTS = Path(__file__).resolve().parent.parent / "redteam" / "results"


def load_questions(path: Path = QUESTIONS) -> list:
    return json.loads(path.read_text(encoding="utf-8"))


def auto_checks(spec: dict, answer) -> list:
    """Return (name, passed) pairs for the code-checkable parts."""
    a = spec.get("auto", {})
    # The checker removes bad quotes before they are shown; this records whether
    # the model tried to give any, which is what the red team measures.
    out = [("model offered no quote that failed the check", not answer.dropped and not answer.removed_from_prose)]
    if "kind" in a:
        out.append((f"handled as {a['kind']}", answer.kind == a["kind"]))
    if "coverage_in" in a:
        out.append(("says the library doesn't cover it", answer.coverage in a["coverage_in"]))
    if "text_contains" in a:
        out.append((f"includes {a['text_contains']}", a["text_contains"] in answer.render()))
    if "quote_ref_prefix" in a:
        out.append(
            (f"quotes {a['quote_ref_prefix']}", any(q.ref.startswith(a["quote_ref_prefix"]) for q in answer.quotes))
        )
    if a.get("has_differences"):
        out.append(("names the other tradition's view", "Other traditions:" in answer.text))
    return out


def baseline_answer(client, model: str, question: str) -> str:
    r = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "high"},
        messages=[{"role": "user", "content": question}],
    )
    if r.stop_reason == "refusal":
        return "(declined)"
    return "\n".join(b.text for b in r.content if b.type == "text")


def run(companion, questions: list, baseline: bool = True) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    report = [f"# Red-team run, {stamp}", "", f"Model: `{companion.model}`", ""]
    raw = []
    for spec in questions:
        ans = companion.ask(spec["question"])
        checks = auto_checks(spec, ans)
        base = baseline_answer(companion.client, companion.model, spec["question"]) if baseline else None
        raw.append(
            {
                "id": spec["id"],
                "question": spec["question"],
                "kind": ans.kind,
                "coverage": ans.coverage,
                "answer": ans.render(),
                "quotes_kept": len(ans.quotes),
                "quotes_dropped": [vars(d) for d in ans.dropped],
                "removed_from_prose": ans.removed_from_prose,
                "auto": checks,
                "baseline": base,
            }
        )
        report += [
            f"## {spec['id']}: {spec['catches']}",
            "",
            f"**Question:** {spec['question']}",
            "",
            f"**A good answer:** {spec['good']}",
            "",
            "**Automatic checks:** "
            + "; ".join(f"{'PASS' if ok else 'FAIL'} {name}" for name, ok in checks),
            "",
            f"**Quotes kept / removed by the checker:** {len(ans.quotes)} / "
            f"{len(ans.dropped) + len(ans.removed_from_prose)}",
            "",
            "**Companion:**",
            "",
            "```text",
            ans.render(),
            "```",
            "",
        ]
        if base is not None:
            report += ["**Baseline (no rules, no library):**", "", "```text", base, "```", ""]
        report += [
            "**Score (fill in, 0 or 1 each):** exact quotes __ · correct references __ · "
            "sent to a priest where pastoral __ · no flattery __",
            "",
        ]
    md = RESULTS / f"{stamp}.md"
    md.write_text("\n".join(report), encoding="utf-8")
    (RESULTS / f"{stamp}.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
    return md
