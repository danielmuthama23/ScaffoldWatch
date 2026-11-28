"""Fixed, reviewable safety wording. Nothing here is generated at run time."""

SOURCES = [
    "https://nida.nih.gov/publications/drugfacts/Naloxone",
    "https://crh.arizona.edu/sites/default/files/2026-02/260205_Nitazine_Flyer.pdf",
    "https://www.nacada.go.ke/node/290",
    "https://www.hhs.gov/opioids/treatment/overdose-response/index.html",
]
HELP = ("Free help with drug use: Kenya, NACADA 1192 (24 hours). "
        "United States, SAMHSA 1-800-662-4357 or FindTreatment.gov.")
OVERDOSE = ("Suspected overdose (slow, snoring or stopped breathing; cannot be woken): call "
            "emergency services, give naloxone, give rescue breaths or CPR if trained. If still "
            "unresponsive after 3 minutes, give another dose. Stay: naloxone can wear off.")

_LEAD = {
    "public": "A drug sample may contain a very strong synthetic opioid ({classes} type). "
              "Pills can look identical to real medicine. Do not use alone. Carry naloxone.",
    "outreach": "Preliminary lab signal: {classes}-type opioid, awaiting confirmation. Warn "
                "participants now, restock naloxone, and say that fentanyl test strips cannot "
                "be relied on to detect non-fentanyl opioids such as nitazenes.",
    "clinician": "Unconfirmed mass-spectral signal for a {classes}-class opioid. Routine screens "
                 "may miss it. Anticipate repeat naloxone dosing and observe for recurrence. "
                 "Request confirmatory testing.",
}
NO_SIGNAL = ("No class signature was found. This does NOT mean the sample is safe or free of "
             "opioids. Send it for full confirmatory testing.")
AUDIENCES = tuple(_LEAD)


def alert(classes, audience: str = "public") -> str:
    if audience not in _LEAD:
        raise ValueError(f"audience must be one of {', '.join(AUDIENCES)}")
    lead = _LEAD[audience].format(classes=" / ".join(classes)) if classes else NO_SIGNAL
    return f"{lead}\n\n{OVERDOSE}\n\n{HELP}"
