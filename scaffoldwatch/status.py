"""US federal schedule lookup. Only entries checked against one Federal Register document."""
SOURCE = ("https://www.federalregister.gov/documents/2026/08/27/2026-17531/"
          "schedules-of-controlled-substances-temporary-placement-of-56-dichloro-brorphine-56-dichloro")
CHECKED = "2026-11-26"
_TEMP = "Schedule I (temporary order, effective 2026-08-27 until 2028-08-27)"

_TABLE = {
    ("cychlorphine", "n-propionitrile chlorphine"): _TEMP,
    ("spirochlorphine", "r-6890"): _TEMP,
    ("5,6-dichloro brorphine", "sr-14968"): _TEMP,
    ("5,6-dichloro desmethylchlorphine", "sr-17018"): _TEMP,
    ("brorphine",): "Schedule I",
    ("metonitazene",): "Schedule I",
    ("n-pyrrolidino metonitazene",): "Schedule I",
    ("fentanyl",): "Schedule II",
    ("carfentanil", "carfentanyl"): "Schedule II",
}


def lookup(name: str):
    key = " ".join(name.lower().split())
    for names, status in _TABLE.items():
        if key in names:
            return {"name": name, "status": status, "jurisdiction": "US federal",
                    "source": SOURCE, "checked": CHECKED}
    return {"name": name, "status": "unknown to this table",
            "note": "This does NOT mean uncontrolled. Check 21 CFR 1308 and local law.",
            "checked": CHECKED}
