// Runs the browser engine on the same spectra as Python. Usage: node tests/parity.js cases.json
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "demo", "artifact.html"), "utf8");
const code = html.split('<script id="engine">')[1].split("</script>")[0];
const mod = {exports: {}};
new Function("module", code)(mod);
const out = JSON.parse(fs.readFileSync(process.argv[2])).map(c => {
  const r = mod.exports.analyze(c.precursor, c.peaks, "public", c.hold_out);
  return r.findings.map(f => [f.cls, f.ions, f.similar, f.neighbours.map(n => [n.r.id, Number(n.score.toFixed(3)), n.n])]);
});
process.stdout.write(JSON.stringify(out));
