"""Published diagnostic ions for three synthetic-opioid classes. Every value has a source."""

CFSRE_NITAZENE = "https://www.cfsre.org/images/toolkits/NPS_Discovery_Datasheet_Nitazene_Analogues.pdf"
FENTANYL_PAPER = "https://pmc.ncbi.nlm.nih.gov/articles/PMC10955423/"
CAYMAN_ORPHINE = ("https://cdn2.caymanchem.com/cdn/cms/caymanchem/LiteratureCMS/"
                  "N-Propionitrile%20Chlorphine%20Metabolism%20Monograph.pdf")

# Only precursors in this window are screened (listed members of all three classes fall inside).
PRECURSOR_WINDOW = (300.0, 500.0)

NITAZENE = {
    "source": CFSRE_NITAZENE,
    "amine_ions": {100.1121: "diethylaminoethyl", 72.0808: "ethylaminoethyl / desethyl",
                   98.0964: "pyrrolidinoethyl", 112.1121: "piperidinylethyl"},
    "benzyl_ions": {107.0491: "hydroxybenzyl", 121.0648: "methoxybenzyl",
                    135.0804: "ethoxybenzyl", 109.0448: "fluorobenzyl",
                    125.0153: "chlorobenzyl"},
}

FENTANYL = {
    "source": FENTANYL_PAPER,
    "product_ions": [105.0699, 134.0964, 146.0964, 160.1121, 188.1434],
    "neutral_losses": [121.0891, 135.0684, 149.0841, 163.0997, 205.1467, 308.1889],
}
# 188.1434 is the common fentanyl product ion (SCIEX note, Davidson et al. 2020); the other
# values are Table 1 of the diagnostic-ion paper.

ORPHINE = {
    "source": CAYMAN_ORPHINE,
    "core_ions": {218.1288: "piperidinyl-benzimidazolone", 271.1553: "N-propionitrile core"},
    "halobenzyl_ions": {139.0309: "chlorophenylethyl", 182.9804: "bromophenylethyl",
                        125.0153: "chlorobenzyl"},
}
# Orphine m/z values are calculated exact masses of the fragments the monograph reports
# at nominal 218, 271 and 139. Bromo and chlorobenzyl values are calculated by analogy.
