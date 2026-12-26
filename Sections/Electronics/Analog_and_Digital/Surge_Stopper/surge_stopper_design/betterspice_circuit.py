"""BetterSPICE of the hand-drawn LTspice sheet.

``bspice import`` reads ``LTSpice/LTC4364-2_nominal.asc``. The encrypted
``LTC4364-2.sub`` has no subckt ngspice can run. When that solve fails, only
U1's model is replaced with a behavioral subcircuit. The resistors, capacitors,
MOSFETs, zener, connectors, wires, and the hand-drawn PWL stay on the imported
sheet. ``write_circuit`` is the older generated sheet and is not what the
notebook solves.
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import analysis
from .params import CHIP, CircuitParams

ROOT = Path(__file__).resolve().parents[1]


def find_bspice() -> Path:
    """The headless engine. The desktop launcher is a different binary."""
    env = os.environ.get("BSPICE")
    if env and Path(env).is_file():
        return Path(env)
    found = shutil.which("bspice")
    if found:
        return Path(found)
    mounted = sorted(Path("/tmp").glob(".mount_Better*/usr/bin/bspice"))
    if mounted:
        return mounted[-1]
    app = _appimage()
    proc = subprocess.Popen(
        [str(app), "--appimage-mount"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    line = proc.stdout.readline().strip() if proc.stdout else ""
    binary = Path(line) / "usr" / "bin" / "bspice"
    if not binary.is_file():
        raise FileNotFoundError(f"bspice not inside {line or app}")
    # The AppImage mount stays up while this process lives.
    _MOUNTS.append(proc)
    return binary


_MOUNTS: list[subprocess.Popen] = []


def _appimage() -> Path:
    apps = sorted(Path.home().joinpath("Applications").glob("BetterSPICE*.AppImage"))
    if not apps:
        raise FileNotFoundError("BetterSPICE AppImage not found. Set BSPICE to the bspice binary.")
    return apps[-1]


def _hv(a: tuple[int, int], b: tuple[int, int], wires: list) -> None:
    if a == b:
        return
    if a[0] == b[0] or a[1] == b[1]:
        wires.append([a[0], a[1], b[0], b[1]])
        return
    mid = (b[0], a[1])
    wires.append([a[0], a[1], mid[0], mid[1]])
    wires.append([mid[0], mid[1], b[0], b[1]])


def write_circuit(path: Path | str, p: CircuitParams | None = None) -> Path:
    """Write the behavioral .bsc. Values follow ``p``."""
    p = p or CircuitParams()
    path = Path(path)
    hot = analysis.surge(p)
    trip = CHIP.vtmr_gate_typ
    vsense = CHIP.vsns_hi_typ
    gain = 100.0
    v_charge = 10.0
    # Rtm stands in for Itmr. The 10 MΩ bleeder keeps the operating point from
    # floating up to the charge source, and the cap starts near v0 rather than 0.
    r_bleed = 10e6
    v0 = 0.20
    lo, hi = 1.0e3, 5.0e6
    for _ in range(48):
        r_tmr = 0.5 * (lo + hi)
        v_final = v_charge * r_bleed / (r_tmr + r_bleed)
        req = r_tmr * r_bleed / (r_tmr + r_bleed)
        got = v_final + (v0 - v_final) * math.exp(-hot.t_fault / (req * p.c_tmr))
        if got > trip:
            lo = r_tmr
        else:
            hi = r_tmr
    r_tmr = 0.5 * (lo + hi)
    wires: list = []
    labels = []
    parts = []

    def lab(name: str, at: tuple[int, int]) -> None:
        labels.append({"name": name, "at": list(at)})

    def part(pid: str, kind: str, pins: list, params: dict | None = None, variant: str | None = None) -> None:
        item = {"id": pid, "type": kind, "pins": [list(pin) for pin in pins]}
        if variant:
            item["variant"] = variant
        if params:
            item["p"] = params
        parts.append(item)

    # A pin is on a net only when it is a wire endpoint or shares a coordinate
    # with one. A ground symbol at that coordinate is node 0. Mid-wire points
    # are not junctions, so every T is split into two wires.
    grounds: list[tuple[int, int]] = []

    def gnd(at: tuple[int, int]) -> None:
        part(f"GND{len(grounds)}", "gnd", [at])
        grounds.append(at)

    # Square-law FETs saturate at hundreds of amps if the gate is driven to 12 V.
    # 6.5 V puts Q1 near the datasheet on-resistance and near 20 A at full enhancement.
    v_gate_hi = 6.5

    # Power path. Q1 drain is VIN. Q2 source ties to Q1 source. OUT is past R3.
    part("V1", "vpwl", [(2, 6), (2, 18)], {
        "points": [[0, 0], [10e-6, p.vin_nom], [p.surge_start, p.vin_nom],
                   [p.surge_start + 10e-6, p.vin_surge], [p.surge_end, p.vin_surge],
                   [p.surge_end + 10e-6, p.vin_nom]],
    })
    lab("VIN", (2, 6))
    _hv((2, 18), (2, 22), wires)
    gnd((2, 22))
    part("Q1", "nmos", [(10, 6), (10, 10), (16, 6)], {
        "kp": 35.0, "vto": 5.35, "lambda": 0.05, "rd": 0.04, "rs": 0.027, "rg": 3.0,
        "cgs": 1.7e-9, "cgd": 2.0e-10, "bodyDiode": 1,
    }, "enh")
    part("Q2", "nmos", [(24, 6), (20, 10), (20, 6)], {
        "kp": 18.0, "vto": 4.0, "lambda": 0.02, "rd": 0.0268, "rg": 3.0,
        "cgs": 2.0e-9, "cgd": 3.0e-10, "bodyDiode": 1,
    }, "enh")
    _hv((2, 6), (10, 6), wires)
    _hv((16, 6), (18, 6), wires)
    _hv((18, 6), (20, 6), wires)
    lab("SRC", (18, 6))
    _hv((24, 6), (28, 6), wires)
    lab("SNS", (28, 6))
    part("R3", "res", [(28, 6), (36, 6)], {"r": p.r_sns})
    lab("OUT", (36, 6))
    part("Rload", "res", [(36, 6), (36, 22)], {"r": p.r_load})
    gnd((36, 22))
    part("C4", "cap", [(38, 6), (38, 22)], {"c": p.c_load})
    _hv((36, 6), (38, 6), wires)
    gnd((38, 22))
    # FB divider is the 26.8 V servo. This 4 ohm load is in current limit, so FB is only observed.
    part("R5", "res", [(42, 6), (42, 12)], {"r": p.r5})
    part("R6", "res", [(42, 12), (42, 22)], {"r": p.r6})
    _hv((36, 6), (42, 6), wires)
    lab("FB", (42, 12))
    gnd((42, 22))
    # VCC feed and the 68 V zener. Shown because it is on the board. The timer here uses Vtm.
    part("R9", "res", [(2, 6), (6, 14)], {"r": p.r9})
    part("D1", "diode", [(6, 22), (6, 14)], {
        "bv": p.vz, "is": 1.54e-17, "n": 1.0, "rs": 0.1,
    }, "zener")
    gnd((6, 22))
    part("C3", "cap", [(8, 14), (8, 22)], {"c": p.c_vcc})
    _hv((6, 14), (8, 14), wires)
    gnd((8, 22))
    lab("VCC", (6, 14))

    # Sense gain across R3. Ground-referred, so it does not take the load common mode.
    part("Esense", "vcvs", [(60, 10), (60, 22), (28, 6), (36, 6)], {"gain": gain})
    gnd((60, 22))
    lab("VS", (60, 10))
    # Vbe of the limit transistor. 0.58 V lines up with the 50 mV trip on this square-law pair.
    part("Ebe", "vcvs", [(22, 15), (22, 18), (28, 6), (36, 6)], {"gain": 0.58 / vsense})
    part("Qlim", "npn", [(22, 12), (22, 15), (22, 18)], {"is": 1e-14, "bf": 100, "vaf": 40})
    _hv((22, 18), (18, 18), wires)
    _hv((18, 18), (18, 8), wires)
    _hv((18, 8), (18, 6), wires)
    # SRC has no DC path once both FETs are off. 100 kΩ holds it without moving the load current.
    part("Rsrc", "res", [(19, 8), (19, 22)], {"r": 100e3})
    _hv((18, 8), (19, 8), wires)
    gnd((19, 22))

    # Pull-up is 6.5 V above SRC, through a switch that opens at the timer trip.
    # 6.5 V keeps the square-law FET near the datasheet on-resistance.
    part("Vhi", "vdc", [(50, 2), (50, 22)], {"v": v_gate_hi})
    gnd((50, 22))
    part("Ehi", "vcvs", [(74, 12), (18, 6), (50, 2), (50, 22)], {"gain": 1.0})
    part("Einv", "vcvs", [(112, 6), (112, 22), (96, 8), (104, 6)], {"gain": -40.0})
    gnd((112, 22))
    part("Vtrip", "vdc", [(104, 6), (104, 22)], {"v": trip})
    gnd((104, 22))
    lab("CTRL", (112, 6))
    part("Sgate", "vswitch", [(74, 12), (78, 12), (112, 6), (112, 16)], {
        "von": 0.3, "voff": 0.1, "ron": 4700.0, "roff": 1e8,
    })
    _hv((112, 16), (112, 22), wires)
    # Split at every gate pin. A midpoint is not a junction.
    _hv((78, 12), (22, 12), wires)
    _hv((22, 12), (20, 12), wires)
    _hv((20, 12), (16, 12), wires)
    _hv((20, 12), (20, 10), wires)
    part("R4", "res", [(16, 12), (10, 12)], {"r": p.r4})
    _hv((10, 12), (10, 10), wires)
    part("Rpd", "res", [(24, 12), (24, 18)], {"r": 100e3})
    _hv((22, 12), (24, 12), wires)
    _hv((24, 18), (22, 18), wires)
    lab("CMD", (16, 12))

    # Timer. Stmr closes in current limit. Shold keeps the ramp going if the load
    # current collapses at the trip, and the zener stops the ramp just above 1.35 V.
    part("Vtm", "vdc", [(84, 4), (84, 22)], {"v": v_charge})
    gnd((84, 22))
    part("Rtm", "res", [(84, 4), (90, 4)], {"r": r_tmr})
    part("Stmr", "vswitch", [(90, 4), (96, 4), (93, 10), (93, 16)], {
        "von": 3.6, "voff": 3.2, "ron": 10.0, "roff": 1e9,
    })
    _hv((60, 10), (93, 10), wires)
    _hv((93, 16), (93, 22), wires)
    gnd((93, 22))
    part("Shold", "vswitch", [(90, 4), (96, 4), (96, 8), (92, 16)], {
        "von": 0.40, "voff": 0.20, "ron": 10.0, "roff": 1e9,
    })
    _hv((92, 16), (92, 22), wires)
    gnd((92, 22))
    _hv((96, 4), (96, 8), wires)
    part("C2", "cap", [(96, 8), (96, 22)], {"c": p.c_tmr})
    gnd((96, 22))
    lab("TMR", (96, 8))
    part("Rbleed", "res", [(100, 8), (100, 22)], {"r": r_bleed})
    _hv((96, 8), (100, 8), wires)
    gnd((100, 22))
    part("Dz", "diode", [(98, 22), (98, 8)], {"bv": trip + 0.35, "is": 1e-14, "n": 1.0, "rs": 10.0}, "zener")
    _hv((96, 8), (98, 8), wires)
    gnd((98, 22))

    doc = {
        "bsc": 1,
        "name": "LTC4364-2 surge stopper, behavioral",
        "description": (
            "Power path as drawn. The encrypted LTC4364-2 model is replaced by a 50 mV "
            "sense loop and a timer that crosses 1.35 V at the analytical fault time. "
            "Q1 drain is VIN. OUT is the load side of R3. The source is the analytical "
            "rectangle, not the ramped PWL in the hand-drawn LTspice schematic."
        ),
        "sim": {
            "dt": 5e-5,
            "speed": 0.05,
            "start": "rest",
            "vRange": p.vin_surge,
            "simulate": {"stop": 0.40, "maxStep": 5e-5, "method": "gear"},
        },
        "parts": parts,
        "wires": wires,
        "labels": labels,
        "probes": [
            {"label": "VIN", "kind": "v", "at": [2, 6], "value": True},
            {"label": "OUT", "kind": "v", "at": [36, 6], "value": True},
            {"label": "TMR", "kind": "v", "at": [96, 8], "value": True},
            {"label": "FB", "kind": "v", "at": [42, 12], "value": True},
            {"label": "SRC", "kind": "v", "at": [18, 6], "value": True},
            {"label": "VS", "kind": "v", "at": [60, 10], "value": True},
        ],
        "graphics": [{
            "kind": "text",
            "at": [2, 26],
            "text": (
                f"Behavioral stand-in, not the encrypted macromodel. "
                f"Qlim holds the sense near {vsense * 1e3:.0f} mV. Rtm is sized so TMR crosses "
                f"1.35 V at {hot.t_fault * 1e3:.1f} ms, then a zener holds it. "
                "Vhi is the 6.5 V gate rail, not a board part. "
                "The source is a flat 92 V pulse, not the ramped LTspice PWL. "
                "The -2 cool-down is minutes and is outside this window."
            ),
        }],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return path


def run(cmd: list[str], timeout: float = 180, cwd: Path | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    if proc.returncode != 0:
        tail = (proc.stdout + "\n" + proc.stderr)[-1500:]
        raise RuntimeError(f"{' '.join(cmd[:4])} failed\n{tail}")
    return proc


def run_tran(circuit: Path, dest: Path, stop: float = 0.40, max_step: float = 5e-5) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    exe = find_bspice()
    print(f"bspice tran {circuit.name}", flush=True)
    run([
        str(exe), "tran", str(circuit),
        "--stop", str(stop), "--max-step", str(max_step),
        "--method", "gear", "--predictor",
        "--probes",
        "V(VIN),V(OUT),V(TMR),V(FB),V(SRC),V(SNS),V(VS),V(CMD),V(CTRL),V(VCC),I(Rload),I(R3)",
        "--out", str(dest), "--timeout", "60",
    ], timeout=90)
    if not dest.is_file():
        raise FileNotFoundError(dest)
    print(f"bspice tran done {dest.name}", flush=True)
    return dest


def render(circuit: Path, dest: Path, scale: int = 14) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    exe = find_bspice()
    print(f"bspice render {dest.name}", flush=True)
    run(
        [str(exe), "render", str(circuit), "--png", str(dest), "--scale", str(scale)],
        cwd=Path(circuit).parent,
    )
    return dest


def load_tran(path: Path) -> dict[str, np.ndarray]:
    with Path(path).open(newline="") as handle:
        rows = list(csv.reader(handle))
    header = rows[0]
    data = np.array([[float(cell) for cell in row] for row in rows[1:] if row], dtype=float)
    return {name: data[:, i] for i, name in enumerate(header)}


def _mean(data: dict[str, np.ndarray], column: str, t0: float, t1: float) -> float:
    time = data["time"]
    mask = (time >= t0) & (time <= t1)
    return float(np.mean(data[column][mask]))


def measure(data: dict[str, np.ndarray], p: CircuitParams) -> dict[str, float]:
    """Window means and the timer crossing, for the table and the figure."""
    import pandas as pd

    time = data["time"]
    trip_at = time[(time > p.surge_start) & (data["V(TMR)"] >= CHIP.vtmr_gate_typ)]
    trip = float(trip_at[0]) if len(trip_at) else float("nan")
    hot = analysis.surge(p)
    cold = analysis.nominal(p)
    limit_end = trip - 0.008 if np.isfinite(trip) else p.surge_start + 0.04
    rows = [
        ("VOUT, 12 V pass", _mean(data, "V(OUT)", 0.05, 0.09), cold.vout, "V"),
        ("load current, 12 V pass", _mean(data, "I(Rload)", 0.05, 0.09), cold.i_load, "A"),
        ("VOUT, 92 V limit", _mean(data, "V(OUT)", p.surge_start + 0.012, limit_end), hot.vout, "V"),
        ("load current, 92 V limit", _mean(data, "I(Rload)", p.surge_start + 0.012, limit_end), hot.i_load, "A"),
        ("time to 1.35 V after the step", trip - p.surge_start, hot.t_fault, "s"),
        ("VOUT after the trip", _mean(data, "V(OUT)", trip + 0.02, p.surge_end - 0.01), 0.0, "V"),
    ]
    frame = pd.DataFrame(rows, columns=["quantity", "betterspice", "analytical", "unit"])
    frame.attrs["trip"] = trip
    return frame


def plot_scope(data: dict[str, np.ndarray], path: Path | str, p: CircuitParams, frame) -> Path:
    """Annotated VIN, OUT, current, and TMR for the behavioral transient."""
    from .plots import BAND, BLUE, CLAY, GOLD, GREEN, RED, _style, save

    import matplotlib.pyplot as plt

    time = data["time"] * 1e3
    trip = frame.attrs["trip"] * 1e3
    if not np.isfinite(trip):
        trip = p.surge_end * 1e3
    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(8.8, 7.8))
    series = (
        (axes[0], data["V(VIN)"], "VIN (V)", BLUE),
        (axes[1], data["V(OUT)"], "VOUT (V)", GREEN),
        (axes[2], data["I(Rload)"], "I(Rload) (A)", CLAY),
        (axes[3], data["V(TMR)"], "V(TMR) (V)", GOLD),
    )
    step = p.surge_start * 1e3
    for ax, values, label, color in series:
        ax.plot(time, values, color=color, linewidth=1.35)
        ax.axvspan(50, 90, color="#d6e2f0", zorder=0)
        ax.axvspan(step, trip, color=BAND, zorder=0)
        ax.axvline(trip, color=RED, linestyle="--", linewidth=1.0)
        ax.set_ylabel(label)
        _style(ax)
    vout_lim = float(frame.loc[frame["quantity"] == "VOUT, 92 V limit", "betterspice"].iloc[0])
    i_lim = float(frame.loc[frame["quantity"] == "load current, 92 V limit", "betterspice"].iloc[0])
    t_ms = float(frame.loc[frame["quantity"] == "time to 1.35 V after the step", "betterspice"].iloc[0]) * 1e3
    t_ref = float(frame.loc[frame["quantity"] == "time to 1.35 V after the step", "analytical"].iloc[0]) * 1e3
    axes[1].annotate(
        f"limit {vout_lim:.2f} V",
        xy=(step + 8, vout_lim),
        xytext=(8, 10),
        textcoords="offset points",
        color=GREEN,
        fontsize=8,
    )
    axes[2].annotate(
        f"{i_lim:.2f} A",
        xy=(step + 8, i_lim),
        xytext=(8, 8),
        textcoords="offset points",
        color=CLAY,
        fontsize=8,
    )
    axes[3].axhline(CHIP.vtmr_gate_typ, color=RED, linewidth=0.8)
    axes[3].annotate(
        f"1.35 V at {t_ms:.1f} ms (analytical {t_ref:.1f} ms)",
        xy=(trip, CHIP.vtmr_gate_typ),
        xytext=(6, 8),
        textcoords="offset points",
        color=RED,
        fontsize=8,
    )
    axes[0].annotate("12 V pass", xy=(52, 2), color=BLUE, fontsize=8)
    axes[0].set_title(
        "BetterSPICE of the imported hand-drawn sheet, 4 Ω\n"
        "The PWL steps to 92 V, then ramps back to 12 V over 250 ms. U1 is the behavioral stand-in."
    )
    axes[3].set_xlabel("Time (ms)")
    axes[3].set_xlim(0, float(time[-1]))
    return save(fig, path)


def _net_index(doc: dict):
    parent: dict[tuple[int, int], tuple[int, int]] = {}

    def find(point: tuple[int, int]) -> tuple[int, int]:
        parent.setdefault(point, point)
        if parent[point] != point:
            parent[point] = find(parent[point])
        return parent[point]

    def union(a: tuple[int, int], b: tuple[int, int]) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for wire in doc["wires"]:
        union((wire[0], wire[1]), (wire[2], wire[3]))
    for part in doc["parts"]:
        for pin in part["pins"]:
            find((pin[0], pin[1]))
    names: dict[tuple[int, int], str] = {}
    for label in doc["labels"]:
        names[find((label["at"][0], label["at"][1]))] = label["name"]
    for part in doc["parts"]:
        if part["type"] == "gnd":
            pin = part["pins"][0]
            names[find((pin[0], pin[1]))] = "0"
    return find, names


def _voltage_at(find, names, data, index: int, point: tuple[int, int]) -> float | None:
    name = names.get(find(point))
    if name in ("0", "GND"):
        return 0.0
    if not name:
        return None
    column = f"V({name})"
    if column not in data:
        return None
    return float(data[column][index])


def animate(circuit: Path, data: dict[str, np.ndarray], dest: Path, p: CircuitParams,
            frames: int = 80) -> Path:
    """Color the nets from the transient and write a GIF of the running circuit."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    from PIL import Image

    from .plots import BLUE, CLAY, GOLD, GREEN, INK, RED

    doc = json.loads(Path(circuit).read_text(encoding="utf-8"))
    find, names = _net_index(doc)
    time = data["time"]
    pick = np.linspace(0, len(time) - 1, frames).astype(int)
    cmap = LinearSegmentedColormap.from_list(
        "net", ["#1a365d", "#1f4e79", "#2f6f4e", "#c4a035", "#b85c38", "#9b2c2c"]
    )
    norm = Normalize(0.0, p.vin_surge)
    unknown = "#c5ced6"
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(12.2, 6.8), dpi=90)
    sch = fig.add_axes((0.03, 0.34, 0.78, 0.58))
    bar = fig.add_axes((0.83, 0.46, 0.018, 0.38))
    scope = fig.add_axes((0.07, 0.08, 0.88, 0.22))
    sch.set_xlim(-1, 118)
    sch.set_ylim(27, -1)
    sch.set_aspect("equal")
    sch.axis("off")
    wire_art = []
    for wire in doc["wires"]:
        line, = sch.plot(
            [wire[0], wire[2]], [wire[1], wire[3]],
            color=unknown, linewidth=2.4, solid_capstyle="round", zorder=1,
        )
        wire_art.append((line, (wire[0], wire[1]), (wire[2], wire[3])))
    _draw_parts(sch, doc, INK)
    label_art = []
    for label in doc["labels"]:
        if label["name"] not in ("VIN", "OUT", "TMR", "SRC", "CMD", "VCC"):
            continue
        text = sch.text(
            label["at"][0], label["at"][1] - 1.6, "",
            ha="center", va="bottom", fontsize=6.5, color=INK, zorder=4,
        )
        label_art.append((text, (label["at"][0], label["at"][1]), label["name"]))
    fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=bar, label="net (V)")
    bar.tick_params(labelsize=7)
    scope.plot(time * 1e3, data["V(VIN)"], color=BLUE, linewidth=1.0, label="VIN")
    scope.plot(time * 1e3, data["V(OUT)"], color=GREEN, linewidth=1.15, label="OUT")
    twin = scope.twinx()
    twin.plot(time * 1e3, data["V(TMR)"], color=GOLD, linewidth=1.05, label="TMR")
    twin.axhline(CHIP.vtmr_gate_typ, color=RED, linewidth=0.7, linestyle="--")
    twin.set_ylim(0, 2.4)
    twin.set_ylabel("TMR (V)", color=GOLD, fontsize=8)
    scope.set_xlim(0, time[-1] * 1e3)
    scope.set_ylim(-2, 100)
    scope.set_xlabel("Time (ms)")
    scope.set_ylabel("VIN, OUT (V)")
    scope.legend(frameon=False, fontsize=7, loc="upper right")
    cursor = scope.axvline(0, color=INK, linewidth=0.9)
    title = fig.suptitle("", color=INK, fontsize=12)
    readout = sch.text(2, 25.2, "", fontsize=8, color=INK, ha="left", va="top")
    pictures = []
    trip = time[(time > p.surge_start) & (data["V(TMR)"] >= CHIP.vtmr_gate_typ)]
    trip_s = float(trip[0]) if len(trip) else p.surge_end
    for index in pick:
        now = float(time[index])
        for line, a, b in wire_art:
            volts = _voltage_at(find, names, data, index, a)
            if volts is None:
                volts = _voltage_at(find, names, data, index, b)
            line.set_color(unknown if volts is None else cmap(norm(volts)))
        for text, point, name in label_art:
            volts = _voltage_at(find, names, data, index, point)
            shown = name if volts is None else f"{name}  {volts:.1f} V"
            text.set_text(shown)
        if now < p.surge_start:
            phase = "12 V pass-through"
        elif now < trip_s:
            phase = "92 V, current limit"
        else:
            phase = "timer tripped, gate off"
        title.set_text(f"t = {now * 1e3:.0f} ms   {phase}")
        amps = float(data["I(Rload)"][index])
        if abs(amps) < 5e-3:
            amps = 0.0
        readout.set_text(f"I(load) = {amps:.2f} A")
        cursor.set_xdata([now * 1e3, now * 1e3])
        fig.canvas.draw()
        buffer = np.asarray(fig.canvas.buffer_rgba())
        pictures.append(Image.fromarray(buffer[:, :, :3].copy()))
    plt.close(fig)
    pictures[0].save(
        dest, save_all=True, append_images=pictures[1:],
        duration=90, loop=0, optimize=True,
    )
    print(f"wrote {dest.name} ({frames} frames)", flush=True)
    return dest


def _draw_parts(ax, doc: dict, ink: str) -> None:
    import matplotlib.pyplot as plt

    for part in doc["parts"]:
        pins = [(pin[0], pin[1]) for pin in part["pins"]]
        kind = part["type"]
        if kind == "gnd":
            x, y = pins[0]
            ax.plot([x - 0.7, x + 0.7], [y, y], color=ink, linewidth=0.9, zorder=3)
            ax.plot([x - 0.45, x + 0.45], [y + 0.28, y + 0.28], color=ink, linewidth=0.9, zorder=3)
            ax.plot([x - 0.2, x + 0.2], [y + 0.52, y + 0.52], color=ink, linewidth=0.9, zorder=3)
            continue
        if kind == "nmos":
            drain, gate, source = pins
            ax.plot([drain[0], source[0]], [drain[1], source[1]], color=ink, linewidth=1.3, zorder=3)
            mid = ((drain[0] + source[0]) / 2, (drain[1] + source[1]) / 2)
            ax.plot([gate[0], mid[0]], [gate[1], mid[1]], color=ink, linewidth=1.0, zorder=3)
            ax.text(mid[0], mid[1] - 0.7, part["id"], fontsize=6, color=ink, ha="center", zorder=3)
            continue
        if kind == "npn":
            collector, base, emitter = pins
            center = collector
            ax.plot([base[0], collector[0]], [base[1], collector[1]], color=ink, linewidth=1.0, zorder=3)
            ax.plot([emitter[0], collector[0]], [emitter[1], collector[1]], color=ink, linewidth=1.0, zorder=3)
            ax.text(center[0] + 0.8, center[1], part["id"], fontsize=6, color=ink, zorder=3)
            continue
        if kind == "vcvs":
            ax.text(pins[0][0], pins[0][1] - 0.7, part["id"], fontsize=6, color=ink, ha="center", zorder=3)
            continue
        if kind == "vswitch":
            a, b = pins[0], pins[1]
            ax.plot([a[0], b[0]], [a[1], b[1]], color=ink, linewidth=1.0, linestyle=(0, (1.2, 0.8)), zorder=3)
            ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.55, part["id"], fontsize=6, color=ink, ha="center", zorder=3)
            continue
        if kind in ("vdc", "vpwl"):
            x, y = pins[0]
            ax.add_patch(plt.Circle((x, y + 0.15), 0.55, fill=False, ec=ink, lw=1.0, zorder=3))
            ax.text(x + 0.9, y, part["id"], fontsize=6, color=ink, va="center", zorder=3)
            continue
        if len(pins) >= 2:
            a, b = pins[0], pins[1]
            ax.plot([a[0], b[0]], [a[1], b[1]], color=ink, linewidth=1.15, zorder=3)
            ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.55, part["id"], fontsize=6, color=ink, ha="center", zorder=3)


# Absolute times of the hand-drawn PWL(0 0 +10u 12 +100m 12 +10u 92 +250m 12).
# A leading '+' in LTspice is a time increment. The importer kept the second
# +10u as an absolute 10 us, so the points below are the sheet's real times.
HAND_PWL = [[0.0, 0.0], [1e-5, 12.0], [0.10001, 12.0], [0.10002, 92.0], [0.35002, 12.0]]

# X-line order from `bspice export-spice` of this imported symbol.
# It is not the datasheet pin order.
BEHAV_SUB = """\
* Behavioral LTC4364-2 inside the imported hand-drawn sheet.
* Pin order is the X-line order, not the datasheet order:
* UV SOURCE DGATE OUT SENSE OV VCC HGATE SHDN FB FLT TMR ENOUT GND
* Gain 14.6 holds R3 near 50 mV. Rb keeps that VCVS off the NPN junction.
* 170 uA into the sheet's 6.8 uF C2 reaches 1.35 V in about 54 ms.
* After that the gate rail is pulled down and the timer current holds TMR up.
.subckt LTC4364-2 UV SOURCE DGATE OUT SENSE OV VCC HGATE SHDN FB FLT TMR ENOUT GND
Esrc src 0 SOURCE 0 1
Vhi hip src DC 12
Rlim hip hi 470
Rhg HGATE hi 2.2k
Rdg DGATE hi 2.2k
Ebe sens SOURCE SENSE OUT 14.6
Rb sens base 220
Qlim hi base SOURCE QLIM
.model QLIM NPN(IS=1e-14 BF=200 VAF=50)
Btm 0 TMR I={170e-6*max(0.5+0.5*tanh((v(SENSE,OUT)-0.040)/0.003),0.5+0.5*tanh((v(TMR)-1.05)/0.04))*(0.5+0.5*tanh((1.55-v(TMR))/0.04))}
Rbl TMR 0 10Meg
Boff hi src I={v(hi,src)*0.02*(0.5+0.5*tanh((v(TMR)-1.35)/0.02))}
Rsh SHDN VCC 100k
Ruv UV 0 10Meg
Rov OV 0 10Meg
Rfb FB 0 10Meg
Rflt FLT 0 10Meg
Ren ENOUT 0 10Meg
.ends
"""

REFERENCE_ASC = ROOT / "LTSpice" / "LTC4364-2_nominal.asc"


def _ltspice_root() -> Path:
    return Path.home() / ".wine/drive_c/users" / Path.home().name / "AppData/Local/LTspice"


def _link_dir(src: Path, dest: Path) -> None:
    if not src.is_dir():
        raise FileNotFoundError(src)
    if dest.is_symlink():
        if dest.resolve() == src.resolve():
            return
        dest.unlink()
    elif dest.exists():
        return
    dest.symlink_to(src, target_is_directory=True)


def _prepare_libs(folder: Path) -> None:
    root = _ltspice_root()
    _link_dir(root / "lib" / "cmp", folder / "cmp")
    _link_dir(root / "lib" / "sub", folder / "sub")
    _link_dir(root, folder / "LTspice")


def _set_u1_lib(doc: dict, libname: str) -> None:
    found = False
    for part in doc["parts"]:
        if part.get("id") != "U1":
            continue
        found = True
        part.setdefault("p", {})
        part["p"]["lib"] = libname
        part["p"]["model"] = "LTC4364-2"
        part["p"].pop("equiv", None)
    if not found:
        raise KeyError("imported sheet has no U1")


def _fix_pwl(doc: dict) -> None:
    for part in doc["parts"]:
        if part.get("id") == "V1" and part.get("type") == "vpwl":
            part.setdefault("p", {})["points"] = [list(pair) for pair in HAND_PWL]
            return
    raise KeyError("imported sheet has no V1 PWL")


def _encrypted_failure(text: str) -> bool:
    low = text.lower()
    return "no .subckt" in low or "no .model" in low or "encrypted" in low or "e_model" in low


def _tran(circuit: Path, dest: Path, stop: float, timeout: float) -> None:
    exe = find_bspice()
    if dest.is_file():
        dest.unlink()
    print(f"bspice tran {circuit.name} stop {stop}", flush=True)
    run(
        [
            str(exe), "tran", circuit.name,
            "--stop", str(stop),
            "--max-step", "50u",
            "--method", "gear",
            "--timeout", str(int(timeout)),
            "--out", dest.name,
        ],
        timeout=timeout + 45,
        cwd=circuit.parent,
    )


def solve_imported(folder: Path, circuit: Path, csv_path: Path) -> dict:
    """Import the hand-drawn sheet. Swap U1's model only if the encrypted sub will not run."""
    folder.mkdir(parents=True, exist_ok=True)
    _prepare_libs(folder)
    exe = find_bspice()
    asc_copy = folder / REFERENCE_ASC.name
    shutil.copyfile(REFERENCE_ASC, asc_copy)
    report = folder / "import_report.json"
    print("bspice import", REFERENCE_ASC.name, flush=True)
    run(
        [str(exe), "import", asc_copy.name, "--out", circuit.name, "--report", report.name],
        timeout=90,
        cwd=folder,
    )
    doc = json.loads(circuit.read_text(encoding="utf-8"))
    _fix_pwl(doc)
    _set_u1_lib(doc, "sub/LTC4364-2.sub")
    circuit.write_text(json.dumps(doc), encoding="utf-8")
    try:
        _tran(circuit, csv_path, stop=0.45, timeout=90)
    except RuntimeError as exc:
        if not _encrypted_failure(str(exc)):
            raise
        found = re.search(r'"message":\s*"([^"]+)"', str(exc))
        reason = found.group(1) if found else "no .subckt named LTC4364-2"
        print("encrypted LTC4364-2.sub did not run. Replacing only U1's model.", flush=True)
        behav = folder / "ltc4364_behav.sub"
        behav.write_text(BEHAV_SUB, encoding="utf-8")
        doc = json.loads(circuit.read_text(encoding="utf-8"))
        _set_u1_lib(doc, behav.name)
        circuit.write_text(json.dumps(doc), encoding="utf-8")
        _tran(circuit, csv_path, stop=0.45, timeout=240)
        return {
            "swapped": True,
            "reason": reason,
            "note": (
                "ngspice could not run the encrypted LTC4364-2.sub "
                f"({reason}). Only U1's model was replaced with the behavioral subcircuit. "
                "Resistors, capacitors, MOSFET models, the zener, the connectors, and the "
                "hand-drawn PWL were not replaced."
            ),
        }
    return {
        "swapped": False,
        "reason": "",
        "note": "BetterSPICE ran the imported sheet with the encrypted LTC4364-2 model.",
    }


def _alias_columns(data: dict[str, np.ndarray], doc: dict) -> dict[str, np.ndarray]:
    out = dict(data)
    if "V(VIN)" not in out and "V(IN)" in out:
        out["V(VIN)"] = out["V(IN)"]
    if "I(Rload)" not in out and "I(RLOAD)" in out:
        out["I(Rload)"] = out["I(RLOAD)"]
    if "V(TMR)" not in out:
        # C2's pin is one grid step off the net name. The TMR net is the U1 pin nearest C2.
        by_id = {part.get("id"): part for part in doc.get("parts", [])}
        c2 = by_id.get("C2")
        u1 = by_id.get("U1")
        chosen = None
        if c2 and u1:
            anchors = [(pin[0], pin[1]) for pin in c2.get("pins", [])]
            best = None
            for pin in u1.get("pins", []):
                column = f"V(N_{pin[0]}_{pin[1]})"
                if column not in out:
                    continue
                dist = min(abs(pin[0] - ax) + abs(pin[1] - ay) for ax, ay in anchors)
                if best is None or dist < best[0]:
                    best = (dist, column)
            if best is not None:
                chosen = best[1]
        if chosen:
            out["V(TMR)"] = out[chosen]
            print(f"TMR probe {chosen}", flush=True)
    missing = [name for name in ("V(VIN)", "V(OUT)", "I(Rload)", "V(TMR)") if name not in out]
    if missing:
        raise KeyError(f"transient is missing {missing}")
    return out


def animate_imported(render_path: Path, data: dict[str, np.ndarray], dest: Path,
                     p: CircuitParams, frame) -> Path:
    """GIF of the hand-drawn LTspice sheet, with a cursor on the imported transient."""
    import matplotlib.pyplot as plt
    from PIL import Image

    from .plots import BLUE, GOLD, GREEN, INK

    sheet = Image.open(render_path).convert("RGB")
    sheet.thumbnail((1280, 720))
    time = data["time"]
    pick = np.linspace(0, len(time) - 1, 40).astype(int)
    fig = plt.figure(figsize=(11.2, 7.4), dpi=80)
    picture = fig.add_axes((0.03, 0.36, 0.94, 0.56))
    picture.imshow(sheet)
    picture.axis("off")
    scope = fig.add_axes((0.08, 0.07, 0.78, 0.24))
    shown = time * 1e3
    scope.plot(shown, data["V(VIN)"], color=BLUE, linewidth=1.0, label="VIN")
    scope.plot(shown, data["V(OUT)"], color=GREEN, linewidth=1.15, label="OUT")
    twin = scope.twinx()
    twin.plot(shown, data["V(TMR)"], color=GOLD, linewidth=1.05)
    twin.axhline(CHIP.vtmr_gate_typ, color="#9b2c2c", linewidth=0.7, linestyle="--")
    twin.set_ylim(0, 2.2)
    twin.set_ylabel("TMR (V)", color=GOLD, fontsize=8)
    scope.set_xlim(0, float(shown[-1]))
    scope.set_ylim(-2, 100)
    scope.set_xlabel("Time (ms)")
    scope.set_ylabel("VIN, OUT (V)")
    scope.legend(frameon=False, fontsize=7, loc="upper right")
    cursor = scope.axvline(0, color=INK, linewidth=0.9)
    title = fig.suptitle("", color=INK, fontsize=11)
    trip = float(frame.attrs.get("trip", float("nan")))
    frames = []
    for index in pick:
        now = float(time[index])
        cursor.set_xdata([now * 1e3, now * 1e3])
        if now < p.surge_start:
            phase = "12 V pass-through"
        elif not np.isfinite(trip) or now < trip:
            phase = "hand-drawn 92 V step and ramp"
        else:
            phase = "timer tripped, gate off"
        amps = float(data["I(Rload)"][index])
        title.set_text(
            f"Hand-drawn LTspice sheet, imported    t = {now * 1e3:.0f} ms    {phase}    "
            f"I(load) = {0.0 if abs(amps) < 5e-3 else amps:.2f} A"
        )
        fig.canvas.draw()
        buffer = np.asarray(fig.canvas.buffer_rgba())
        frames.append(Image.fromarray(buffer[:, :, :3].copy()))
    plt.close(fig)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        dest, save_all=True, append_images=frames[1:],
        duration=120, loop=0, optimize=True,
    )
    print(f"wrote {dest.name} ({len(frames)} frames)", flush=True)
    return dest


def run_case(p: CircuitParams, folder: Path | str, figures: Path | str, force: bool = False) -> dict:
    """Import the hand-drawn sheet, solve it when the sheet or the model changed, and build the figures."""
    import hashlib

    folder = Path(folder)
    figures = Path(figures)
    folder.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    circuit = folder / "surge_stopper.bsc"
    csv_path = folder / "tran.csv"
    stamp_path = folder / "tran.sha256"
    note_path = folder / "model_swap.json"
    digest = hashlib.sha256(REFERENCE_ASC.read_bytes() + b"\n" + BEHAV_SUB.encode("utf-8")).hexdigest()
    gif = figures / "13_betterspice.gif"
    scope = figures / "13_betterspice_scope.png"
    # The notebook picture is the LTspice window of the hand-drawn sheet.
    # bspice render draws U1 as a blank SUBCKT box, and the generated
    # behavioral drawing is not this circuit.
    rendered = figures / "13_betterspice_schematic.png"
    gif_mark = figures / "13_betterspice.gif.txt"
    stale = (
        force
        or not csv_path.is_file()
        or not circuit.is_file()
        or not stamp_path.is_file()
        or stamp_path.read_text(encoding="utf-8").strip() != digest
    )
    if stale:
        note = solve_imported(folder, circuit, csv_path)
        stamp_path.write_text(digest + "\n", encoding="utf-8")
        note_path.write_text(json.dumps(note, indent=1), encoding="utf-8")
    else:
        print("BetterSPICE cache", csv_path.name, flush=True)
        note = json.loads(note_path.read_text(encoding="utf-8")) if note_path.is_file() else {
            "note": "BetterSPICE cache. See model_swap.json.",
        }
    from .artifacts import _schematic_painted, ltspice_schematic
    captured = ROOT / "results" / "figures" / "05_ltspice_schematic.png"
    if captured.is_file() and _schematic_painted(captured):
        shutil.copyfile(captured, rendered)
        sheet = rendered
        print("schematic is the LTspice window of the hand-drawn sheet")
    else:
        if rendered.is_file():
            rendered.unlink()
        sheet = ltspice_schematic(rendered, force=True)
        if sheet is None:
            print("LTspice did not draw the hand-drawn sheet. No generated schematic was substituted.")
    doc = json.loads(circuit.read_text(encoding="utf-8"))
    data = _alias_columns(load_tran(csv_path), doc)
    frame = measure(data, p)
    plot_scope(data, scope, p, frame)
    gif_ok = gif_mark.is_file() and gif_mark.read_text(encoding="utf-8").strip() == "ltspice-sheet"
    if sheet is not None and (force or not gif.is_file() or not gif_ok):
        animate_imported(sheet, data, gif, p, frame)
        gif_mark.write_text("ltspice-sheet\n", encoding="utf-8")
    return {
        "circuit": circuit,
        "csv": csv_path,
        "render": rendered,
        "scope": scope,
        "gif": gif,
        "table": frame,
        "note": note.get("note", ""),
    }
