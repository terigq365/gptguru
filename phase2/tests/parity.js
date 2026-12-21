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
  same("quote " + c.ids + " " + c.text.slice(0, 40), { ok: r.ok, ref: r.ref }, { ok: c.ok, ref: c.ref });
});
cases.scrub.forEach((c) => {
  const r = core.scrubProse(idx, c.prose);
  same("scrub " + c.prose.slice(0, 30), { out: r.text, removed: r.removed }, { out: c.out, removed: c.removed });
});

console.log(`${total - fails}/${total} agree` + (fails ? ` (${fails} differ)` : ""));
process.exit(fails ? 1 : 0);
