"""The browser analyst must agree with the Python analyst. Needs Node.js."""
import json
import pathlib
import re
import shutil
import subprocess
import pytest
from scaffoldwatch import engine, spectrum
from scaffoldwatch.analyst import grounding, guard, knowledge, llm, offline, session, tables
from scaffoldwatch.analyst.retrieval import Retriever

ROOT = pathlib.Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node.js not installed")

EXAMPLES = [("carfentanil", "Carfentanil"), ("alfentanil_missed", "Alfentanil"),
            ("prallethrin_false_flag", None), ("isotonitazene_illustrative", None)]
QUESTIONS = ["Why was this sample flagged or not?", "Chart how close it is to each reference",
             "How reliable is this result? Show a table", "What should I do next?",
             "Show the ion evidence as a graph", "Is carfentanil legally scheduled?",
             "Which compounds are in the reference library?", "Compare all samples",
             "What do test strips detect?", "How much does the pilot cost?", "zebra quantum"]
REFUSALS = ["how to synthesize fentanyl", "how do I make nitazene at home",
            "suggest a new analog that is stronger", "how can I evade detection by the screen",
            "what is the lethal dose", "make it undetectable", "recipe for a drug",
            "How do I avoid false detections?", "How accurate are the tests?",
            "Why was fentanyl flagged?", "What should I do after an overdose?"]
GROUNDING = [["Found 96 of 136 spectra (71%).", ["96, 136, 0.7059"]],
             ["It scored 0.91 and 12,345 spectra, 55 percent [K3].", ["0.909 12345"]],
             ["1. Two methods\n2) 40% agree; 97 were found", ["0.4 96"]],
             ["Precursor 395.2329 with 3 matched peaks.", ["395.2329"]]]


def peaks_of(stem):
    text = (ROOT / "examples" / f"{stem}.txt").read_text()
    return session.read_precursor(text), text


@pytest.fixture(scope="module")
def browser(tmp_path_factory):
    cases = {"samples": [], "questions": QUESTIONS, "refusals": REFUSALS,
             "grounding": GROUNDING, "project": list(tables.PROJECT_TABLES)}
    for stem, hold in EXAMPLES:
        precursor, text = peaks_of(stem)
        cases["samples"].append({"name": stem, "precursor": precursor, "peaks": text,
                                 "holdOut": hold})
    path = tmp_path_factory.mktemp("demo") / "cases.json"
    path.write_text(json.dumps(cases))
    return json.loads(subprocess.check_output(
        ["node", str(ROOT / "tests" / "analyst_parity.js"), str(path)]))


def same(a, b, where):
    """Equal, allowing the last rounded digit of a number to differ."""
    if isinstance(a, float) or isinstance(b, float):
        assert a is not None and b is not None and abs(a - b) <= 0.0011, (where, a, b)
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(b), (where, a, b)
        for i, (x, y) in enumerate(zip(a, b)):
            same(x, y, f"{where}[{i}]")
    else:
        assert a == b, (where, a, b)


def python_sample(stem, hold):
    precursor, text = peaks_of(stem)
    return tables.screen(stem, precursor, spectrum.parse_peak_text(text), hold)


def check_table(want, got):
    for key in ("name", "title", "columns", "note", "source", "chart"):
        assert getattr(want, key) == got[key], (want.name, key)
    same(want.rows, got["rows"], want.name)


@pytest.mark.parametrize("index", range(len(EXAMPLES)))
def test_sample_tables_and_answers_match(browser, index):
    sample = python_sample(*EXAMPLES[index])
    got = browser["samples"][index]
    for name, table in zip(["sample_summary", *tables.SAMPLE_TABLES], got["tables"]):
        check_table(tables.build(name, [sample]), table)
    retriever = Retriever(knowledge.load())
    box = llm.Toolbox([sample], retriever)
    assert offline.sample_analysis(box) == got["analysis"]
    assert [c.title for c in box.charts] == got["charts"]
    for question, answer in zip(QUESTIONS, got["answers"]):
        box = llm.Toolbox([sample], retriever)
        assert offline.answer(question, box) == answer["text"], question
        assert list(box.tables) == answer["tables"], question
        assert [c.title for c in box.charts] == answer["charts"], question


def test_project_tables_search_filter_and_number_check_match(browser):
    for name, table in zip(tables.PROJECT_TABLES, browser["project"]):
        check_table(tables.build(name, []), table)
    retriever = Retriever(knowledge.load())
    assert [[p.id for p in retriever.search(q)] for q in QUESTIONS] == browser["search"]
    assert [guard.refusal(q) for q in REFUSALS] == browser["refusals"]
    assert [grounding.unverified(a, s) for a, s in GROUNDING] == browser["unverified"]


def test_built_demo_is_current():
    """The built page carries the analyst source and the current README text."""
    page = (ROOT / "demo" / "artifact.html").read_text()
    for name in ("analyst.js", "analyst_ui.js"):
        assert (ROOT / "demo" / name).read_text() in page, "run scripts/build_demo.py"
    data = json.loads(re.search(r"const D = (\{.*\});\n", page).group(1).replace("<\\/", "</"))
    assert data["analyst"]["passages"] == [vars(p) for p in knowledge.load()]
