"""Run the behavioral ngspice deck and parse the printed node voltages."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd

from .netlist import write_check_deck
from .params import CircuitParams


def find_ngspice(explicit: str | None = None) -> Path:
    env = explicit or os.environ.get("NGSPICE_EXE")
    if env and Path(env).is_file():
        return Path(env)
    found = shutil.which("ngspice")
    if found:
        return Path(found)
    raise FileNotFoundError("ngspice not found. Set NGSPICE_EXE.")


def run_check(p: CircuitParams, directory: Path | str, force: bool = False) -> dict[str, float]:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    deck = write_check_deck(directory / "check.cir", p)
    log = directory / "ngspice.log"
    wave = directory / "wave.txt"
    exe = find_ngspice()
    fresh = log.exists() and wave.exists() and log.stat().st_mtime >= deck.stat().st_mtime
    if not force and fresh:
        text = log.read_text(errors="replace")
        print(f"ngspice cache {exe}")
    else:
        print(f"ngspice start {exe}")
        proc = subprocess.run(
            [str(exe), "-b", deck.name],
            cwd=directory, capture_output=True, text=True, timeout=60,
        )
        text = proc.stdout + "\n" + proc.stderr
        log.write_text(text)
        if "t_cross" not in text and "v(fb)" not in text:
            raise RuntimeError(text[-800:])
        if not wave.exists():
            raise FileNotFoundError(wave)
        print(f"ngspice done {wave}")
    return _parse(text)


def load_wave(directory: Path | str) -> pd.DataFrame:
    """ngspice wrdata: time and value are repeated for each vector."""
    path = Path(directory) / "wave.txt"
    rows = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 6:
            rows.append((float(parts[0]), float(parts[1]), float(parts[3]), float(parts[5])))
        elif len(parts) == 4:
            rows.append((float(parts[0]), float(parts[1]), float(parts[2]), float(parts[3])))
    if not rows:
        raise ValueError(f"{path} has no samples")
    return pd.DataFrame(rows, columns=["t_s", "vout", "vtmr", "vfb"])


def _parse(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for line in text.splitlines():
        m = re.search(r"v\((fb|uv|ov)\)\s*=\s*([+-]?[\d.eE+-]+)", line)
        if m:
            out[m.group(1)] = float(m.group(2))
        m = re.search(r"t_cross\s*=\s*([+-]?[\d.eE+-]+)", line)
        if m:
            out["t_cross"] = float(m.group(1))
    return out
