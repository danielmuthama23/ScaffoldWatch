// Draws the analyst section. All values reach the page through textContent, never as markup.
(() => {
const $ = id => document.getElementById(id), NS = "http://www.w3.org/2000/svg";
const S = SWA.session();
const h = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const k in attrs) if (attrs[k] != null) k === "text" ? n.textContent = attrs[k] : n.setAttribute(k, attrs[k]);
  n.append(...kids.filter(k => k != null));
  return n;
};
const fmt = v => v == null ? "–" : typeof v === "number" ? v.toLocaleString("en", {maximumFractionDigits: 4, useGrouping: Math.abs(v) >= 10000}) : String(v);
const LABELS = {sample_summary: "Samples screened", findings: "Result by drug family", sample_peaks: "Sample peaks", ion_check: "Signature check",
  library_matches: "Similarity to references", benchmark_methods: "Benchmark by method", benchmark_compounds: "Benchmark by compound",
  benchmark_false_flags: "Commonest false flags", reference_library: "Reference library", legal_status: "US legal status"};

// --- charts ---------------------------------------------------------------------------
function bars(c) {
  const values = c.rows.flatMap(r => c.y.map(k => r[k] || 0));
  const max = c.y.every(k => k.includes("%")) && c.y.every(k => !k.includes("wrongly")) ? 100 : c.y[0] === "similarity score" ? 1 : Math.max(...values) || 1;
  const box = h("div", {class: "bars"});
  if (c.y.length > 1) box.append(h("div", {class: "legend"}, ...c.y.map((k, i) => h("span", {}, h("span", {class: `key s${i + 1}`}), k))));
  else box.append(h("p", {class: "axis", text: c.y[0]}));
  for (const r of c.rows) {
    const group = h("div", {class: "barrow"}, h("span", {class: "barname", text: fmt(r[c.x])}));
    const stack = h("div", {class: "barstack"});
    c.y.forEach((k, i) => {
      const fill = h("span", {class: `bar s${i + 1}`});
      fill.style.width = `${Math.max(0, (r[k] || 0) / max * 100)}%`;
      stack.append(h("div", {class: "barline", title: `${fmt(r[c.x])}: ${k} ${fmt(r[k])}`}, h("div", {class: "track"}, fill), h("span", {class: "barvalue", text: fmt(r[k])})));
    });
    group.append(stack); box.append(group);
  }
  return box;
}
function sticks(c, width) {
  const W = Math.max(280, Math.min(width || 700, 900)), H = 260, key = c.y[0];
  const max = Math.max(...c.rows.map(r => r[c.x])) * 1.05, top = Math.max(...c.rows.map(r => r[key])) || 1;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", c.title);
  const el = (tag, attrs, text) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (text != null) n.textContent = text; svg.append(n); return n; };
  const X = m => 36 + m / max * (W - 48), Y = v => 216 - v / top * 190, tip = h("p", {class: "axis", text: "Point at or tap a peak to read it."});
  const step = W < 500 ? 100 : 50;
  for (let t = 0; t <= max; t += step) { el("line", {x1: X(t), x2: X(t), y1: 20, y2: 216, stroke: "var(--line)"}); el("text", {x: X(t), y: 234, "text-anchor": "middle", "font-size": 12, fill: "var(--mute)"}, t); }
  el("line", {x1: 36, x2: W - 12, y1: 216, y2: 216, stroke: "var(--mute)"});
  el("text", {x: W - 12, y: 252, "text-anchor": "end", "font-size": 12, fill: "var(--mute)"}, c.x);
  el("text", {x: 2, y: 12, "font-size": 12, fill: "var(--mute)"}, key);
  el("text", {x: 2, y: Y(top) + 4, "font-size": 12, fill: "var(--mute)"}, fmt(top));
  const labelled = [];
  [...c.rows].sort((a, b) => b[key] - a[key]).forEach(r => {
    el("line", {x1: X(r[c.x]), x2: X(r[c.x]), y1: 216, y2: Y(r[key]), stroke: "var(--s1)", "stroke-width": 2});
    const hit = el("rect", {x: X(r[c.x]) - 6, y: Y(r[key]) - 6, width: 12, height: 222 - Y(r[key]), fill: "transparent"});
    const show = () => tip.textContent = `m/z ${fmt(r[c.x])}: ${key} ${fmt(r[key])}`;
    hit.addEventListener("pointerenter", show); hit.addEventListener("click", show);
    if (labelled.length < 5 && labelled.every(x => Math.abs(x - X(r[c.x])) > 42)) {
      labelled.push(X(r[c.x]));
      el("text", {x: X(r[c.x]), y: Y(r[key]) - 4, "text-anchor": "middle", "font-size": 11, fill: "var(--ink)"}, r[c.x].toFixed(1));
    }
  });
  return h("div", {class: "spec"}, svg, tip);
}
function chartBlock(c, width) {
  return h("figure", {class: "chart"}, h("figcaption", {text: c.title}), c.kind === "spectrum" ? sticks(c, width) : bars(c));
}

// --- tables ---------------------------------------------------------------------------
function tableBlock(t) {
  const head = h("tr", {}, ...t.columns.map(c => h("th", {scope: "col", text: c})));
  const body = t.rows.map(r => h("tr", {}, ...r.map(v => h("td", {class: typeof v === "number" ? "n" : null, text: fmt(v)}))));
  const done = h("span", {class: "mute", role: "status"}), copy = h("button", {type: "button", class: "ghost", text: "Copy as CSV"});
  const raw = h("textarea", {readonly: "", "aria-label": `${t.title} as CSV`}); raw.hidden = true;
  copy.addEventListener("click", async () => {
    const text = SWA.csv(t);
    try { await navigator.clipboard.writeText(text); done.textContent = "Copied."; }
    catch { raw.value = text; raw.hidden = false; raw.focus(); raw.select(); done.textContent = "Select and copy the text below."; }
  });
  return h("div", {class: "tableblock"}, h("h3", {text: t.title}),
    h("div", {class: "scroll tall", tabindex: "0"}, h("table", {}, h("thead", {}, head), h("tbody", {}, ...body))),
    h("p", {class: "mute small", text: `${t.note} Source: ${t.source}`.trim()}), h("div", {class: "row"}, copy, done), raw);
}

// --- answers --------------------------------------------------------------------------
function prose(text) {
  const box = h("div", {class: "prose"});
  const inline = (node, s) => s.split("**").forEach((part, i) => node.append(i % 2 ? h("strong", {text: part}) : part));
  let list = null;
  for (const line of text.split("\n")) {
    if (line.startsWith("- ")) { if (!list) box.append(list = h("ul")); const li = h("li"); inline(li, line.slice(2)); list.append(li); continue; }
    list = null;
    if (!line.trim()) continue;
    const heading = line.match(/^#+\s+(.*)/);
    const node = heading ? h("h3") : h("p");
    inline(node, heading ? heading[1] : line); box.append(node);
  }
  return box;
}
function answerBlock(a, width) {
  const label = {ai: "AI answer from Claude", offline: "Built-in analysis (no AI model used)", refused: "Not answered"}[a.mode];
  const box = h("article", {class: "answer"}, h("p", {class: `badge ${a.mode}`, text: label}),
    ...a.warnings.map(w => h("p", {class: "warning", text: w})), prose(a.text));
  a.charts.forEach(c => box.append(chartBlock(c, width)));
  if (a.tables.length) box.append(h("details", a.charts.length ? {} : {open: ""}, h("summary", {text: `Tables (${a.tables.length})`}), ...a.tables.map(tableBlock)));
  if (a.passages.length) box.append(h("details", {}, h("summary", {text: `Documents searched (${a.passages.length})`}),
    ...a.passages.map(p => h("div", {class: "passage"}, h("h3", {text: `[${p.id}] ${p.title}`}), h("p", {text: p.text}), h("p", {class: "mute small", text: p.source})))));
  return box;
}

// --- screens --------------------------------------------------------------------------
const tabs = ["tables", "analysis", "ask"];
function showTab(name) {
  for (const t of tabs) { $(`tab-${t}`).setAttribute("aria-selected", t === name); $(`tab-${t}`).tabIndex = t === name ? 0 : -1; $(`view-${t}`).hidden = t !== name; }
  if (name === "tables") drawTable();
}
function drawTable() {
  const box = $("tableview"); box.textContent = "";
  try {
    const t = SWA.table($("which").value, S.samples);
    if (t.chart) box.append(chartBlock(SWA.chart(t), box.clientWidth));
    box.append(tableBlock(t));
  } catch (e) { box.append(h("p", {class: "mute", text: e.message})); }
}
let claudeSample = null, running = null;
async function run(target, job, replace) {
  if (running) return;
  const useAI = claudeSample && $("useai").checked, ctl = new AbortController();
  const live = h("div", {class: "pending"}, h("p", {class: "mute", role: "status", text: useAI ? "Claude is thinking. This can take up to a minute." : "Working…"}));
  if (useAI) { const stop = h("button", {type: "button", class: "ghost", text: "Stop"}); stop.addEventListener("click", () => ctl.abort()); live.append(stop); }
  const draft = h("p", {class: "draft"}); live.append(draft);
  if (replace) target.textContent = "";
  target.prepend(live);
  running = ctl; $("analyse").disabled = $("send").disabled = true;
  const at = S.samples[S.samples.length - 1];
  try {
    const a = await job(useAI ? {sample: claudeSample, signal: ctl.signal, onText: u => draft.textContent = u.text} : null);
    if (["not_granted", "sampling_disabled", "not_declared", "tools_unavailable", "capability_disabled", "capability_removed"].includes(a.errorCode)) hideAI();
    const block = answerBlock(a, target.clientWidth - 32);
    if (live.isConnected) live.replaceWith(block);
    return {block, at};
  } catch (e) { live.replaceWith(h("p", {class: "warning", text: e.message})); }
  finally { running = null; $("analyse").disabled = $("send").disabled = false; }
}
function hideAI() { claudeSample = null; $("useai").checked = false; $("aibox").hidden = true; }
$("analyse").addEventListener("click", () => run($("analysisview"), ai => S.analyze(ai), true));
async function ask(question) {
  if (!question.trim() || running) { $("question").focus(); return; }
  $("question").value = "";
  const turn = h("div", {class: "turn"}, h("p", {class: "asked", text: question}));
  const out = h("div"); turn.append(out); $("thread").prepend(turn);
  await run(out, ai => S.ask(question, ai));
}
$("askform").addEventListener("submit", e => { e.preventDefault(); ask($("question").value); });
$("chips").addEventListener("click", e => { if (e.target.dataset.q) ask(e.target.dataset.q); });
$("clear").addEventListener("click", () => { running?.abort(); S.clear(); $("thread").textContent = ""; $("analysisview").textContent = ""; drawTable(); });
for (const name of SWA.NAMES) $("which").add(new Option(LABELS[name] || name, name));
$("which").value = "findings";
$("which").addEventListener("change", drawTable);
tabs.forEach((t, i) => {
  $(`tab-${t}`).addEventListener("click", () => showTab(t));
  $(`tab-${t}`).addEventListener("keydown", e => {
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (step) { const next = tabs[(i + step + tabs.length) % tabs.length]; showTab(next); $(`tab-${next}`).focus(); }
  });
});
function screened(d) {
  if (!d) { $("current").textContent = "The last spectrum could not be screened, so the analyst still shows the one before it."; return; }
  const s = SWA.screen(d.name, d.precursor, d.peaks, d.holdOut, d.audience);
  S.add(s);
  $("current").textContent = `Looking at: ${s.name} (${s.verdict})`;
  $("analysisview").textContent = "";
  drawTable();
}
document.addEventListener("sw:screened", e => screened(e.detail));
screened(window.swLast);
showTab("tables");
// Claude is offered only where the page is allowed to use it, with page tools.
(async () => {
  try {
    const sample = await window.claude?.use("sample");
    if (!sample) return;
    const limits = await sample.limits?.().catch(() => null);
    if (!limits?.tools) return;
    claudeSample = sample; $("aibox").hidden = false; $("noai").hidden = true;
  } catch { /* stays offline */ }
})();
})();
