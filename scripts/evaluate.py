"""Benchmark on MassBank. Usage: python scripts/evaluate.py mb.jsonl

Compounds are split into development and test halves by a hash of the InChIKey. Rule form
and thresholds were chosen on development data; the headline numbers come from test data.
For similarity, every opioid query is searched against a library with ALL spectra of its
own compound removed, which imitates a molecule the library has never seen.
"""
import hashlib, json, math, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scaffoldwatch import library, rules, signatures
from scaffoldwatch.spectrum import Spectrum
from scaffoldwatch.structures import classify_smiles


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def rate(k, n):
    return {"hits": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n)}


def main(path):
    lib = library.load()
    keys_in_lib = {r["compound_key"] for r, _ in lib}
    tally = collections.Counter()
    per_compound, false_names = {}, collections.Counter()
    compounds = collections.defaultdict(set)
    for line in open(path):
        r = json.loads(line)
        key = (r["inchikey"] or r["smiles"]).split("-")[0]
        if int(hashlib.sha256(key.encode()).hexdigest(), 16) % 2 == 0:
            continue                                    # development half
        s = Spectrum.build(r["precursor"], r["peaks"])
        positive = "fentanyl" in classify_smiles(r["smiles"])
        group = "fentanyl" if positive else "other"
        compounds[group].add(key)
        flagged = {f["class"] for f in rules.screen(s)}
        ref = [x for x in lib if x[0]["compound_key"] != key] if key in keys_in_lib else lib
        by_rule = "fentanyl" in flagged
        by_sim = any(h["class"] == "fentanyl" for h in library.neighbours(s, ref))
        tally[group, "n"] += 1
        tally[group, "rules"] += by_rule
        tally[group, "similarity"] += by_sim
        tally[group, "either"] += by_rule or by_sim
        tally[group, "both"] += by_rule and by_sim
        if positive:
            c = per_compound.setdefault(r["name"], [0, 0])
            c[0] += by_rule or by_sim
            c[1] += 1
        else:
            for cls in ("nitazene", "orphine"):
                tally["other", cls] += cls in flagged
            if by_rule or by_sim:
                false_names[r["name"]] += 1
            in_window = signatures.PRECURSOR_WINDOW[0] <= s.precursor_mz <= signatures.PRECURSOR_WINDOW[1]
            tally["window", "n"] += in_window
            tally["window", "either"] += in_window and (by_rule or by_sim)

    methods = ("rules", "similarity", "either", "both")
    n_pos, n_neg = tally["fentanyl", "n"], tally["other", "n"]
    # Nitazene check: the rules were written from this same table, so this is NOT validation.
    table = json.loads((ROOT / "data" / "cfsre_nitazene_ions.json").read_text())["compounds"]
    missed = [c["name"] for c in table if not any(
        f["class"] == "nitazene"
        for f in rules.screen(Spectrum.build(c["mh"], [(m, 100) for m in c["ions"]])))]
    result = {
        "split": "test half",
        "test_compounds": {k: len(v) for k, v in compounds.items()},
        "fentanyl_detection": {m: rate(tally["fentanyl", m], n_pos) for m in methods},
        "false_flags_fentanyl": {m: rate(tally["other", m], n_neg) for m in methods},
        "false_flags_fentanyl_mz300_500": rate(tally["window", "either"], tally["window", "n"]),
        "false_flags_nitazene_rule": rate(tally["other", "nitazene"], n_neg),
        "false_flags_orphine_rule": rate(tally["other", "orphine"], n_neg),
        "per_compound_either": {k: {"hits": a, "n": b} for k, (a, b) in sorted(per_compound.items())},
        "commonest_false_flags": false_names.most_common(10),
        "nitazene_table_consistency": {"matched": len(table) - len(missed), "n": len(table),
                                       "missed": missed, "independent": False},
    }
    (ROOT / "results" / "evaluation.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
