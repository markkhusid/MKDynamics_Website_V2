"""Annotated figures. Each function writes a PNG and returns its path."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

# A notebook that already imported pyplot keeps its backend. Headless runs use Agg.
if "matplotlib.pyplot" not in sys.modules and not os.environ.get("DISPLAY"):
    matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#1c2833"
BLUE = "#1f4e79"
CLAY = "#b85c38"
GREEN = "#2f6f4e"
RED = "#9b2c2c"
GOLD = "#8a6a2f"
GRID = "#d5d8dc"
BAND = "#f4e8d0"


def _style(ax) -> None:
    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(INK)
    ax.spines["bottom"].set_color(INK)
    ax.tick_params(colors=INK, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.xaxis.label.set_color(INK)
    ax.yaxis.label.set_color(INK)
    ax.title.set_color(INK)


def save(fig, path: Path | str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def show(path: Path | str) -> Path:
    """Put the PNG into the notebook output."""
    path = Path(path)
    from IPython.display import Image, display
    display(Image(filename=str(path)))
    return path


def _stride(time: np.ndarray, *series: np.ndarray, limit: int = 6000):
    step = max(1, len(time) // limit)
    return (time[::step],) + tuple(values[::step] for values in series)


def plot_mc(samples: pd.DataFrame, column: str, path: Path | str, xlabel: str, title: str,
            reference: float | None = None, reference_label: str | None = None) -> Path:
    values = samples[column].replace([np.inf, -np.inf], np.nan).dropna()
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.hist(values, bins=30, color=BLUE, edgecolor="white")
    median = float(values.median())
    ax.axvline(median, color=CLAY, linewidth=1.6)
    ax.annotate(f"median {median:.4g}", xy=(median, ax.get_ylim()[1] * 0.92),
                xytext=(6, 0), textcoords="offset points", color=CLAY, fontsize=9)
    if reference is not None:
        ax.axvline(reference, color=RED, linewidth=1.4, linestyle="--")
        ax.annotate(reference_label or f"{reference:.4g}", xy=(reference, ax.get_ylim()[1] * 0.72),
                    xytext=(6, 0), textcoords="offset points", color=RED, fontsize=9)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Draws")
    ax.set_title(title)
    _style(ax)
    return save(fig, path)


def plot_tornado(sens: pd.DataFrame, metric: str, path: Path | str, title: str, unit: str, scale: float = 1.0) -> Path:
    part = sens[sens.metric == metric].sort_values("span")
    nominal = float(part.nominal.iloc[0]) * scale
    low = part.low.to_numpy() * scale - nominal
    high = part.high.to_numpy() * scale - nominal
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    y = np.arange(len(part))
    ax.barh(y, np.minimum(low, 0), color=BLUE, label="Low tolerance")
    ax.barh(y, np.maximum(high, 0), color=CLAY, label="High tolerance")
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.set_yticks(y, part.parameter)
    ax.set_xlabel(f"Change from nominal ({unit})")
    ax.set_title(f"{title}\nnominal {nominal:.4g} {unit}")
    ax.legend(frameon=False, fontsize=8)
    _style(ax)
    return save(fig, path)


def plot_power(table: pd.DataFrame, path: Path | str) -> Path:
    """Rated parts only, so the 92 V Q1 surge does not flatten the R9 fail."""
    rated = table[table.limit_W.notna()].copy()
    surge = table[(table.ref == "Q1") & table.case.str.contains("92")]
    surge_w = float(surge.P_W.iloc[0]) if len(surge) else float("nan")
    labels = (rated.ref + "  " + rated.case).tolist()
    power = rated.P_W.to_numpy()
    limits = rated.limit_W.to_numpy()
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    y = np.arange(len(labels))
    colors = [RED if pwr > lim else BLUE for pwr, lim in zip(power, limits)]
    ax.barh(y, power, color=colors)
    for i, (pwr, lim) in enumerate(zip(power, limits)):
        ax.plot([lim, lim], [i - 0.35, i + 0.35], color=GOLD, linewidth=2)
        ax.annotate(f"{pwr:.3g} W  limit {lim:.3g} W", xy=(max(pwr, lim), i), xytext=(4, 0),
                    textcoords="offset points", color=INK, fontsize=8, va="center")
    ax.set_yticks(y, labels, fontsize=8)
    ax.set_xlabel("Dissipation (W)")
    ax.set_title(
        f"Derated ratings. Red is over the gold limit.\n"
        f"Q1 at 92 V is {surge_w:.0f} W and is a GAP: no SOA number, so it is not on this axis."
    )
    _style(ax)
    return save(fig, path)


def plot_supply(budget: pd.DataFrame, path: Path | str) -> Path:
    low = budget[budget.case.str.startswith("12 V")]
    high = budget[budget.case.str.startswith("92 V")]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0))
    for ax, part, title in (
        (axes[0], low, "12 V, while conducting"),
        (axes[1], high, "92 V, while the gate is up"),
    ):
        x = np.arange(len(part))
        width = 0.25
        ax.bar(x - width, part.p_in_W, width, color=INK, label="Input")
        ax.bar(x, part.p_load_W, width, color=BLUE, label="Load")
        ax.bar(x + width, part.p_q1_W, width, color=CLAY, label="Q1")
        ax.set_xticks(x, part.case, rotation=15, ha="right", fontsize=8)
        ax.set_ylabel("Power (W)")
        ax.set_title(title)
        _style(ax)
    axes[1].legend(frameon=False, fontsize=8)
    fig.suptitle("Supply budget. The 92 V, 4 Ω bar is the current-limit interval, not a one-second average.", color=INK)
    return save(fig, path)


def plot_corners(corners: pd.DataFrame, path: Path | str) -> Path:
    labels = [name.split("(")[0].strip() for name in corners.corner]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2))
    y = np.arange(len(labels))
    axes[0].barh(y, corners.vreg, color=BLUE)
    nominal_v = float(corners.vreg.iloc[0])
    axes[0].axvline(nominal_v, color=CLAY, linewidth=1.2)
    axes[0].set_yticks(y, labels, fontsize=8)
    axes[0].set_xlabel("VREG (V)")
    axes[0].set_title(f"Clamp voltage\nnominal {nominal_v:.2f} V")
    fault_ms = corners.t_fault_92 * 1e3
    axes[1].barh(y, fault_ms, color=BLUE)
    axes[1].axvline(150, color=RED, linewidth=1.3, linestyle="--")
    axes[1].annotate("150 ms pulse", xy=(150, len(labels) - 0.6), xytext=(4, 0),
                     textcoords="offset points", color=RED, fontsize=8)
    axes[1].set_xlabel("92 V, 4 Ω fault time (ms)")
    axes[1].set_title("A bar shorter than 150 ms turns HGATE off during the surge")
    axes[1].set_yticks(y, [])
    for ax in axes:
        _style(ax)
    return save(fig, path)


def plot_temperature(frame: pd.DataFrame, path: Path | str) -> Path:
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7.6, 5.0))
    axes[0].plot(frame.temp_c, frame.i_12, color=BLUE, linewidth=1.8)
    axes[0].scatter([25], [frame.loc[(frame.temp_c - 25).abs().idxmin(), "i_12"]], color=CLAY, zorder=3)
    axes[0].annotate("25 °C", xy=(25, frame.loc[(frame.temp_c - 25).abs().idxmin(), "i_12"]),
                     xytext=(8, 8), textcoords="offset points", color=CLAY, fontsize=9)
    axes[0].set_ylabel("12 V current (A)")
    axes[0].set_title("Pass current moves with resistor tempco and RDS(on)")
    axes[1].plot(frame.temp_c, frame.t_fault_92 * 1e3, color=BLUE, linewidth=1.8)
    axes[1].axhline(150, color=RED, linestyle="--", linewidth=1.1)
    axes[1].annotate("150 ms pulse", xy=(frame.temp_c.iloc[-1], 150),
                     xytext=(-70, 8), textcoords="offset points", color=RED, fontsize=8)
    axes[1].set_ylabel("92 V fault time (ms)")
    axes[1].set_xlabel("Temperature (°C)")
    axes[1].set_title("Q1 RDS uses an assumed 2.0× rise at 150 °C. The IC boxes are not given a second slope.")
    for ax in axes:
        _style(ax)
    return save(fig, path)


def plot_waveform(frame: pd.DataFrame, path: Path | str, surge_start: float, surge_end: float,
                  t_fault: float, lt_time: np.ndarray | None = None, lt_vout: np.ndarray | None = None,
                  lt_vin: np.ndarray | None = None, lt_tmr: np.ndarray | None = None) -> Path:
    """Analytical rectangle against the hand-drawn LTspice ramp, 0–400 ms.

    The closed form holds 92 V from 100 ms to 250 ms. The LTspice sheet steps
    to 92 V and ramps back to 12 V over the next 250 ms. Both are drawn.
    """
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(8.6, 7.4))
    ms = np.asarray(frame.t_s, dtype=float) * 1e3
    analytical_ms = (surge_start + t_fault) * 1e3
    rows = (
        (axes[0], np.asarray(frame.vin, dtype=float), lt_vin, "VIN (V)"),
        (axes[1], np.asarray(frame.vout, dtype=float), lt_vout, "VOUT (V)"),
        (axes[2], np.asarray(frame.v_tmr, dtype=float), lt_tmr, "TMR (V)"),
    )
    for ax, analytical, spice, label in rows:
        ax.plot(ms, analytical, color=BLUE, linewidth=1.6, label="Analytical rectangle")
        ax.axvspan(surge_start * 1e3, surge_end * 1e3, color=BAND, zorder=0)
        ax.axvline(analytical_ms, color=RED, linestyle="--", linewidth=1.0)
        if lt_time is not None and spice is not None:
            shown, values = _stride(np.abs(np.asarray(lt_time, dtype=float)) * 1e3,
                                    np.asarray(spice, dtype=float), limit=2500)
            ax.plot(shown, values, color=GREEN, linewidth=1.25, label="LTspice ramp")
        ax.set_ylabel(label)
        _style(ax)
    axes[0].legend(frameon=False, fontsize=8, loc="upper right")
    axes[0].annotate("flat 92 V", xy=(surge_start * 1e3 + 8, 78), color=BLUE, fontsize=8)
    axes[1].annotate(
        f"analytical off {analytical_ms:.0f} ms",
        xy=(analytical_ms, 12), xytext=(6, 0), textcoords="offset points", color=RED, fontsize=8,
    )
    axes[2].axhline(1.35, color=GOLD, linewidth=0.9)
    axes[2].annotate("1.35 V", xy=(15, 1.42), color=GOLD, fontsize=8)
    axes[2].set_xlabel("Time (ms)")
    axes[2].set_xlim(0, 400)
    axes[0].set_title(
        "4 Ω waveform, first 400 ms\n"
        "Blue holds 92 V for 150 ms. Green is the hand-drawn sheet: a step, then a 250 ms ramp."
    )
    return save(fig, path)


def plot_ngspice(wave: pd.DataFrame, path: Path | str, t_cross: float, v_fb: float) -> Path:
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(7.8, 6.0))
    axes[0].plot(wave.t_s, wave.vout, color=GREEN, linewidth=1.6)
    axes[0].set_ylabel("V(OUT) (V)")
    axes[0].set_title("ngspice behavioral check. OUT is held at the analytical clamp.\nThis is not the current-limit waveform.")
    axes[1].plot(wave.t_s, wave.vfb, color=GREEN, linewidth=1.6, label="ngspice")
    axes[1].axhline(v_fb, color=BLUE, linestyle="--", linewidth=1.1, label="analytical servo")
    axes[1].set_ylabel("V(FB) (V)")
    axes[1].legend(frameon=False, fontsize=8)
    axes[2].plot(wave.t_s, wave.vtmr, color=GREEN, linewidth=1.6, label="ngspice")
    axes[2].axhline(1.35, color=GOLD, linewidth=1.0)
    axes[2].axvline(t_cross, color=RED, linestyle="--", linewidth=1.1)
    axes[2].annotate(f"t_cross {t_cross * 1e3:.2f} ms", xy=(t_cross, 1.35),
                     xytext=(6, -12), textcoords="offset points", color=RED, fontsize=8)
    axes[2].set_ylabel("V(TMR) (V)")
    axes[2].set_xlabel("Time (s)")
    for ax in axes:
        _style(ax)
    return save(fig, path)


def _at(time: np.ndarray, values: np.ndarray, when: float) -> float:
    return float(values[np.argmin(np.abs(time - when))])


def _gate_off_s(time: np.ndarray, vout: np.ndarray, after: float = 0.11, level: float = 5.0) -> float:
    """First time after the surge step when VOUT has fallen below `level`."""
    hit = np.where((time > after) & (vout < level))[0]
    if len(hit) == 0:
        return float("nan")
    return float(time[hit[0]])


def plot_ltspice_nominal(time, vin, vout, current, tmr, path: Path | str,
                         surge_start: float, surge_end: float, t_fault: float) -> Path:
    time = np.asarray(time, dtype=float)
    vin, vout, current, tmr = (np.asarray(v, dtype=float) for v in (vin, vout, current, tmr))
    shown, vin_s, vout_s, i_s, tmr_s = _stride(time * 1e3, vin, vout, current, tmr)
    v_pass, i_pass = _at(time, vout, 0.05), _at(time, current, 0.05)
    v_lim, i_lim = _at(time, vout, 0.13), _at(time, current, 0.13)
    off_ms = _gate_off_s(time, vout) * 1e3
    analytical_ms = (surge_start + t_fault) * 1e3
    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(8.6, 7.8))
    rows = (
        (axes[0], vin_s, "VIN (V)", BLUE),
        (axes[1], vout_s, "VOUT (V)", GREEN),
        (axes[2], i_s, "I(Rload) (A)", CLAY),
        (axes[3], tmr_s, "V(TMR) (V)", GOLD),
    )
    for ax, values, label, color in rows:
        ax.plot(shown, values, color=color, linewidth=1.45)
        ax.axvspan(40, 90, color="#d6e2f0", zorder=0)
        ax.axvspan(100, off_ms, color=BAND, zorder=0)
        ax.axvline(analytical_ms, color=RED, linestyle="--", linewidth=1.0)
        ax.axvline(off_ms, color=INK, linestyle=":", linewidth=1.0)
        ax.set_ylabel(label)
        _style(ax)
    axes[0].annotate("12 V pass", xy=(48, 4), color=BLUE, fontsize=8)
    axes[0].annotate("step, then 250 ms ramp", xy=(108, 78), color=BLUE, fontsize=8)
    axes[1].annotate(f"{v_pass:.2f} V", xy=(48, v_pass - 3.2), color=GREEN, fontsize=8)
    axes[1].annotate(f"limit {v_lim:.2f} V", xy=(112, v_lim + 0.6), color=GREEN, fontsize=8)
    axes[1].annotate(
        f"off {off_ms:.0f} ms\nanalytical {analytical_ms:.0f} ms",
        xy=(off_ms, 8), xytext=(6, 0), textcoords="offset points", color=INK, fontsize=8,
    )
    axes[2].annotate(f"{i_pass:.2f} A", xy=(48, i_pass + 0.25), color=CLAY, fontsize=8)
    axes[2].annotate(f"{i_lim:.2f} A", xy=(112, i_lim + 0.15), color=CLAY, fontsize=8)
    axes[3].axhline(1.35, color=RED, linewidth=0.8)
    axes[3].annotate("1.35 V", xy=(20, 1.42), color=RED, fontsize=8)
    axes[3].set_xlabel("Time (ms)")
    axes[3].set_xlim(0, max(400.0, (surge_end + 0.15) * 1e3))
    axes[0].set_title(
        "LTspice nominal, LTC4364-2 macromodel, 4 Ω\n"
        f"Pass {v_pass:.2f} V at {i_pass:.2f} A. "
        f"Current limit {v_lim:.2f} V at {i_lim:.2f} A until {off_ms:.0f} ms."
    )
    return save(fig, path)


def plot_ltspice_wc(traces: dict[str, tuple[np.ndarray, np.ndarray]], path: Path | str,
                    t_fault: float, surge_start: float) -> Path:
    """VOUT for the corners that move, and the turn-off time of every corner.

    On this 4 Ω load the macromodel is in current limit. The FB divider and
    the UV/OV divider do not move VOUT, so they are one trace, not eight copies.
    """
    parsed = []
    for label, (time, vout) in traces.items():
        time = np.abs(np.asarray(time, dtype=float))
        vout = np.asarray(vout, dtype=float)
        parsed.append((label, time, vout, _gate_off_s(time, vout)))
    moving = [row for row in parsed if "C2" in row[0] or "R3" in row[0]]
    still = [row for row in parsed if row not in moving]
    fig, axes = plt.subplots(
        2, 1, figsize=(8.8, 7.6), gridspec_kw={"height_ratios": [1.45, 1]},
    )
    fig.subplots_adjust(hspace=0.55, right=0.68)
    ax = axes[0]
    if still:
        label, time, vout, _off = still[0]
        tt, vv = _stride(time * 1e3, vout, limit=2000)
        ax.plot(tt, vv, color="#8aa0b2", linewidth=2.0, label="FB, UV, and OV corners")
    palette = (
        ("C2 min", BLUE),
        ("C2 max", CLAY),
        ("R3 max", GREEN),
        ("R3 min", RED),
    )
    for label, time, vout, off in moving:
        color = next((tone for key, tone in palette if key in label), INK)
        tt, vv = _stride(time * 1e3, vout, limit=2000)
        ax.plot(tt, vv, color=color, linewidth=1.45, label=f"{label}  ({off * 1e3:.0f} ms)")
    analytical_ms = (surge_start + t_fault) * 1e3
    ax.axvline(analytical_ms, color=RED, linestyle="--", linewidth=1.0)
    ax.annotate("analytical off", xy=(analytical_ms, 22), xytext=(4, 0),
                textcoords="offset points", color=RED, fontsize=8)
    ax.set_xlim(90, 200)
    ax.set_ylim(-1, 26)
    ax.set_ylabel("V(OUT) (V)")
    ax.set_xlabel("Time (ms)")
    ax.set_title(
        "LTspice corners on the 4 Ω surge\n"
        "FB and the UV/OV window do not move this waveform. C2 moves the turn-off. R3 moves the clamp."
    )
    r3_levels = [_at(time, vout, 0.13) for label, time, vout, _off in moving if "R3" in label]
    if r3_levels:
        ax.annotate(
            f"R3 clamp {min(r3_levels):.2f}–{max(r3_levels):.2f} V",
            xy=(118, 22.2), color=GREEN, fontsize=8,
        )
    ax.legend(frameon=False, fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, 0.35))
    _style(ax)
    order = sorted(parsed, key=lambda row: row[3])
    labels = [row[0] for row in order]
    offs = [row[3] * 1e3 for row in order]
    colors = [BLUE if "C2" in name else GREEN if "R3" in name else "#8aa0b2" for name in labels]
    bars = axes[1]
    y = np.arange(len(labels))
    bars.barh(y, offs, color=colors)
    bars.axvline(analytical_ms, color=RED, linestyle="--", linewidth=1.0)
    bars.set_yticks(y, labels, fontsize=8)
    bars.set_xlabel("Time VOUT falls (ms)")
    bars.set_xlim(140, 180)
    bars.set_title("C2 moves the turn-off. R3 moves the clamp voltage in the plot above.")
    _style(bars)
    return save(fig, path)


def plot_ltspice_mc(bundle: list[tuple[np.ndarray, np.ndarray]], nominal: tuple[np.ndarray, np.ndarray],
                    meas: pd.DataFrame, path: Path | str) -> Path:
    """Twenty VOUT traces and the time each one falls.

    `meas` is the log table. The fall time is read from the waveform, because
    the 120–200 ms average mixes the 20 V plateau with the off interval.
    """
    del meas
    fig = plt.figure(figsize=(10.4, 4.8))
    wave = fig.add_axes((0.07, 0.14, 0.58, 0.72))
    strips = fig.add_axes((0.74, 0.14, 0.22, 0.72))
    offs = []
    for time, vout in bundle:
        time = np.abs(np.asarray(time, dtype=float))
        vout = np.asarray(vout, dtype=float)
        tt, vv = _stride(time * 1e3, vout, limit=1500)
        wave.plot(tt, vv, color="#b7c4ce", linewidth=0.7)
        offs.append(_gate_off_s(time, vout) * 1e3)
    nom_t = np.abs(np.asarray(nominal[0], dtype=float))
    nom_v = np.asarray(nominal[1], dtype=float)
    tt, vv = _stride(nom_t * 1e3, nom_v, limit=2500)
    nom_off = _gate_off_s(nom_t, nom_v) * 1e3
    wave.plot(tt, vv, color=GREEN, linewidth=1.7, label=f"Nominal, off {nom_off:.0f} ms")
    wave.set_xlim(90, 200)
    wave.set_ylim(-1, 26)
    wave.set_xlabel("Time (ms)")
    wave.set_ylabel("V(OUT) (V)")
    wave.set_title("20 Monte Carlo draws. The spread is when the output falls.")
    wave.legend(frameon=False, fontsize=8)
    _style(wave)
    offs_arr = np.asarray(offs, dtype=float)
    strips.scatter(np.zeros(len(offs_arr)), offs_arr, color=BLUE, s=22, zorder=3)
    strips.scatter([0], [float(np.median(offs_arr))], color=CLAY, s=42, zorder=4)
    strips.axhline(nom_off, color=GREEN, linewidth=1.0)
    strips.set_xlim(-0.6, 0.6)
    strips.set_xticks([])
    low = float(np.nanmin(offs_arr))
    high = float(np.nanmax(offs_arr))
    strips.set_ylim(low - 4, high + 4)
    strips.set_ylabel("Time VOUT falls (ms)")
    strips.set_title(f"20 fall times\n{low:.0f}–{high:.0f} ms\nclay is the median")
    _style(strips)
    return save(fig, path)


def plot_faults(names: list[str], fault_ms: list[float], path: Path | str, holdup_ms: float) -> Path:
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    y = np.arange(len(names))
    colors = [RED if value < 150 else BLUE for value in fault_ms]
    ax.barh(y, fault_ms, color=colors)
    ax.axvline(150, color=INK, linestyle="--", linewidth=1.1)
    ax.annotate("150 ms pulse", xy=(150, len(names) - 0.7), xytext=(6, 0),
                textcoords="offset points", color=INK, fontsize=8)
    ax.set_yticks(y, names, fontsize=8)
    ax.set_xlabel("Fault time (ms)")
    ax.set_title(f"Red bars turn off during the pulse. Hold-up of the 22 µF load to 6 V is {holdup_ms:.2f} ms.")
    _style(ax)
    return save(fig, path)


def plot_junction(labels: list[str], tab_c: list[float], junction_c: list[float], path: Path | str,
                  limits: list[float]) -> Path:
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = np.arange(len(labels))
    width = 0.36
    ax.bar(x - width / 2, tab_c, width, color=BLUE, label="Tab solid")
    ax.bar(x + width / 2, junction_c, width, color=CLAY, label="Tab + RθJC·P")
    for i, (tj, limit) in enumerate(zip(junction_c, limits)):
        ax.annotate(f"{tj:.1f} °C\nlimit {limit:.0f} °C", xy=(x[i] + width / 2, tj),
                    xytext=(0, 6), textcoords="offset points", ha="center", color=INK, fontsize=8)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Temperature (°C)")
    ax.set_ylim(0, max(junction_c) + 18)
    ax.set_title("12 V conduction only. The limit is Tjmax, drawn as a number because it is far above this scale.")
    ax.legend(frameon=False, fontsize=8)
    _style(ax)
    return save(fig, path)
