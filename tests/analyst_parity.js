// Runs the browser analyst on cases from Python. Usage: node tests/analyst_parity.js cases.json
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "demo", "artifact.html"), "utf8");
const block = id => html.split(`<script id="${id}">`)[1].split("</script>")[0];
const mod = {exports: {}};
new Function("module", block("engine") + "\n" + block("analyst"))(mod);
const {SWA} = mod.exports;
const cases = JSON.parse(fs.readFileSync(process.argv[2]));
const out = {
  samples: cases.samples.map(c => {
    const s = SWA.screen(c.name, c.precursor, c.peaks, c.holdOut);
    const box = SWA.toolbox([s]);
    const tables = ["sample_summary", ...SWA.SAMPLE_TABLES].map(n => SWA.table(n, [s]));
    const analysis = SWA.sampleAnalysis(box);
    const answers = cases.questions.map(q => {
      const b = SWA.toolbox([s]), text = SWA.offlineAnswer(q, b);
      return {text, tables: [...b.tables.keys()], charts: b.charts.map(x => x.title)};
    });
    return {tables, analysis, charts: box.charts.map(x => x.title), answers, csv: SWA.csv(tables[1])};
  }),
  project: cases.project.map(n => SWA.table(n, [])),
  search: cases.questions.map(q => SWA.search(q).map(p => p.id)),
  refusals: cases.refusals.map(q => SWA.refusal(q)),
  unverified: cases.grounding.map(([a, src]) => SWA.unverified(a, src)),
};
process.stdout.write(JSON.stringify(out));
