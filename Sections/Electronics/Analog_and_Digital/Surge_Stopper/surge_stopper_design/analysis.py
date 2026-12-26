"""Closed forms for the LTC4364-2 surge stopper.

Timer currents follow LTC4364 Rev. B Applications Information. The electrical
table endpoints bound the min and max. VCC during a surge is the zener
voltage, and the timer uses VCC − VOUT. MOSFET VDS uses VIN, because the
drain of Q1 is on the input side of the VCC resistor.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .params import CHIP, CircuitParams


def _pick(triple: tuple, which: str) -> float:
    return {"min": triple[0], "typ": triple[1], "max": triple[2]}[which]


def _span_current(dv: float, endpoints: tuple, which: str) -> float:
    lo_v, hi_v = CHIP.itmr_v_span
    x = min(hi_v, max(lo_v, dv))
    lo = _pick(endpoints[0], which)
    hi = _pick(endpoints[1], which)
    return lo + (hi - lo) * (x - lo_v) / (hi_v - lo_v)


def fb_v(which: str = "typ") -> float:
    return {"min": CHIP.vfb_min, "typ": CHIP.vfb_typ, "max": CHIP.vfb_max}[which]


def v_reg(p: CircuitParams, which: str = "typ", r5: float | None = None, r6: float | None = None) -> float:
    r5 = p.r5 if r5 is None else r5
    r6 = p.r6 if r6 is None else r6
    return fb_v(which) * (r5 + r6) / r6


def v_reg_bounds(p: CircuitParams) -> tuple[float, float, float]:
    """Smallest and largest clamp, stacking the FB box with R5/R6 tolerance."""
    t = p.r_fb_tol
    lo = CHIP.vfb_min * (p.r5 * (1 - t) + p.r6 * (1 + t)) / (p.r6 * (1 + t))
    hi = CHIP.vfb_max * (p.r5 * (1 + t) + p.r6 * (1 - t)) / (p.r6 * (1 - t))
    return lo, v_reg(p), hi


def delta_vsns(vout: float, which: str = "typ", fulltemp: bool = False) -> float:
    """Sense threshold. Between 1.5 V and 2.5 V the table has no row, so the
    value blends linearly. That blend is an assumption."""
    if fulltemp and vout >= CHIP.v_out_hi:
        lo, hi = CHIP.vsns_fulltemp_min, CHIP.vsns_fulltemp_max
        typ = CHIP.vsns_hi_typ
        return {"min": lo, "typ": typ, "max": hi}[which]
    hi = {"min": CHIP.vsns_hi_min, "typ": CHIP.vsns_hi_typ, "max": CHIP.vsns_hi_max}[which]
    lo = {"min": CHIP.vsns_lo_min, "typ": CHIP.vsns_lo_typ, "max": CHIP.vsns_lo_max}[which]
    if vout >= CHIP.v_out_hi:
        return hi
    if vout <= CHIP.v_out_lo:
        return lo
    a = (vout - CHIP.v_out_lo) / (CHIP.v_out_hi - CHIP.v_out_lo)
    return lo * (1 - a) + hi * a


def i_limit(p: CircuitParams, vout: float, which: str = "typ", r_sns: float | None = None, fulltemp: bool = False) -> float:
    r = p.r_sns if r_sns is None else r_sns
    return delta_vsns(vout, which, fulltemp) / r


def _rsum_div(p: CircuitParams) -> float:
    return p.r1 + p.r10 + p.r2


def vin_at_uv(p: CircuitParams, v_pin: float, r1: float | None = None, r10: float | None = None, r2: float | None = None) -> float:
    r1 = p.r1 if r1 is None else r1
    r10 = p.r10 if r10 is None else r10
    r2 = p.r2 if r2 is None else r2
    return v_pin * (r1 + r10 + r2) / (r10 + r2)


def vin_at_ov(p: CircuitParams, v_pin: float, r1: float | None = None, r10: float | None = None, r2: float | None = None) -> float:
    r1 = p.r1 if r1 is None else r1
    r10 = p.r10 if r10 is None else r10
    r2 = p.r2 if r2 is None else r2
    return v_pin * (r1 + r10 + r2) / r2


def uv_falling(p: CircuitParams, which: str = "typ") -> float:
    v = {"min": CHIP.vuv_min, "typ": CHIP.vuv_typ, "max": CHIP.vuv_max}[which]
    return vin_at_uv(p, v)


def uv_rising(p: CircuitParams, which: str = "typ") -> float:
    hyst = {"min": CHIP.vuv_hyst_min, "typ": CHIP.vuv_hyst_typ, "max": CHIP.vuv_hyst_max}[which]
    v = {"min": CHIP.vuv_min, "typ": CHIP.vuv_typ, "max": CHIP.vuv_max}[which]
    return vin_at_uv(p, v + hyst)


def ov_rising(p: CircuitParams, which: str = "typ") -> float:
    v = {"min": CHIP.vov_min, "typ": CHIP.vov_typ, "max": CHIP.vov_max}[which]
    return vin_at_ov(p, v)


def ov_falling(p: CircuitParams, which: str = "typ") -> float:
    v = {"min": CHIP.vov_min, "typ": CHIP.vov_typ, "max": CHIP.vov_max}[which]
    return vin_at_ov(p, v - CHIP.vov_hyst_typ)


def uv_ov_bounds(p: CircuitParams) -> dict[str, float]:
    """Divider tolerance stacked so each threshold moves as far as it can."""
    t = p.r_div_tol
    # UV falls when (R10+R2)/(R1+R10+R2) * VIN = Vuv. Lowest VIN: small bottom, large top, small Vuv.
    uv_lo = CHIP.vuv_min * (p.r1 * (1 + t) + (p.r10 + p.r2) * (1 - t)) / ((p.r10 + p.r2) * (1 - t))
    uv_hi = CHIP.vuv_max * (p.r1 * (1 - t) + (p.r10 + p.r2) * (1 + t)) / ((p.r10 + p.r2) * (1 + t))
    ov_lo = CHIP.vov_min * (p.r1 * (1 + t) + p.r10 * (1 + t) + p.r2 * (1 - t)) / (p.r2 * (1 - t))
    ov_hi = CHIP.vov_max * (p.r1 * (1 - t) + p.r10 * (1 - t) + p.r2 * (1 + t)) / (p.r2 * (1 + t))
    return {"uv_min": uv_lo, "uv_typ": uv_falling(p), "uv_max": uv_hi,
            "ov_min": ov_lo, "ov_typ": ov_rising(p), "ov_max": ov_hi}


def vcc(p: CircuitParams, vin: float, which: str = "typ") -> float:
    """VCC after R9. The zener conducts only when the pin would otherwise exceed Vz."""
    icc = CHIP.icc_max if which == "max" else CHIP.icc_typ
    vz = p.vz * (1 + p.vz_tol) if which == "max" else p.vz * (1 - p.vz_tol) if which == "min" else p.vz
    open_pin = vin - icc * p.r9
    if open_pin <= vz:
        return max(0.0, open_pin)
    return vz


def zener_current(p: CircuitParams, vin: float, which: str = "typ") -> float:
    """Current in D1. which='max' uses the larger of Vz tolerance and zero ICC,
    which raises zener current."""
    if which == "max":
        vz = p.vz * (1 - p.vz_tol)
        icc = 0.0
    elif which == "min":
        vz = p.vz * (1 + p.vz_tol)
        icc = CHIP.icc_max
    else:
        vz = p.vz
        icc = CHIP.icc_typ
    return max(0.0, (vin - vz) / p.r9 - icc)


def itmr_ov(dv: float, which: str = "typ") -> float:
    if which == "typ":
        if dv <= CHIP.itmr_v_span[0]:
            return CHIP.itmr_ov_floor
        return CHIP.itmr_ov_floor + CHIP.itmr_ov_slope * (dv - CHIP.itmr_v_span[0])
    return _span_current(dv, (CHIP.itmr_ov_at_lo, CHIP.itmr_ov_at_hi), which)


def itmr_oc(dv: float, which: str = "typ") -> float:
    if which == "typ":
        if dv <= CHIP.itmr_v_span[0]:
            return CHIP.itmr_oc_floor
        return CHIP.itmr_oc_floor + CHIP.itmr_oc_slope * (dv - CHIP.itmr_v_span[0])
    return _span_current(dv, (CHIP.itmr_oc_at_lo, CHIP.itmr_oc_at_hi), which)


def t_warn(p: CircuitParams, which: str = "typ", c_tmr: float | None = None) -> float:
    c = p.c_tmr if c_tmr is None else c_tmr
    return c * CHIP.vtmr_warn_typ / _pick(CHIP.itmr_warn, which)


def t_ov(p: CircuitParams, dv: float, which: str = "typ", c_tmr: float | None = None) -> float:
    """Time from the start of an overvoltage clamp until HGATE turns off.

    which='min' is the shortest time (most timer current, and the caller
    passes the small capacitor). which='max' is the longest.
    """
    c = p.c_tmr if c_tmr is None else c_tmr
    i_which = {"min": "max", "max": "min", "typ": "typ"}[which]
    return c * CHIP.vtmr_flt_typ / itmr_ov(dv, i_which) + t_warn(p, i_which, c)


def t_oc(p: CircuitParams, dv: float, which: str = "typ", c_tmr: float | None = None) -> float:
    c = p.c_tmr if c_tmr is None else c_tmr
    i_which = {"min": "max", "max": "min", "typ": "typ"}[which]
    vgate = {"min": CHIP.vtmr_gate_min, "typ": CHIP.vtmr_gate_typ, "max": CHIP.vtmr_gate_max}[which]
    return c * vgate / itmr_oc(dv, i_which)


def t_cool(p: CircuitParams, which: str = "typ", c_tmr: float | None = None) -> float:
    c = p.c_tmr if c_tmr is None else c_tmr
    i_which = {"min": "max", "max": "min", "typ": "typ"}[which]
    return CHIP.cool_num * c * CHIP.cool_volt / _pick(CHIP.itmr_cool, i_which)


def rds_at(rds_25: float, temp_c: float, ratio: float, t_hot: float) -> float:
    """Linear stand-in between 25 °C and the hot datasheet point."""
    return rds_25 * (1.0 + (ratio - 1.0) / (t_hot - 25.0) * (temp_c - 25.0))


def rds_q1(p: CircuitParams, temp_c: float = 25.0, worst: bool = False) -> float:
    base = p.rds_q1_max if worst else p.rds_q1
    if temp_c == 25.0:
        return base
    return rds_at(base, temp_c, p.q1_hot_ratio, p.q1_hot_c)


def rds_q2(p: CircuitParams, temp_c: float = 25.0, worst: bool = False) -> float:
    base = p.rds_q2_max if worst else p.rds_q2
    if temp_c == 25.0:
        return base
    ratio = p.rds_q2_hot / p.rds_q2
    return rds_at(base, temp_c, ratio, p.rds_q2_hot_c)


def r_series(p: CircuitParams, temp_c: float = 25.0, worst: bool = False) -> float:
    return rds_q1(p, temp_c, worst) + rds_q2(p, temp_c, worst) + p.r_sns


@dataclass(frozen=True)
class Point:
    vin: float
    vout: float
    i_load: float
    mode: str
    vcc: float
    vds_q1: float
    p_q1: float
    p_q2: float
    p_sns: float
    p_zener: float
    p_r9: float
    vsense: float
    dv_timer: float
    t_fault: float
    t_on: float
    gate_stays_up: bool
    p2t: float

    def as_dict(self) -> dict:
        return dict(self.__dict__)


def _fault_time(p: CircuitParams, mode: str, dv: float, which: str) -> float:
    if mode == "voltage":
        return t_ov(p, dv, which)
    if mode == "current":
        return t_oc(p, dv, which)
    return float("inf")


def solve(
    p: CircuitParams,
    vin: float,
    *,
    r_load: float | None = None,
    i_load: float | None = None,
    which: str = "typ",
    temp_c: float = 25.0,
    worst_rds: bool = False,
    pulse_s: float | None = None,
) -> Point:
    """Operating point at a fixed VIN.

    A resistive load uses ``r_load``. A constant-current load (the datasheet
    0.5 A plot) sets ``i_load`` and ignores the resistor value. ``pulse_s`` is
    how long VIN stays at this value. The default is the schematic surge width
    when VIN is the surge, and infinity at the nominal input.
    """
    r_load = p.r_load if r_load is None else r_load
    rq1 = rds_q1(p, temp_c, worst_rds)
    rq2 = rds_q2(p, temp_c, worst_rds)
    rs = p.r_sns
    vreg = v_reg(p, "typ")
    series = rq1 + rq2 + rs

    def ilim(vout: float) -> float:
        return i_limit(p, vout, which, rs, fulltemp=False)

    if i_load is None:
        i_pass = vin / (series + r_load)
        i_v = vreg / r_load
        i_c = ilim(2.5)
        for _ in range(12):
            i_c = ilim(i_c * r_load)
        i = min(i_pass, i_v, i_c)
        if i == i_pass:
            mode = "pass"
        elif i == i_c:
            mode = "current"
        else:
            mode = "voltage"
        vout = i * r_load
        i_out = i
    else:
        i_out = i_load
        v_pass = vin - i_load * series
        if i_load <= ilim(vreg) and v_pass > vreg:
            mode, vout = "voltage", vreg
        elif i_load <= ilim(max(v_pass, 0.0)):
            mode, vout = "pass", max(v_pass, 0.0)
        else:
            # A current source above the limit pulls the output down to 0 V
            # and the low-OUT sense box sets the current.
            mode = "current"
            i_out = ilim(0.0)
            vout = 0.0

    vsense = i_out * rs
    v_source = vout + vsense + i_out * rq2
    vds = max(0.0, vin - v_source)
    p_q1 = vds * i_out
    p_q2 = (i_out ** 2) * rq2
    p_sns = (i_out ** 2) * rs
    pin_vcc = vcc(p, vin, "typ")
    iz = zener_current(p, vin, "typ")
    p_z = p.vz * iz
    i_r9 = iz + CHIP.icc_typ
    p_r9 = (i_r9 ** 2) * p.r9
    dv = max(0.0, pin_vcc - vout)
    t_fault = _fault_time(p, mode, dv, which)
    if pulse_s is None:
        pulse_s = (p.surge_end - p.surge_start) if vin >= p.vin_surge - 1e-6 else float("inf")
    t_on = min(pulse_s, t_fault) if mode != "pass" else 0.0
    stays = mode == "pass" or t_fault > pulse_s
    p2t = (p_q1 ** 2) * t_on if mode != "pass" else 0.0
    return Point(vin, vout, i_out, mode, pin_vcc, vds, p_q1, p_q2, p_sns, p_z, p_r9,
                 vsense, dv, t_fault, t_on, stays, p2t)


def surge_width(p: CircuitParams) -> float:
    return p.surge_end - p.surge_start


def nominal(p: CircuitParams) -> Point:
    return solve(p, p.vin_nom, pulse_s=float("inf"))


def surge(p: CircuitParams, i_load: float | None = None) -> Point:
    if i_load is None:
        return solve(p, p.vin_surge)
    return solve(p, p.vin_surge, i_load=i_load)


def compare_half_amp(p: CircuitParams) -> Point:
    return solve(p, p.vin_surge, i_load=p.i_compare)


def operating_table(p: CircuitParams) -> pd.DataFrame:
    rows = []
    for name, pt in (
        ("12 V, 4 Ω", nominal(p)),
        ("92 V, 4 Ω", surge(p)),
        ("92 V, 0.5 A", compare_half_amp(p)),
        ("12 V, output short", solve(p, p.vin_nom, r_load=1e-4)),
    ):
        d = pt.as_dict()
        d["case"] = name
        rows.append(d)
    return pd.DataFrame(rows)


def headline(p: CircuitParams) -> str:
    nom = nominal(p)
    hot = surge(p)
    ref = compare_half_amp(p)
    return (
        f"At {p.vin_nom:.0f} V the {p.r_load:.0f} Ω load draws {nom.i_load:.2f} A in {nom.mode} mode. "
        f"At {p.vin_surge:.0f} V that load is in {hot.mode} mode at {hot.i_load:.2f} A, "
        f"VOUT {hot.vout:.1f} V, Q1 {hot.p_q1:.0f} W for {hot.t_on*1e3:.0f} ms. "
        f"The 0.5 A comparison is in {ref.mode} mode at {ref.vout:.1f} V."
    )


def forward_drop(p: CircuitParams, i: float | None = None) -> float:
    pt = nominal(p)
    i = pt.i_load if i is None else i
    return i * rds_q2(p, worst=True)


def holdup_s(p: CircuitParams, i: float | None = None, v_start: float | None = None, v_stop: float = 6.0) -> float:
    """Ideal-diode hold-up of Cload after the input is shorted. Linear estimate."""
    i = nominal(p).i_load if i is None else i
    v0 = p.vin_nom if v_start is None else v_start
    if i <= 0 or v0 <= v_stop:
        return 0.0
    return p.c_load * (v0 - v_stop) / i
