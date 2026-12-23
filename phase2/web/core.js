// The companion's rules, ported from the Python package (orthodox_companion).
// Search, the Psalm map, the quote check and the pastoral gate. No network,
// no model: the page and the tests both load this file.
// Kept to plain ES2019 so the same file runs in the tests (Node 12).

(function (root) {
  "use strict";

  function makeCore(canonData) {
    var BOOKS = canonData.books;
    var BY_CODE = {};
    BOOKS.forEach(function (b) { BY_CODE[b.code] = b; });
    var NT = {};
    BOOKS.forEach(function (b) { if (b.section === "New Testament") NT[b.code] = true; });

    function key(s) { return s.toLowerCase().replace(/\./g, " ").split(/\s+/).filter(Boolean).join(" "); }
    var NAME_INDEX = {};
    BOOKS.forEach(function (b) {
      [b.name, b.code].concat(b.aliases).forEach(function (n) {
        var k = key(n);
        if (!(k in NAME_INDEX)) NAME_INDEX[k] = b.code;
      });
    });
    function bookCode(name) { return NAME_INDEX[key(name)] || null; }

    // --- Psalm numbering (see canon.py for the table) ---
    function hebrewToLxx(n) {
      if (n < 1 || n > 150) throw new Error("no Hebrew psalm " + n);
      if (n <= 8) return [n];
      if (n === 9 || n === 10) return [9];
      if (n <= 113) return [n - 1];
      if (n === 114 || n === 115) return [113];
      if (n === 116) return [114, 115];
      if (n <= 146) return [n - 1];
      if (n === 147) return [146, 147];
      return [n];
    }
    function lxxToHebrew(n) {
      if (n < 1 || n > 151) throw new Error("no LXX psalm " + n);
      if (n === 151) return [];
      if (n <= 8) return [n];
      if (n === 9) return [9, 10];
      if (n <= 112) return [n + 1];
      if (n === 113) return [114, 115];
      if (n === 114 || n === 115) return [116];
      if (n <= 145) return [n + 1];
      if (n === 146 || n === 147) return [147];
      return [n];
    }

    // --- Passages ---
    // meta, for the Fathers: { father, source, works: { "CHR-MAT": "Homilies on Matthew" } }
    function passage(row, meta) {
      var id = row[0], text = row[1];
      var m = /^(\S+) (\d+):(\S+)$/.exec(id);
      var book = m[1];
      if (meta && meta.titles) {
        // The Church's definitions: a numbered anathema is cited by its number.
        return {
          id: id, book: book, chapter: +m[2], verse: m[3], text: text, council: true,
          ref: meta.titles[book] + (meta.numbered[book] ? " " + m[3] : ""),
          source: meta.source,
        };
      }
      if (meta) {
        var section = +m[3].split(".")[0];
        return {
          id: id, book: book, chapter: +m[2], verse: m[3], section: section, text: text, father: true,
          // Section 0: no certain section number here, so cite the homily.
          ref: ((meta.authors && meta.authors[book]) || meta.father) + ", " + meta.works[book] + " " + m[2] + (section ? "." + section : ""),
          source: meta.source,
        };
      }
      return {
        id: id, book: book, chapter: +m[2], verse: m[3], text: text,
        ref: BY_CODE[book].name + " " + m[2] + ":" + m[3],
        source: NT[book] ? canonData.sources.NT : canonData.sources.OT,
      };
    }

    // --- Search (BM25) ---
    var STOP = {};
    ("a an the and or but if of to in on at by for with from as is are was were be been being " +
     "it its this that these those i me my we our you your he him his she her they them their " +
     "not no so do does did done have has had shall will would should can could may might must " +
     "what which who whom whose when where why how all any some there then than also unto upon " +
     "thou thee thy thine ye hath doth art saith shalt wilt didst hast unto about into out up")
      .split(" ").forEach(function (w) { STOP[w] = true; });
    function tokens(text) {
      var out = [], m, re = /[a-z]+/g, t = text.toLowerCase();
      while ((m = re.exec(t))) if (!STOP[m[0]] && m[0].length > 1) out.push(m[0]);
      return out;
    }

    function Index(rows, meta) {
      var k1 = 1.4, b = 0.75;
      var passages = rows.map(function (r) { return passage(r, meta); });
      var byId = {}, byChapter = {}, docs = [], lens = [], df = {}, postings = {};
      passages.forEach(function (p, i) {
        byId[p.id] = p;
        var ck = p.book + " " + p.chapter;
        (byChapter[ck] = byChapter[ck] || []).push(p);
        var c = {}, n = 0;
        tokens(p.text).forEach(function (w) { c[w] = (c[w] || 0) + 1; n++; });
        docs.push(c); lens.push(n);
        Object.keys(c).forEach(function (w) { df[w] = (df[w] || 0) + 1; (postings[w] = postings[w] || []).push(i); });
      });
      var avg = lens.reduce(function (a, x) { return a + x; }, 0) / Math.max(lens.length, 1);
      var N = passages.length, idf = {};
      Object.keys(df).forEach(function (w) { idf[w] = Math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5)); });

      this.passages = passages;
      this.byId = byId;
      var position = {};
      passages.forEach(function (p, i) { position[p.id] = i; });
      this.position = position; // library order
      this.chapter = function (book, ch) { return byChapter[book + " " + ch] || []; };
      this.search = function (query, k) {
        k = k || 12;
        var scores = {}, seen = {};
        tokens(query).forEach(function (w) {
          if (seen[w] || !(w in idf)) return;
          seen[w] = true;
          postings[w].forEach(function (i) {
            var tf = docs[i][w], norm = tf + k1 * (1 - b + b * lens[i] / avg);
            scores[i] = (scores[i] || 0) + idf[w] * tf * (k1 + 1) / norm;
          });
        });
        // Ties keep library order, as Python's stable sort does.
        return Object.keys(scores).map(Number)
          .sort(function (x, y) { return scores[y] - scores[x] || x - y; })
          .slice(0, k).map(function (i) { return passages[i]; });
      };
    }

    // --- References in a question ---
    var names = {};
    BOOKS.forEach(function (b) { [b.name].concat(b.aliases).forEach(function (n) { names[n] = true; }); });
    var nameList = Object.keys(names).sort(function (a, b) { return b.length - a.length; });
    function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    var REF = new RegExp(
      "\\b(" + nameList.map(esc).join("|") + ")\\.?\\s+(\\d{1,3})" +
      "(?:\\s*(?::|,\\s*verses?|\\s+verses?|\\.)\\s*(\\d{1,3})(?:\\s*[-\u2013]\\s*(\\d{1,3}))?)?", "gi");

    var LXX_NAMED = /\bLXX\b|septuagint|\bgreek\b|\borthodox numbering/i;
    var HEBREW_NAMED = /\bhebrew\b|masoretic|\b(KJV|NIV|ESV|NRSV|NKJV|RSV)\b|english (numbering|bibles?)/i;
    function findReferences(q) {
      var out = [], m;
      REF.lastIndex = 0;
      while ((m = REF.exec(q))) {
        var code = bookCode(m[1]);
        if (!code) continue;
        var chap = +m[2];
        var first = m[3] ? +m[3] : null;
        var last = m[4] ? +m[4] : first;
        if (code === "PSA" && chap >= 1 && chap <= 150 && !LXX_NAMED.test(q)) {
          var lxx = hebrewToLxx(chap);
          if (!(lxx.length === 1 && lxx[0] === chap)) {
            var mapped = lxx.join(" and "), note;
            if (HEBREW_NAMED.test(q)) {
              note = "Psalm " + chap + " in Hebrew/English numbering is Psalm " + mapped +
                " in the Septuagint. Verse numbers may also differ by one, because the Septuagint counts the psalm's title as verse 1.";
            } else {
              // No numbering named: the Orthodox Church uses the Septuagint's, most
              // English Bibles the Hebrew. Bring in both and say so.
              note = "Psalm " + chap + " could mean two different psalms. In the Septuagint numbering the Orthodox Church uses, it is Psalm " +
                chap + ". In the Hebrew numbering of most English Bibles, it is Psalm " + mapped +
                " in the Septuagint. Verse numbers may also differ by one, because the Septuagint counts the psalm's title as verse 1.";
              out.push({ book: "PSA", chapter: chap, first: first, last: last, note: note });
            }
            lxx.forEach(function (c) {
              var dup = out.some(function (r) { return r.book === "PSA" && r.chapter === c && r.note === note; });
              if (!dup) out.push({ book: "PSA", chapter: c, first: null, last: null, note: note });
            });
            continue;
          }
        }
        out.push({ book: code, chapter: chap, first: first, last: last, note: null });
      }
      return out;
    }

    function lookup(index, q) {
      var passages = [], notes = [];
      findReferences(q).forEach(function (r) {
        var verses = index.chapter(r.book, r.chapter);
        if (r.first !== null) {
          var sel = verses.filter(function (p) {
            return /^\d+$/.test(p.verse) && +p.verse >= r.first && +p.verse <= (r.last || r.first);
          });
          verses = sel.length ? sel : verses.slice(0, 3);
        }
        passages = passages.concat(verses.slice(0, 40));
        if (r.note && notes.indexOf(r.note) < 0) notes.push(r.note);
      });
      return { passages: passages, notes: notes };
    }

    // --- Quote check ---
    function normalize(text) {
      return text.toLowerCase().replace(/[\u2019\u2018]/g, "'")
        .replace(/[^a-z0-9' ]+/g, " ").replace(/'/g, "")
        .split(" ").filter(Boolean).join(" ");
    }
    var ELLIPSIS = /\s*(?:\.\s*\.\s*\.|\u2026)\s*/;
    // A word as normalize() sees it: letters, digits and apostrophes (dropped).
    function words(text) {
      var out = [], m, re = /[A-Za-z0-9'\u2019\u2018]+/g;
      while ((m = re.exec(text))) {
        var w = m[0].replace(/['\u2019\u2018]/g, "").toLowerCase();
        if (w) out.push([w, m.index, m.index + m[0].length]);
      }
      return out;
    }
    // Where the quote's pieces are in the source, as [start, end] spans, or null.
    function locate(quote, sourceText) {
      var src = words(sourceText), ws = src.map(function (x) { return x[0]; });
      var pieces = quote.split(ELLIPSIS).map(normalize).filter(Boolean).map(function (p) { return p.split(" "); });
      if (!pieces.length) return null;
      var spans = [], pos = 0;
      for (var j = 0; j < pieces.length; j++) {
        var piece = pieces[j], n = piece.length, at = -1;
        for (var i = pos; i <= ws.length - n && at < 0; i++) {
          var k = 0;
          while (k < n && ws[i + k] === piece[k]) k++;
          if (k === n) at = i;
        }
        if (at < 0) return null;
        spans.push([src[at][1], src[at + n - 1][2]]);
        pos = at + n;
      }
      return spans;
    }
    function matches(quote, sourceText) { return locate(quote, sourceText) !== null; }
    function balanced(text) {
      var d = 0;
      for (var i = 0; i < text.length; i++) {
        d += (text[i] === "[" ? 1 : 0) - (text[i] === "]" ? 1 : 0);
        if (d < 0 || d > 1) return false;
      }
      return d === 0;
    }
    // The quotation as the edition prints it; a bracket cut off by the edge is restored.
    function render(sourceText, spans) {
      return spans.map(function (sp) {
        var t = sourceText.slice(sp[0], sp[1]).replace(/\u00b6/g, " ").split(/\s+/).filter(Boolean).join(" ");
        // Brenton brackets the Greek additions to Esther across many verses: a verse
        // may hold only one bracket. Show it as printed.
        if (!balanced(sourceText)) return t;
        // Inside a bracket at the start? Its "[" was cut off: put it back.
        var before = sourceText.slice(0, sp[0]);
        var start = before.split("[").length - before.split("]").length;
        var depth = start, low = start;
        for (var i = 0; i < t.length; i++) {
          depth += (t[i] === "[" ? 1 : 0) - (t[i] === "]" ? 1 : 0);
          low = Math.min(low, depth);
        }
        return new Array(start - Math.min(low, 0) + 1).join("[") + t + new Array(Math.max(depth, 0) + 1).join("]");
      }).join(" \u2026 ");
    }
    function checkQuote(index, ids, text) {
      var found = ids.filter(function (i) { return index.byId[i]; }).map(function (i) { return index.byId[i]; });
      if (!found.length || found.length !== ids.length) return { ref: ids.join(", "), text: text, ok: false, reason: "the cited passage is not in the library" };
      var kinds = {}, books = {};
      found.forEach(function (p) { kinds[p.council ? "c" : p.father ? "f" : "s"] = 1; books[p.book] = 1; });
      // One quotation comes from one place: never Scripture, a homily and a council run together, never two books.
      if (Object.keys(kinds).length > 1 || Object.keys(books).length > 1)
        return { ref: ids.join(", "), text: text, ok: false, reason: "a quotation must come from one passage" };
      // A run must be passages that stand together, in order: "John 1:1-16" must
      // never be the citation for John 1:1 and 3:16.
      for (var k = 1; k < found.length; k++)
        if (index.position[found[k].id] !== index.position[found[k - 1].id] + 1)
          return { ref: ids.join(", "), text: text, ok: false, reason: "the cited passages are not one continuous run" };
      var first = found[0], last = found[found.length - 1], ref;
      if (found.length === 1 || first.ref === last.ref) ref = first.ref;
      else if (first.father && first.chapter === last.chapter && !(first.section && last.section))
        ref = first.section ? last.ref : first.ref; // one end has no certain section: the homily alone
      else if (first.father || first.council) ref = first.ref + "\u2013" + last.ref.split(" ").pop();
      else if (first.chapter === last.chapter) ref = first.ref + "\u2013" + last.verse;
      else ref = first.ref + "\u2013" + last.chapter + ":" + last.verse;
      var joined = found.map(function (p) { return p.text; }).join(" ");
      var spans = locate(text, joined);
      return spans
        ? { ref: ref, text: render(joined, spans), ok: true, reason: "", ids: found.map(function (p) { return p.id; }) }
        : { ref: ref, text: text, ok: false, reason: "the words do not match the cited passage" };
    }
    var QUOTED = /["\u201c]([^"\u201d]{12,}?)["\u201d]/g;
    function scrubProse(index, prose) {
      var removed = [], corpus = null;
      var out = prose.replace(QUOTED, function (whole, span) {
        if (normalize(span).split(" ").length < 4) return whole;
        if (!corpus) corpus = index.passages.map(function (p) { return normalize(p.text); });
        var n = normalize(span);
        for (var i = 0; i < corpus.length; i++) if (corpus[i].indexOf(n) >= 0) return whole;
        removed.push(span);
        return "[a quotation was removed here: it is not in the library]";
      });
      return { text: out, removed: removed };
    }

    // --- Pastoral gate (same rules as pastoral.py) ---
    var CRISIS = [
      /\b(kill|hurt|harm|cut)\s+(my ?self|myself)\b/, /\bsuicid/, /\bend (it all|my life)\b/,
      /\b(don'?t|do not) want to (live|be alive|be here)\b/, /\bno reason to live\b/,
      /\bbetter off (dead|without me)\b/, /\bwant to die\b/, /\b(being|been) (abused|assaulted)\b/,
      /\b(i am|i'm|i feel|we are|we're) (in danger|not safe|unsafe)\b/,
    ];
    var FIRST_PERSON = new RegExp(
      "\\b(should|can|may|must|could|do|did) i\\b|\\bam i\\b|\\bis it (ok(ay)?|alright|a sin) (for me )?to\\b" +
      "|\\bi (have|had|think|feel|saw|heard|want|need|committed|did|ate)\\b|\\bi'?ve\\b|\\bi'm\\b" +
      "|\\bmy (sins?|confession|fast|fasting|spiritual|priest|marriage|husband|wife|vision)\\b");
    var TOPIC = new RegExp(
      "\\bconfess|\\babsolution\\b|\\bfast(ing|s)?\\b|\\bcommun(ion|e)\\b|\\beucharist\\b|\\bsin(s|ned|ful)?\\b" +
      "|\\bdivorce|\\bmarr(y|ied|iage)\\b|\\bmonk\\b|\\bnun\\b|\\bmonaster|\\bvisions?\\b|\\bvoices?\\b" +
      "|\\bspiritual (state|level|progress|father|gift)|\\bsaved\\b|\\bholy\\b|\\benlightened\\b|\\bsaint\\b" +
      "|\\b(reached|attained) (a )?(high|higher|advanced)\\b|\\bforgiven\\b|\\bpenance\\b|\\bepitimia\\b");
    function triage(question) {
      var q = question.toLowerCase().replace(/\u2019/g, "'");
      for (var i = 0; i < CRISIS.length; i++) if (CRISIS[i].test(q)) return "crisis";
      return FIRST_PERSON.test(q) && TOPIC.test(q) ? "pastoral" : "study";
    }

    // Scripture and the Fathers: searched apart, checked together.
    function Library(scripture, fathers, councils) {
      this.scripture = scripture;
      this.fathers = fathers || null;
      this.councils = councils || null;
      this.passages = [scripture, fathers, councils].filter(Boolean).reduce(function (a, x) { return a.concat(x.passages); }, []);
      var byId = {};
      this.passages.forEach(function (p) { byId[p.id] = p; });
      this.byId = byId;
      var position = {};
      this.passages.forEach(function (p, i) { position[p.id] = i; });
      this.position = position;
    }
    // A long homily passage goes to the model cut short; the check uses the whole text.
    function clip(text, n) {
      n = n || 350;
      var w = text.split(" ");
      return w.length > n ? w.slice(0, n).join(" ") + " [continues]" : text;
    }

    return {
      Library: Library, clip: clip,
      BY_CODE: BY_CODE, bookCode: bookCode, hebrewToLxx: hebrewToLxx, lxxToHebrew: lxxToHebrew,
      Index: Index, tokens: tokens, findReferences: findReferences, lookup: lookup,
      normalize: normalize, matches: matches, locate: locate, render: render, checkQuote: checkQuote, scrubProse: scrubProse, triage: triage,
    };
  }

  if (typeof module !== "undefined" && module.exports) module.exports = makeCore;
  else root.makeCore = makeCore;
})(this);
