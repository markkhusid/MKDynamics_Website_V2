"""External-part temperature. IC min/max boxes already include temperature."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import analysis
from .params import CircuitParams


def _r_at(nom: float, tempco: float, temp_c: float) -> float:
    return nom * (1.0 + tempco * (temp_c - 25.0))


def sweep(p: CircuitParams, t_min: float = -40.0, t_max: float = 125.0, n: int = 34) -> pd.DataFrame:
    from dataclasses import replace
    rows = []
    for temp in np.linspace(t_min, t_max, n):
        q = replace(
            p,
            r5=_r_at(p.r5, p.r_tempco, temp),
            r6=_r_at(p.r6, p.r_tempco, temp),
            r1=_r_at(p.r1, p.r_tempco, temp),
            r10=_r_at(p.r10, p.r_tempco, temp),
            r2=_r_at(p.r2, p.r_tempco, temp),
            r_sns=_r_at(p.r_sns, p.r_sns_tempco, temp),
        )
        nom = analysis.solve(q, q.vin_nom, temp_c=temp, pulse_s=float("inf"))
        hot = analysis.solve(q, q.vin_surge, temp_c=temp)
        rows.append({
            "temp_c": temp,
            "vreg": analysis.v_reg(q),
            "uv": analysis.uv_falling(q),
            "ov": analysis.ov_rising(q),
            "i_12": nom.i_load,
            "rds_q1": analysis.rds_q1(q, temp),
            "rds_q2": analysis.rds_q2(q, temp),
            "mode_92": hot.mode,
            "p_q1_92": hot.p_q1,
            "t_fault_92": hot.t_fault,
        })
    return pd.DataFrame(rows)
