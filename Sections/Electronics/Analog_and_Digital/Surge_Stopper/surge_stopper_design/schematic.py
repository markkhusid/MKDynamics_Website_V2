"""Annotated power path. The fabrication drawing is the KiCad export."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

from . import analysis
from .params import CircuitParams


def draw_schematic(path: Path | str, p: CircuitParams) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    nom = analysis.nominal(p)
    hot = analysis.surge(p)
    fig, ax = plt.subplots(figsize=(11.2, 4.6))
    ax.set_axis_off()
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.2)
    boxes = [
        (0.15, 2.3, 2.1, 1.7, f"VIN\n{p.vin_nom:.0f} V pass\n{p.vin_surge:.0f} V for 150 ms"),
        (2.55, 2.3, 2.2, 1.7, f"Q1 {p.q1_name}\npass {nom.vds_q1:.2f} V\nsurge {hot.vds_q1:.0f} V"),
        (5.05, 2.3, 2.2, 1.7, f"Q2 {p.q2_name}\nsource tied to Q1\ndrain feeds R3"),
        (7.55, 2.3, 1.8, 1.7, f"R3\n{p.r_sns * 1e3:.0f} mΩ\n{nom.vsense * 1e3:.0f} mV at 12 V"),
        (9.65, 2.3, 2.15, 1.7, f"OUT\n{nom.vout:.2f} V pass\n{hot.vout:.1f} V limited"),
    ]
    for x, y, w, h, text in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=False, linewidth=1.2, edgecolor="#1c2833"))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8, color="#1c2833")
    for x0, x1 in ((2.25, 2.55), (4.75, 5.05), (7.25, 7.55), (9.35, 9.65)):
        ax.annotate("", xy=(x1, 3.15), xytext=(x0, 3.15),
                    arrowprops=dict(arrowstyle="-|>", color="#1c2833", lw=1.1))
    note = (
        f"FB wants {analysis.v_reg(p):.2f} V, so 4 Ω is current limit at {hot.i_load:.2f} A, "
        f"not the datasheet 0.5 A clamp.\n"
        f"HGATE off at {hot.t_fault * 1e3:.1f} ms. Q1 dissipation on that interval is {hot.p_q1:.0f} W. "
        f"Sense at 12 V is under the 45 mV minimum trip, so the pass stays enhanced.\n"
        f"R4 is 10 Ω in series with HGATE. DGATE ties to the Q2 gate. VCC is zener-clamped near {p.vz:.0f} V."
    )
    ax.text(0.15, 0.35, note, ha="left", va="bottom", fontsize=8, color="#1c2833",
            bbox=dict(boxstyle="round,pad=0.4", fc="#f7f4ef", ec="#d5d8dc"))
    ax.set_title("Power path as drawn. Q1 drain is VIN. OUT is the load side of R3.", color="#1c2833", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
