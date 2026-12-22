// Check that web/core.js gives the same answers as the Python package.
// Usage: node tests/parity.js cases.json   (cases from tests/parity_cases.py)
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const web = path.join(__dirname, "..", "web");
const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(web, "canon.js"), "utf8"), sandbox);
const core = require(path.join(web, "core.js"))(sandbox.window.CANON);
const rows = JSON.parse(fs.readFileSync(path.join(web, "library.json"), "utf8"));
const idx = new core.Index(rows);
const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

let fails = 0, total = 0;
function same(label, a, b) {
  total++;
  if (JSON.stringify(a) !== JSON.stringify(b)) {
    fails++;
    if (fails <= 15) console.log("DIFF", label, "\n  python:", JSON.stringify(b), "\n  js:    ", JSON.stringify(a));
  }
}

cases.search.forEach((c) => same("search " + c.q, idx.search(c.q, 12).map((p) => p.id), c.ids));
cases.refs.forEach((c) => {
  const r = core.lookup(idx, c.q);
  same("refs " + c.q, { ids: r.passages.map((p) => p.id), notes: r.notes }, { ids: c.ids, notes: c.notes });
});
cases.triage.forEach((c) => same("triage " + c.q, core.triage(c.q), c.kind));
cases.quotes.forEach((c) => {
  const r = core.checkQuote(idx, c.ids, c.text);
  same("quote " + c.ids + " " + c.text.slice(0, 40), { ok: r.ok, ref: r.ref, shown: r.text }, { ok: c.ok, ref: c.ref, shown: c.shown });
});
cases.scrub.forEach((c) => {
  const r = core.scrubProse(idx, c.prose);
  same("scrub " + c.prose.slice(0, 30), { out: r.text, removed: r.removed }, { out: c.out, removed: c.removed });
});

if (cases.fathers) {
  const f = JSON.parse(fs.readFileSync(path.join(web, "fathers.json"), "utf8"));
  const fidx = new core.Index(f.rows, f);
  const lib = new core.Library(idx, fidx);
  cases.fathers.search.forEach((c) => same("fathers search " + c.q, fidx.search(c.q, 5).map((p) => p.id), c.ids));
  cases.fathers.quotes.forEach((c) => {
    const r = core.checkQuote(lib, c.ids, c.text);
    same("fathers quote " + c.ids + " " + c.text.slice(0, 40), { ok: r.ok, ref: r.ref, shown: r.text }, { ok: c.ok, ref: c.ref, shown: c.shown });
  });
  cases.fathers.scrub.forEach((c) => {
    const r = core.scrubProse(lib, c.prose);
    same("fathers scrub " + c.prose.slice(0, 30), { out: r.text, removed: r.removed }, { out: c.out, removed: c.removed });
  });
  cases.fathers.clip.forEach((c) => same("clip", core.clip(c.text), c.out));
} else console.log("(no Fathers built: their cases skipped)");

if (cases.councils) {
  const c0 = JSON.parse(fs.readFileSync(path.join(web, "councils.json"), "utf8"));
  const cidx = new core.Index(c0.rows, c0);
  const fj = path.join(web, "fathers.json");
  const fidx = fs.existsSync(fj) ? (() => { const f = JSON.parse(fs.readFileSync(fj, "utf8")); return new core.Index(f.rows, f); })() : null;
  const lib = new core.Library(idx, fidx, cidx);
  cases.councils.search.forEach((c) => same("councils search " + c.q, cidx.search(c.q, 4).map((p) => p.id), c.ids));
  cases.councils.quotes.forEach((c) => {
    const r = core.checkQuote(lib, c.ids, c.text);
    same("councils quote " + c.ids + " " + c.text.slice(0, 40), { ok: r.ok, ref: r.ref, shown: r.text }, { ok: c.ok, ref: c.ref, shown: c.shown });
  });
  cases.councils.scrub.forEach((c) => {
    const r = core.scrubProse(lib, c.prose);
    same("councils scrub " + c.prose.slice(0, 30), { out: r.text, removed: r.removed }, { out: c.out, removed: c.removed });
  });
} else console.log("(no definitions built: their cases skipped)");

console.log(`${total - fails}/${total} agree` + (fails ? ` (${fails} differ)` : ""));
process.exit(fails ? 1 : 0);
