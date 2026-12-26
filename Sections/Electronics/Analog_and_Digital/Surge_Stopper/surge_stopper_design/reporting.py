"""Verdict table. A PASS covers only the checks that are listed."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import analysis, thermal
from .params import CHIP, CircuitParams


def design_checks(p: CircuitParams, kitherm: dict | None = None) -> pd.DataFrame:
    rows = []

    def add(name, value, limit, unit, notebook, basis, higher_is_pass=False, gap=False):
        if gap or limit is None or not np.isfinite(value):
            status = "GAP" if gap or limit is None else "GAP"
            margin = np.nan
            margin_pct = np.nan
        elif higher_is_pass:
            margin = value - limit
            margin_pct = 100 * margin / abs(limit) if limit else np.nan
            status = "PASS" if margin >= 0 else "FAIL"
        else:
            margin = limit - value
            margin_pct = 100 * margin / abs(limit) if limit else np.nan
            status = "PASS" if margin >= 0 else "FAIL"
        rows.append(dict(check=name, value=value, limit=limit if limit is not None else np.nan,
                         margin=margin, unit=unit, margin_pct=margin_pct, status=status,
                         details=notebook, basis=basis))

    nom = analysis.nominal(p)
    hot = analysis.surge(p)
    ref = analysis.compare_half_amp(p)
    add("12 V load below minimum current limit", nom.i_load, analysis.i_limit(p, nom.vout, "min"),
        "A", "01_analytical_operating_point.ipynb", "Minimum 50 mV or 25 mV box, nominal R3")
    t = p.r_div_tol
    vpin = CHIP.vuv_max + CHIP.vuv_hyst_max
    uv_rise_max = vpin * (p.r1 * (1 + t) + (p.r10 + p.r2) * (1 - t)) / ((p.r10 + p.r2) * (1 - t))
    add("UV rising maximum below 12 V", uv_rise_max, p.vin_min_operate,
        "V", "04_worst_case.ipynb", "Divider tolerance stacked on the maximum rising threshold")
    add("Q1 VDS at 92 V versus 80% of rating", hot.vds_q1, 0.8 * p.vds_q1,
        "V", "06_derating_soa.ipynb", "Drain is on VIN; screening limit is 80% of BVDSS")
    add("Q2 VDS when the input is shorted", nom.vout, 0.8 * p.vds_q2,
        "V", "11_limits_and_faults.ipynb", "Held-up output across Q2, 80% of BVDSS")
    add("Q2 forward drop at the 12 V current", analysis.forward_drop(p), p.vfw_budget,
        "V", "01_analytical_operating_point.ipynb", "RDS max at 10 V, datasheet example budget 0.25 V")
    table = thermal.power_table(p)
    for row in table.itertuples():
        if row.limit_W == row.limit_W and row.limit_W is not None:
            add(f"{row.ref} {row.case}", row.P_W, row.limit_W, "W",
                "06_derating_soa.ipynb", row.basis)
    soa = thermal.soa_row(p)
    add("Q1 P2t over the interval HGATE is on", soa["p2t"], soa["limit"],
        "W²s", "06_derating_soa.ipynb",
        "Flat-top surge. No SOA limit number is stored until a datasheet point is entered.",
        gap=soa["limit"] is None)
    # Mode facts are recorded as checks against the pulse width.
    add("4 Ω fault time versus the 150 ms pulse", hot.t_fault, analysis.surge_width(p),
        "s", "10_time_domain.ipynb",
        "PASS means HGATE is still up at the end of the pulse.", higher_is_pass=True)
    add("0.5 A fault time versus the 150 ms pulse", ref.t_fault, analysis.surge_width(p),
        "s", "10_time_domain.ipynb",
        "Datasheet front-page load. A pass means the clamp rides through the pulse.", higher_is_pass=True)
    if kitherm:
        for ref_name, theta, tjmax in (("Q1", p.theta_jc_q1, p.tjmax_q1), ("Q2", p.theta_jc_q2, p.tjmax_q2)):
            src = kitherm.get(ref_name)
            if not src:
                continue
            watts = thermal.conduction_12v(p)[ref_name]
            tj = thermal.junction_from_tab(watts, src["t_tab"], theta)
            add(f"{ref_name} junction from KiTherm tab", tj, tjmax, "°C",
                "14_kitherm_mosfets.ipynb",
                "Tab solid plus datasheet RθJC times the 12 V loss. Not a surge result.")
    frame = pd.DataFrame(rows)
    return frame.sort_values("margin_pct", na_position="first")


def verdict_text(p: CircuitParams, checks: pd.DataFrame) -> str:
    scored = checks[checks.status.isin(["PASS", "FAIL"])]
    failed = checks[checks.status == "FAIL"]
    gaps = checks[checks.status == "GAP"]
    state = "CHECK FAILURES" if len(failed) else "PASS for evaluated analytical checks"
    return (
        f"Design verdict — {state}. {len(scored) - len(failed)}/{len(scored)} scored checks pass. "
        f"{len(gaps)} checks have no limit on file. "
        "Smallest normalized margins are listed first. "
        "Scope: the closed forms and the ratings configured on the BOM. "
        "This is not loop stability, Kelvin-layout proof, or a hardware qualification. "
        "The 92 V, 4 Ω case is named by its loop in the operating table."
    )
