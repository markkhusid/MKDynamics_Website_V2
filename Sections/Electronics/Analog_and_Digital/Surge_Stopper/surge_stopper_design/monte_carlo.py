"""Uniform independent draws. Quantiles describe this sampling, not yield."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import analysis
from .params import CircuitParams


def _scale(nom: float, tol: float, u: float) -> float:
    return nom * (1.0 + tol * (2.0 * u - 1.0))


@dataclass(frozen=True)
class McResult:
    samples: pd.DataFrame
    seed: int


def sample_params(p: CircuitParams, n: int = 20, seed: int = 42) -> list[CircuitParams]:
    """Resistor and timer draws. The first n match sample_metrics for the same seed.

    The sense-threshold draw stays inside the LTC4364 macromodel, so it is
    consumed and not applied here.
    """
    from dataclasses import replace
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        u = rng.random(8)
        out.append(replace(
            p,
            r5=_scale(p.r5, p.r_fb_tol, u[0]),
            r6=_scale(p.r6, p.r_fb_tol, u[1]),
            r_sns=_scale(p.r_sns, p.r_sns_tol, u[2]),
            r1=_scale(p.r1, p.r_div_tol, u[3]),
            r10=_scale(p.r10, p.r_div_tol, u[4]),
            r2=_scale(p.r2, p.r_div_tol, u[5]),
            c_tmr=_scale(p.c_tmr, p.c_tmr_tol, u[6]),
        ))
    return out


def sample_metrics(p: CircuitParams, n: int = 500, seed: int = 42) -> McResult:
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        u = rng.random(8)
        r5 = _scale(p.r5, p.r_fb_tol, u[0])
        r6 = _scale(p.r6, p.r_fb_tol, u[1])
        rs = _scale(p.r_sns, p.r_sns_tol, u[2])
        r1 = _scale(p.r1, p.r_div_tol, u[3])
        r10 = _scale(p.r10, p.r_div_tol, u[4])
        r2 = _scale(p.r2, p.r_div_tol, u[5])
        c = _scale(p.c_tmr, p.c_tmr_tol, u[6])
        # Sense threshold uniform across the 0 °C to 125 °C box.
        vs = CHIP_SPAN(u[7])
        from dataclasses import replace
        q = replace(p, r5=r5, r6=r6, r_sns=rs, r1=r1, r10=r10, r2=r2, c_tmr=c)
        hot = analysis.surge(q)
        # Override the trip only for the reported limit; the solve uses the typ box.
        ilim = vs / rs
        rows.append({
            "vreg": analysis.v_reg(q),
            "ilim": ilim,
            "uv": analysis.uv_falling(q),
            "ov": analysis.ov_rising(q),
            "mode_92": hot.mode,
            "t_fault_92": hot.t_fault,
            "p2t_92": hot.p2t,
            "gate_up_92": hot.gate_stays_up,
        })
    return McResult(pd.DataFrame(rows), seed)


def CHIP_SPAN(u: float) -> float:
    from .params import CHIP
    return CHIP.vsns_hi_min + u * (CHIP.vsns_hi_max - CHIP.vsns_hi_min)
