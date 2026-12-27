"""Configure stpsc10h065b_dpak_4x.thermal.json the same way as setup_project.py of
KiTherm_STPSC10H065B_DPAK_6A / KiTherm_20A_SMD_Diode, for four DPAK sources D1..D4:
package model from the KiCad TO-252-2 STEP model (moulding + lead frame), 2 oz copper,
still-air boundary conditions, and the stated power per part.
The far faces of the bottom-side parts (src_D3_top, src_D4_top) face down, so they get the
down-facing h = 8.05; the far faces of the top parts keep the up-facing h = 16.09."""
import json
import subprocess
import sys
from pathlib import Path

POWER_W = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
CASE = sys.argv[2] if len(sys.argv) > 2 else "still_air_4x_6A"
proj_path = Path("stpsc10h065b_dpak_4x.thermal.json")
p = json.loads(proj_path.read_text())

kitherm = str(Path.home() / ".local" / "bin" / "kitherm.exe")
for src in p["sources"]:
    ref = src["ref"]
    info = json.loads(subprocess.run([kitherm, "part-inspect", str(proj_path), ref],
                                     capture_output=True, text=True, check=True).stdout)
    solids = []
    for row in info["rows"]:
        s = info["suggest"][row["id"]]
        role = s["role"]
        mat = s["material"]
        k = {"IC package body (effective)": 20.0, "Copper alloy leadframe (C194)": 260.0}[mat]
        solids.append({"id": row["id"], "name": row["name"], "rgb": row["rgb"],
                       "volume_mm3": round(row["volume"], 4), "role": role, "material": mat, "k": k,
                       "power": POWER_W if role == "source" else 0})
    src["power"] = POWER_W
    src["preset"] = "exposed_pad"
    src["contact"] = "pads"
    src["body_model"] = {"enabled": True, "file": "", "split": info.get("split", {}),
                         "key": info["key"], "path": info["path"], "solids": solids}
    print(ref, [(s["id"], s["role"], s["k"]) for s in solids])

p["geometry"]["layer_thickness"] = {"F.Cu": 0.07, "B.Cu": 0.07}
p["ambient_C"] = 25.0
p["boundaries"] = [
    {"name": "Up-facing: board, laminate", "type": "convection", "h": 16.09, "T": 25.0, "emissivity": 0.9,
     "surfaces": ["top_bare", "src_D1_top", "src_D2_top", "sources_sides"]},
    {"name": "Up-facing: copper", "type": "convection", "h": 16.09, "T": 25.0, "emissivity": 0.9,
     "surfaces": ["top_cu"]},
    {"name": "Down-facing: laminate", "type": "convection", "h": 8.05, "T": 25.0, "emissivity": 0.9,
     "surfaces": ["bottom_bare", "src_D3_top", "src_D4_top"]},
    {"name": "Down-facing: copper", "type": "convection", "h": 8.05, "T": 25.0, "emissivity": 0.9,
     "surfaces": ["bottom_cu"]},
    {"name": "Edges", "type": "convection", "h": 16.09, "T": 25.0, "emissivity": 0.9,
     "surfaces": ["edges"]},
]
p["case"] = CASE
proj_path.write_text(json.dumps(p, indent=2))
