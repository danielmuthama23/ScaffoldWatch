"""Combines the two independent methods into one triage result."""
from __future__ import annotations
from . import library, rules, guidance
from .spectrum import Spectrum, parse_peak_text

DISCLAIMER = ("Triage lead only. Not an identification, not forensic or clinical evidence. "
              "Confirm with a reference standard in an accredited laboratory.")


def analyze(precursor_mz: float, peaks, audience: str = "public", hold_out: str | None = None):
    s = peaks if isinstance(peaks, Spectrum) else Spectrum.build(precursor_mz, peaks)
    findings = {}
    for f in rules.screen(s):
        findings[f["class"]] = {"class": f["class"], "methods": ["diagnostic ions"],
                                "evidence": f["evidence"], "source": f["source"], "neighbours": []}
    reference = library.without(hold_out) if hold_out else None
    for hit in library.neighbours(s, reference):
        f = findings.setdefault(hit["class"], {"class": hit["class"], "methods": [],
                                               "evidence": [], "source": None, "neighbours": []})
        if "spectral similarity" not in f["methods"]:
            f["methods"].append("spectral similarity")
        f["neighbours"].append(hit)
    out = sorted(findings.values(), key=lambda f: -len(f["methods"]))
    for f in out:
        f["support"] = "two methods agree" if len(f["methods"]) == 2 else "one method only"
    return {"precursor_mz": s.precursor_mz, "peaks_used": len(s.peaks),
            "verdict": "class signal" if out else "no signal", "findings": out,
            "alert": guidance.alert([f["class"] for f in out], audience),
            "disclaimer": DISCLAIMER}


def analyze_text(precursor_mz: float, peak_text: str, audience: str = "public",
                 hold_out: str | None = None):
    return analyze(precursor_mz, parse_peak_text(peak_text), audience, hold_out)
