"""Check the browser engine agrees with Python. Usage: python scripts/check_parity.py mb.jsonl"""
import json, pathlib, random, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scaffoldwatch import engine, library
from scaffoldwatch.structures import classify_smiles

records = [json.loads(l) for l in open(sys.argv[1])]
names = {r["name"].lower() for r, _ in library.load()}
positives = [r for r in records if classify_smiles(r["smiles"])]
random.seed(1)
cases = positives + random.sample([r for r in records if r not in positives], 3000)
payload = [{"precursor": r["precursor"], "peaks": r["peaks"],
            "hold_out": r["name"] if r["name"].lower() in names else None} for r in cases]
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
    json.dump(payload, fh)
js = json.loads(subprocess.check_output(["node", str(ROOT / "tests" / "parity.js"), fh.name]))
different = 0
for case, got in zip(payload, js):
    py = engine.analyze(case["precursor"], case["peaks"], hold_out=case["hold_out"])
    want = [[f["class"], "diagnostic ions" in f["methods"], "spectral similarity" in f["methods"],
             [[n["accession"], n["score"], n["matched_peaks"]] for n in f["neighbours"]]]
            for f in py["findings"]]
    same = len(want) == len(got) and all(
        a[:3] == b[:3] and len(a[3]) == len(b[3]) and all(
            x[0] == y[0] and abs(x[1] - y[1]) <= 0.0011 and x[2] == y[2] for x, y in zip(a[3], b[3]))
        for a, b in zip(want, got))
    different += not same
print(f"{len(payload)} spectra compared ({sum(bool(x) for x in js)} flagged), {different} disagreements")
sys.exit(1 if different else 0)
