// Analyst logic for the browser page: the same tables, offline answers, passage search, safety
// filter and number check as scaffoldwatch/analyst. Wording and constants come from Python
// through scripts/build_demo.py; scripts/check_parity.py and tests/test_demo.py compare results.
const SWA = (() => {
const E = SW, D = SW.data, A = D.analyst, C = D.const;
const FAMILIES = ["fentanyl", "nitazene", "orphine"];
const SAMPLE_TABLES = ["findings", "sample_peaks", "ion_check", "library_matches"];
const MAX_ROWS = 40, KINDS = ["bar", "barh", "spectrum"];
// Rounds like Python: an exact half goes to the even digit.
function round(v, d) {
  const long = v.toFixed(60), cut = long.indexOf(".") + 1 + d;
  if (/^50*$/.test(long.slice(cut))) {
    const down = long.slice(0, cut);
    if (Number(down.replace(/\D/g, "").slice(-1)) % 2 === 0) return Number(down);
  }
  return Number(v.toFixed(d));
}
// Python prints a whole float as "1.0"; keep the written text the same.
const num = v => Number.isInteger(v) ? v.toFixed(1) : String(v);

function screen(name, precursor, peakText, holdOut = null, audience = "public") {
  const r = E.analyze(precursor, E.parse(peakText), audience, holdOut);
  const findings = r.findings.map(f => ({
    cls: f.cls,
    methods: [...(f.ions ? ["diagnostic ions"] : []), ...(f.similar ? ["spectral similarity"] : [])],
    support: f.ions && f.similar ? "two methods agree" : "one method only",
    evidence: f.evidence,
    neighbours: f.neighbours.map(h => ({name: h.r.name, score: round(h.score, 3), matched: h.n})),
  }));
  return {name, spectrum: r.spectrum, holdOut, findings, alert: r.alert,
          verdict: findings.length ? "class signal" : "no signal"};
}

// --- tables ---------------------------------------------------------------------------
function make(name, title, rows, note) {
  const m = A.tables[name];
  return {name, title: title || m.title, columns: m.columns, rows, note: note ?? m.note,
          source: m.source, chart: m.chart};
}
const records = t => t.rows.map(r => Object.fromEntries(t.columns.map((c, i) => [c, r[i]])));
function reference(s) {
  if (!s.holdOut) return E.library;
  const hidden = new Set(E.library.filter(r => r.name.toLowerCase() === s.holdOut.toLowerCase()).map(r => r.compound_key));
  return E.library.filter(r => !hidden.has(r.compound_key));
}
const fragments = s => s.peaks.filter(p => Math.abs(p[0] - s.precursor) > 1.5);
const inWindow = s => C.window[0] <= s.precursor && s.precursor <= C.window[1];
// Each compound's best spectrum: a passing one outranks a higher score with too few peaks.
function matches(s) {
  const best = new Map();
  for (const r of reference(s)) {
    const [score, n] = E.cosine(s.spectrum, r.spec);
    const passes = score >= C.minScore && n >= C.minMatches, old = best.get(r.compound_key);
    if (!old || (passes && !old.passes) || (passes === old.passes && score > old.score))
      best.set(r.compound_key, {passes, score, n, r});
  }
  // Scores equal to nine places are ties and keep library order.
  return [...best.values()].sort((a, b) => (b.passes - a.passes) || (round(b.score, 9) - round(a.score, 9)));
}
const builders = {
  sample_summary: (samples) => make("sample_summary", null, samples.map(s => [
    s.name, s.spectrum.precursor, s.spectrum.peaks.length, s.verdict,
    s.findings.map(f => f.cls).join(", ") || "none",
    s.findings.map(f => f.support).join("; ") || "-", s.holdOut || "none"])),
  findings: (s) => {
    const flagged = new Set(s.findings.filter(f => f.methods.includes("diagnostic ions")).map(f => f.cls));
    const near = matches(s).filter(h => h.passes).sort((a, b) => b.score - a.score);
    const covered = new Set(reference(s).map(r => r.class));
    return make("findings", `Result by drug family: ${s.name}`, FAMILIES.map(fam => {
      const hit = near.find(h => h.r.class === fam);
      let sim = "not flagged", best = null, score = null, n = null;
      if (!covered.has(fam)) sim = "not testable (no reference spectra)";
      else if (hit) { sim = "flagged"; best = hit.r.name; score = round(hit.score, 3); n = hit.n; }
      return [fam, flagged.has(fam) ? "flagged" : "not flagged", sim, best, score, n];
    }));
  },
  sample_peaks: (s) => {
    const q = s.spectrum;
    return make("sample_peaks", `Peaks used, strongest first: ${s.name}`,
      [...q.peaks].sort((a, b) => b[1] - a[1]).map(([mz, i]) => {
        const frag = Math.abs(mz - q.precursor) > 1.5, marks = [];
        if (frag && inWindow(q)) for (const [fam, kind, expected, , loss] of A.listed)
          if (Math.abs((loss ? q.precursor - mz : mz) - expected) <= C.ruleTol) marks.push(`${fam} ${kind} ${expected}`);
        return [round(mz, 4), round(i * 100, 1), round(q.precursor - mz, 4), frag ? "fragment" : "precursor", marks.join("; ") || null];
      }));
  },
  ion_check: (s) => {
    const q = s.spectrum, frags = fragments(q).map(p => p[0]), inside = inWindow(q);
    const rows = A.listed.map(([fam, kind, expected, label, loss]) => {
      let nearest = null;
      for (const m of frags) {
        const v = loss ? q.precursor - m : m;
        if (nearest === null || Math.abs(v - expected) < Math.abs(nearest - expected)) nearest = v;
      }
      const found = inside && nearest !== null && Math.abs(nearest - expected) <= C.ruleTol;
      return [fam, kind, expected, label || null, found ? round(nearest, 4) : null,
              found ? round((nearest - expected) * 1000, 2) : null, found ? "yes" : "no"];
    });
    const note = (inside ? "" : `Precursor ${q.precursor} is outside ${C.window[0]}-${C.window[1]}, so the ion rules were not applied. `) + A.tables.ion_check.note;
    return make("ion_check", `Signature-by-signature check: ${s.name}`, rows, note);
  },
  library_matches: (s) => make("library_matches", `Similarity to each reference compound: ${s.name}`,
    matches(s).map(h => [h.r.name, h.r.class, round(h.score, 3), h.n, h.passes ? "yes" : "no", h.r.id]),
    A.tables.library_matches.note + (s.holdOut ? ` ${s.holdOut} is hidden from the library.` : "")),
};
const NAMES = ["sample_summary", ...SAMPLE_TABLES, ...Object.keys(A.project)];
function table(name, samples, sampleName = null) {
  if (Object.hasOwn(A.project, name)) return {name, ...A.project[name]};
  if (!NAMES.includes(name)) throw new Error(`unknown table '${name}'; choose from ${NAMES.join(", ")}`);
  if (!samples.length) throw new Error("no sample has been screened yet");
  if (name === "sample_summary") return builders[name](samples);
  let chosen = samples[samples.length - 1];
  if (sampleName) {
    const found = samples.filter(s => s.name === sampleName);
    if (!found.length) throw new Error(`no sample called '${sampleName}'; screened: ${samples.map(s => s.name).join(", ")}`);
    chosen = found[found.length - 1];
  }
  return builders[name](chosen);
}
function csv(t) {
  const cell = v => { const s = v == null ? "" : String(v); return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  return [t.columns, ...t.rows].map(r => r.map(cell).join(",")).join("\n") + "\n";
}

// --- charts (description only; the page draws them) -----------------------------------
function chart(t, x, y, kind) {
  const s = t.chart || {};
  x = x || s.x; y = y && y.length ? y : s.y; kind = kind || s.kind;
  if (!(x && y && kind)) throw new Error(`table ${t.name} needs x, y and kind to be charted`);
  if (!KINDS.includes(kind)) throw new Error(`kind must be one of ${KINDS.join(", ")}`);
  const missing = [x, ...y].filter(c => !t.columns.includes(c));
  if (missing.length) throw new Error(`no column '${missing[0]}'; columns are ${t.columns.join(", ")}`);
  if (y.length > 3) throw new Error("chart at most 3 columns at once");
  const rec = records(t);
  for (const c of y) {
    const values = rec.map(r => r[c]).filter(v => v != null);
    if (!values.length || !values.every(v => typeof v === "number")) throw new Error(`column '${c}' has no numbers to chart`);
  }
  if (y.length > 1 && new Set(y.map(c => c.includes("%"))).size > 1) throw new Error("do not mix percentages and counts on one axis");
  if (y.length > 1 && new Set(y.map(c => c.includes("wrongly"))).size > 1) throw new Error("detections and false flags have different totals; chart them apart");
  if (kind === "spectrum" && (y.length !== 1 || !rec.every(r => typeof r[x] === "number"))) throw new Error("a spectrum chart needs one numeric x and one y column");
  let rows = rec.filter(r => y.some(c => r[c] != null));
  if (kind !== "spectrum") rows = rows.slice(0, MAX_ROWS);
  return {table: t, title: t.title, x, y: [...y], kind, rows};
}

// --- passage search (BM25 keywords) ---------------------------------------------------
const STOP = new Set(A.stop);
const tokens = text => (text.toLowerCase().match(/[a-z0-9]+(?:\.[0-9]+)?/g) || []).filter(t => !STOP.has(t))
  .map(t => t.length > 3 && t.endsWith("s") ? t.slice(0, -1) : t);
const docs = A.passages.map(p => { const m = new Map(); for (const t of tokens(`${p.title} ${p.title} ${p.text}`)) m.set(t, (m.get(t) || 0) + 1); return m; });
const length = d => [...d.values()].reduce((a, b) => a + b, 0);
const avg = docs.reduce((a, d) => a + length(d), 0) / Math.max(1, docs.length);
const df = new Map(); for (const d of docs) for (const t of d.keys()) df.set(t, (df.get(t) || 0) + 1);
function search(query, k = 5) {
  const q = [...new Set(tokens(query))];
  return docs.map((d, i) => {
    const len = length(d);
    let score = 0;
    for (const t of q) if (d.has(t)) {
      const idf = Math.log(1 + (docs.length - df.get(t) + 0.5) / (df.get(t) + 0.5));
      score += idf * d.get(t) * 2.2 / (d.get(t) + 1.2 * (0.25 + 0.75 * len / avg));
    }
    return [score, i];
  }).filter(x => x[0] > 0).sort((a, b) => b[0] - a[0] || a[1] - b[1]).slice(0, k).map(x => A.passages[x[1]]);
}

// --- safety filter and number check ---------------------------------------------------
const rules = A.refusals.map(([topic, patterns]) => [topic, patterns.map(p => new RegExp(p))]);
function refusal(question) {
  const q = question.toLowerCase().split(/\s+/).filter(Boolean).join(" ");
  for (const [topic, patterns] of rules) if (patterns.some(p => p.test(q))) return A.refusalText.replace("{topic}", topic);
  return null;
}
const NUMBER = /(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+(?:\.\d+)?/g;
function unverified(answer, sources) {
  const known = [...new Set(sources.flatMap(s => s.match(NUMBER) || []).map(n => Number(n.replace(/,/g, ""))))];
  const text = answer.replace(/\[K\d+(?:\s*,\s*K\d+)*\]/g, "").replace(/^\s*(?:\d+[.)]|#+)\s/gm, "");
  const bad = [];
  for (const m of text.matchAll(NUMBER)) {
    const raw = m[0].replace(/,/g, ""), value = Number(raw), digits = raw.includes(".") ? raw.split(".")[1].length : 0;
    const after = text.slice(m.index + m[0].length, m.index + m[0].length + 8).trimStart();
    const percent = after.startsWith("%") || after.startsWith("percent");
    if (digits === 0 && value <= 12 && !percent) continue;
    const tol = digits || percent ? 0.5 * 10 ** -digits + 1e-9 : 1e-9, scales = percent ? [1, 100] : [1];
    if (!known.some(k => scales.some(s => Math.abs(k * s - value) <= tol)) && !bad.includes(m[0])) bad.push(m[0]);
  }
  return bad;
}

// --- answers --------------------------------------------------------------------------
function toolbox(samples) {
  const box = {samples, tables: new Map(), charts: [], passages: new Map(), seen: []};
  box.table = (name, sample) => { const t = table(name, samples, sample); box.tables.set(t.title, t); return t; };
  box.chart = (name, sample, x, y, kind) => {
    const c = chart(box.table(name, sample), x, y, kind);
    const key = o => JSON.stringify([o.title, o.x, o.y, o.kind]);
    if (!box.charts.some(o => key(o) === key(c))) box.charts.push(c);
    return c;
  };
  box.search = q => { const found = search(q); found.forEach(p => box.passages.set(p.id, p)); return found; };
  const payload = t => ({table: t.name, title: t.title, columns: t.columns, rows: t.rows.slice(0, 80), total_rows: t.rows.length, note: t.note, source: t.source});
  box.run = (name, a = {}) => {
    let out;
    try {
      if (name === "search_knowledge") out = box.search(String(a.query)).map(p => ({id: p.id, title: p.title, text: p.text, source: p.source}));
      else if (name === "get_table") out = payload(box.table(String(a.name), a.sample));
      else if (name === "make_chart") { const c = box.chart(String(a.table), a.sample, a.x, a.y_columns, a.kind); out = {chart_shown: c.title, x: c.x, y: c.y, kind: c.kind, data: payload(c.table)}; }
      else out = {error: `unknown tool ${name}`};
    } catch (e) { out = {error: e.message}; }
    box.seen.push(JSON.stringify(out));
    return out;
  };
  return box;
}
function sampleAnalysis(box) {
  const s = box.samples[box.samples.length - 1];
  const found = records(box.table("findings")), ions = records(box.table("ion_check")), near = records(box.table("library_matches"));
  box.chart("sample_peaks"); box.chart("library_matches");
  const lines = [`### Analysis of ${s.name}`, `**Verdict: ${s.verdict}.** Precursor m/z ${num(s.spectrum.precursor)}, ${s.spectrum.peaks.length} peaks used.`];
  for (const f of s.findings) lines.push(`- **${f.cls}**: ${f.support} (${f.methods.join(", ")}).`);
  lines.push("\n**Signature check**");
  for (const row of found) {
    const mine = ions.filter(i => i.family === row.family), hit = mine.filter(i => i.found === "yes");
    const listed = hit.map(i => String(i["expected m/z"])).join(", ") || "none";
    lines.push(`- ${row.family}: ${hit.length} of ${mine.length} listed signatures found (${listed}). Ion rule ${row["diagnostic-ion rule"]}.`);
  }
  lines.push("\n**Closest references**");
  for (const m of near.slice(0, 3)) lines.push(`- ${m["reference compound"]}: score ${num(m["similarity score"])}, ${m["matched peaks"]} matched peaks, ${m["passes threshold"] === "yes" ? "passes" : "does not pass"}.`);
  lines.push(`\nPassing needs score ${C.minScore} and ${C.minMatches} matched peaks. A score is not a probability.`);
  lines.push("\n**What this does not show**");
  lines.push("It does not identify the compound or measure how much is present. Nitazene and orphine detection is untested on measured spectra, and no reference spectra for them are held.");
  lines.push("\n**Next step**");
  if (s.findings.length) lines.push("Send for confirmation with a reference standard. " + (Math.max(...s.findings.map(f => f.methods.length)) === 2 ? "Two methods agree." : "Only one method flagged it, so a false alarm is more likely."));
  else lines.push(D.noSignal);
  return lines.join("\n");
}
function why(s) {
  if (!s.findings.length) return `### Why nothing was flagged\nNo ion rule was met and no reference compound passed the similarity threshold. ${D.noSignal}`;
  return ["### Why it was flagged", ...s.findings.map(f => `**${f.cls}**, ${f.support}:\n` +
    [...f.evidence, ...f.neighbours.map(n => `resembles ${n.name} (score ${num(n.score)}, ${n.matched} matched peaks)`)].map(e => `- ${e}`).join("\n"))].join("\n\n");
}
const topics = A.topics.map(([p, names]) => [new RegExp(p), names]);
function offlineAnswer(question, box) {
  const q = question.toLowerCase(), s = box.samples[box.samples.length - 1];
  let wanted = [];
  for (const [p, names] of topics) if (p.test(q)) for (const n of names) if (!wanted.includes(n)) wanted.push(n);
  if (!s) wanted = wanted.filter(n => n !== "sample_summary" && !SAMPLE_TABLES.includes(n));
  const parts = [];
  if (s && /\b(why|flagged|evidence)\b/.test(q)) parts.push(why(s));
  if (s && /\b(next|what now|should i do|warn)/.test(q)) parts.push(`### Safety alert and next step\n${s.alert}\n\nSend the sample to an accredited laboratory for confirmation.`);
  let matched = !!(wanted.length || parts.length);
  if (!matched && s && /\b(sample|result|analy|verdict|famil)/.test(q)) { wanted = ["findings"]; matched = true; }
  const lines = [];
  for (const name of wanted) {
    const t = box.table(name);
    lines.push(`- **${t.title}** (${t.rows.length} rows). ${t.note}`.trimEnd());
    if (t.chart && /\b(chart|graph|plot|visual|draw)/.test(q)) box.chart(name);
  }
  if (wanted.length && !box.charts.length) {
    const first = wanted.find(n => box.table(n).chart);
    if (first) box.chart(first);
  }
  if (lines.length) parts.push("### Tables for your question\n" + lines.join("\n"));
  if (!matched || !parts.length) {
    const found = box.search(question).slice(0, 2);
    if (found.length) parts.unshift("### From the project documents\n" + found.map(p => `**${p.title}** [${p.id}]\n\n${p.text.slice(0, 700)}${p.text.length > 700 ? "…" : ""}`).join("\n\n"));
  }
  return parts.join("\n\n") || "Nothing in the project data matches that question.";
}

// --- one session ----------------------------------------------------------------------
const PROBLEMS = {not_granted: "Claude was not allowed for this page", sampling_disabled: "Claude is not available for this account",
  rate_limited: "usage or rate limit reached; try again later", session_expired: "please sign in again", refused: "Claude declined this request",
  cancelled: "stopped", tools_unavailable: "this view cannot run the analyst tools"};
function session() {
  const state = {samples: [], history: [], read: []};
  const answer = (text, box, mode, warnings = []) => ({text, mode, warnings, tables: [...box.tables.values()], charts: box.charts, passages: [...box.passages.values()]});
  state.add = s => {
    const key = x => JSON.stringify([x.name, x.spectrum, x.holdOut, x.alert]);
    state.samples = state.samples.filter(x => key(x) !== key(s));
    state.samples.push(s);
  };
  state.clear = () => { state.samples = state.samples.slice(-1); state.history = []; state.read = []; };
  // ai: null for offline, otherwise {sample, signal, onText}
  state.respond = async (question, fallback, ai) => {
    const warnings = [];
    if (ai) {
      const box = toolbox(state.samples), s = state.samples[state.samples.length - 1];
      const context = s ? `Latest sample: ${JSON.stringify(s.name)}. Engine verdict: ${s.verdict}. Families flagged: ${s.findings.map(f => `${f.cls} (${f.support})`).join(", ") || "none"}. Compound hidden from library: ${s.holdOut || "none"}. Samples screened: ${state.samples.length}.` : "No sample has been screened yet.";
      const messages = [...state.history.slice(-8), {role: "user", content: `[Session context: ${context}]\n\n${question}`}];
      const tools = A.tools.map(t => ({name: t.name, description: t.description, inputSchema: t.inputSchema, execute: input => box.run(t.name, input)}));
      try {
        const result = await ai.sample([{role: "user", content: A.instructions}, ...messages], {tools, cache: false, signal: ai.signal, onText: ai.onText});
        let text = result.text.replace(/!\[[^\]]*\]\([^)]*\)/g, "").trim();
        if (!text) throw {code: "empty_completion"};
        if (result.truncated) text += "\n\n(The answer was cut off by the length limit.)";
        state.read.push(...box.seen);
        const unknown = unverified(text, [...state.read, ...messages.filter(m => m.role === "user").map(m => m.content)]);
        if (unknown.length) warnings.push("Check these numbers; they were not found in the data the model read: " + unknown.join(", "));
        if (state.samples.length) text += `\n\n${D.disclaimerShort}`;
        state.history.push({role: "user", content: question}, {role: "assistant", content: text});
        return answer(text, box, "ai", warnings);
      } catch (e) {
        const code = e && e.code || "upstream_error";
        warnings.push(`AI answer unavailable: ${PROBLEMS[code] || "request failed"}. Showing the offline analysis instead.`);
        warnings.code = code;
      }
    }
    const box = toolbox(state.samples);
    let text = fallback(box);
    if (state.samples.length) text += `\n\n${D.disclaimerShort}`;
    const out = answer(text, box, "offline", warnings);
    out.errorCode = warnings.code;
    return out;
  };
  state.analyze = ai => {
    if (!state.samples.length) throw new Error("screen a sample first");
    return state.respond(A.analysisRequest, sampleAnalysis, ai);
  };
  state.ask = async (question, ai) => {
    question = question.trim().slice(0, 2000);
    if (!question) throw new Error("Type a question first.");
    const refused = refusal(question);          // checked before anything is sent
    if (refused) return {text: refused, mode: "refused", warnings: [], tables: [], charts: [], passages: []};
    return state.respond(question, box => offlineAnswer(question, box), ai);
  };
  return state;
}
return {screen, table, records, chart, csv, search, refusal, unverified, toolbox, sampleAnalysis, offlineAnswer, session, NAMES, SAMPLE_TABLES};
})();
if (typeof module !== "undefined") module.exports = {SW, SWA};
