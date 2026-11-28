"""Command line:
  python -m scaffoldwatch analyze examples/carfentanil.txt --precursor 395.2329 --hold-out Carfentanil
  python -m scaffoldwatch status cychlorphine
  python -m scaffoldwatch structure "<SMILES>"
"""
import argparse
import json
import pathlib
import sys
from . import engine, guidance, status


def main(argv=None):
    ap = argparse.ArgumentParser(prog="scaffoldwatch")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="triage a peak list")
    a.add_argument("peaks", type=pathlib.Path)
    a.add_argument("--precursor", type=float, required=True, help="[M+H]+ m/z")
    a.add_argument("--audience", choices=guidance.AUDIENCES, default="public")
    a.add_argument("--json", action="store_true")
    a.add_argument("--hold-out", metavar="COMPOUND",
                   help="remove a compound from the reference library first")
    sub.add_parser("status", help="US schedule lookup").add_argument("name")
    sub.add_parser("structure", help="class of a known structure").add_argument("smiles")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "status":
            print(json.dumps(status.lookup(args.name), indent=2))
        elif args.cmd == "structure":
            from .structures import classify_smiles
            print(", ".join(classify_smiles(args.smiles)) or "none of the three classes")
        else:
            r = engine.analyze_text(args.precursor, args.peaks.read_text(), args.audience,
                                    args.hold_out)
            if args.json:
                print(json.dumps(r, indent=2))
                return 0
            print(f"VERDICT: {r['verdict'].upper()}  (precursor {r['precursor_mz']}, "
                  f"{r['peaks_used']} peaks)")
            for f in r["findings"]:
                print(f"\n  {f['class']} class: {f['support']}")
                for e in f["evidence"]:
                    print(f"    - {e}")
                for n in f["neighbours"]:
                    print(f"    - resembles {n['name']} (score {n['score']}, "
                          f"{n['matched_peaks']} peaks, {n['accession']})")
            print(f"\n{r['alert']}\n\n{r['disclaimer']}")
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
