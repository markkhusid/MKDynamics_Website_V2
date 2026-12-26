"""KiCad pictures, the LTspice sheet capture, and the KiTherm report the notebooks embed."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

from . import thermal
from .params import CircuitParams

ROOT = Path(__file__).resolve().parents[1]
_BACKPLANE_CLI = Path.home() / (
    ".backplane/kicad/backplane-kicad-linux-x86_64-10.99.0-bp.17.3/bin/kicad-cli"
)
_BACKPLANE_3D = _BACKPLANE_CLI.parents[1] / "share" / "kicad" / "3dmodels"
_USER_3D = Path.home() / ".local/share/kicad/3dmodels"


def _run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "")[-1200:]
        raise RuntimeError(f"{' '.join(cmd[:4])} failed\n{tail}")
    if proc.stdout.strip():
        print(proc.stdout.strip())


def _fresh(dest: Path, source: Path, force: bool) -> bool:
    return dest.is_file() and not force and dest.stat().st_mtime >= source.stat().st_mtime


def _kicad_cli() -> str:
    """The live board is KiCad 10.99. Stock 10.0.8 cannot be assumed to load it."""
    env = os.environ.get("KICAD_CLI")
    if env and Path(env).is_file():
        return env
    if _BACKPLANE_CLI.is_file():
        return str(_BACKPLANE_CLI)
    return "kicad-cli"


def _kicad_env() -> dict[str, str]:
    env = os.environ.copy()
    models = _USER_3D if (_USER_3D / "Package_SO.3dshapes").is_dir() else _BACKPLANE_3D
    if models.is_dir():
        env.setdefault("KICAD10_3DMODEL_DIR", str(models))
        env.setdefault("KICAD9_3DMODEL_DIR", str(models))
        env.setdefault("KICAD8_3DMODEL_DIR", str(models))
    return env


def _matching_paren(text: str, open_at: int) -> int:
    depth = 0
    i = open_at
    n = len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("unbalanced s-expression in the board file")


def _insert_footprint_at(text: str) -> str:
    """KiCad 10.99 stores the pose as (transform). KiTherm reads a direct (at)."""
    token = "\n\t(footprint "
    out: list[str] = []
    i = 0
    inserted = 0
    while True:
        j = text.find(token, i)
        if j < 0:
            out.append(text[i:])
            break
        end = _matching_paren(text, j + 1)
        block = text[j:end + 1]
        found = re.search(
            r"\(transform\s*\(translate\s+([-\d.eE+]+)\s+([-\d.eE+]+)\)\s*\(rotate\s+([-\d.eE+]+)\)",
            block,
        )
        if found is None:
            raise RuntimeError("a footprint has no (transform (translate) (rotate))")
        x, y, rot = found.group(1), found.group(2), found.group(3)
        # block[0] is the newline in front of (footprint. The next newline ends the header.
        newline = block.find("\n", 1)
        if newline < 0:
            raise RuntimeError("a footprint header has no closing newline")
        if "(at " not in block[newline + 1:newline + 48]:
            block = block[:newline + 1] + f"\t\t(at {x} {y} {rot})\n" + block[newline + 1:]
            inserted += 1
        out.append(text[i:j])
        out.append(block)
        i = end + 1
    if inserted == 0:
        raise RuntimeError("no footprint (at) lines were inserted")
    print(f"KiTherm board copy: inserted (at) on {inserted} footprints")
    return "".join(out)


def kitherm_board() -> Path:
    """Write the routed board in the form KiTherm's parser accepts. The KiCad file stays as routed."""
    source = ROOT / "kicad" / "surge_stopper.kicad_pcb"
    dest = ROOT / "thermal" / "surge_stopper_kitherm.kicad_pcb"
    dest.write_text(_insert_footprint_at(source.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _point_thermal_projects() -> None:
    old = '"../kicad/surge_stopper.kicad_pcb"'
    new = '"surge_stopper_kitherm.kicad_pcb"'
    for name in ("surge_stopper.thermal.json", "surge_stopper_fine.thermal.json"):
        path = ROOT / "thermal" / name
        text = path.read_text(encoding="utf-8")
        if old in text:
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
        elif new not in text:
            raise RuntimeError(f"{path.name} does not point at the KiTherm board copy")


def _sync_watts(path: Path, watts: dict[str, float]) -> None:
    doc = json.loads(path.read_text(encoding="utf-8"))
    changed = False
    for src in doc.get("sources", []):
        ref = src.get("ref")
        if ref not in watts:
            continue
        power = float(watts[ref])
        if abs(float(src.get("power", -1)) - power) > 1e-9:
            src["power"] = power
            changed = True
        for solid in (src.get("body_model") or {}).get("solids") or []:
            if solid.get("role") == "source" and abs(float(solid.get("power", -1)) - power) > 1e-9:
                solid["power"] = power
                changed = True
    if changed:
        path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        print(f"updated 12 V conduction watts in {path.name}")


def _tab_temperature(source: dict) -> float:
    """Leadframe solid s2. That is the tab temperature the junction estimate uses."""
    solids = source.get("solids") or []
    for solid in solids:
        if solid.get("id") == "s2":
            return float(solid["T_max_C"])
    conductors = [s for s in solids if s.get("role") == "conductor"]
    if not conductors:
        raise KeyError(f"{source.get('ref')} has no leadframe solid")
    return float(max(conductors, key=lambda s: float(s.get("k") or 0))["T_max_C"])


def _publish_results(case: str) -> None:
    src = ROOT / "thermal" / "thermal_sim" / case / "results.json"
    dest_dir = ROOT / "results" / "kitherm"
    dest_dir.mkdir(parents=True, exist_ok=True)
    if not src.is_file():
        raise FileNotFoundError(src)
    shutil.copy(src, dest_dir / f"{case}_results.json")
    if case != "baseline":
        return
    doc = json.loads(src.read_text(encoding="utf-8"))
    tabs = {src_row["ref"]: {"t_tab": _tab_temperature(src_row)} for src_row in doc.get("sources", [])}
    (dest_dir / "baseline_tabs.json").write_text(json.dumps(tabs, indent=2) + "\n", encoding="utf-8")
    print("KiTherm tabs", {ref: round(row["t_tab"], 3) for ref, row in tabs.items()})


def kicad_schematic(dest: Path | str, force: bool = False) -> Path:
    dest = Path(dest)
    sch = ROOT / "kicad" / "surge_stopper.kicad_sch"
    if _fresh(dest, sch, force):
        print(f"KiCad schematic cache {dest.name}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    pdf = dest.with_suffix(".pdf")
    env = _kicad_env()
    cli = _kicad_cli()
    print("kicad-cli sch export pdf", cli)
    try:
        _run([cli, "sch", "export", "pdf", "--output", str(pdf), str(sch)], env=env)
    except RuntimeError:
        if cli == "kicad-cli":
            raise
        print("Backplane kicad-cli refused the sheet. Retrying the stock kicad-cli.")
        _run(["kicad-cli", "sch", "export", "pdf", "--output", str(pdf), str(sch)], env=env)
    print("pdftoppm")
    _run(["pdftoppm", "-png", "-r", "140", "-singlefile", str(pdf), str(dest.with_suffix(""))])
    if not dest.is_file():
        raise FileNotFoundError(dest)
    _crop_sheet(dest)
    return dest


def _crop_sheet(path: Path) -> None:
    """Trim the empty A3 sheet around the KiCad export. The pixels stay the export."""
    import numpy as np
    from PIL import Image

    image = Image.open(path).convert("RGB")
    pixels = np.asarray(image).astype(np.int16)
    background = pixels[8, 8]
    ink = np.max(np.abs(pixels - background), axis=2) > 18
    green = (pixels[:, :, 1] > pixels[:, :, 0] + 20) & (pixels[:, :, 1] > 60)
    gys, gxs = np.where(green)
    if len(gxs) < 50:
        return
    pad = 48
    y0 = max(0, int(gys.min()) - pad)
    y1 = min(pixels.shape[0], int(gys.max()) + pad)
    x0 = max(0, int(gxs.min()) - pad)
    x1 = min(pixels.shape[1], int(gxs.max()) + pad)
    # Pull in reference text that sits just outside the wire box.
    band = ink[max(0, y0 - 80):min(pixels.shape[0], y1 + 80), max(0, x0 - 80):min(pixels.shape[1], x1 + 80)]
    if band.any():
        local_y, local_x = np.where(band)
        origin_y = max(0, y0 - 80)
        origin_x = max(0, x0 - 80)
        y0 = max(0, origin_y + int(local_y.min()) - 16)
        y1 = min(pixels.shape[0], origin_y + int(local_y.max()) + 16)
        x0 = max(0, origin_x + int(local_x.min()) - 16)
        x1 = min(pixels.shape[1], origin_x + int(local_x.max()) + 16)
    cropped = image.crop((x0, y0, x1, y1))
    cropped.save(path)
    print(f"cropped KiCad schematic to {cropped.size[0]}x{cropped.size[1]}")


def kicad_board(iso: Path | str, top: Path | str, force: bool = False) -> tuple[Path, Path]:
    iso, top = Path(iso), Path(top)
    pcb = ROOT / "kicad" / "surge_stopper.kicad_pcb"
    if _fresh(iso, pcb, force) and _fresh(top, pcb, force):
        print("KiCad board render cache")
        return iso, top
    iso.parent.mkdir(parents=True, exist_ok=True)
    env = _kicad_env()
    cli = _kicad_cli()

    def render(dest: Path, extra: list[str]) -> None:
        base = [cli, "pcb", "render", "--output", str(dest), "--width", "1600",
                "--height", "1000", "--background", "opaque", "--quality", "high"]
        print("kicad-cli pcb render", dest.name)
        try:
            _run(base + extra + [str(pcb)], env=env)
        except RuntimeError as exc:
            print(f"high quality render failed, retrying basic: {exc}")
            basic = [cli, "pcb", "render", "--output", str(dest), "--width", "1600",
                     "--height", "1000", "--background", "opaque", "--quality", "basic"]
            _run(basic + extra + [str(pcb)], env=env)

    # -45,0,45 is the isometric example in `kicad-cli pcb render --help`.
    render(iso, ["--perspective", "--floor", "--rotate", "-45,0,45"])
    render(top, ["--side", "top"])
    return iso, top


def _window_id(env: dict[str, str]) -> str | None:
    """The LTspice frame. A terminal whose title mentions the part number is not it."""
    proc = subprocess.run(["xwininfo", "-root", "-tree"], capture_output=True, text=True, env=env)
    best: tuple[int, str] | None = None
    for line in proc.stdout.splitlines():
        low = line.lower()
        if "ltspice" not in low:
            continue
        if "grok" in low or "terminator" in low:
            continue
        found = re.search(r"(0x[0-9a-fA-F]+).+?(\d+)x(\d+)\+", line)
        if not found:
            continue
        area = int(found.group(2)) * int(found.group(3))
        if area < 200 * 150:
            continue
        if best is None or area > best[0]:
            best = (area, found.group(1))
    return None if best is None else best[1]


def _schematic_painted(path: Path) -> bool:
    """Reject a black LTspice canvas. Wine sometimes does not put the sheet into the screenshot."""
    if not path.is_file():
        return False
    import numpy as np
    from PIL import Image

    image = np.asarray(Image.open(path).convert("RGB"))
    if image.size == 0:
        return False
    spread = image.max(axis=2).astype(np.int16) - image.min(axis=2).astype(np.int16)
    return bool((spread > 40).mean() > 0.002)


def _pgrep(pattern: str) -> set[int]:
    proc = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return {int(line) for line in proc.stdout.split() if line.strip().isdigit()}


def ltspice_schematic(dest: Path | str, force: bool = False) -> Path | None:
    """Capture the LTspice window of the hand-drawn sheet. Returns None when that window is not drawn."""
    dest = Path(dest)
    asc = ROOT / "LTSpice" / "LTC4364-2_nominal.asc"
    if _fresh(dest, asc, force) and dest.stat().st_size > 8000 and _schematic_painted(dest):
        print(f"LTspice schematic cache {dest.name}")
        return dest
    exe = Path.home() / ".wine/drive_c/users" / Path.home().name / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"
    if not exe.is_file():
        print(f"LTspice executable not found at {exe}")
        return None
    if shutil.which("import") is None or shutil.which("xwininfo") is None:
        print("import or xwininfo is not installed, so the LTspice window was not captured")
        return None
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    env.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))
    env["WINEDEBUG"] = "-all"
    # The schematic canvas stays black in an X screenshot unless Wine draws it in software.
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    windows = subprocess.run(["winepath", "-w", str(asc.resolve())], capture_output=True, text=True, env=env)
    asc_arg = windows.stdout.strip() if windows.returncode == 0 and windows.stdout.strip() else str(asc)
    dest.parent.mkdir(parents=True, exist_ok=True)
    before = _pgrep(r"LTspice\.exe")
    log_path = dest.with_suffix(".launch.log")
    log_handle = log_path.open("w", encoding="utf-8")
    print(f"opening the hand-drawn sheet in LTspice ({asc_arg})")
    proc = subprocess.Popen(
        ["wine", str(exe), asc_arg],
        env=env,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    captured = False
    try:
        win = None
        deadline = time.time() + 45
        while time.time() < deadline:
            if proc.poll() not in (None, 0) and win is None:
                break
            win = _window_id(env)
            if win:
                break
            time.sleep(0.5)
        if not win:
            print("LTspice did not open a window for the hand-drawn schematic")
            return None
        time.sleep(5.0)
        shot = subprocess.run(
            ["import", "-display", env["DISPLAY"], "-window", win, str(dest)],
            capture_output=True, text=True, env=env, timeout=30,
        )
        size = dest.stat().st_size if dest.is_file() else 0
        if shot.returncode != 0 or size < 8000 or not _schematic_painted(dest):
            tail = (shot.stderr or shot.stdout or "")[-500:]
            print(
                "LTspice opened, but the hand-drawn sheet was not in the screenshot "
                f"(exit {shot.returncode}, {size} bytes). No substitute schematic was made.\n{tail}"
            )
            if dest.is_file():
                dest.unlink()
            return None
        captured = True
        print(f"captured LTspice window {win} -> {dest.name}")
        return dest
    finally:
        log_handle.close()
        new = _pgrep(r"LTspice\.exe") - before
        new.add(proc.pid)
        for pid in new:
            try:
                os.kill(pid, 15)
            except OSError:
                pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, 9)
            except OSError:
                pass
        if not captured and dest.is_file() and dest.stat().st_size < 8000:
            dest.unlink()


_WAVE_PLT = """[Transient Analysis]
{
   Npanes: 3
   Active Pane: 3
   {
      traces: 2 {524291,0,"V(in)"} {268959746,0,"V(out)"}
      X: ('m',0,0,0.05,0.45)
      Y[0]: (' ',0,0,10,100)
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,0,0,10,100)
      Log: 0 0 0
      GridStyle: 1
   },
   {
      traces: 1 {268959748,0,"I(Rload)"}
      X: ('m',0,0,0.05,0.45)
      Y[0]: (' ',0,0,1,6)
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,0,0,1,6)
      Log: 0 0 0
      GridStyle: 1
   },
   {
      traces: 1 {524293,0,"(V(in)-V(n001))*Id(Q1)"}
      X: ('m',0,0,0.05,0.45)
      Y[0]: (' ',0,0,50,400)
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,0,0,50,400)
      Log: 0 0 0
      GridStyle: 1
   }
}
"""


def ltspice_waveform(dest: Path | str, force: bool = False) -> Path | None:
    """Capture the LTspice plot of the nominal raw.

    The top pane is Q1 dissipation, the middle pane is I(Rload), and the
    bottom pane is V(in) and V(out). LTspice draws the first pane at the bottom.
    """
    dest = Path(dest)
    raw = ROOT / "results" / "ltspice_preview" / "surge_nom.raw"
    if not raw.is_file():
        print(f"nominal raw is missing: {raw}")
        return None
    plt_path = raw.with_suffix(".plt")
    plt_path.write_text(_WAVE_PLT, encoding="utf-8")
    if _fresh(dest, raw, force) and dest.stat().st_size > 8000 and _schematic_painted(dest):
        print(f"LTspice waveform cache {dest.name}")
        return dest
    exe = Path.home() / ".wine/drive_c/users" / Path.home().name / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"
    if not exe.is_file() or shutil.which("import") is None:
        print("LTspice waveform window was not captured")
        return None
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    env.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))
    env["WINEDEBUG"] = "-all"
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    windows = subprocess.run(["winepath", "-w", str(raw.resolve())], capture_output=True, text=True, env=env)
    raw_arg = windows.stdout.strip() if windows.returncode == 0 and windows.stdout.strip() else str(raw)
    dest.parent.mkdir(parents=True, exist_ok=True)
    before = _pgrep(r"LTspice\.exe")
    log_handle = dest.with_suffix(".wave.log").open("w", encoding="utf-8")
    print(f"opening the nominal raw in LTspice ({raw_arg})")
    proc = subprocess.Popen(
        ["wine", str(exe), raw_arg],
        env=env, stdout=log_handle, stderr=subprocess.STDOUT, start_new_session=True,
    )
    captured = False
    try:
        win = None
        deadline = time.time() + 40
        while time.time() < deadline:
            win = _window_id(env)
            if win:
                break
            time.sleep(0.5)
        if not win:
            print("LTspice did not open a waveform window")
            return None
        time.sleep(5.0)
        shot = subprocess.run(
            ["import", "-display", env["DISPLAY"], "-window", win, str(dest)],
            capture_output=True, text=True, env=env, timeout=30,
        )
        size = dest.stat().st_size if dest.is_file() else 0
        if shot.returncode != 0 or size < 8000 or not _schematic_painted(dest):
            print(f"LTspice waveform capture failed (exit {shot.returncode}, {size} bytes)")
            if dest.is_file():
                dest.unlink()
            return None
        captured = True
        print(f"captured LTspice waveform {win} -> {dest.name}")
        return dest
    finally:
        log_handle.close()
        for pid in _pgrep(r"LTspice\.exe") - before | {proc.pid}:
            try:
                os.kill(pid, 15)
            except OSError:
                pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, 9)
            except OSError:
                pass
        if not captured and dest.is_file() and dest.stat().st_size < 8000:
            dest.unlink()


def kitherm_isometric(top: Path | str, bottom: Path | str, force: bool = False) -> tuple[Path | None, Path | None]:
    """Isometric views of the same surface the overhead KiTherm map draws."""
    from .thermal_view import load_baseline, render_isometric

    top, bottom = Path(top), Path(bottom)
    source = ROOT / "thermal" / "thermal_sim" / "baseline" / "mesh" / "case_t0001.vtu"
    if not source.is_file():
        print("The baseline temperature field is missing, so no isometric thermal image was made")
        return None, None
    if (
        _fresh(top, source, force)
        and _fresh(bottom, source, force)
        and top.stat().st_size > 8000
        and bottom.stat().st_size > 8000
    ):
        print("KiTherm isometric cache")
        return top, bottom
    print("isometric inferno, same surface as the overhead map")
    nodes, triangles, temperature = load_baseline()
    low, high = float(np.nanmin(temperature)), float(np.nanmax(temperature))
    render_isometric(
        top, nodes, triangles, temperature, upward=True, vmin=low, vmax=high,
        title="top surface, 12 V conduction, isometric",
    )
    render_isometric(
        bottom, nodes, triangles, temperature, upward=False, vmin=low, vmax=high,
        title="bottom surface, 12 V conduction, isometric",
    )
    return top, bottom


def kitherm_blender_note() -> str:
    """Say whether an isometric KiTherm picture exists. Do not draw a substitute."""
    npz = ROOT / "thermal" / "thermal_sim" / "blender" / "view.npz"
    if shutil.which("blender"):
        return f"Blender is on PATH. KiTherm export: {npz}"
    where = f" KiTherm wrote {npz}." if npz.is_file() else ""
    return (
        "Blender is not installed, so there is no isometric KiTherm picture. "
        "The top and bottom maps are the KiTherm report. "
        "`kitherm blender-export` writes view.npz for Blender 5, and "
        "`blender --python kitherm/blender/__init__.py -- view.npz` draws it."
        + where
    )


def kitherm_report(p: CircuitParams, force: bool = False) -> dict[str, Path]:
    """Solve when the routed board or the 12 V watts are newer than the saved results."""
    board = kitherm_board()
    _point_thermal_projects()
    project = ROOT / "thermal" / "surge_stopper.thermal.json"
    fine = ROOT / "thermal" / "surge_stopper_fine.thermal.json"
    watts = thermal.conduction_12v(p)
    for path in (project, fine):
        _sync_watts(path, watts)
    # The canonical board is the clock. The copy above is rewritten on every call.
    canonical = ROOT / "kicad" / "surge_stopper.kicad_pcb"
    stored = ROOT / "results" / "kitherm" / "baseline_results.json"
    stale = force or not stored.is_file() or canonical.stat().st_mtime > stored.stat().st_mtime
    if stored.is_file() and not stale:
        on_file = json.loads(project.read_text(encoding="utf-8"))
        by_ref = {src["ref"]: float(src["power"]) for src in on_file.get("sources", [])}
        stale = any(abs(by_ref.get(ref, -1) - watts[ref]) > 1e-6 for ref in ("Q1", "Q2"))
    print(f"KiTherm board {board.name}, stale={stale}")
    if stale:
        print("kitherm run baseline and fine, 12 V conduction, 4 ohm load")
        _run(["kitherm", "run", str(project), "--case", "baseline"])
        _run(["kitherm", "run", str(fine), "--case", "fine"])
        _publish_results("baseline")
        _publish_results("fine")
        try:
            _run(["kitherm", "blender-export", str(project), "--case", "baseline"])
        except RuntimeError as exc:
            print(f"kitherm blender-export failed\n{exc}")
    else:
        print("KiTherm results are current with the routed board and the 12 V watts")
        if not (ROOT / "results" / "kitherm" / "baseline_tabs.json").is_file():
            _publish_results("baseline")
    print(kitherm_blender_note())
    figures = ROOT / "results" / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    for label, proj, case in (("baseline", project, "baseline"), ("fine", fine, "fine")):
        print(f"kitherm report {label}")
        _run(["kitherm", "report", str(proj), "--case", case])
        report = ROOT / "thermal" / "thermal_sim" / case / "report"
        names = {
            "01_map_top.png": f"12_kitherm_{label}_top.png",
            "01_map_bottom.png": f"12_kitherm_{label}_bottom.png",
            "00_summary.png": f"12_kitherm_{label}_summary.png",
        }
        for src_name, dest_name in names.items():
            src = report / src_name
            if src.is_file():
                shutil.copy(src, figures / dest_name)
                shutil.copy(src, ROOT / "results" / "kitherm" / dest_name)
    return {
        "baseline_top": figures / "12_kitherm_baseline_top.png",
        "baseline_bottom": figures / "12_kitherm_baseline_bottom.png",
        "fine_top": figures / "12_kitherm_fine_top.png",
        "summary": figures / "12_kitherm_baseline_summary.png",
    }
