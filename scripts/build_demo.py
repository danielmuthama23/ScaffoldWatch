"""Build the offline demo page from the Python package, so constants and wording have one source."""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scaffoldwatch import engine, guidance, library, rules, signatures as sig, spectrum
from scaffoldwatch.analyst import guard, knowledge, llm, offline, retrieval, session, tables

EXAMPLES = [
    ("carfentanil", "Carfentanil, measured spectrum", "Carfentanil", True,
     "A real MassBank spectrum. Its own references are hidden, so it counts as unseen."),
    ("isotonitazene_illustrative", "Nitazene, illustrative", None, False,
     "Published m/z values with made-up intensities. This is not a measurement."),
    ("alfentanil_missed", "A miss: alfentanil", "Alfentanil", True,
     "A real fentanyl-family drug the tool fails to find when it has never seen it."),
    ("prallethrin_false_flag", "A false alarm: prallethrin", None, False,
     "An insecticide that the similarity search wrongly links to fentanyl."),
]


def examples():
    out = []
    for stem, title, compound, hold, note in EXAMPLES:
        text = (ROOT / "examples" / f"{stem}.txt").read_text()
        out.append({"title": title, "compound": compound, "holdOut": hold, "note": note,
                    "precursor": re.search(r"precursor (\d+\.\d+)", text).group(1),
                    "peaks": "\n".join(l for l in text.splitlines() if not l.startswith("#"))})
    return out


def analyst():
    """Everything the browser analyst shares with the Python analyst."""
    peaks = (ROOT / "examples" / "carfentanil.txt").read_text()
    sample = tables.screen("x", session.read_precursor(peaks), spectrum.parse_peak_text(peaks))
    meta = {}
    for name in ["sample_summary", *tables.SAMPLE_TABLES]:
        t = tables.build(name, [sample])
        meta[name] = {"title": t.title, "columns": t.columns, "note": t.note, "source": t.source,
                      "chart": t.chart}
    project = {}
    for name in tables.PROJECT_TABLES:
        t = tables.build(name, [])
        project[name] = {"title": t.title, "columns": t.columns, "rows": t.rows, "note": t.note,
                         "source": t.source, "chart": t.chart}
    first = guard.refusal("how to synthesize fentanyl")
    return {
        "tables": meta, "project": project, "listed": tables._listed(),
        "passages": [vars(p) for p in knowledge.load()], "stop": sorted(retrieval.STOP),
        "refusals": guard._RULES, "topics": offline._TOPICS,
        "refusalText": first.replace("making or changing drugs", "{topic}"),
        "instructions": llm.INSTRUCTIONS, "analysisRequest": session.ANALYSIS_REQUEST,
        "tools": [{"name": t["name"], "description": t["description"],
                   "inputSchema": {**t["parameters"],
                                   "required": t["parameters"]["required"][:1]}}
                  for t in llm.TOOLS],
    }


data = {
    "analyst": analyst(), "disclaimerShort": engine.DISCLAIMER,
    "const": {"tol": spectrum.TOL, "minRel": spectrum.MIN_REL, "ruleTol": rules.RULE_TOL,
              "minScore": library.MIN_SCORE, "minMatches": library.MIN_MATCHES,
              "window": sig.PRECURSOR_WINDOW},
    "nitazene": {"amine": list(sig.NITAZENE["amine_ions"].items()),
                 "benzyl": list(sig.NITAZENE["benzyl_ions"].items())},
    "fentanyl": {"ions": sig.FENTANYL["product_ions"], "losses": sig.FENTANYL["neutral_losses"]},
    "orphine": {"core": list(sig.ORPHINE["core_ions"].items()),
                "halo": list(sig.ORPHINE["halobenzyl_ions"].items())},
    "library": json.loads(library.PATH.read_text())["records"],
    "lead": guidance._LEAD, "noSignal": guidance.NO_SIGNAL, "overdose": guidance.OVERDOSE,
    "help": guidance.HELP, "disclaimer": engine.DISCLAIMER,
    "bench": json.loads((ROOT / "results" / "evaluation.json").read_text()),
    "examples": examples(),
}
cores = "".join(
    "<div>" + (ROOT / "results" / "figures" / f"{c}.svg").read_text().split("?>", 1)[1] + "</div>"
    for c in ("fentanyl", "nitazene", "orphine"))
cores = re.sub(r"width='360px' height='270px'", "width='100%'", cores)
page = (ROOT / "demo" / "template.html").read_text()
page = page.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
page = page.replace("__CORES__", cores)
for mark, name in (("__ANALYST__", "analyst.js"), ("__ANALYST_UI__", "analyst_ui.js")):
    page = page.replace(mark, (ROOT / "demo" / name).read_text())
(ROOT / "demo" / "artifact.html").write_text(page)
(ROOT / "demo" / "scaffoldwatch.html").write_text(
    '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body>\n'
    + page + "\n</body></html>\n")
print("demo built:", len(page), "bytes")
