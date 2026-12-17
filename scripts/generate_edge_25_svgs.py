"""Deterministic offline generator for AI-180 static 2D SVG depictions.

Reads `etl/fixtures/moonshot_edge_25.json` verbatim and renders 24 static SVGs
into `apps/web/src/assets/structures/` using the locked `etl` Python 3.12 RDKit
environment, explicitly skipping `JON-UIO-82a15e73-12` (`excluded_reason: invalid_smiles`).
"""

from __future__ import annotations

import json
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = REPO_ROOT / "etl" / "fixtures" / "moonshot_edge_25.json"
OUT_DIR = REPO_ROOT / "apps" / "web" / "src" / "assets" / "structures"


def main() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    compounds = payload["compounds"]
    if len(compounds) != 25:
        raise RuntimeError(f"Expected 25 compounds in fixture, found {len(compounds)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale_svg in OUT_DIR.glob("*.svg"):
        stale_svg.unlink()

    rendered_count = 0
    excluded_ids: list[str] = []

    for compound in compounds:
        source_id = compound["identity"]["source_compound_id"]
        selection = compound["contract_evaluation"]["structure_selection"]
        smiles = selection["selected_smiles_raw"]

        if smiles is None:
            if selection["excluded_reason"] != "invalid_smiles":
                raise RuntimeError(
                    f"Unexpected null selected_smiles_raw for {source_id}: "
                    f"excluded_reason={selection['excluded_reason']!r}"
                )
            excluded_ids.append(source_id)
            continue

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise RuntimeError(f"RDKit failed to parse selected_smiles_raw for {source_id}: {smiles}")

        rdDepictor.Compute2DCoords(mol)
        drawer = rdMolDraw2D.MolDraw2DSVG(320, 220)
        opts = drawer.drawOptions()
        opts.addStereoAnnotation = True
        opts.padding = 0.08
        opts.bondLineWidth = 1.6
        opts.clearBackground = True
        drawer.DrawMolecule(mol)
        drawer.FinishDrawing()

        svg_text = drawer.GetDrawingText()
        if "<svg" not in svg_text or "</svg>" not in svg_text:
            raise RuntimeError(f"Invalid SVG output generated for {source_id}")

        out_path = OUT_DIR / f"{source_id}.svg"
        out_path.write_text(svg_text, encoding="utf-8")
        rendered_count += 1

    if rendered_count != 24 or excluded_ids != ["JON-UIO-82a15e73-12"]:
        raise RuntimeError(
            f"Unexpected render summary: rendered={rendered_count}, excluded={excluded_ids}"
        )

    print(f"Generated {rendered_count} deterministic SVGs in {OUT_DIR}; excluded={excluded_ids}")


if __name__ == "__main__":
    main()
