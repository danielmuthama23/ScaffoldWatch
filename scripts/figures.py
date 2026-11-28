"""Draw one public, already-scheduled example per class with the class-defining core highlighted."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D
from scaffoldwatch.structures import CLASS_SMARTS

EXAMPLES = {
    "fentanyl": ("Fentanyl", "CCC(=O)N(C1CCN(CCc2ccccc2)CC1)c1ccccc1"),
    "nitazene": ("Isotonitazene", "CCN(CC)CCn1c(Cc2ccc(OC(C)C)cc2)nc2cc([N+](=O)[O-])ccc21"),
    "orphine": ("Cychlorphine", "CC(c1ccc(Cl)cc1)N1CCC(CC1)n1c(=O)n(CCC#N)c2ccccc21"),
}
TEAL = (0.55, 0.84, 0.80)


def draw(smiles, smarts, drawer, legend):
    mol = Chem.MolFromSmiles(smiles)
    AllChem.Compute2DCoords(mol)
    atoms = list(mol.GetSubstructMatch(Chem.MolFromSmarts(smarts)))
    if not atoms:
        raise SystemExit(f"{legend}: core not found")
    bonds = [b.GetIdx() for b in mol.GetBonds()
             if b.GetBeginAtomIdx() in atoms and b.GetEndAtomIdx() in atoms]
    rdMolDraw2D.PrepareAndDrawMolecule(
        drawer, mol, legend=legend, highlightAtoms=atoms, highlightBonds=bonds,
        highlightAtomColors={a: TEAL for a in atoms}, highlightBondColors={b: TEAL for b in bonds})
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def main():
    out = ROOT / "results" / "figures"
    for cls, (name, smi) in EXAMPLES.items():
        svg = draw(smi, CLASS_SMARTS[cls], rdMolDraw2D.MolDraw2DSVG(360, 270), f"{name} ({cls} core)")
        (out / f"{cls}.svg").write_text(svg)
        png = draw(smi, CLASS_SMARTS[cls], rdMolDraw2D.MolDraw2DCairo(720, 540), f"{name} ({cls} core)")
        (out / f"{cls}.png").write_bytes(png)
    from PIL import Image
    tiles = [Image.open(out / f"{c}.png").convert("RGB") for c in EXAMPLES]
    sheet = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height), "white")
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.width
    sheet.save(out / "class_cores.png")
    print("figures written")


if __name__ == "__main__":
    main()
