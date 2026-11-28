"""Command line:
  python -m scaffoldwatch.analyst app
  python -m scaffoldwatch.analyst report examples/carfentanil.txt --hold-out Carfentanil
  python -m scaffoldwatch.analyst ask "Why was it flagged?" --peaks examples/carfentanil.txt
  python -m scaffoldwatch.analyst chat --peaks examples/carfentanil.txt
"""
import argparse
import pathlib
import subprocess
import sys
from . import charts, config
from .session import Analyst


def save(answer, folder: pathlib.Path):
    folder.mkdir(parents=True, exist_ok=True)
    parts = [f"*Mode: {answer.mode}*", answer.text]
    parts += [f"> Warning: {w}" for w in answer.warnings]
    for n, chart in enumerate(answer.charts, 1):
        (folder / f"chart_{n}.png").write_bytes(charts.to_png(chart))
        parts.append(f"![{chart.title}](chart_{n}.png)")
    for table in answer.tables:
        (folder / f"table_{table.name}.csv").write_text(table.to_csv())
        parts.append(table.to_markdown())
    (folder / "report.md").write_text("\n\n".join(parts) + "\n")


def show(answer, folder):
    print(f"\n[{answer.mode}]")
    for w in answer.warnings:
        print(f"WARNING: {w}")
    print(answer.text)
    for table in answer.tables:
        print("\n" + table.to_markdown(limit=12))
    if folder and (answer.tables or answer.charts):
        save(answer, folder)
        print(f"\nSaved report.md, {len(answer.charts)} chart(s) and "
              f"{len(answer.tables)} table(s) in {folder}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="scaffoldwatch.analyst")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("app", help="open the web app (this computer only)")
    for name, text in (("report", "further analysis of one spectrum"),
                       ("ask", "one question"), ("chat", "ask questions until you type exit")):
        p = sub.add_parser(name, help=text)
        if name == "report":
            p.add_argument("peaks", type=pathlib.Path)
        else:
            if name == "ask":
                p.add_argument("question")
            p.add_argument("--peaks", type=pathlib.Path)
        p.add_argument("--precursor", type=float, help="[M+H]+ m/z, if not in the file")
        p.add_argument("--hold-out", metavar="COMPOUND")
        p.add_argument("--out", type=pathlib.Path, default=pathlib.Path("analyst_output"))
        p.add_argument("--offline", action="store_true", help="do not contact OpenAI")
    args = ap.parse_args(argv)
    if args.cmd == "app":
        script = pathlib.Path(__file__).with_name("app.py")
        return subprocess.call(
            [sys.executable, "-m", "streamlit", "run", str(script), "--server.address",
             "localhost", "--browser.gatherUsageStats", "false"], cwd=config.ROOT)
    try:
        settings = config.load()
        if args.offline:
            settings.api_key = None
        analyst = Analyst(settings)
        if args.peaks:
            analyst.screen(args.peaks.stem, args.precursor,
                           args.peaks.read_text(encoding="utf-8-sig"), args.hold_out)
        if not analyst.ai_enabled:
            print("No OpenAI key in use: offline mode.", file=sys.stderr)
        if args.cmd == "report":
            show(analyst.analyze(), args.out)
        elif args.cmd == "ask":
            show(analyst.ask(args.question), args.out)
        else:
            print("Ask a question, or type exit.")
            while True:
                try:
                    q = input("\n> ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if q.lower() in ("exit", "quit"):
                    break
                if q:
                    show(analyst.ask(q), args.out)
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
