"""Check that numbers in a written answer also appear in the data the writer was given.

This catches invented figures. It cannot tell whether a real figure is used correctly.
"""
from __future__ import annotations
import re

_NUMBER = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+(?:\.\d+)?")


def numbers(text: str) -> list:
    return [m.group(0) for m in _NUMBER.finditer(text)]


def unverified(answer: str, sources: list) -> list:
    known = {float(n.replace(",", "")) for s in sources for n in numbers(s)}
    text = re.sub(r"\[K\d+(?:\s*,\s*K\d+)*\]", "", answer)       # passage citations
    text = re.sub(r"(?m)^\s*(?:\d+[.)]|#+)\s", "", text)         # list numbers, headings
    bad = []
    for match in _NUMBER.finditer(text):
        raw = match.group(0).replace(",", "")
        value = float(raw)
        digits = len(raw.split(".")[1]) if "." in raw else 0
        percent = text[match.end():match.end() + 8].lstrip().startswith(("%", "percent"))
        if digits == 0 and value <= 12 and not percent:           # "two methods", "3 families"
            continue
        tol = 0.5 * 10 ** -digits + 1e-9
        scales = (1, 100) if percent else (1,)                    # 0.71 may be written 71%
        if not (digits or percent):
            tol = 1e-9                                            # whole numbers match exactly
        if not any(abs(k * s - value) <= tol for k in known for s in scales):
            if match.group(0) not in bad:
                bad.append(match.group(0))
    return bad
