"""RDKit class definitions, used to label known public structures (ground truth and lookup)."""
from rdkit import Chem, RDLogger
RDLogger.DisableLog("rdApp.*")

CLASS_SMARTS = {
    # N-substituted 4-(N-acyl-anilino)piperidine
    "fentanyl": "[NX3;!$(NC=O)]([#6])1CC[CX4](CC1)N(c1ccccc1)[CX3]=O",
    # 2-benzyl-benzimidazole carrying an N1-aminoalkyl chain
    "nitazene": "c1ccc2c(c1)nc([CH2]c1ccccc1)n2[CH2][CH2][NX3]",
    # 1-(1-benzyl-piperidin-4-yl)-benzimidazol-2-one, benzyl may be alpha-methylated
    "orphine": "O=c1[nH0,nH1]c2ccccc2n1C1CCN(CC1)[CX4;H1,H2]c1ccccc1",
}
_PATTERNS = {k: Chem.MolFromSmarts(v) for k, v in CLASS_SMARTS.items()}


def classify_smiles(smiles: str):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError("could not read that SMILES")
    return [k for k, p in _PATTERNS.items() if mol.HasSubstructMatch(p)]
