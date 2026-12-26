"""Dissipation against ratings, and the surge P²t of Q1.

KiTherm is a separate steady-state solve at the 12 V conduction loss.
This module does not apply surge power to a steady-state thermal model.
"""

from __future__ import annotations

import pandas as pd

from . import analysis
from .params import CHIP, CircuitParams


def conduction_12v(p: CircuitParams) -> dict[str, float]:
    """12 V losses using maximum RDS(on). These watts go into KiTherm."""
    pt = analysis.solve(p, p.vin_nom, worst_rds=True, pulse_s=float("inf"))
    return {"Q1": pt.p_q1, "Q2": pt.p_q2, "R3": pt.p_sns, "i_load": pt.i_load}


def power_table(p: CircuitParams) -> pd.DataFrame:
    nom = analysis.solve(p, p.vin_nom, worst_rds=True, pulse_s=float("inf"))
    hot = analysis.solve(p, p.vin_surge, worst_rds=True)
    iz = analysis.zener_current(p, p.vin_surge, "max")
    vz = p.vz * (1 - p.vz_tol)
    p_z = vz * iz
    i_r9 = (p.vin_surge - vz) / p.r9
    p_r9 = i_r9 ** 2 * p.r9
    rows = [
        ("Q1", "12 V conduction", nom.p_q1, None, "RDS max, I²R"),
        ("Q2", "12 V conduction", nom.p_q2, None, "RDS max, I²R"),
        ("R3", "12 V conduction", nom.p_sns, p.r_sns_pwr * p.derate_frac, "sense resistor"),
        ("Q1", "92 V while the timer runs", hot.p_q1, None, "linear-mode surge, RDS not used for VDS"),
        ("Q2", "92 V while the timer runs", hot.p_q2, None, "ideal diode still enhanced"),
        ("R3", "92 V while the timer runs", hot.p_sns, p.r_sns_pwr * p.derate_frac, "at the current limit"),
        ("D1", "92 V zener", p_z, p.vz_pwr * p.derate_frac, "Vz min, ICC = 0"),
        ("R9", "92 V feed", p_r9, p.r9_pwr * p.derate_frac, "assumed 0.25 W package"),
        ("U1", "12 V supply", CHIP.icc_max * nom.vcc, None, "ICC max times VCC"),
    ]
    frame = pd.DataFrame(rows, columns=["ref", "case", "P_W", "limit_W", "basis"])
    frame["status"] = [
        "n/a" if limit is None or not (limit == limit) else ("PASS" if power <= limit else "FAIL")
        for power, limit in zip(frame.P_W, frame.limit_W)
    ]
    return frame


def soa_row(p: CircuitParams) -> dict:
    hot = analysis.solve(p, p.vin_surge, which="min", worst_rds=True)
    # Shortest timer is the which='min' path (highest timer current).
    limit = p.soa_p2t_limit
    if limit is None:
        status = "GAP"
    else:
        status = "PASS" if hot.p2t <= limit else "FAIL"
    return {
        "p_q1_W": hot.p_q1,
        "t_on_s": hot.t_on,
        "p2t": hot.p2t,
        "limit": limit,
        "status": status,
        "vds": hot.vds_q1,
        "mode": hot.mode,
        "gate_stays_up": hot.gate_stays_up,
    }


def junction_from_tab(p_w: float, t_tab: float, theta_jc: float) -> float:
    """Our estimate. KiTherm reports the package, not the die."""
    return t_tab + p_w * theta_jc
