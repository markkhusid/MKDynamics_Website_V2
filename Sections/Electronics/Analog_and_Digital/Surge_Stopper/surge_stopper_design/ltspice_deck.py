"""Generated copies of the reference schematic, with .meas lines added.

The hand-drawn LTSpice/LTC4364-2_nominal.asc is not rewritten.
LTC4364-2.sub is copied beside a deck at run time and is not committed.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .params import CircuitParams

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "LTSpice" / "LTC4364-2_nominal.asc"
SUB_CANDIDATES = [
    Path.home() / ".wine/drive_c/users" / Path.home().name / "AppData/Local/LTspice/lib/sub/LTC4364-2.sub",
]


def _fmt(value: float) -> str:
    return f"{value:.8g}"


def ensure_sub(dest_dir: Path) -> Path:
    dest = dest_dir / "LTC4364-2.sub"
    if dest.exists():
        return dest
    for src in SUB_CANDIDATES:
        if src.is_file():
            shutil.copy(src, dest)
            return dest
    raise FileNotFoundError("LTC4364-2.sub is not in the LTspice library")


def _meas_block() -> str:
    return "\n".join([
        "TEXT 2760 1400 Left 2 !.meas tran vout_pre AVG V(OUT) FROM 0.05 TO 0.09",
        "TEXT 2760 1480 Left 2 !.meas tran vout_surge AVG V(OUT) FROM 0.12 TO 0.20",
        "TEXT 2760 1560 Left 2 !.meas tran i_surge AVG I(Rload) FROM 0.12 TO 0.20",
        "TEXT 2760 1640 Left 2 !.meas tran vtmr_end FIND V(TMR) AT 0.25",
        "TEXT 2760 1720 Left 2 !.meas tran p_est AVG (V(IN)-V(OUT))*I(Rload) FROM 0.12 TO 0.20",
        "FLAG 2384 1184 TMR",
    ])


def write_from_reference(path: Path, p: CircuitParams) -> Path:
    # The reference file is Latin-1. 0xB5 is the micro sign on C3 and Cload.
    text = REFERENCE.read_text(encoding="latin-1")
    swaps = {
        "R1": _fmt(p.r1),
        "R2": _fmt(p.r2),
        "R3": _fmt(p.r_sns),
        "R5": _fmt(p.r5),
        "R6": _fmt(p.r6),
        "R10": _fmt(p.r10),
        "C2": _fmt(p.c_tmr),
        "Rload": _fmt(p.r_load),
    }
    lines = text.splitlines()
    out = []
    pending = None
    for line in lines:
        if line.startswith("SYMBOL "):
            pending = None
        if line.startswith("SYMATTR InstName "):
            pending = line.split()[-1]
        if line.startswith("SYMATTR Value ") and pending in swaps:
            line = "SYMATTR Value " + swaps[pending]
            pending = None
        if line.startswith("SYMATTR InstName "):
            pass
        out.append(line)
    # C2 is written in the reference as 6.8µ, which the loop above replaces
    # when InstName C2 is seen first. The reference order is Value then InstName
    # for some parts, so do a second pass on known values.
    joined = "\n".join(out)
    # The reference stores Value before InstName. Patch by InstName blocks.
    import re
    def repl(match: re.Match) -> str:
        body, name = match.group(1), match.group(2)
        if name in swaps:
            body = re.sub(r"SYMATTR Value .*", "SYMATTR Value " + swaps[name], body, count=1)
        return body + "\nSYMATTR InstName " + name
    joined = re.sub(r"(SYMATTR Value [^\n]+)\nSYMATTR InstName (\w+)", repl, joined)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(joined + "\n" + _meas_block() + "\n", encoding="latin-1")
    try:
        ensure_sub(path.parent)
    except FileNotFoundError:
        pass
    return path


def write_nominal(directory: Path, p: CircuitParams) -> Path:
    return write_from_reference(Path(directory) / "surge_nom.asc", p)


WC_LABELS = {
    "fb_hi": "FB high, R5 max, R6 min",
    "fb_lo": "FB low, R5 min, R6 max",
    "r3_hi": "R3 max, lower trip current",
    "r3_lo": "R3 min, higher trip current",
    "ctmr_lo": "C2 min, shorter timer",
    "ctmr_hi": "C2 max, longer timer",
    "uv_hi": "UV divider, rising maximum",
    "ov_lo": "OV divider, rising minimum",
}


def wc_params(p: CircuitParams) -> dict[str, CircuitParams]:
    """Eight grouped corners. The LTC4364 boxes stay inside the macromodel."""
    from dataclasses import replace
    fb = p.r_fb_tol
    rs = p.r_sns_tol
    t = p.r_div_tol
    c = p.c_tmr_tol
    return {
        "fb_hi": replace(p, r5=p.r5 * (1 + fb), r6=p.r6 * (1 - fb)),
        "fb_lo": replace(p, r5=p.r5 * (1 - fb), r6=p.r6 * (1 + fb)),
        "r3_hi": replace(p, r_sns=p.r_sns * (1 + rs)),
        "r3_lo": replace(p, r_sns=p.r_sns * (1 - rs)),
        "ctmr_lo": replace(p, c_tmr=p.c_tmr * (1 - c)),
        "ctmr_hi": replace(p, c_tmr=p.c_tmr * (1 + c)),
        "uv_hi": replace(p, r1=p.r1 * (1 + t), r10=p.r10 * (1 - t), r2=p.r2 * (1 - t)),
        "ov_lo": replace(p, r1=p.r1 * (1 + t), r10=p.r10 * (1 + t), r2=p.r2 * (1 - t)),
    }


def write_wc(directory: Path, p: CircuitParams) -> list[Path]:
    directory = Path(directory)
    return [
        write_from_reference(directory / f"surge_{name}.asc", q)
        for name, q in wc_params(p).items()
    ]
