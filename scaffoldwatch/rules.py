"""Diagnostic-ion rules: transparent, and every flag lists its evidence."""
from __future__ import annotations
from . import signatures as sig
from .spectrum import Spectrum

RULE_TOL = 0.005    # Da; the rules assume high-resolution fragment masses


def _hit(values, target):
    return any(abs(v - target) <= RULE_TOL for v in values)


def screen(s: Spectrum):
    lo, hi = sig.PRECURSOR_WINDOW
    if not lo <= s.precursor_mz <= hi:
        return []
    frags = [m for m, _ in s.peaks if abs(m - s.precursor_mz) > 1.5]
    losses = [s.precursor_mz - m for m in frags]
    out = []

    amine = [(mz, n) for mz, n in sig.NITAZENE["amine_ions"].items() if _hit(frags, mz)]
    benzyl = [(mz, n) for mz, n in sig.NITAZENE["benzyl_ions"].items() if _hit(frags, mz)]
    if amine and benzyl:
        out.append(("nitazene", [f"amine ion {m} ({n})" for m, n in amine]
                    + [f"benzyl ion {m} ({n})" for m, n in benzyl], sig.NITAZENE["source"]))

    ions = [m for m in sig.FENTANYL["product_ions"] if _hit(frags, m)]
    nls = [m for m in sig.FENTANYL["neutral_losses"] if _hit(losses, m)]
    # Either both signature ions (188 and 105), or a listed neutral loss plus two listed ions.
    # Chosen on the development half of the benchmark (see scripts/evaluate.py).
    if (188.1434 in ions and 105.0699 in ions) or (nls and len(ions) >= 2):
        out.append(("fentanyl", [f"product ion {m}" for m in ions]
                    + [f"neutral loss {m}" for m in nls], sig.FENTANYL["source"]))

    core = [(mz, n) for mz, n in sig.ORPHINE["core_ions"].items() if _hit(frags, mz)]
    halo = [(mz, n) for mz, n in sig.ORPHINE["halobenzyl_ions"].items() if _hit(frags, mz)]
    if core and halo:
        out.append(("orphine", [f"core ion {m} ({n})" for m, n in core]
                    + [f"halobenzyl ion {m} ({n})" for m, n in halo], sig.ORPHINE["source"]))
    return [{"class": c, "evidence": e, "source": src} for c, e, src in out]
