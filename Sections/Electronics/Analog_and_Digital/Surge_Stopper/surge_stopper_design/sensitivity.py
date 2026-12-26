"""One-at-a-time spans. Bar length is not a joint worst case."""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from . import analysis
from .params import CircuitParams


def _metrics(p: CircuitParams) -> dict[str, float]:
    hot = analysis.surge(p)
    ref = analysis.compare_half_amp(p)
    return {
        "vreg": analysis.v_reg(p),
        "ilim": analysis.i_limit(p, 5.0),
        "uv": analysis.uv_falling(p),
        "ov": analysis.ov_rising(p),
        "t_fault_4ohm": hot.t_fault,
        "t_fault_0a5": ref.t_fault,
    }


def full_sensitivity(p: CircuitParams) -> pd.DataFrame:
    knobs = {
        "R5": ("r5", p.r_fb_tol),
        "R6": ("r6", p.r_fb_tol),
        "R3": ("r_sns", p.r_sns_tol),
        "R1": ("r1", p.r_div_tol),
        "R10": ("r10", p.r_div_tol),
        "R2": ("r2", p.r_div_tol),
        "C2": ("c_tmr", p.c_tmr_tol),
    }
    base = _metrics(p)
    rows = []
    for label, (field, tol) in knobs.items():
        lo = _metrics(replace(p, **{field: getattr(p, field) * (1 - tol)}))
        hi = _metrics(replace(p, **{field: getattr(p, field) * (1 + tol)}))
        for metric, mid in base.items():
            rows.append({
                "parameter": label,
                "metric": metric,
                "low": lo[metric],
                "nominal": mid,
                "high": hi[metric],
                "span": abs(hi[metric] - lo[metric]),
            })
    return pd.DataFrame(rows)
