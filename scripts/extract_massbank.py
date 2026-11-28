"""Extract positive-mode [M+H]+ high-resolution MS2 records from a MassBank-data checkout.

Usage: python scripts/extract_massbank.py /path/to/MassBank-data out.jsonl
MassBank files are treated as data only. Licences are carried through per record.
"""
import json, pathlib, sys


def read(path):
    r, peaks, in_peaks = {}, [], False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if in_peaks:
            if line.startswith("//"):
                break
            p = line.split()
            if len(p) >= 2:
                peaks.append([float(p[0]), float(p[1])])
            continue
        if line.startswith("PK$PEAK:"):
            in_peaks = True
            continue
        key, _, val = line.partition(": ")
        if key == "AC$MASS_SPECTROMETRY" or key == "MS$FOCUSED_ION" or key == "CH$LINK":
            sub, _, v = val.partition(" ")
            r[sub] = v.strip()
        elif key in ("ACCESSION", "LICENSE", "AUTHORS", "CH$SMILES", "AC$INSTRUMENT_TYPE"):
            r[key] = val.strip()
        elif key == "CH$NAME":
            r.setdefault("name", val.strip())
    r["peaks"] = peaks
    return r


def main(root, out):
    n = 0
    with open(out, "w") as fh:
        for path in sorted(pathlib.Path(root).rglob("MSBNK-*.txt")):
            if path.is_symlink():
                continue
            try:
                r = read(path)
                inst = r.get("AC$INSTRUMENT_TYPE", "")
                if (r.get("MS_TYPE") != "MS2" or r.get("ION_MODE") != "POSITIVE"
                        or r.get("PRECURSOR_TYPE") != "[M+H]+" or not r["peaks"]
                        or not ("TOF" in inst or "FT" in inst)
                        or r.get("CH$SMILES", "N/A") == "N/A"):
                    continue
                fh.write(json.dumps({
                    "id": r["ACCESSION"], "name": r.get("name", ""), "smiles": r["CH$SMILES"],
                    "inchikey": r.get("INCHIKEY", ""), "license": r.get("LICENSE", ""),
                    "authors": r.get("AUTHORS", ""),
                    "precursor": float(r["PRECURSOR_M/Z"]), "peaks": r["peaks"]}) + "\n")
                n += 1
            except (ValueError, KeyError):
                continue
    print(n, "records written")


if __name__ == "__main__":
    main(*sys.argv[1:3])
