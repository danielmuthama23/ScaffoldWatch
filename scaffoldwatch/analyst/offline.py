"""Works without an API key: picks tables by keyword and writes fixed-form analysis."""
from __future__ import annotations
import re
from .. import guidance, library
from .llm import Toolbox

_TOPICS = (
    (r"\b(ion|ions|fragment|fragments|why|signature|peak|peaks|spectrum|evidence|miss)",
     ("ion_check", "sample_peaks")),
    (r"\b(similar|similarity|match|matches|close|resembl|relative|score)",
     ("library_matches",)),
    (r"\b(accura|benchmark|perform|reliab|false|trust|how good|tested|rate|result)",
     ("benchmark_methods", "benchmark_compounds")),
    (r"\b(false|wrong)", ("benchmark_false_flags",)),
    (r"\b(legal|schedul|banned|controlled)", ("legal_status",)),
    (r"\b(reference library|reference spectra|library cover|which compounds)", ("reference_library",)),
    (r"\b(compare|all samples|batch|summary)", ("sample_summary",)),
)


def sample_analysis(box: Toolbox) -> str:
    """Further analysis of the latest sample, every number taken from its tables."""
    sample = box.samples[-1]
    found = box.table("findings").records()
    ions = box.table("ion_check").records()
    matches = box.table("library_matches").records()
    box.chart("sample_peaks")
    box.chart("library_matches")
    r = sample.result
    lines = [f"### Analysis of {sample.name}",
             f"**Verdict: {r['verdict']}.** Precursor m/z {r['precursor_mz']}, "
             f"{r['peaks_used']} peaks used."]
    flagged = r["findings"]
    for f in flagged:
        lines.append(f"- **{f['class']}**: {f['support']} ({', '.join(f['methods'])}).")
    lines.append("\n**Signature check**")
    for row in found:
        fam = row["family"]
        mine = [i for i in ions if i["family"] == fam]
        hit = [i for i in mine if i["found"] == "yes"]
        listed = ", ".join(str(i["expected m/z"]) for i in hit) or "none"
        lines.append(f"- {fam}: {len(hit)} of {len(mine)} listed signatures found ({listed}). "
                     f"Ion rule {row['diagnostic-ion rule']}.")
    lines.append("\n**Closest references**")
    for m in matches[:3]:
        lines.append(f"- {m['reference compound']}: score {m['similarity score']}, "
                     f"{m['matched peaks']} matched peaks, "
                     f"{'passes' if m['passes threshold'] == 'yes' else 'does not pass'}.")
    lines.append(f"\nPassing needs score {library.MIN_SCORE} and {library.MIN_MATCHES} matched "
                 "peaks. A score is not a probability.")
    lines.append("\n**What this does not show**")
    lines.append("It does not identify the compound or measure how much is present. Nitazene "
                 "and orphine detection is untested on measured spectra, and no reference "
                 "spectra for them are held.")
    lines.append("\n**Next step**")
    if flagged:
        methods = max(len(f["methods"]) for f in flagged)
        lines.append("Send for confirmation with a reference standard. "
                     + ("Two methods agree." if methods == 2 else
                        "Only one method flagged it, so a false alarm is more likely."))
    else:
        lines.append(guidance.NO_SIGNAL)
    return "\n".join(lines)


def _why(sample) -> str:
    if not sample.result["findings"]:
        return ("### Why nothing was flagged\nNo ion rule was met and no reference compound "
                f"passed the similarity threshold. {guidance.NO_SIGNAL}")
    lines = ["### Why it was flagged"]
    for f in sample.result["findings"]:
        near = [f"resembles {n['name']} (score {n['score']}, {n['matched_peaks']} matched "
                "peaks)" for n in f["neighbours"]]
        lines.append(f"**{f['class']}**, {f['support']}:\n"
                     + "\n".join(f"- {e}" for e in [*f["evidence"], *near]))
    return "\n\n".join(lines)


def answer(question: str, box: Toolbox) -> str:
    q = question.lower()
    sample = box.samples[-1] if box.samples else None
    wanted = []
    for pattern, names in _TOPICS:
        if re.search(pattern, q):
            wanted += [n for n in names if n not in wanted]
    if not sample:
        wanted = [n for n in wanted if n not in
                  ("ion_check", "sample_peaks", "library_matches", "sample_summary")]
    parts = []
    if sample and re.search(r"\b(why|flagged|evidence)\b", q):
        parts.append(_why(sample))
    if sample and re.search(r"\b(next|what now|should i do|warn)", q):
        parts.append(f"### Safety alert and next step\n{sample.result['alert']}\n\n"
                     "Send the sample to an accredited laboratory for confirmation.")
    matched = bool(wanted or parts)
    if not matched and sample and re.search(r"\b(sample|result|analy|verdict|famil)", q):
        wanted, matched = ["findings"], True
    lines = []
    for name in wanted:
        t = box.table(name)
        lines.append(f"- **{t.title}** ({len(t.rows)} rows). {t.note}".rstrip())
        if t.chart and re.search(r"\b(chart|graph|plot|visual|draw)", q):
            box.chart(name)
    if wanted and not box.charts:
        for name in wanted:
            if box.table(name).chart:
                box.chart(name)
                break
    if lines:
        parts.append("### Tables for your question\n" + "\n".join(lines))
    # Document text is quoted only when no table or sample answer fits the question.
    if not matched or not parts:
        passages = box.search(question)[:2]
        if passages:
            parts.insert(0, "### From the project documents\n" + "\n\n".join(
                f"**{p.title}** [{p.id}]\n\n{p.text[:700]}{'…' if len(p.text) > 700 else ''}"
                for p in passages))
    return "\n\n".join(parts) or "Nothing in the project data matches that question."
