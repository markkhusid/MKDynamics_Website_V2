"""KiCad layer plots, a thermal map on those same axes, and the routing movie.

The Backplane window was not recorded. The movie is the board file at each
saved step of that session, plotted the same way as the finished layout.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from matplotlib.tri import Triangulation
from PIL import Image

from .artifacts import ROOT, _kicad_cli, _kicad_env, _run
from .thermal_view import _vtu_temperature

PCB = ROOT / "kicad" / "surge_stopper.kicad_pcb"
KICAD_GIT = ROOT / "kicad"

# Fresh board through the finished route. Nearly identical cleanup commits are omitted.
ROUTING_STEPS = (
    ("54c1047", "Twenty footprints dropped on the board"),
    ("a908c81", "First placement"),
    ("61dd85b", "Placement before the parts were moved again"),
    ("3d3fe96", "First tracks on that placement"),
    ("64b5c93", "More tracks"),
    ("eabac94", "Parts moved, copper cleared"),
    ("630d47f", "Final positions, routing started"),
    ("a8cee10", "First vias"),
    ("0922266", "More vias"),
    ("429a173", "Most nets routed"),
    ("eee0510", "Track cleanup"),
    ("e9f5eb1", "Inner ground zone"),
    ("0cefd85", "Finished board"),
)

LAYERS = (
    ("top", "F.Cu,F.SilkS,Edge.Cuts", "Top copper and silkscreen"),
    ("f_cu", "F.Cu,Edge.Cuts", "F.Cu"),
    ("in1", "In1.Cu,Edge.Cuts", "In1.Cu, the ground zone"),
    ("in2", "In2.Cu,Edge.Cuts", "In2.Cu"),
    ("b_cu", "B.Cu,Edge.Cuts", "B.Cu, same axes as the top, not a mirror"),
)


def footprints(pcb: Path | str = PCB) -> list[tuple[str, float, float]]:
    """Reference designator and board position, in millimetres. KiCad y increases downward."""
    text = Path(pcb).read_text(encoding="utf-8", errors="replace")
    found = []
    for chunk in text.split("(footprint ")[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', chunk)
        pose = re.search(
            r"\(transform\s*\(translate ([-\d.]+) ([-\d.]+)\)\s*\(rotate ([-\d.]+)\)",
            chunk,
        )
        if ref and pose:
            found.append((ref.group(1), float(pose.group(1)), float(pose.group(2))))
    return found


def _crop_paper(path: Path) -> None:
    """Keep the board and drop the empty page around a KiCad plot."""
    image = Image.open(path).convert("RGB")
    pixels = np.asarray(image)
    ink = np.any(pixels < 248, axis=2)
    if int(ink.sum()) < 100:
        return
    ys, xs = np.where(ink)
    pad = 16
    box = (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(pixels.shape[1], int(xs.max()) + pad),
        min(pixels.shape[0], int(ys.max()) + pad),
    )
    image.crop(box).save(path)


def plot_pcb(pcb: Path, dest: Path, layers: str) -> Path:
    """One KiCad plot. The page is cropped to the board."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    pdf = dest.with_suffix(".pdf")
    _run([
        _kicad_cli(), "pcb", "export", "pdf",
        "--output", str(pdf),
        "--layers", layers,
        "--mode-single",
        "--ev",
        "--scale", "2.2",
        "--bg-color", "#ffffff",
        str(pcb),
    ], env=_kicad_env())
    prefix = dest.with_suffix("")
    subprocess.run(
        ["pdftoppm", "-png", "-r", "110", "-singlefile", str(pdf), str(prefix)],
        check=True,
    )
    rendered = prefix.with_suffix(".png")
    if rendered != dest:
        rendered.replace(dest)
    pdf.unlink(missing_ok=True)
    _crop_paper(dest)
    return dest


def layer_plots(directory: Path | str, force: bool = False) -> dict[str, Path]:
    """Finished-board plots, one copper layer at a time, all in the same orientation."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    written = {}
    for key, layers, _title in LAYERS:
        dest = directory / f"12_layer_{key}.png"
        if dest.is_file() and not force and dest.stat().st_mtime >= PCB.stat().st_mtime:
            written[key] = dest
            continue
        print(f"KiCad plot {layers}")
        written[key] = plot_pcb(PCB, dest, layers)
    return written


def _faces(nodes: np.ndarray, triangles: np.ndarray, upward: bool) -> np.ndarray:
    points = nodes[triangles]
    normal = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    nz = normal[:, 2] / np.maximum(np.linalg.norm(normal, axis=1), 1e-30)
    mask = nz > 0.3 if upward else nz < -0.3
    return triangles[mask]


def _load_case(case: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Nodes (mm), boundary triangles, and temperature (°C) for one saved KiTherm case."""
    mesh_dir = ROOT / "thermal" / "thermal_sim" / case / "mesh"
    stored = np.load(mesh_dir / "mesh.npz")
    nodes = np.asarray(stored["X"], dtype=np.float64)
    triangles = np.asarray(stored["bnd"], dtype=np.int64)
    temperature = _vtu_temperature(mesh_dir / "case_t0001.vtu", len(nodes))
    return nodes, triangles, temperature


def aligned_thermal(dest: Path | str, side: str = "top", force: bool = False, case: str = "baseline") -> Path:
    """Temperature on the KiCad axes: x to the right, y downward, labels on the parts."""
    dest = Path(dest)
    source = ROOT / "thermal" / "thermal_sim" / case / "mesh" / "case_t0001.vtu"
    if dest.is_file() and not force and dest.stat().st_mtime >= max(source.stat().st_mtime, PCB.stat().st_mtime):
        return dest
    nodes, triangles, temperature = _load_case(case)
    faces = _faces(nodes, triangles, upward=(side == "top"))
    board_x = nodes[:, 0] + 35.0
    board_y = 25.0 - nodes[:, 1]
    fig, axis = plt.subplots(figsize=(8.2, 6.2), dpi=140)
    fig.patch.set_facecolor("white")
    mesh = axis.tripcolor(
        Triangulation(board_x, board_y, faces),
        temperature,
        shading="gouraud",
        cmap="inferno",
    )
    axis.set_aspect("equal")
    axis.set_xlim(-1, 71)
    axis.set_ylim(-1, 51)
    axis.invert_yaxis()
    for ref, x, y in footprints():
        axis.plot(x, y, marker="o", color="white", markersize=3.5, markeredgecolor="#1c2833", markeredgewidth=0.4)
        axis.text(
            x + 1.1, y, ref, color="white", fontsize=7, ha="left", va="center",
            path_effects=[patheffects.withStroke(linewidth=2.2, foreground="#1c2833")],
        )
    axis.set_xlabel("x mm")
    axis.set_ylabel("y mm, downward, same as the KiCad layout")
    face = "Top" if side == "top" else "Bottom"
    mesh_name = "fine mesh" if case == "fine" else "baseline mesh"
    axis.set_title(f"{face} temperature, {mesh_name}, 12 V conduction")
    fig.colorbar(mesh, ax=axis, label="°C", shrink=0.85)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return dest


def routing_movie(gif: Path | str, directory: Path | str, force: bool = False) -> dict[str, Path]:
    """GIF and stills from the Backplane git history. The live window was not captured."""
    gif = Path(gif)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    head = subprocess.check_output(["git", "-C", str(KICAD_GIT), "rev-parse", "HEAD"], text=True).strip()
    stamp = gif.with_suffix(".rev")
    stills = {key: directory / f"13_route_{key}.png" for key in ("placed", "tracks", "vias", "finished")}
    if (
        not force
        and gif.is_file()
        and stamp.is_file()
        and stamp.read_text(encoding="utf-8").strip() == head
        and all(path.is_file() for path in stills.values())
    ):
        print("routing movie cache")
        return {"gif": gif, **stills}

    frames: list[Image.Image] = []
    work = directory / "_route_frame.kicad_pcb"
    picked = {
        "a908c81": "placed",
        "630d47f": "tracks",
        "429a173": "vias",
        "0cefd85": "finished",
    }
    for commit, caption in ROUTING_STEPS:
        pcb_text = subprocess.check_output(
            ["git", "-C", str(KICAD_GIT), "show", f"{commit}:surge_stopper.kicad_pcb"],
        )
        work.write_bytes(pcb_text)
        raw = directory / f"13_route_{commit}.png"
        print(f"routing frame {commit} {caption}")
        plot_pcb(work, raw, "F.Cu,F.SilkS,Edge.Cuts")
        image = Image.open(raw).convert("RGB")
        frames.append(_caption(image, caption))
        if commit in picked:
            frames[-1].save(stills[picked[commit]])
    work.unlink(missing_ok=True)
    gif.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=700, loop=0)
    stamp.write_text(head + "\n", encoding="utf-8")
    return {"gif": gif, **stills}


def _caption(image: Image.Image, text: str) -> Image.Image:
    bar = 36
    canvas = Image.new("RGB", (image.width, image.height + bar), "white")
    canvas.paste(image, (0, bar))
    # Pillow default font. A missing font still draws nothing harmful.
    from PIL import ImageDraw

    draw = ImageDraw.Draw(canvas)
    draw.text((12, 8), text, fill="#1c2833")
    return canvas
