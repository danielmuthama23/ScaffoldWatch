"""The documents the analyst may search (the 'R' in RAG), cut into short passages."""
from __future__ import annotations
import json
import re
from dataclasses import dataclass
from .. import guidance, library, rules, signatures as sig, status, spectrum
from . import tables
from .config import ROOT

BACKGROUND = ROOT / "data" / "knowledge"


@dataclass(frozen=True)
class Passage:
    id: str
    title: str
    text: str
    source: str


def _sections(path, source):
    """Split a Markdown file at its ## headings."""
    title, lines = path.stem, []
    for line in path.read_text(encoding="utf-8").splitlines() + ["## "]:
        if line.startswith("## "):
            text = "\n".join(lines).strip()
            if text:
                yield title, text, source
            title, lines = line[3:].strip(), []
        elif not re.match(r"#\s", line):
            lines.append(line)


def _generated():
    lo, hi = sig.PRECURSOR_WINDOW
    yield ("How screening works",
           "Two independent methods screen a tandem mass spectrum. Diagnostic-ion rules look "
           f"for published fragment masses within {rules.RULE_TOL} Da, only for precursors "
           f"from {lo:g} to {hi:g} m/z. Spectral similarity uses modified cosine with a "
           f"{spectrum.TOL} Da tolerance and passes at score {library.MIN_SCORE} with at "
           f"least {library.MIN_MATCHES} matched peaks. Peaks under "
           f"{spectrum.MIN_REL * 100:g}% of the strongest peak are ignored. Agreement of both "
           "methods is the strongest signal. A flag is a lead for an accredited laboratory, "
           "not an identification.", "scaffoldwatch source code")
    for name, data in (("fentanyl", sig.FENTANYL), ("nitazene", sig.NITAZENE),
                       ("orphine", sig.ORPHINE)):
        parts = []
        for key, value in data.items():
            if isinstance(value, dict):
                parts.append(f"{key.replace('_', ' ')}: "
                             + ", ".join(f"{m} ({label})" for m, label in value.items()))
            elif isinstance(value, list):
                parts.append(f"{key.replace('_', ' ')}: " + ", ".join(map(str, value)))
        yield (f"Signatures for the {name} family", ". ".join(parts) + ".", data["source"])
    for audience in guidance.AUDIENCES:
        yield (f"Safety alert wording for the {audience}",
               guidance.alert(["fentanyl"], audience), guidance.SOURCES[0])
    yield ("Overdose response and help lines", guidance.OVERDOSE + " " + guidance.HELP,
           " ".join(guidance.SOURCES))
    yield ("Meaning of no signal", guidance.NO_SIGNAL, "scaffoldwatch/guidance.py")
    for t in (tables.benchmark_methods(), tables.benchmark_compounds(),
              tables.benchmark_false_flags(), tables.legal_status(), tables.reference_library()):
        body = "; ".join(", ".join(f"{k}: {v}" for k, v in r.items()) for r in t.records())
        yield (t.title, f"{body}. {t.note}", t.source)
    ev = json.loads(tables.EVALUATION.read_text())
    ni, orp = ev["false_flags_nitazene_rule"], ev["false_flags_orphine_rule"]
    table = ev["nitazene_table_consistency"]
    yield ("Nitazene and orphine limits",
           "No measured nitazene or orphine spectra were available, so detection rate for "
           f"both is unknown. The nitazene rule wrongly flagged {ni['hits']} of {ni['n']} other "
           f"spectra and the orphine rule {orp['hits']}. The nitazene rule matches "
           f"{table['matched']} of {table['n']} entries of the datasheet it was written from, "
           "which is a consistency check and not validation.", "results/evaluation.json")


def load() -> list:
    items = list(_generated())
    items += _sections(ROOT / "README.md", "README.md")
    for path in sorted(BACKGROUND.glob("*.md")):
        items += _sections(path, f"data/knowledge/{path.name}")
    return [Passage(f"K{i}", title, text, source)
            for i, (title, text, source) in enumerate(items, 1)]
