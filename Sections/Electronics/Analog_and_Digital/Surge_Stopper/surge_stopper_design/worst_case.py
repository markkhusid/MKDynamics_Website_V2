"""Grouped corners. Each row moves one group, not every tolerance at once."""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from . import analysis
from .params import CircuitParams


def _row(name: str, p: CircuitParams, which: str = "typ", c_tmr: float | None = None) -> dict:
    if c_tmr is not None:
        p = replace(p, c_tmr=c_tmr)
    nom = analysis.nominal(p)
    hot = analysis.solve(p, p.vin_surge, which=which)
    ref = analysis.solve(p, p.vin_surge, i_load=p.i_compare, which=which)
    bounds = analysis.uv_ov_bounds(p)
    return {
        "corner": name,
        "vreg": analysis.v_reg(p),
        "ilim_5v": analysis.i_limit(p, 5.0, which),
        "uv": bounds["uv_typ"] if "divider" not in name else bounds["uv_max"],
        "ov": bounds["ov_typ"] if "divider" not in name else bounds["ov_min"],
        "i_12": nom.i_load,
        "mode_92": hot.mode,
        "i_92": hot.i_load,
        "vout_92": hot.vout,
        "t_fault_92": hot.t_fault,
        "gate_up_92": hot.gate_stays_up,
        "p_q1_92": hot.p_q1,
        "p2t_92": hot.p2t,
        "mode_0a5": ref.mode,
        "t_fault_0a5": ref.t_fault,
        "gate_up_0a5": ref.gate_stays_up,
    }


def grouped_corners(p: CircuitParams) -> pd.DataFrame:
    t = p.r_sns_tol
    fb = p.r_fb_tol
    rows = [
        _row("typical", p),
        _row("FB low (Vfb min, R5 min, R6 max)", replace(
            p, r5=p.r5 * (1 - fb), r6=p.r6 * (1 + fb)), "min"),
        _row("FB high (Vfb max, R5 max, R6 min)", replace(
            p, r5=p.r5 * (1 + fb), r6=p.r6 * (1 - fb)), "max"),
        _row("sense low trip (ΔV min, R3 max)", replace(p, r_sns=p.r_sns * (1 + t)), "min"),
        _row("sense high trip (ΔV max, R3 min)", replace(p, r_sns=p.r_sns * (1 - t)), "max"),
        _row("timer short (C min)", p, "min", p.c_tmr * (1 - p.c_tmr_tol)),
        _row("timer long (C max)", p, "max", p.c_tmr * (1 + p.c_tmr_tol)),
    ]
    div = analysis.uv_ov_bounds(p)
    base = _row("divider box", p)
    base["uv"] = div["uv_max"]
    base["ov"] = div["ov_min"]
    rows.append(base)
    return pd.DataFrame(rows)


def rss_vreg(p: CircuitParams) -> dict[str, float]:
    """Root-sum-square of the FB servo box and the two resistor tolerances.

    This is a statistical estimate, not a guaranteed bound.
    """
    typ = analysis.v_reg(p)
    parts = []
    for which, r5s, r6s in (
        ("min", 1.0, 1.0),
        ("max", 1.0, 1.0),
        ("typ", 1 - p.r_fb_tol, 1.0),
        ("typ", 1 + p.r_fb_tol, 1.0),
        ("typ", 1.0, 1 - p.r_fb_tol),
        ("typ", 1.0, 1 + p.r_fb_tol),
    ):
        v = analysis.v_reg(p, which, p.r5 * r5s, p.r6 * r6s)
        parts.append(v - typ)
    # The three independent contributors are the full FB box half-width and each resistor.
    fb = 0.5 * (analysis.v_reg(p, "max") - analysis.v_reg(p, "min"))
    r5 = abs(analysis.v_reg(p, "typ", p.r5 * (1 + p.r_fb_tol), p.r6) - typ)
    r6 = abs(analysis.v_reg(p, "typ", p.r5, p.r6 * (1 - p.r_fb_tol)) - typ)
    sigma = (fb ** 2 + r5 ** 2 + r6 ** 2) ** 0.5
    return {"typ": typ, "rss": sigma, "low": typ - sigma, "high": typ + sigma}
