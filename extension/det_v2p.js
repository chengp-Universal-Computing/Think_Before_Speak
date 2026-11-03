// det_v2p, the offline checker: a line-by-line transcription of
// tbs/candidates/elicitation_det_v2p.py, which EXP-0026 found gives exactly det_v2's output in
// Python. Each function here has the Python function of the same name (fooBar here, _foo_bar
// there). Strings are arrays of code points (Array.from), so indexes mean what they mean in
// Python. The rules (word lists, ordered alternatives, question texts) are data exported from
// Python into generated/tbs_data.js. There are no regular expressions: Python's character tests
// above U+007F (\w, isalpha, isupper, \d) come as code-point ranges in R.unicode, so the result
// does not depend on the browser's Unicode version.

const CLAUSE_END = ["", ".", "?", "!", ","];

function decode(ranges) {
  return ranges.split(" ").map((tok) => {
    const [a, b] = tok.split("-");
    return [parseInt(a, 16), parseInt(b === undefined ? a : b, 16)];
  });
}

function inRanges(ranges, cp) {
  let lo = 0, hi = ranges.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (cp < ranges[mid][0]) hi = mid - 1;
    else if (cp > ranges[mid][1]) lo = mid + 1;
    else return true;
  }
  return false;
}

export function makeChecker(R) {
  const WS = R.ws;
  const S = {};
  for (const k of Object.keys(R.sets)) S[k] = new Set(R.sets[k]);
  const U = { alnum: decode(R.unicode.alnum), alpha: decode(R.unicode.alpha),
              upper: decode(R.unicode.upper), decimal: decode(R.unicode.decimal) };
  const COMMON_CAPS = new Set([...S.SQL_HTTP, ...S.EMPHASIS, ...S.KNOWN_ACRONYMS]);
  const NOT_BEFORE_LIMIT = new Set([...S.LIMIT_NOT_BEFORE, ...S.DOCUMENT_VERBS]);
  const D = R.decision, L = R.limit, P = R.placeholder, Q = R.questions;

  // ---- character steps ----
  const at = (s, i) => (i >= 0 && i < s.length ? s[i] : "");
  const isIn = (c, chars) => c !== "" && chars.includes(c);
  const isUpper = (c) => c !== "" && c >= "A" && c <= "Z";
  const isLower = (c) => c !== "" && c >= "a" && c <= "z";
  const isDigit = (c) => c !== "" && c >= "0" && c <= "9";
  const isAlnum = (c) => isUpper(c) || isLower(c) || isDigit(c);
  const isWord = (c) => isAlnum(c) || c === "_" || (c > "\x7f" && inRanges(U.alnum, c.codePointAt(0)));
  const isLetter = (c) => isUpper(c) || isLower(c) || (c > "\x7f" && inRanges(U.alpha, c.codePointAt(0)));
  const isCap = (c) => isUpper(c) || (c > "\x7f" && inRanges(U.upper, c.codePointAt(0)));
  const isDecimal = (c) => isDigit(c) || (c > "\x7f" && inRanges(U.decimal, c.codePointAt(0)));
  const isSpace = (c) => isIn(c, WS);
  const boundary = (s, i) => isWord(at(s, i - 1)) !== isWord(at(s, i));
  const lowerChar = (c) => (isUpper(c) ? String.fromCharCode(c.charCodeAt(0) + 32) : c);
  const lower = (s) => s.map(lowerChar);                       // array to array
  const lowerStr = (t) => Array.from(t).map(lowerChar).join(""); // string to string
  const sub = (s, i, j) => s.slice(i, j).join("");
  function starts(s, i, lit) {                                 // every rule literal is ASCII
    for (let k = 0; k < lit.length; k++) if (s[i + k] !== lit[k]) return false;
    return true;
  }
  function skipSpace(s, i) {
    while (i < s.length && isSpace(s[i])) i++;
    return i;
  }
  function strip(s, chars) {
    let a = 0, b = s.length;
    while (a < b && isIn(s[a], chars)) a++;
    while (b > a && isIn(s[b - 1], chars)) b--;
    return s.slice(a, b);
  }
  function splitWs(s) {
    const out = [];
    let i = 0;
    const n = s.length;
    while (i < n) {
      if (isSpace(s[i])) { i++; continue; }
      let j = i;
      while (j < n && !isSpace(s[j])) j++;
      out.push(sub(s, i, j));
      i = j;
    }
    return out;
  }
  function find(s, lit, i) {
    for (let k = Math.max(i, 0); k + lit.length <= s.length; k++) if (starts(s, k, lit)) return k;
    return -1;
  }
  const normalize = (text) => Array.from(text).map((c) => (isIn(c, R.other_space) ? " " : c));

  function splitSentences(text) {
    const t = strip(normalize(text), WS);
    const parts = [];
    let start = 0, i = 0;
    const n = t.length;
    while (i < n) {
      let j;
      if (isSpace(t[i]) && i > 0 && isIn(t[i - 1], ".!?")) {
        j = skipSpace(t, i);
      } else if (t[i] === "\n") {
        j = i;
        while (j < n && t[j] === "\n") j++;
      } else {
        i++;
        continue;
      }
      parts.push(t.slice(start, i));
      start = i = j;
    }
    parts.push(t.slice(start));
    const out = [];
    for (const p of parts) {
      const q = strip(p, " -*\t");
      if (q.length) out.push(q.join(""));
    }
    return out;
  }

  function codeSpans(s) {
    const spans = [];
    let i = 0;
    for (;;) {
      const a = find(s, "`", i);
      if (a < 0) return spans;
      const b = find(s, "`", a + 1);
      if (b < 0) return spans;
      spans.push([a, b + 1]);
      i = b + 1;
    }
  }
  function maskCode(s) {
    const chars = s.slice();
    for (const [a, b] of codeSpans(s)) for (let k = a; k < b; k++) chars[k] = " ";
    return chars;
  }
  function tokens(s) {
    const out = [];
    let i = 0;
    const n = s.length;
    while (i < n) {
      const c = s[i];
      if (isSpace(c)) { i++; continue; }
      let j = i + 1;
      if (isAlnum(c)) while (j < n && (isAlnum(s[j]) || isIn(s[j], "'-"))) j++;
      out.push([sub(s, i, j), i, j]);
      i = j;
    }
    return out;
  }
  function scan(s, atFn) {
    const out = [];
    let i = 0;
    const n = s.length;
    while (i < n) {
      const e = atFn(s, i);
      if (e > i) { out.push([i, e]); i = e; } else i++;
    }
    return out;
  }
  function literalAt(s, i, lits) {
    for (const lit of lits) if (starts(s, i, lit) && boundary(s, i + lit.length)) return i + lit.length;
    return -1;
  }
  function run(s, i, ok) {
    while (i < s.length && ok(s[i])) i++;
    return i;
  }

  // ---- det_v2's patterns as steps ----
  function placeholderAt(s, i) {
    const c = s[i], prev = at(s, i - 1);
    if (c === "{" && at(s, i + 1) === "{") {
      const j = run(s, i + 2, (x) => !isIn(x, "{}"));
      if (j - (i + 2) >= 1 && j - (i + 2) <= 40 && starts(s, j, "}}")) return j + 2;
    }
    if (c === "[" && !isWord(prev) && prev !== "]") {
      const first = at(s, i + 1);
      let ok = null;
      if (isUpper(first)) ok = (x) => isUpper(x) || isDigit(x) || isIn(x, " _/-");
      else if (isLower(first)) ok = (x) => isLower(x) || isIn(x, " _/");
      if (ok !== null) {
        const j = run(s, i + 2, ok);
        if (j - (i + 2) >= 1 && j - (i + 2) <= 30 && at(s, j) === "]" && !isIn(at(s, j + 1), "(+*?{")) return j + 1;
      }
    }
    if (c === "<" && !isWord(prev) && prev !== "/" && (isUpper(at(s, i + 1)) || isLower(at(s, i + 1)))) {
      const j = run(s, i + 2, (x) => isWord(x) || isIn(x, " -"));
      if (j - (i + 2) >= 1 && j - (i + 2) <= 30 && at(s, j) === ">") return j + 1;
    }
    if (boundary(s, i)) {
      const e = literalAt(s, i, P.markers);
      if (e > 0) return e;
    }
    if (c === "?") {
      const j = run(s, i, (x) => x === "?");
      if (j - i >= 3) return j;
    }
    if (boundary(s, i) && isIn(c, "NX") && at(s, i + 1) === " ") {
      const e = literalAt(s, i + 2, P.units);
      if (e > 0) return e;
    }
    if (boundary(s, i) && starts(s, i, "X%")) return i + 2;
    if (c === "$" && at(s, i + 1) === "X") {
      const j = run(s, i + 1, (x) => x === "X");
      if (boundary(s, j)) return j;
    }
    return -1;
  }

  function decisionTail(s, a) {
    if (!isSpace(at(s, a))) return -1;
    const r = skipSpace(s, a);
    for (const adv of D.adverbs) {
      if (starts(s, r, adv) && isSpace(at(s, r + adv.length))) {
        const e = literalAt(s, skipSpace(s, r + adv.length), D.verbs);
        if (e > 0) return e;
      }
    }
    return literalAt(s, r, D.verbs);
  }
  function decisionActor(s, q) {
    for (const actor of D.actors) {
      if (starts(s, q, actor)) {
        const e = decisionTail(s, q + actor.length);
        if (e > 0) return e;
      }
    }
    if (isUpper(at(s, q))) {
      const j = run(s, q + 1, isLower);
      if (j > q + 1) {
        if (at(s, j) === " " && isUpper(at(s, j + 1))) {
          const k = run(s, j + 2, isLower);
          if (k > j + 2) {
            const e = decisionTail(s, k);
            if (e > 0) return e;
          }
        }
        return decisionTail(s, j);
      }
    }
    return -1;
  }
  function decisionAt(s, i) {
    if (!boundary(s, i)) return -1;
    let q = -1;
    for (const d of D.determiners) {
      if (starts(s, i, d) && isSpace(at(s, i + d.length))) {
        q = skipSpace(s, i + d.length);
        break;
      }
    }
    if (q < 0) return -1;
    for (let k = 0; k <= D.max_fillers; k++) {
      const e = decisionActor(s, q);
      if (e > 0 || k === D.max_fillers) return e;
      if (D.stop.some((w) => starts(s, q, w) && boundary(s, q + w.length))) return -1;
      const j = run(s, q, (x) => isWord(x) || isIn(x, "'-"));
      if (j === q || !isSpace(at(s, j))) return -1;
      q = skipSpace(s, j);
    }
    return -1;
  }
  function contextAt(low, i) {
    if (!boundary(low, i)) return -1;
    return literalAt(low, i, R.context);
  }
  function limitAt(low, i) {
    if (!boundary(low, i)) return -1;
    for (const d of L.determiners) {
      if (starts(low, i, d) && isSpace(at(low, i + d.length))) {
        let q = skipSpace(low, i + d.length);
        for (let k = 0; k <= L.max_fillers; k++) {
          const e = literalAt(low, q, L.nouns);
          if (e > 0) return e;
          if (k === L.max_fillers) break;
          const j = run(low, q, (x) => isWord(x) || x === "-");
          if (j === q || !isSpace(at(low, j))) break;
          q = skipSpace(low, j);
        }
        break;
      }
    }
    return literalAt(low, i, L.budget);
  }
  function ishAt(s, i) {
    if (!(isWord(s[i]) || s[i] === ":") || !boundary(s, i)) return -1;
    const r = run(s, i, (x) => isWord(x) || x === ":");
    for (let q = r; q > i; q--) {
      if (at(s, q) === "-" && lowerStr(sub(s, q + 1, q + 4)) === "ish" && boundary(s, q + 4)) return q + 4;
      if (lowerStr(sub(s, q, q + 3)) === "ish" && boundary(s, q + 3)) return q + 3;
    }
    return -1;
  }
  function acronymMatches(s) {
    const out = [];
    let i = 0;
    const n = s.length;
    while (i < n) {
      const prev = at(s, i - 1);
      if (isUpper(s[i]) && !(isWord(prev) || isIn(prev, "/.-$@#"))) {
        const j = run(s, i, isUpper);
        if (j - i >= 3 && j - i <= 6) {
          if (at(s, j) === "s" && !(isWord(at(s, j + 1)) || at(s, j + 1) === "-")) {
            out.push([sub(s, i, j), i, j + 1]);
            i = j + 1;
            continue;
          }
          if (!(isWord(at(s, j)) || at(s, j) === "-")) {
            out.push([sub(s, i, j), i, j]);
            i = j;
            continue;
          }
        }
      }
      i++;
    }
    return out;
  }
  function definedInline(text, ac) {
    let i = find(text, "(", 0);
    while (i >= 0) {
      const j = skipSpace(text, i + 1);
      if (starts(text, j, ac)) {
        const k = j + ac.length;
        if (at(text, k) === "s" && at(text, skipSpace(text, k + 1)) === ")") return true;
        if (at(text, skipSpace(text, k)) === ")") return true;
      }
      i = find(text, "(", i + 1);
    }
    i = find(text, ac, 0);
    while (i >= 0) {
      if (boundary(text, i)) {
        const k = i + ac.length;
        for (const k1 of (at(text, k) === "s" ? [k + 1, k] : [k])) {
          const k2 = skipSpace(text, k1);
          if (at(text, k2) === "(") {
            const close = find(text, ")", k2 + 1);
            if (close >= 0 && close - (k2 + 1) >= 3) return true;
          }
        }
      }
      i = find(text, ac, i + 1);
    }
    return false;
  }
  function phraseMatches(low, ph) {
    return scan(low, (s, i) => (starts(s, i, ph) && !isLower(at(s, i - 1)) && !isLower(at(s, i + ph.length)) ? i + ph.length : -1));
  }

  // ---- det_v2's procedures ----
  function isQuantity(tok, dates = false) {
    const low = lowerStr(tok);
    return Array.from(tok).some(isDecimal) || S.NUMBER_WORDS.has(low) || tok === "%" || tok === "$" ||
      (dates && S.DATE_WORDS.has(low));
  }
  function spanIndex(toks, start, end) {
    const out = [];
    toks.forEach(([, s, e], i) => { if (s < end && e > start) out.push(i); });
    return out;
  }
  function quantityNear(toks, start, end, before = 3, after = 6) {
    const idx = spanIndex(toks, start, end);
    if (!idx.length) return false;
    const lo = Math.max(0, idx[0] - before), hi = Math.min(toks.length, idx[idx.length - 1] + 1 + after);
    return toks.slice(lo, hi).some(([t]) => isQuantity(t, true));
  }
  function vagueQuantified(toks, start, end) {
    const idx = spanIndex(toks, start, end);
    if (!idx.length) return false;
    if (toks.slice(Math.max(0, idx[0] - 2), idx[0]).some(([t]) => isQuantity(t))) return true;
    const last = idx[idx.length - 1];
    const after = toks.slice(last + 1, last + 5);
    for (let k = 0; k < after.length; k++) {
      if (S.QUANT_LINKS.has(lowerStr(after[k][0])) && after.slice(k + 1, k + 4).some(([x]) => isQuantity(x))) return true;
    }
    return false;
  }
  const question = (rule, span) => Q[rule][0] + span + Q[rule][1];

  function collector() {
    const found = [], spans = [], seen = new Set();
    return {
      found,
      add(kind, sentIdx, start, end, span, rule) {
        const key = kind + "\u0000" + splitWs(Array.from(lowerStr(span))).join(" ");
        if (seen.has(key)) return;
        if (spans.some(([i, s, e]) => i === sentIdx && start < e && end > s)) return;
        seen.add(key);
        spans.push([sentIdx, start, end]);
        found.push({ kind, span, sentence_index: sentIdx, question: question(rule, span) });
      },
      has(kind, sentIdx) {
        return found.some((a) => a.kind === kind && a.sentence_index === sentIdx);
      },
    };
  }

  function placeholders(c, i, s) {
    const code = codeSpans(s);
    for (const [st, en] of scan(s, placeholderAt)) {
      const tok = sub(s, st, en);
      if (s[st] === "<" && S.HTML_TAGS.has(lowerStr(strip(s.slice(st + 1, en - 1), WS).join("")))) continue;
      if (isIn(s[st], "<[") && code.some(([a, b]) => a <= st && st < b)) continue;
      c.add("placeholder", i, st, en, tok, "placeholder");
    }
  }
  function references(c, i, s) {
    for (const [st, en] of scan(s, decisionAt)) c.add("dangling_reference", i, st, en, sub(s, st, en), "decision");
    for (const [st, en] of scan(lower(s), contextAt)) c.add("dangling_reference", i, st, en, sub(s, st, en), "context");
  }
  function limits(c, i, s, toks) {
    for (const [st, en] of scan(lower(s), limitAt)) {
      const span = sub(s, st, en);
      const before = splitWs(s.slice(0, st));
      if (before.length && NOT_BEFORE_LIMIT.has(lowerStr(before[before.length - 1]))) continue;
      const words = splitWs(s.slice(st, en));
      if (words.length >= 2 && S.LIMIT_NOT_BEFORE.has(lowerStr(words[words.length - 2]))) continue;
      if (quantityNear(toks, st, en, 3, 6)) continue;
      c.add("unquantified", i, st, en, span, "limit");
    }
  }
  function acronyms(c, i, s, fullText, defined) {
    const caps = acronymMatches(maskCode(s));
    caps.forEach(([ac, st, en], k) => {
      if (COMMON_CAPS.has(ac) || defined.has(lowerStr(ac))) return;
      const neighbours = [];
      for (const j of [k - 1, k + 1]) {
        if (j >= 0 && j < caps.length && Math.abs(caps[j][1] - (j < k ? st : en)) <= 2 + caps[j][0].length) neighbours.push(caps[j][0]);
      }
      if (neighbours.some((n) => S.SQL_HTTP.has(n) || S.EMPHASIS.has(n))) return;
      if (definedInline(fullText, ac)) return;
      c.add("undefined_acronym", i, st, en, ac, "acronym");
    });
  }
  const isAlpha = (w) => w !== "" && Array.from(w).every(isLetter);

  function vague(c, i, s) {
    const masked = maskCode(s);
    const low = lower(masked);
    const toks = tokens(masked);
    const words = toks.map(([t, st, en]) => [lowerStr(t), st, en]);
    const flag = (st, en, rule) => c.add("vague", i, st, en, sub(masked, st, en), rule);

    for (const ph of R.lists.VAGUE_PHRASES) {
      for (const [st, en] of phraseMatches(low, ph)) {
        if (ph === "or so" && quantityNear(toks, st, en, 3, 0)) continue;
        flag(st, en, "vague_phrase");
      }
    }
    for (const [st, en] of scan(masked, ishAt)) {
      if (!S.ISH_NOT.has(lowerStr(sub(masked, st, en)))) flag(st, en, "vague_ish");
    }
    for (let k = 0; k < words.length; k++) {
      const [w, st, en] = words[k];
      const prev = words.slice(Math.max(0, k - 3), k).map((x) => x[0]);
      const nxt = k + 1 < words.length ? words[k + 1][0] : "";
      if (S.COMPARATIVES.has(w)) {
        if (w === "better" && (nxt === "yet" || nxt === "off" || (prev.length && ["had", "'d", "you'd"].includes(prev[prev.length - 1])))) continue;
        if (!vagueQuantified(toks, st, en)) flag(st, en, "vague_comparative");
      } else if ((w === "more" || w === "less") && S.MORE_LESS_ADJ.has(nxt)) {
        const nen = words[k + 1][2];
        if (!vagueQuantified(toks, st, nen)) flag(st, nen, "vague_more_less");
      } else if (w === "enough" && k > 0 && isAlpha(words[k - 1][0]) &&
                 !S.ENOUGH_EXCLUDE.has(words[k - 1][0]) && !S.DETERMINERS.has(words[k - 1][0])) {
        if (nxt === "to") continue;
        if (!vagueQuantified(toks, words[k - 1][1], en)) flag(words[k - 1][1], en, "vague_enough");
      } else if (S.DEGREE_ADVERBS.has(w)) {
        if (!vagueQuantified(toks, st, en)) flag(st, en, "vague_degree");
      } else if (S.FREQUENCY_MANNER.has(w)) {
        if (!vagueQuantified(toks, st, en)) flag(st, en, "vague_frequency");
      } else if (S.QUALITY_ADJ.has(w) && prev.some((p) => S.REQUIREMENT_FRAME.has(p))) {
        if (nxt === "enough") continue;
        if (!vagueQuantified(toks, st, en)) flag(st, en, "vague_quality");
      }
    }
    if (c.has("vague", i)) return;
    for (const ph of R.lists.GOAL_VERBS) {
      for (const [st, en] of phraseMatches(low, ph)) {
        if (!vagueQuantified(toks, st, en)) flag(st, en, "vague_goal");
      }
    }
  }

  function openingPronoun(c, s, text) {
    const masked = maskCode(s);
    const toks = tokens(masked);
    const stripped = strip(s, WS);
    const forward = (stripped.length > 0 && stripped[stripped.length - 1] === ":") || find(text, "```", 0) >= 0;
    const pronouns = S.PRONOUNS;
    for (let k = 0; k < toks.length; k++) {
      const [t, st, en] = toks[k];
      const w = lowerStr(t);
      if (S.DETERMINERS.has(w) || (k > 0 && isCap(Array.from(t)[0]) && !pronouns.has(w)) || find(s.slice(0, st), "`", 0) >= 0) return;
      if (!pronouns.has(w)) continue;
      const nxt = k + 1 < toks.length ? lowerStr(toks[k + 1][0]) : "";
      const nxt2 = k + 2 < toks.length ? lowerStr(toks[k + 2][0]) : "";
      if (k > 3 && !(["it", "this", "that"].includes(w) && CLAUSE_END.includes(nxt))) continue;
      if (w === "it") {
        if (S.EXPLETIVE_NEXT.has(nxt) || (["is", "'s", "was"].includes(nxt) && S.EXPLETIVE_AFTER_IS.has(nxt2))) return;
      } else if (["this", "that", "these", "those"].includes(w) && !S.PRONOUN_NEXT.has(nxt)) {
        return;
      } else if (w === "that" && k > 0 && !CLAUSE_END.includes(nxt)) {
        return;
      }
      if ((w === "this" || w === "these") && forward) return;
      c.add("dangling_reference", 0, st, en, t, "pronoun");
      return;
    }
  }

  function detectAmbiguities(sentences, definedTerms = []) {
    const sents = sentences.map((x) => normalize(x));
    const defined = new Set(Array.from(definedTerms || [], (t) => lowerStr(t)));   // Python: "or set()"
    const fullText = Array.from(sents.map((a) => a.join("")).join(" "));
    const c = collector();
    sents.forEach((s, i) => {
      const toks = tokens(maskCode(s));
      placeholders(c, i, s);
      references(c, i, s);
      limits(c, i, s, toks);
      acronyms(c, i, s, fullText, defined);
      vague(c, i, s);
      if (i === 0) openingPronoun(c, s, fullText);
    });
    return c.found.filter((a) => !defined.has(lowerStr(a.span)));
  }

  function elicit(text, definedTerms = []) {
    const sentences = splitSentences(text);
    const ambiguities = detectAmbiguities(sentences, definedTerms);
    const questions = [];
    for (const a of ambiguities) if (!questions.includes(a.question)) questions.push(a.question);
    return { sentences, ambiguities, questions };
  }

  return { name: R.name, elicit, splitSentences, detectAmbiguities };
}
