"""Build data/reference_library.json from the extracted MassBank records.

Usage: python scripts/build_reference.py mb.jsonl <massbank commit hash>
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scaffoldwatch.spectrum import Spectrum
from scaffoldwatch.structures import classify_smiles

out = []
for line in open(sys.argv[1]):
    r = json.loads(line)
    classes = classify_smiles(r["smiles"]) if r["smiles"] else []
    if not classes:
        continue
    s = Spectrum.build(r["precursor"], r["peaks"])
    out.append({"id": r["id"], "name": r["name"], "class": classes[0],
                "compound_key": (r["inchikey"] or r["smiles"]).split("-")[0],
                "license": r["license"], "authors": r["authors"],
                "precursor": s.precursor_mz,
                "peaks": [[round(m, 4), round(i, 4)] for m, i in s.peaks]})
doc = {"source": "https://github.com/MassBank/MassBank-data", "commit": sys.argv[2],
       "note": "Each record keeps its own licence and authors.", "records": out}
(ROOT / "data" / "reference_library.json").write_text(json.dumps(doc, separators=(",", ":")))
print(len(out), "reference spectra,", len({r["compound_key"] for r in out}), "compounds")
