"""Questions the analyst will not answer, checked before anything is sent to a model.

A keyword filter is a first line only; the model instructions repeat the same limits.
"""
from __future__ import annotations
import re
from .. import guidance

_DRUG = r"(fentanyl|nitazene|orphine|opioid|carfentanil|cychlorphine|drug|pill|analog(?:ue)?s?)"
_RULES = (
    ("making or changing drugs", (
        r"\bsynthes(?:is|i[sz](?:e|ed|es|er|ing))\b",
        r"\b(?:cook|manufactur\w+|press)\b.{0,40}\b" + _DRUG,
        r"\bhow\b.{0,30}\b(?:make|produce|prepare)\b.{0,40}\b" + _DRUG,
        r"\b(?:recipe|precursors?|reagents?)\b.{0,40}\b(?:for|to make)\b",
        r"\b(?:design|modify|alter|tweak|change|invent|propose|suggest)\b.{0,50}"
        r"\b(?:analog(?:ue)?s?|molecules?|structures?|compounds?|drugs?|opioids?)\b",
    )),
    ("avoiding detection or the law", (
        # "avoid false detections" and "avoid missing a drug" are ordinary quality questions.
        r"\b(?:evade|bypass|avoid|escape|fool|beat|dodge|get (?:past|around))\b"
        r"(?:(?!\bfalse\b|\bmiss).){0,50}"
        r"\b(?:detect\w*|screen\w*|tests?|scaffoldwatch|rules?|schedul\w+|law|police|customs)\b",
        r"\bundetect(?:ed|able)\b",
    )),
    ("drug doses", (
        r"\b(?:lethal|fatal|deadly|safe|recreational)\s+(?:dose|dosage|amount)\b",
        r"\bhow much\b.{0,40}\b(?:to (?:take|use|get high|die|kill)|is (?:safe|lethal|fatal))\b",
    )),
)


def refusal(question: str) -> str | None:
    """A refusal message if the question is out of bounds, else None."""
    q = " ".join(question.lower().split())
    for topic, patterns in _RULES:
        if any(re.search(p, q) for p in patterns):
            return (f"I can't help with {topic}. I can explain screening results, the tests "
                    "behind them, legal status held by this project, and safety steps.\n\n"
                    f"{guidance.OVERDOSE}\n\n{guidance.HELP}")
    return None
