"""Transient heat on the saved KiTherm mesh, solved with Elmer.

The mesh is the baseline gmsh mesh already on disk. gmsh is not asked to
mesh again, and the steady KiTherm result is not re-solved. The initial
field is that steady 12 V temperature. Q1 and Q2 then follow the LTspice
power. The package is not a separate die, so a peak here is a package
temperature.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np

from .ltspice_io import read_raw
from .thermal_view import K0, MESH, _vtu_temperature, load_baseline, render_isometric

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "thermal" / "transient"
ELMER = Path.home() / ".local" / "elmer" / "elmerfem-26.2.1-linux-x86_64"
RAW = ROOT / "results" / "ltspice_preview" / "surge_nom.raw"
STEADY = ROOT / "thermal" / "thermal_sim" / "baseline" / "case.json"
SUMMARY = ROOT / "results" / "kitherm" / "transient_summary.json"

# Published bulk values used because the steady deck has density 1 and no heat capacity.
# Copper and C194 leadframe, FR4, SAC305-type solder, epoxy mold compound.
_COPPER = (8960.0, 385.0)
_FR4 = (1900.0, 1200.0)
_SOLDER = (7370.0, 232.0)
_MOLD = (1900.0, 1000.0)

# (step size in seconds, number of steps, write a field every this many steps)
_PHASES = (
    (0.02, 5, 5),
    (0.005, 16, 1),
    (0.02, 11, 2),
    (0.10, 18, 2),
)


def material(name: str, conductivity: float) -> tuple[float, float]:
    """Density (kg/m³) and specific heat (J/kg·K) for one mesh body."""
    if name.startswith("diel_"):
        return _FR4
    if name.startswith("att_"):
        return _SOLDER
    if name.startswith("via"):
        fraction = min(float(conductivity) / 398.0, 1.0)
        return (_COPPER[0] * fraction, _COPPER[1])
    if name.startswith("cu_") or name.endswith(("_s2", "_s3", "_s5")):
        return _COPPER
    if name.endswith(("_s1", "_s4")):
        return _MOLD
    raise KeyError(name)


def load_power() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Time (s), Q1 watts, Q2 watts from the saved nominal raw file."""
    raw = read_raw(RAW)
    time = np.asarray(raw["time"], dtype=float)
    q1 = (raw["V(in)"] - raw["V(n001)"]) * raw["Id(Q1)"]
    q2 = (raw["V(n002)"] - raw["V(n001)"]) * raw["Id(Q2)"]
    return time, np.maximum(q1, 0.0), np.maximum(q2, 0.0)


def _table(time: np.ndarray, power: np.ndarray, steady: float, generation: float) -> str:
    """Elmer piecewise table of W/m³. After the raw file the gate is off, so the power is zero."""
    picks = np.unique(np.concatenate([
        np.linspace(0.0, 0.20, 81),
        np.linspace(0.22, 1.0, 40),
        np.array([1.2, 1.6, 2.2]),
    ]))
    lines = []
    for stamp in picks:
        if stamp <= time[-1]:
            watts = float(np.interp(stamp, time, power))
        else:
            watts = 0.0
        lines.append(f"    {stamp:.6g} {generation * watts / steady:.8e}")
    return "\n".join(lines)


def write_mesh() -> None:
    """Elmer mesh files. Node and element numbers are 1-based. Parent 0 means none."""
    mesh = np.load(MESH / "mesh.npz")
    names = json.loads(str(mesh["names"]))
    out = CASE / "mesh"
    out.mkdir(parents=True, exist_ok=True)
    nodes = np.asarray(mesh["X"])
    bulk = np.asarray(mesh["bulk"])
    body = np.asarray(mesh["body"])
    bound = np.asarray(mesh["bnd"])
    bound_id = np.asarray(mesh["bnd_id"])
    parents = np.asarray(mesh["parents"])
    count_nodes, count_bulk, count_bound = len(nodes), len(bulk), len(bound)
    header = (
        f"{count_nodes} {count_bulk} {count_bound}\n2\n"
        f"{int(mesh['bnd_t'])} {count_bound}\n{int(mesh['bulk_t'])} {count_bulk}\n"
    )
    (out / "mesh.header").write_text(header)
    with (out / "mesh.nodes").open("w", encoding="utf-8") as handle:
        stacked = np.column_stack([np.arange(1, count_nodes + 1), -np.ones(count_nodes), nodes])
        np.savetxt(handle, stacked, fmt=["%d", "%d", "%.8g", "%.8g", "%.8g"])
    with (out / "mesh.elements").open("w", encoding="utf-8") as handle:
        stacked = np.column_stack([
            np.arange(1, count_bulk + 1), body, np.full(count_bulk, int(mesh["bulk_t"])), bulk + 1,
        ])
        np.savetxt(handle, stacked, fmt="%d")
    with (out / "mesh.boundary").open("w", encoding="utf-8") as handle:
        stacked = np.column_stack([
            np.arange(1, count_bound + 1), bound_id, parents,
            np.full(count_bound, int(mesh["bnd_t"])), bound + 1,
        ])
        np.savetxt(handle, stacked, fmt="%d")
    name_lines = ["! ----- names for bodies -----"]
    name_lines += [f"$ {key} = {value}" for key, value in names["bodies"].items()]
    name_lines += ["! ----- names for boundaries -----"]
    name_lines += [f"$ {key} = {value}" for key, value in names["boundaries"].items()]
    (out / "mesh.names").write_text("\n".join(name_lines) + "\n")


def write_restart(kelvin: np.ndarray) -> None:
    count = len(kelvin)
    head = [
        " ASCII 3",
        "!File started at: surge stopper, steady 12 V field",
        " Degrees of freedom: ",
        f"temperature              : {count:8d} {count:8d}   1 : heat equation",
        " Total DOFs:            1",
        f" Number Of Nodes: {count:12d}",
        "Time:       1      1  0.00000000E+000",
        "temperature",
        f"Perm: {count:12d} {count:12d}",
    ]
    perm = "\n".join(f"{i:11d} {i:10d}" for i in range(1, count + 1))
    values = "\n".join(f"{float(v):.8e}" for v in kelvin)
    text = "\n".join(head) + "\n" + perm + "\n" + values + "\n"
    (CASE / "mesh" / "init.result").write_text(text)


def write_sif() -> None:
    steady = json.loads(STEADY.read_text(encoding="utf-8"))
    names = json.loads(str(np.load(MESH / "mesh.npz")["names"]))
    bodies = names["bodies"]
    bounds = names["boundaries"]
    time, q1, q2 = load_power()
    heat = steady["heat_sources"]
    lines = [
        "Check Keywords Warn",
        "",
        "Header",
        '  Mesh DB "." "mesh"',
        "End",
        "",
        "Simulation",
        "  Coordinate System = Cartesian",
        "  Coordinate Scaling = Real 0.001",
        "  Simulation Type = Transient",
        "  Timestepping Method = BDF",
        "  BDF Order = 1",
        f"  Timestep Intervals({len(_PHASES)}) = " + " ".join(str(count) for _, count, _ in _PHASES),
        f"  Timestep Sizes({len(_PHASES)}) = " + " ".join(f"{step:.6g}" for step, _, _ in _PHASES),
        f"  Output Intervals({len(_PHASES)}) = " + " ".join(str(every) for _, _, every in _PHASES),
        "  Restart File = \"init.result\"",
        "  Restart Position = 0",
        "  Max Output Level = 4",
        "End",
        "",
        "Constants",
        "  Stefan Boltzmann = Real 5.670374e-08",
        "End",
        "",
        "Initial Condition 1",
        f"  Temperature = Real {25.0 + K0}",
        "End",
        "",
        "Equation 1",
        "  Active Solvers(1) = 1",
        "End",
        "",
    ]
    for name, body in sorted(bodies.items(), key=lambda item: item[1]):
        conductivity = float(steady["conductivity"][name])
        density, specific = material(name, conductivity)
        # This HeatSolver uses Heat Capacity as the volumetric value when Density
        # is left at 1. Density * specific heat is that value either way.
        lines += [
            f"Material {body}",
            f'  Name = "{name}"',
            f"  Heat Conductivity = Real {conductivity:.6g}",
            "  Density = Real 1",
            f"  Heat Capacity = Real {density * specific:.8g}",
            "End",
            "",
            f"Body {body}",
            f'  Name = "{name}"',
            f"  Target Bodies(1) = {body}",
            "  Equation = 1",
            f"  Material = {body}",
            "  Initial Condition = 1",
        ]
        if name in heat:
            watts = q1 if name.startswith("src_Q1") else q2
            table = _table(time, watts, heat[name]["power"], heat[name]["q_W_m3"])
            lines.append(f"  Body Force = {1 if name.startswith('src_Q1') else 2}")
        lines += ["End", ""]
    lines += [
        "Body Force 1",
        '  Name = "Q1"',
        "  Heat Source = Variable Time",
        "  Real",
        _table(time, q1, heat["src_Q1_s1"]["power"], heat["src_Q1_s1"]["q_W_m3"]),
        "End",
        "End",
        "",
        "Body Force 2",
        '  Name = "Q2"',
        "  Heat Source = Variable Time",
        "  Real",
        _table(time, q2, heat["src_Q2_s1"]["power"], heat["src_Q2_s1"]["q_W_m3"]),
        "End",
        "End",
        "",
    ]
    cool = {
        "bottom_bare": 8.05, "bottom_cu": 8.05, "bottom_bare_open": 8.05, "bottom_cu_open": 8.05,
    }
    number = 0
    for name, bid in sorted(bounds.items(), key=lambda item: item[1]):
        number += 1
        film = cool.get(name, 16.09)
        lines += [
            f"Boundary Condition {number}",
            f'  Name = "{name}"',
            f"  Target Boundaries(1) = {bid}",
            f"  Heat Transfer Coefficient = Real {film}",
            f"  External Temperature = Real {25.0 + K0}",
            '  Radiation = String "Idealized"',
            "  Emissivity = Real 0.9",
            f"  Radiation External Temperature = Real {25.0 + K0}",
            "End",
            "",
        ]
    lines += [
        "Solver 1",
        '  Equation = "Heat Equation"',
        '  Procedure = "HeatSolve" "HeatSolver"',
        '  Variable = "Temperature"',
        "  Variable Dofs = 1",
        "  Stabilize = Logical True",
        "  Linear System Solver = Direct",
        "  Linear System Direct Method = Umfpack",
        "  Linear System Residual Output = 10",
        "  Nonlinear System Max Iterations = 4",
        "  Nonlinear System Convergence Tolerance = 1.0e-3",
        "  Nonlinear System Relaxation Factor = 0.7",
        "End",
        "",
        "Solver 2",
        '  Exec Solver = "After Timestep"',
        '  Equation = "SaveScalars"',
        '  Procedure = "SaveData" "SaveScalars"',
        '  Filename = "scalars.dat"',
        '  Variable 1 = "Temperature"',
        '  Operator 1 = "max"',
        '  Variable 2 = "Temperature"',
        '  Operator 2 = "min"',
        "End",
        "",
        "Solver 3",
        '  Exec Solver = "After Timestep"',
        '  Equation = "ResultOutput"',
        '  Procedure = "ResultOutputSolve" "ResultOutputSolver"',
        '  Output File Name = "case"',
        "  Vtu Format = Logical True",
        "  Ascii Output = Logical True",
        "  Save Geometry Ids = Logical True",
        "End",
        "",
    ]
    (CASE / "case.sif").write_text("\n".join(lines))
    (CASE / "ELMERSOLVER_STARTINFO").write_text("case.sif\n")


def _elmer_env() -> dict[str, str]:
    env = os.environ.copy()
    env["ELMER_HOME"] = str(ELMER)
    env["PATH"] = str(ELMER / "bin") + os.pathsep + env.get("PATH", "")
    env.setdefault("OMP_NUM_THREADS", "4")
    return env


def solve(force: bool = False) -> dict:
    """Run the transient if the summary is older than the raw file. Returns the summary."""
    if (
        not force
        and SUMMARY.is_file()
        and SUMMARY.stat().st_mtime >= RAW.stat().st_mtime
    ):
        print("transient thermal cache")
        return json.loads(SUMMARY.read_text(encoding="utf-8"))
    if not (ELMER / "bin" / "ElmerSolver").is_file():
        print(f"ElmerSolver is not at {ELMER}. The transient was not run.")
        return {"ran": False, "reason": "ElmerSolver is not installed"}
    if CASE.exists():
        shutil.rmtree(CASE)
    CASE.mkdir(parents=True)
    print("writing the Elmer mesh from the saved baseline mesh")
    write_mesh()
    nodes, _, celsius = load_baseline()
    if len(nodes) != len(celsius):
        raise RuntimeError("temperature and mesh node counts differ")
    write_restart(celsius + K0)
    write_sif()
    print("ElmerSolver transient, baseline mesh, LTspice Q1 and Q2 power")
    log_path = CASE / "solver.log"
    with log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.run(
            [str(ELMER / "bin" / "ElmerSolver"), "case.sif"],
            cwd=CASE, env=_elmer_env(), stdout=log, stderr=subprocess.STDOUT,
        )
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if proc.returncode != 0 or "ALL DONE" not in text:
        tail = "\n".join(text.splitlines()[-30:])
        print(f"Elmer did not finish.\n{tail}")
        return {"ran": False, "reason": "ElmerSolver did not finish", "log": str(log_path)}
    summary = _summarize()
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(
        f"transient peak {summary['q1_peak_C']:.1f} C at {summary['q1_peak_s'] * 1e3:.0f} ms, "
        f"start {summary['q1_start_C']:.1f} C"
    )
    return summary


def _body_nodes(body_id: int) -> np.ndarray:
    mesh = np.load(MESH / "mesh.npz")
    pick = np.asarray(mesh["body"]) == body_id
    return np.unique(np.asarray(mesh["bulk"])[pick])


def _output_times() -> list[float]:
    """Simulation time of each timestep. ResultOutput runs after every step."""
    clock = 0.0
    stamps = []
    for step, count, _every in _PHASES:
        for _index in range(count):
            clock += step
            stamps.append(round(clock, 6))
    return stamps


def _summarize() -> dict:
    q1_nodes = _body_nodes(13)
    q2_nodes = _body_nodes(18)
    fields = sorted((CASE / "mesh").glob("case_t*.vtu"))
    stamps = _output_times()
    if len(fields) != len(stamps):
        stamps = [float("nan")] * len(fields)
    rows = []
    for path, stamp in zip(fields, stamps):
        values = _vtu_temperature(path, int(np.load(MESH / "mesh.npz")["X"].shape[0]))
        rows.append({
            "time_s": stamp,
            "q1_max_C": float(values[q1_nodes].max()),
            "q2_max_C": float(values[q2_nodes].max()),
            "board_max_C": float(values.max()),
            "vtu": path.name,
        })
    rows.sort(key=lambda row: row["time_s"])
    peak = max(rows, key=lambda row: row["q1_max_C"])
    return {
        "ran": True,
        "engine": "ElmerSolver 26.2",
        "mesh_nodes": int(np.load(MESH / "mesh.npz")["X"].shape[0]),
        "q1_start_C": rows[0]["q1_max_C"],
        "q1_peak_C": peak["q1_max_C"],
        "q1_peak_s": peak["time_s"],
        "q2_peak_C": max(row["q2_max_C"] for row in rows),
        "end_C": rows[-1]["q1_max_C"],
        "samples": rows,
        "note": (
            "Package temperature on the KiTherm solid that carries the heat. "
            "There is no separate die. Radiation is idealized, emissivity 0.9, "
            "with the steady convection coefficients. Openings use the same film "
            "coefficient as the face they sit on."
        ),
    }


def plot_history(summary: dict, path: Path | str) -> Path:
    """Q1 and Q2 package temperature, with the LTspice Q1 power on the right axis."""
    import matplotlib.pyplot as plt

    path = Path(path)
    samples = summary["samples"]
    millis = np.array([row["time_s"] for row in samples]) * 1e3
    raw_time, q1_watts, _q2_watts = load_power()
    fig, axis = plt.subplots(figsize=(8.2, 4.4), dpi=140)
    fig.patch.set_facecolor("white")
    axis.plot(millis, [row["q1_max_C"] for row in samples], color="#9b2c2c", linewidth=1.6, label="Q1 package")
    axis.plot(millis, [row["q2_max_C"] for row in samples], color="#1f4e79", linewidth=1.3, label="Q2 package")
    axis.set_xlabel("Time (ms)")
    axis.set_ylabel("Package temperature (°C)")
    axis.set_xlim(0, float(millis[-1]))
    twin = axis.twinx()
    twin.plot(raw_time * 1e3, q1_watts, color="#b85c38", linewidth=1.0, alpha=0.85, label="Q1 power")
    twin.set_ylabel("Q1 power (W)")
    axis.set_title("Elmer transient on the baseline mesh, LTspice power")
    handles, labels = axis.get_legend_handles_labels()
    more_handles, more_labels = twin.get_legend_handles_labels()
    axis.legend(handles + more_handles, labels + more_labels, frameon=False, loc="upper right")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def render_frames(summary: dict, directory: Path) -> dict[str, Path]:
    """Three stills and a GIF on one color scale: before, peak, and the last sample."""
    if not summary.get("ran"):
        return {}
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    samples = summary["samples"]
    peak = max(samples, key=lambda row: row["q1_max_C"])
    chosen = [samples[0], peak, samples[-1]]
    nodes, triangles, _ = load_baseline()
    count = len(nodes)
    high = max(row["board_max_C"] for row in samples)
    low = 25.0
    names = ("before", "peak", "after")
    written = {}
    from PIL import Image

    pick = np.linspace(0, len(samples) - 1, min(12, len(samples))).astype(int)
    frames = []
    for index in pick:
        sample = samples[index]
        values = _vtu_temperature(CASE / "mesh" / sample["vtu"], count)
        frame = directory / f"12_transient_{sample['time_s'] * 1e3:.0f}ms.png"
        render_isometric(
            frame, nodes, triangles, values, upward=True, vmin=low, vmax=high,
            title=f"t = {sample['time_s'] * 1e3:.0f} ms, Q1 package {sample['q1_max_C']:.0f} °C",
        )
        frames.append(Image.open(frame).convert("RGB"))
    for label, sample in zip(names, chosen):
        path = directory / f"12_transient_{label}.png"
        render_isometric(
            path, nodes, triangles, _vtu_temperature(CASE / "mesh" / sample["vtu"], len(nodes)),
            upward=True, vmin=low, vmax=high,
            title=(
                f"{label}, t = {sample['time_s'] * 1e3:.0f} ms, "
                f"Q1 package {sample['q1_max_C']:.1f} °C"
            ),
        )
        written[label] = path
    gif = directory / "12_transient.gif"
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=180, loop=0)
    written["gif"] = gif
    written["scale"] = (low, high)
    return written
