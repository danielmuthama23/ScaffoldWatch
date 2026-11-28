"""Every table the analyst can show. All values are computed here from project data."""
from __future__ import annotations
import collections
import csv
import io
import json
from dataclasses import dataclass, field
from .. import engine, library, rules, signatures as sig, status
from ..spectrum import Spectrum, modified_cosine
from .config import ROOT

EVALUATION = ROOT / "results" / "evaluation.json"
FAMILIES = ("fentanyl", "nitazene", "orphine")


@dataclass
class Table:
    name: str
    title: str
    columns: list
    rows: list
    source: str
    note: str = ""
    chart: dict | None = None        # suggested chart: {"x":, "y": [..], "kind":}

    def records(self) -> list:
        return [dict(zip(self.columns, r)) for r in self.rows]

    def to_csv(self) -> str:
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(self.columns)
        w.writerows([["" if v is None else v for v in r] for r in self.rows])
        return out.getvalue()

    def to_markdown(self, limit: int = 30) -> str:
        cell = lambda v: "" if v is None else str(v).replace("|", "/")
        lines = [f"**{self.title}**", "", "| " + " | ".join(self.columns) + " |",
                 "|" + "---|" * len(self.columns)]
        lines += ["| " + " | ".join(map(cell, r)) + " |" for r in self.rows[:limit]]
        if len(self.rows) > limit:
            lines.append(f"\n{len(self.rows) - limit} more rows not shown.")
        if self.note:
            lines.append(f"\n{self.note}")
        return "\n".join(lines)

    def payload(self, limit: int = 80) -> dict:
        return {"table": self.name, "title": self.title, "columns": self.columns,
                "rows": self.rows[:limit], "total_rows": len(self.rows),
                "note": self.note, "source": self.source}


@dataclass
class Sample:
    name: str
    spectrum: Spectrum
    hold_out: str | None
    result: dict = field(default_factory=dict)


def screen(name: str, precursor_mz: float, peaks, hold_out: str | None = None,
           audience: str = "public") -> Sample:
    s = Spectrum.build(precursor_mz, peaks)
    return Sample(name, s, hold_out, engine.analyze(s.precursor_mz, s, audience, hold_out))


def _reference(sample: Sample):
    return library.without(sample.hold_out) if sample.hold_out else library.load()


def _fragments(s: Spectrum):
    return [(m, i) for m, i in s.peaks if abs(m - s.precursor_mz) > 1.5]


def _listed():
    """Every listed signature as (family, type, expected m/z, label, is_loss)."""
    out = [("fentanyl", "product ion", m, "", False) for m in sig.FENTANYL["product_ions"]]
    out += [("fentanyl", "neutral loss", m, "", True) for m in sig.FENTANYL["neutral_losses"]]
    for fam, groups in (("nitazene", (("amine ion", sig.NITAZENE["amine_ions"]),
                                      ("benzyl ion", sig.NITAZENE["benzyl_ions"]))),
                        ("orphine", (("core ion", sig.ORPHINE["core_ions"]),
                                     ("halobenzyl ion", sig.ORPHINE["halobenzyl_ions"])))):
        for kind, ions in groups:
            out += [(fam, kind, m, label, False) for m, label in ions.items()]
    return out


# --- tables about the screened sample -------------------------------------------------

def sample_summary(samples):
    rows = []
    for s in samples:
        f = s.result["findings"]
        rows.append([s.name, s.spectrum.precursor_mz, s.result["peaks_used"],
                     s.result["verdict"], ", ".join(x["class"] for x in f) or "none",
                     "; ".join(x["support"] for x in f) or "-", s.hold_out or "none"])
    return Table("sample_summary", "Samples screened in this session",
                 ["sample", "precursor m/z", "peaks used", "verdict", "families flagged",
                  "support", "compound hidden from library"], rows,
                 "ScaffoldWatch engine", "A 'no signal' result does not mean a sample is safe.")


def findings(sample: Sample):
    flagged = {f["class"] for f in rules.screen(sample.spectrum)}
    reference = _reference(sample)
    near = library.neighbours(sample.spectrum, reference, limit=len(reference))
    covered = {r["class"] for r, _ in reference}
    rows = []
    for fam in FAMILIES:
        hits = [h for h in near if h["class"] == fam]
        if fam not in covered:
            sim, best, score, matched = "not testable (no reference spectra)", None, None, None
        elif hits:
            sim, best = "flagged", hits[0]["name"]
            score, matched = hits[0]["score"], hits[0]["matched_peaks"]
        else:
            sim, best, score, matched = "not flagged", None, None, None
        rows.append([fam, "flagged" if fam in flagged else "not flagged", sim, best, score,
                     matched])
    return Table("findings", f"Result by drug family: {sample.name}",
                 ["family", "diagnostic-ion rule", "spectral similarity",
                  "closest passing reference", "similarity score", "matched peaks"], rows,
                 "ScaffoldWatch engine",
                 f"Similarity passes at score {library.MIN_SCORE} or more with at least "
                 f"{library.MIN_MATCHES} matched peaks.")


def sample_peaks(sample: Sample):
    s = sample.spectrum
    lo, hi = sig.PRECURSOR_WINDOW
    rows = []
    for mz, inten in sorted(s.peaks, key=lambda p: -p[1]):
        is_fragment = abs(mz - s.precursor_mz) > 1.5
        marks = []
        if is_fragment and lo <= s.precursor_mz <= hi:
            for fam, kind, expected, _, loss in _listed():
                value = s.precursor_mz - mz if loss else mz
                if abs(value - expected) <= rules.RULE_TOL:
                    marks.append(f"{fam} {kind} {expected}")
        rows.append([round(mz, 4), round(inten * 100, 1), round(s.precursor_mz - mz, 4),
                     "fragment" if is_fragment else "precursor", "; ".join(marks) or None])
    return Table("sample_peaks", f"Peaks used, strongest first: {sample.name}",
                 ["m/z", "relative intensity %", "neutral loss", "peak type",
                  "matches listed signature"], rows, "Uploaded peak list",
                 "Peaks below 1% of the strongest peak are dropped.",
                 {"x": "m/z", "y": ["relative intensity %"], "kind": "spectrum"})


def ion_check(sample: Sample):
    s = sample.spectrum
    frags = [m for m, _ in _fragments(s)]
    lo, hi = sig.PRECURSOR_WINDOW
    inside = lo <= s.precursor_mz <= hi
    rows = []
    for fam, kind, expected, label, loss in _listed():
        values = [s.precursor_mz - m for m in frags] if loss else frags
        nearest = min(values, key=lambda v: abs(v - expected), default=None)
        found = inside and nearest is not None and abs(nearest - expected) <= rules.RULE_TOL
        rows.append([fam, kind, expected, label or None,
                     round(nearest, 4) if found else None,
                     round((nearest - expected) * 1000, 2) if found else None,
                     "yes" if found else "no"])
    note = (f"A signature counts within {rules.RULE_TOL} Da. Rules: fentanyl needs ions 188.1434 "
            "and 105.0699, or a listed neutral loss plus two listed ions; nitazene needs one "
            "amine ion and one benzyl ion; orphine needs one core ion and one halobenzyl ion.")
    if not inside:
        note = (f"Precursor {s.precursor_mz} is outside {lo:g}-{hi:g}, so the ion rules were "
                "not applied. " + note)
    return Table("ion_check", f"Signature-by-signature check: {sample.name}",
                 ["family", "signature type", "expected m/z", "meaning", "found value",
                  "difference mDa", "found"], rows, "scaffoldwatch/signatures.py", note)


def library_matches(sample: Sample):
    best = {}
    for rec, ref in _reference(sample):
        score, n = modified_cosine(sample.spectrum, ref)
        passes = score >= library.MIN_SCORE and n >= library.MIN_MATCHES
        key = rec["compound_key"]
        # A passing spectrum outranks a higher-scoring one with too few peaks (as the engine does).
        if key not in best or (passes, score) > best[key][:2]:
            best[key] = (passes, score, n, rec)
    # Scores equal to nine places are ties and keep library order.
    ranked = sorted(best.values(), key=lambda h: (-h[0], -round(h[1], 9)))
    rows = [[r["name"], r["class"], round(score, 3), n, "yes" if passes else "no", r["id"]]
            for passes, score, n, r in ranked]
    hidden = f" {sample.hold_out} is hidden from the library." if sample.hold_out else ""
    return Table("library_matches", f"Similarity to each reference compound: {sample.name}",
                 ["reference compound", "family", "similarity score", "matched peaks",
                  "passes threshold", "MassBank record"], rows, "data/reference_library.json",
                 f"Passing needs score {library.MIN_SCORE}+ and {library.MIN_MATCHES}+ matched "
                 "peaks. Each row is the compound's best passing spectrum, or its highest score "
                 "if none passes. A score is not a probability." + hidden,
                 {"x": "reference compound", "y": ["similarity score"], "kind": "barh"})


# --- tables about the project ---------------------------------------------------------

def _evaluation():
    return json.loads(EVALUATION.read_text())


def _pct(h, n, digits=1):
    return round(100 * h / n, digits)


def benchmark_methods():
    e = _evaluation()
    labels = {"rules": "Diagnostic ions", "similarity": "Spectral similarity",
              "either": "Either", "both": "Both agree"}
    rows = []
    for key, label in labels.items():
        d, f = e["fentanyl_detection"][key], e["false_flags_fentanyl"][key]
        rows.append([label, d["hits"], d["n"], _pct(d["hits"], d["n"]), f["hits"], f["n"],
                     _pct(f["hits"], f["n"], 2)])
    return Table("benchmark_methods", "Benchmark: fentanyl-family detection by method",
                 ["method", "fentanyl spectra found", "fentanyl spectra tested", "found %",
                  "other spectra wrongly flagged", "other spectra tested", "wrongly flagged %"],
                 rows, "results/evaluation.json",
                 f"Test half only; {e['test_compounds']['fentanyl']} fentanyl-family compounds. "
                 "Nitazene and orphine detection is untested on measured spectra.",
                 {"x": "method", "y": ["found %"], "kind": "bar"})


def benchmark_compounds():
    per = _evaluation()["per_compound_either"]
    rows = sorted([[k, v["hits"], v["n"], _pct(v["hits"], v["n"])] for k, v in per.items()],
                  key=lambda r: -r[3])
    return Table("benchmark_compounds", "Benchmark: spectra found for each test compound",
                 ["compound", "found", "tested", "found %"], rows, "results/evaluation.json",
                 "Either method. Each compound's own reference spectra were removed.",
                 {"x": "compound", "y": ["found %"], "kind": "barh"})


def benchmark_false_flags():
    rows = [list(x) for x in _evaluation()["commonest_false_flags"]]
    return Table("benchmark_false_flags", "Benchmark: compounds most often wrongly flagged",
                 ["compound", "spectra wrongly flagged"], rows, "results/evaluation.json",
                 "Counted against the fentanyl family.",
                 {"x": "compound", "y": ["spectra wrongly flagged"], "kind": "barh"})


def reference_library():
    groups = collections.defaultdict(list)
    for rec, _ in library.load():
        groups[(rec["name"], rec["class"])].append(rec)
    rows = [[name, fam, len(v), ", ".join(sorted({r["license"] for r in v}))]
            for (name, fam), v in sorted(groups.items(), key=lambda g: -len(g[1]))]
    return Table("reference_library", "Reference spectra in the library",
                 ["compound", "family", "spectra", "licence"], rows,
                 "MassBank, https://github.com/MassBank/MassBank-data",
                 "No nitazene or orphine reference spectra are included.",
                 {"x": "compound", "y": ["spectra"], "kind": "barh"})


def legal_status():
    rows = [[names[0], value, status.CHECKED] for names, value in status._TABLE.items()]
    return Table("legal_status", "US federal schedule entries held by the project",
                 ["substance", "status", "checked on"], rows, status.SOURCE,
                 "A small, dated table. A substance missing here is not thereby legal.")


SAMPLE_TABLES = {"findings": findings, "sample_peaks": sample_peaks, "ion_check": ion_check,
                 "library_matches": library_matches}
PROJECT_TABLES = {"benchmark_methods": benchmark_methods,
                  "benchmark_compounds": benchmark_compounds,
                  "benchmark_false_flags": benchmark_false_flags,
                  "reference_library": reference_library, "legal_status": legal_status}
NAMES = ["sample_summary", *SAMPLE_TABLES, *PROJECT_TABLES]


def build(name: str, samples: list, sample_name: str | None = None) -> Table:
    """The named table. Sample tables use the latest sample unless another is named."""
    if name in PROJECT_TABLES:
        return PROJECT_TABLES[name]()
    if name not in NAMES:
        raise ValueError(f"unknown table {name!r}; choose from {', '.join(NAMES)}")
    if not samples:
        raise ValueError("no sample has been screened yet")
    if name == "sample_summary":
        return sample_summary(samples)
    chosen = samples[-1]
    if sample_name:
        matches = [s for s in samples if s.name == sample_name]
        if not matches:
            raise ValueError(f"no sample called {sample_name!r}; screened: "
                             + ", ".join(s.name for s in samples))
        chosen = matches[-1]
    return SAMPLE_TABLES[name](chosen)
