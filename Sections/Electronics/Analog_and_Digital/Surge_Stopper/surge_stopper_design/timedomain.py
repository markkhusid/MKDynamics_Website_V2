"""Piecewise trace of the schematic PWL. Flat segments, 10 µs edges omitted."""

from __future__ import annotations

import pandas as pd

from . import analysis
from .params import CHIP, CircuitParams


def waveform(p: CircuitParams, n: int = 400) -> pd.DataFrame:
    """VIN, VOUT, and TMR for the 4 Ω load across one second."""
    import numpy as np
    width = analysis.surge_width(p)
    hot = analysis.surge(p)
    nom = analysis.nominal(p)
    t = np.linspace(0.0, 1.0, n)
    vin = np.where((t >= p.surge_start) & (t < p.surge_end), p.vin_surge, np.where(t < p.t_rise, 0.0, p.vin_nom))
    # Before the rails are up, the output is zero.
    vout = np.zeros_like(t)
    tm = np.zeros_like(t)
    on = (t >= p.t_rise) & (t < p.surge_start)
    vout[on] = nom.vout
    during = (t >= p.surge_start) & (t < p.surge_start + hot.t_on)
    vout[during] = hot.vout
    # After the timer opens HGATE, the output falls. After VIN returns, it
    # restarts only once OV has released and the cool-down has finished.
    cool = analysis.t_cool(p)
    restart = p.surge_end + cool
    back = t >= max(p.surge_end, restart) if not hot.gate_stays_up else t >= p.surge_end
    # If the gate stayed up, VOUT follows the input back down immediately.
    if hot.gate_stays_up:
        vout[t >= p.surge_end] = nom.vout
    else:
        vout[(t >= p.surge_end) & (t < restart)] = 0.0
        vout[t >= restart] = nom.vout
    # TMR ramps only during the fault, then cools.
    if hot.mode != "pass" and hot.dv_timer > 0:
        i_tmr = analysis.itmr_oc(hot.dv_timer) if hot.mode == "current" else analysis.itmr_ov(hot.dv_timer)
        elapsed = np.clip(t - p.surge_start, 0, hot.t_on)
        charging = (t >= p.surge_start) & (t < p.surge_start + hot.t_on)
        tm[charging] = i_tmr * (t[charging] - p.surge_start) / p.c_tmr
        # After gate-off, discharge from 1.35 V toward the cool-down sawtooth.
        # Show only the first discharge to 0.15 V; the 32 cycles are in t_cool.
        after = t >= p.surge_start + hot.t_on
        fall = CHIP.vtmr_gate_typ - (CHIP.itmr_cool[1] / p.c_tmr) * (t - (p.surge_start + hot.t_on))
        tm[after] = np.clip(fall[after], 0.0, CHIP.vtmr_gate_typ)
        tm[t >= restart] = 0.0
    return pd.DataFrame({"t_s": t, "vin": vin, "vout": vout, "v_tmr": tm})
