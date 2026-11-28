"""Reference spectra (public, from MassBank) and nearest-neighbour search."""
from __future__ import annotations
import json
import pathlib
from functools import lru_cache
from .spectrum import Spectrum, modified_cosine

PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "reference_library.json"
MIN_SCORE = 0.70     # chosen on the development half of the benchmark
MIN_MATCHES = 3


@lru_cache(maxsize=1)
def load(path: str = str(PATH)):
    records = json.loads(pathlib.Path(path).read_text())["records"]
    return tuple((r, Spectrum.build(r["precursor"], r["peaks"])) for r in records)


def without(name: str, library=None):
    """The library minus every spectrum of the named compound (to imitate an unseen analog)."""
    library = load() if library is None else library
    keys = {r["compound_key"] for r, _ in library if r["name"].lower() == name.strip().lower()}
    if not keys:
        raise ValueError(f"no reference compound called {name!r}")
    return tuple(x for x in library if x[0]["compound_key"] not in keys)


def neighbours(query: Spectrum, library=None, limit: int = 3):
    """Best match per reference compound that passes both thresholds, highest first."""
    best = {}
    for rec, ref in (load() if library is None else library):
        score, n = modified_cosine(query, ref)
        if score >= MIN_SCORE and n >= MIN_MATCHES:
            key = rec["compound_key"]
            if key not in best or score > best[key][0]:
                best[key] = (score, n, rec)
    ranked = sorted(best.values(), key=lambda h: -h[0])[:limit]
    return [{"name": r["name"], "class": r["class"], "score": round(score, 3), "matched_peaks": n,
             "accession": r["id"], "license": r["license"], "compound_key": r["compound_key"]}
            for score, n, r in ranked]
