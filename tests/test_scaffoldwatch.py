import asyncio
import pathlib
import re

import pytest
from mcp import Client

from scaffoldwatch import engine, guidance, rules, status
from scaffoldwatch.__main__ import main
from scaffoldwatch.mcp_server import server
from scaffoldwatch.spectrum import Spectrum, modified_cosine, parse_peak_text
from scaffoldwatch.structures import classify_smiles

EXAMPLES = pathlib.Path(__file__).resolve().parent.parent / "examples"


def example(name):
    text = (EXAMPLES / f"{name}.txt").read_text()
    precursor = float(re.search(r"precursor (\d+\.\d+)", text).group(1))
    return precursor, text


def classes(result):
    return [f["class"] for f in result["findings"]]


def test_parser_accepts_commas_and_comments_and_rejects_junk():
    assert parse_peak_text("# x\n100.1, 5\n\n200 10 # y") == [(100.1, 5.0), (200.0, 10.0)]
    with pytest.raises(ValueError):
        parse_peak_text("100.1")


@pytest.mark.parametrize("precursor,peaks", [(0, [(1, 1)]), (300, []), (float("nan"), [(1, 1)]),
                                              (300, [(100, -1)])])
def test_bad_spectra_are_refused(precursor, peaks):
    with pytest.raises(ValueError):
        Spectrum.build(precursor, peaks)


def test_identical_spectra_score_one():
    s = Spectrum.build(300, [(100, 50), (150, 100), (200, 20)])
    score, matched = modified_cosine(s, s)
    assert score == pytest.approx(1.0) and matched == 3


def test_shifted_fragments_match_through_precursor_difference():
    a = Spectrum.build(300, [(100, 100), (200, 100)])
    b = Spectrum.build(314, [(100, 100), (214, 100)])
    score, matched = modified_cosine(a, b)
    assert score == pytest.approx(1.0) and matched == 2


def test_unseen_carfentanil_is_flagged_by_both_methods():
    precursor, text = example("carfentanil")
    result = engine.analyze_text(precursor, text, hold_out="Carfentanil")
    assert classes(result) == ["fentanyl"]
    finding = result["findings"][0]
    assert finding["support"] == "two methods agree"
    assert "Carfentanil" not in [n["name"] for n in finding["neighbours"]]


def test_known_miss_stays_documented():
    precursor, text = example("alfentanil_missed")
    result = engine.analyze_text(precursor, text, hold_out="Alfentanil")
    assert result["verdict"] == "no signal"


def test_known_false_flag_has_only_one_method():
    precursor, text = example("prallethrin_false_flag")
    result = engine.analyze_text(precursor, text)
    assert result["findings"][0]["support"] == "one method only"


def test_hold_out_rejects_unknown_compound():
    with pytest.raises(ValueError):
        engine.analyze(300, [(100, 1)], hold_out="nothing")


def test_illustrative_nitazene_is_flagged():
    precursor, text = example("isotonitazene_illustrative")
    assert classes(engine.analyze_text(precursor, text)) == ["nitazene"]


def test_orphine_ions_are_flagged():
    s = Spectrum.build(409.1790, [(271.1553, 100), (139.0309, 80)])
    assert [f["class"] for f in rules.screen(s)] == ["orphine"]


def test_rules_ignore_precursors_outside_window():
    assert rules.screen(Spectrum.build(250, [(100.1121, 100), (107.0491, 50)])) == []


def test_no_signal_never_reads_as_safe():
    result = engine.analyze(195.0877, [(138.0662, 100), (110.0713, 30)])
    assert result["verdict"] == "no signal"
    assert "does NOT mean the sample is safe" in result["alert"]


@pytest.mark.parametrize("audience", guidance.AUDIENCES)
def test_every_alert_carries_overdose_steps_and_help(audience):
    text = guidance.alert(["nitazene"], audience)
    assert "naloxone" in text and "1192" in text and "emergency services" in text


@pytest.mark.parametrize("smiles,expected", [
    ("CCC(=O)N(C1CCN(CCc2ccccc2)CC1)c1ccccc1", ["fentanyl"]),
    ("CCN(CC)CCn1c(Cc2ccc(OC(C)C)cc2)nc2cc([N+](=O)[O-])ccc21", ["nitazene"]),
    ("CC(c1ccc(Cl)cc1)N1CCC(CC1)n1c(=O)n(CCC#N)c2ccccc21", ["orphine"]),
    ("Cn1cnc2c1c(=O)n(C)c(=O)n2C", []),                        # caffeine
    ("CN1CC[C@]23c4c5ccc(O)c4O[C@H]2[C@@H](O)C=C[C@H]3[C@H]1C5", []),  # morphine
])
def test_structure_classes(smiles, expected):
    assert classify_smiles(smiles) == expected


def test_unknown_substance_is_not_called_legal():
    assert "does NOT mean uncontrolled" in status.lookup("something new")["note"]
    assert "2026-08-27" in status.lookup("Cychlorphine")["status"]


def test_cli_reports_errors_cleanly(tmp_path, capsys):
    bad = tmp_path / "bad.txt"
    bad.write_text("hello")
    assert main(["analyze", str(bad), "--precursor", "300"]) == 2
    assert "error" in capsys.readouterr().err


def test_mcp_server_round_trip():
    async def run():
        async with Client(server) as client:
            tools = {t.name for t in (await client.list_tools()).tools}
            precursor, text = example("carfentanil")
            reply = await client.call_tool("triage_spectrum",
                                           {"precursor_mz": precursor, "peak_list": text})
            return tools, reply
    tools, reply = asyncio.run(run())
    assert tools == {"triage_spectrum", "scheduling_status", "structure_class", "safety_message"}
    assert not reply.is_error
    assert "fentanyl" in str(reply.structured_content)
