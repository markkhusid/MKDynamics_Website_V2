"""ngspice decks that check the closed forms. Not an LTC4364 macromodel."""

from __future__ import annotations

from pathlib import Path

from . import analysis
from .params import CircuitParams


def _f(value: float) -> str:
    return f"{value:.8g}"


def write_check_deck(path: Path | str, p: CircuitParams) -> Path:
    """Dividers at DC, plus a TMR ramp at the 4 Ω surge current."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    hot = analysis.surge(p)
    i_tmr = analysis.itmr_oc(hot.dv_timer) if hot.mode == "current" else analysis.itmr_ov(hot.dv_timer)
    vreg = analysis.v_reg(p)
    text = f"""* LTC4364 closed-form check. Behavioral only.
* FB divider is driven at the analytical clamp. v(fb) should be the servo.
Vout out 0 DC {_f(vreg)}
R5 out fb {_f(p.r5)}
R6 fb 0 {_f(p.r6)}
Vin in 0 DC {p.vin_nom}
R1 in uv {_f(p.r1)}
R10 uv ov {_f(p.r10)}
R2 ov 0 {_f(p.r2)}
Itmr 0 tmr DC {_f(i_tmr)}
Ctmr tmr 0 {_f(p.c_tmr)}
Rbleed tmr 0 1e15
.ic v(tmr)=0
.control
op
print v(fb) v(uv) v(ov)
tran 20u {max(hot.t_on if hot.t_on > 0 else hot.t_fault, 1e-3) * 1.3:.8g} uic
meas tran t_cross when v(tmr)=1.35 rise=1
print t_cross
wrdata wave.txt v(out) v(tmr) v(fb)
.endc
.end
"""
    if not path.exists() or path.read_text() != text:
        path.write_text(text)
    return path
