"""Run LTspice under Wine and read the raw transient."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = ("vout_pre", "vout_surge", "i_surge", "vtmr_end", "p_est")


def find_ltspice(explicit: str | None = None) -> Path:
    env = explicit or os.environ.get("LTSPICE_EXE")
    if env and Path(env).is_file():
        return Path(env)
    candidates = [
        Path.home() / ".wine/drive_c/users" / Path.home().name / "AppData/Local/Programs/ADI/LTspice/LTspice.exe",
        Path("/usr/bin/ltspice"),
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    found = shutil.which("LTspice") or shutil.which("ltspice")
    if found:
        return Path(found)
    raise FileNotFoundError("LTspice not found. Set LTSPICE_EXE.")


def _parse_log(path: Path) -> dict[str, float]:
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff") or (len(data) > 3 and data[1:2] == b"\x00"):
        text = data.decode("utf-16", errors="replace")
    else:
        text = data.decode("utf-8", errors="replace")
    out: dict[str, float] = {}
    for line in text.splitlines():
        match = re.match(
            r"\s*([A-Za-z_]\w*)\s*:.*?=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|inf|nan)",
            line,
            re.I,
        )
        if match:
            try:
                out[match.group(1).lower()] = float(match.group(2))
            except ValueError:
                continue
    return out


def validate(values: dict) -> list[str]:
    bad = []
    for key in REQUIRED:
        value = values.get(key)
        if value is None or value != value:
            bad.append(f"missing {key}")
    return bad


def _digest(deck: Path) -> str:
    return hashlib.sha256(deck.read_bytes()).hexdigest()


def _spice_arg(deck: Path, exe: Path) -> str:
    """LTspice under Wine opens a Windows path. A Linux path exits with no log."""
    if str(exe).lower().endswith(".exe"):
        proc = subprocess.run(
            ["winepath", "-w", str(deck.resolve())],
            capture_output=True, text=True, check=False,
        )
        windows = proc.stdout.strip()
        if proc.returncode == 0 and windows:
            return windows
    return deck.name


def _wine(exe: Path, args: list[str], cwd: Path, side: Path, timeout_s: float) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["WINEDEBUG"] = "-all"
    if str(exe).lower().endswith(".exe"):
        cmd = ["wine", str(exe), *args]
    else:
        cmd = [str(exe), *args]
    with side.open("w", encoding="utf-8") as handle:
        return subprocess.run(
            cmd, cwd=cwd, check=False, timeout=timeout_s,
            stdout=handle, stderr=subprocess.STDOUT, env=env,
        )


def run_deck(deck: Path, exe: Path | None = None, timeout_s: float = 1800, force: bool = False) -> dict[str, float]:
    """Run one deck. A matching raw and a finite log are reused.

    LTspice 24 treats ``-b`` as a netlist switch. A schematic is exported
    with ``-netlist`` first, then that netlist is solved.
    """
    deck = Path(deck)
    exe = exe or find_ltspice()
    raw = deck.with_suffix(".raw")
    log = deck.with_suffix(".log")
    stamp = deck.with_suffix(".sha256")
    digest = _digest(deck)
    if not force and stamp.is_file() and stamp.read_text().strip() == digest and raw.is_file() and log.is_file():
        values = _parse_log(log)
        if not validate(values):
            values["raw"] = str(raw)
            print(f"LTspice cache {deck.name}", flush=True)
            return values
    spice_deck = deck
    if deck.suffix.lower() == ".asc":
        net = deck.with_suffix(".net")
        print(f"LTspice netlist {deck.name}", flush=True)
        proc = _wine(exe, ["-netlist", _spice_arg(deck, exe)], deck.parent, deck.with_suffix(".netlist.log"), 120)
        if not net.is_file():
            tail = deck.with_suffix(".netlist.log").read_text(errors="replace")[-800:]
            raise FileNotFoundError(f"{net} (exit {proc.returncode})\n{tail}")
        spice_deck = net
    print(f"LTspice start {spice_deck.name}", flush=True)
    side = deck.with_suffix(".wine.log")
    proc = _wine(exe, ["-b", _spice_arg(spice_deck, exe)], deck.parent, side, timeout_s)
    if not log.exists():
        tail = side.read_text(errors="replace")[-1500:] if side.exists() else ""
        raise FileNotFoundError(f"{log} (wine exit {proc.returncode})\n{tail}")
    values = _parse_log(log)
    bad = validate(values)
    if bad:
        raise RuntimeError(f"{deck.name}: {', '.join(bad)}")
    if not raw.is_file():
        raise FileNotFoundError(raw)
    stamp.write_text(digest + "\n")
    values["raw"] = str(raw)
    print(f"LTspice done {deck.name}")
    return values


def run_decks(decks: list[Path], force: bool = False) -> pd.DataFrame:
    rows = []
    for deck in decks:
        values = run_deck(deck, force=force)
        values["deck"] = deck.name
        rows.append(values)
    return pd.DataFrame(rows)


def _header_text(data: bytes) -> tuple[str, int]:
    """ASCII or UTF-16 header, and the byte offset where samples start.

    LTspice 24 writes the raw file as UTF-16 LE and often omits the BOM.
    """
    utf16 = data[:2] in (b"\xff\xfe", b"\xfe\xff") or (len(data) > 4 and data[1:2] == b"\x00")
    if utf16:
        for token in ("Binary:\r\n", "Binary:\n", "Values:\r\n", "Values:\n"):
            encoded = token.encode("utf-16-le")
            at = data.find(encoded)
            if at >= 0:
                offset = at + len(encoded)
                header = data[:offset].decode("utf-16-le", errors="replace")
                return header, offset
        raise ValueError("raw file has no Binary or Values marker")
    for token in (b"Binary:\r\n", b"Binary:\n", b"Values:\r\n", b"Values:\n"):
        at = data.find(token)
        if at >= 0:
            offset = at + len(token)
            return data[:offset].decode("utf-8", errors="replace"), offset
    raise ValueError("raw file has no Binary or Values marker")


def _variables(header: str) -> list[str]:
    names = []
    started = False
    for line in header.splitlines():
        if line.strip().lower().startswith("variables"):
            started = True
            continue
        if not started:
            continue
        if line.strip().lower().startswith(("binary:", "values:")):
            break
        parts = line.split()
        if len(parts) >= 2 and parts[0].isdigit():
            names.append(parts[1])
    if not names:
        raise ValueError("raw file lists no variables")
    return names


def _points(header: str) -> int:
    match = re.search(r"No\.\s*Points:\s*(\d+)", header, re.I)
    if not match:
        raise ValueError("raw file has no point count")
    return int(match.group(1))


def read_raw(path: Path | str) -> dict[str, np.ndarray]:
    """Load a real-valued LTspice raw file. No extra package."""
    path = Path(path)
    data = path.read_bytes()
    header, offset = _header_text(data)
    names = _variables(header)
    count = _points(header)
    body = data[offset:]
    if "values:" in header.lower() and "binary:" not in header.lower():
        rows = []
        numbers: list[float] = []
        for line in header.split("Values:", 1)[-1].splitlines():
            for word in line.split():
                try:
                    numbers.append(float(word))
                except ValueError:
                    continue
        # The values block is in `body` when the marker split kept it out of header.
        if len(numbers) < count * len(names):
            for line in body.decode("utf-8", errors="replace").splitlines():
                for word in line.split():
                    try:
                        numbers.append(float(word))
                    except ValueError:
                        continue
        array = np.asarray(numbers[: count * len(names)], dtype=float).reshape(count, len(names))
        return {name: array[:, i] for i, name in enumerate(names)}
    remaining = len(body)
    widths = {
        "double": count * len(names) * 8,
        "float_rest": count * (8 + (len(names) - 1) * 4),
    }
    if remaining == widths["double"] or remaining > widths["double"] and (remaining - widths["double"]) < 16:
        array = np.frombuffer(body[: widths["double"]], dtype="<f8").reshape(count, len(names)).copy()
    elif remaining == widths["float_rest"] or remaining > widths["float_rest"] and (remaining - widths["float_rest"]) < 16:
        points = []
        step = 8 + (len(names) - 1) * 4
        view = body[: count * step]
        for i in range(count):
            chunk = view[i * step: (i + 1) * step]
            time = np.frombuffer(chunk[:8], dtype="<f8")[0]
            rest = np.frombuffer(chunk[8:], dtype="<f4")
            points.append(np.concatenate([[time], rest]))
        array = np.vstack(points)
    else:
        raise ValueError(f"{path.name}: {remaining} data bytes, {count} points, {len(names)} variables")
    loaded = {name: array[:, i] for i, name in enumerate(names)}
    # LTspice writes a negative time on some points of a forward transient.
    # The magnitude is the simulation time. Plotting the signed values makes
    # the pen jump backwards across the page.
    for name, values in loaded.items():
        if name.lower() != "time" or not np.any(values < -1e-15):
            continue
        folded = np.abs(values)
        if np.all(np.diff(folded) >= -1e-9):
            loaded[name] = folded
    return loaded


def trace(raw: dict[str, np.ndarray], *needles: str) -> np.ndarray:
    """First variable whose name contains every needle, case-insensitive."""
    for name, values in raw.items():
        folded = name.lower()
        if all(needle.lower() in folded for needle in needles):
            return values
    raise KeyError(f"none of {list(raw)} matches {needles}")
