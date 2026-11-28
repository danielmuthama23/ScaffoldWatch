"""Peak-list handling and modified cosine similarity (Watrous et al., 2012)."""
from __future__ import annotations
import math
from dataclasses import dataclass

TOL = 0.01          # Da, for high-resolution data
MIN_REL = 0.01      # ignore peaks below 1 % of the base peak


@dataclass(frozen=True)
class Spectrum:
    precursor_mz: float          # [M+H]+
    peaks: tuple                 # ((mz, intensity), ...)

    @classmethod
    def build(cls, precursor_mz, peaks):
        precursor_mz = float(precursor_mz)
        if not math.isfinite(precursor_mz) or precursor_mz <= 0:
            raise ValueError("precursor m/z must be a positive number")
        clean = [(float(m), float(i)) for m, i in peaks]
        clean = [(m, i) for m, i in clean
                 if math.isfinite(m) and math.isfinite(i) and m > 0 and i > 0]
        if not clean:
            raise ValueError("spectrum has no usable peaks")
        top = max(i for _, i in clean)
        kept = sorted((m, i / top) for m, i in clean if i / top >= MIN_REL)
        return cls(precursor_mz, tuple(kept))


def parse_peak_text(text: str):
    """One 'mz intensity' pair per line (space, tab or comma). '#' starts a comment."""
    peaks = []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#", 1)[0].replace(",", " ").strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2:
            raise ValueError(f"line {n}: expected 'mz intensity'")
        peaks.append((float(parts[0]), float(parts[1])))
    return peaks


def _fragments(s: Spectrum):
    # The unfragmented precursor says nothing about shared structure, so drop it.
    return [(m, math.sqrt(i)) for m, i in s.peaks if abs(m - s.precursor_mz) > 1.5]


def modified_cosine(a: Spectrum, b: Spectrum, tol: float = TOL):
    """Return (score 0..1, matched peak count).

    Peaks match directly, or after shifting by the precursor mass difference. That shift
    is what lets a relative with one modified group still line up. Greedy assignment.
    """
    pa, pb = _fragments(a), _fragments(b)
    if not pa or not pb:
        return 0.0, 0
    shift = a.precursor_mz - b.precursor_mz
    cands = []
    for i, (ma, wa) in enumerate(pa):
        for j, (mb, wb) in enumerate(pb):
            if abs(ma - mb) <= tol or abs(ma - mb - shift) <= tol:
                cands.append((wa * wb, i, j))
    cands.sort(reverse=True)
    used_a, used_b, total = set(), set(), 0.0
    for prod, i, j in cands:
        if i not in used_a and j not in used_b:
            used_a.add(i)
            used_b.add(j)
            total += prod
    norm = math.sqrt(sum(w * w for _, w in pa)) * math.sqrt(sum(w * w for _, w in pb))
    return min(total / norm, 1.0), len(used_a)
