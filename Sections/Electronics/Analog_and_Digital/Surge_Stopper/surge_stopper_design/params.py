"""Shipped defaults for the LTC4364-2 surge stopper in LTSpice/LTC4364-2_nominal.asc.

The notebook BOM cell constructs ``CircuitParams``. These defaults are what a
fresh notebook starts from. Tolerances are fractions (0.01 = 1%).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def format_eng(value: float, unit: str = "", digits: int = 4) -> str:
    """Compact engineering string. The prefix sticks to the unit: ``10 mΩ``."""
    if value is None or (isinstance(value, float) and not math.isfinite(value)):
        return "—"
    sign = "-" if value < 0 else ""
    v = abs(float(value))
    prefix = ""
    scaled = 0.0 if v == 0 else v
    if v > 0:
        exp = int(math.floor(math.log10(v) / 3.0) * 3)
        exp = max(-12, min(12, exp))
        scaled = v / (10**exp)
        prefix = {-12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G", 12: "T"}[exp]
    body = f"{sign}{scaled:.{digits}g}"
    if unit or prefix:
        return f"{body} {prefix}{unit}".rstrip()
    return body


@dataclass(frozen=True)
class Chip:
    """LTC4364 Rev. B electrical-table numbers used by the closed forms.

    Sense and servo limits that already span temperature are not given a
    second tempco. Typical timer currents follow the Applications Information
    straight-line fits. Min and max currents are linear between the table
    endpoints at 0.5 V and 75 V of VCC − VOUT.
    """

    name: str = "LTC4364-2"
    rev: str = "B"
    vfb_min: float = 1.22
    vfb_typ: float = 1.25
    vfb_max: float = 1.28
    vsns_hi_min: float = 0.045
    vsns_hi_typ: float = 0.050
    vsns_hi_max: float = 0.055
    vsns_fulltemp_min: float = 0.043
    vsns_fulltemp_max: float = 0.057
    vsns_lo_min: float = 0.018
    vsns_lo_typ: float = 0.025
    vsns_lo_max: float = 0.032
    v_out_hi: float = 2.5
    v_out_lo: float = 1.5
    vuv_min: float = 1.22
    vuv_typ: float = 1.25
    vuv_max: float = 1.28
    vuv_hyst_min: float = 0.025
    vuv_hyst_typ: float = 0.050
    vuv_hyst_max: float = 0.080
    vov_min: float = 1.22
    vov_typ: float = 1.25
    vov_max: float = 1.28
    vov_hyst_typ: float = 0.012
    vtmr_flt_typ: float = 1.25
    vtmr_gate_min: float = 1.32
    vtmr_gate_typ: float = 1.35
    vtmr_gate_max: float = 1.38
    vtmr_warn_typ: float = 0.100
    itmr_ov_slope: float = 0.644e-6
    itmr_ov_floor: float = 2.0e-6
    itmr_ov_at_lo: tuple = (1.3e-6, 2.2e-6, 3.0e-6)
    itmr_ov_at_hi: tuple = (40e-6, 50e-6, 60e-6)
    itmr_oc_slope: float = 3.36e-6
    itmr_oc_floor: float = 10.0e-6
    itmr_oc_at_lo: tuple = (6.0e-6, 10.0e-6, 14.0e-6)
    itmr_oc_at_hi: tuple = (210e-6, 260e-6, 310e-6)
    itmr_warn: tuple = (3.0e-6, 5.0e-6, 7.0e-6)
    itmr_cool: tuple = (1.1e-6, 2.0e-6, 2.7e-6)
    itmr_v_span: tuple = (0.5, 75.0)
    cool_num: float = 63.0
    cool_volt: float = 1.2
    icc_typ: float = 370e-6
    icc_max: float = 750e-6
    tjmax: float = 150.0
    theta_ja_msop: float = 120.0


CHIP = Chip()


@dataclass(frozen=True)
class CircuitParams:
    """One operating design. Every analysis function takes this object.

    Resistor references match LTSpice/LTC4364-2_nominal.asc. Q1 is the
    datasheet surge MOSFET M1. Q2 is the ideal-diode MOSFET M2.
    """

    r1: float = 383e3
    r10: float = 90.9e3
    r2: float = 10e3
    r_div_tol: float = 0.01

    r5: float = 102e3
    r6: float = 4.99e3
    r_fb_tol: float = 0.01

    r_sns: float = 10e-3
    r_sns_tol: float = 0.01
    r_sns_pwr: float = 1.0
    r_sns_tempco: float = 50e-6

    r9: float = 2.2e3
    r9_tol: float = 0.01
    r9_pwr: float = 0.25  # assumed 1206; the schematic does not state a package
    r4: float = 10.0
    r7: float = 100e3
    r8: float = 100e3
    r_pull_pwr: float = 0.1

    c_tmr: float = 6.8e-6
    c_tmr_tol: float = 0.20
    c_hgate: float = 6.8e-9
    c_vcc: float = 0.1e-6
    c_load: float = 22e-6
    c_load_esr: float = 0.1

    r_load: float = 4.0
    r_load_pwr: float = 200.0  # external load in the LTspice deck, not a board part
    i_compare: float = 0.5

    vz: float = 68.0
    vz_tol: float = 0.05
    vz_pwr: float = 5.0

    vin_nom: float = 12.0
    vin_surge: float = 92.0
    surge_start: float = 0.100
    surge_end: float = 0.250
    t_rise: float = 10e-6

    rds_q1: float = 0.077
    rds_q1_max: float = 0.094
    vds_q1: float = 250.0
    theta_jc_q1: float = 0.53
    theta_ja_q1: float = 40.0
    tjmax_q1: float = 150.0
    q1_hot_ratio: float = 2.0  # assumed RDS(150 °C) / RDS(25 °C); table has no hot RDS
    q1_hot_c: float = 150.0
    q1_name: str = "FDB33N25"

    rds_q2: float = 0.032
    rds_q2_max: float = 0.036
    rds_q2_hot: float = 0.080
    rds_q2_hot_c: float = 175.0
    vds_q2: float = 100.0
    theta_jc_q2: float = 1.58
    theta_ja_q2: float = 43.0
    tjmax_q2: float = 175.0
    q2_name: str = "FDB3682"
    vfw_budget: float = 0.25

    vin_min_operate: float = 12.0
    t_amb: float = 25.0
    derate_frac: float = 0.50
    package: str = "MSOP-16"
    theta_ja: float = 120.0
    r_tempco: float = 100e-6

    soa_p2t_limit: float | None = None

    def __post_init__(self) -> None:
        positive = {
            "r1": self.r1,
            "r10": self.r10,
            "r2": self.r2,
            "r5": self.r5,
            "r6": self.r6,
            "r_sns": self.r_sns,
            "r9": self.r9,
            "r_load": self.r_load,
            "c_tmr": self.c_tmr,
            "vz": self.vz,
            "vin_nom": self.vin_nom,
            "vin_surge": self.vin_surge,
            "rds_q1": self.rds_q1,
            "rds_q2": self.rds_q2,
        }
        for name, val in positive.items():
            if val <= 0:
                raise ValueError(f"{name} must be > 0, got {val}")
        if self.surge_end <= self.surge_start:
            raise ValueError("surge_end must be after surge_start")
