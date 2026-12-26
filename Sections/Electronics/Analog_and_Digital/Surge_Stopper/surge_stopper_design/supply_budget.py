"""Input current while each operating point is conducting.

The surge rows are the flat top, not a one-second average. After HGATE opens,
input current falls to the VCC feed.
"""

from __future__ import annotations

import pandas as pd

from . import analysis
from .params import CHIP, CircuitParams


def table(p: CircuitParams) -> pd.DataFrame:
    cases = [
        ("12 V, 4 Ω", analysis.nominal(p)),
        ("92 V, 4 Ω", analysis.surge(p)),
        ("92 V, 0.5 A", analysis.compare_half_amp(p)),
        ("12 V, output short", analysis.solve(p, p.vin_nom, r_load=1e-4)),
    ]
    rows = []
    for name, pt in cases:
        iz = analysis.zener_current(p, pt.vin, "typ")
        i_in = pt.i_load + iz + CHIP.icc_typ
        rows.append({
            "case": name,
            "mode": pt.mode,
            "vin_V": pt.vin,
            "vout_V": pt.vout,
            "i_load_A": pt.i_load,
            "i_zener_A": iz,
            "i_in_A": i_in,
            "p_in_W": pt.vin * i_in,
            "p_load_W": pt.vout * pt.i_load,
            "p_q1_W": pt.p_q1,
            "p_q2_W": pt.p_q2,
            "p_r3_W": pt.p_sns,
            "p_d1_W": pt.p_zener,
            "p_r9_W": pt.p_r9,
            "t_on_s": pt.t_on,
        })
    return pd.DataFrame(rows)
