"""Isometric views of a KiTherm surface, colored like the overhead report.

The overhead map is a matplotlib ``inferno`` tripcolor of the upward (or
downward) faces. These pictures use those same faces and that same scale.
There is no extra light, so a temperature is the same color in both.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

ROOT = Path(__file__).resolve().parents[1]
MESH = ROOT / "thermal" / "thermal_sim" / "baseline" / "mesh"
K0 = 273.15
# True isometric: the view direction is (1, -1, 1).
_EYE = np.array([1.0, -1.0, 1.0], dtype=float)
_EYE /= np.linalg.norm(_EYE)


def load_baseline() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Node coordinates (mm), boundary triangles, and temperature (°C)."""
    mesh = np.load(MESH / "mesh.npz")
    nodes = np.asarray(mesh["X"], dtype=np.float64)
    triangles = np.asarray(mesh["bnd"], dtype=np.int64)
    temperature = _vtu_temperature(MESH / "case_t0001.vtu", len(nodes))
    return nodes, triangles, temperature


def _vtu_temperature(path: Path, count: int) -> np.ndarray:
    text = path.read_text(encoding="utf-8", errors="replace")
    marker = 'Name="temperature"'
    start = text.find(marker)
    if start < 0:
        raise RuntimeError(f"{path} has no temperature")
    start = text.find(">", start) + 1
    end = text.find("</DataArray>", start)
    values = np.fromstring(text[start:end], sep=" ")
    if len(values) != count:
        raise RuntimeError(f"{path.name}: {len(values)} temperatures, mesh has {count} nodes")
    # Elmer and KiTherm write Kelvin in this file. The report colorbar is °C.
    if float(np.nanmax(values)) > 200.0:
        values = values - K0
    return values


def _camera(upward: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    eye = _EYE.copy()
    if not upward:
        eye[2] *= -1.0
    forward = -eye
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, forward)
    right /= np.linalg.norm(right)
    up = np.cross(forward, right)
    return eye, right, up


def _project(points: np.ndarray, right: np.ndarray, up: np.ndarray) -> np.ndarray:
    return np.stack((points @ right, points @ up), axis=-1)


def render_isometric(
    path: Path | str,
    nodes: np.ndarray,
    triangles: np.ndarray,
    temperature: np.ndarray,
    *,
    upward: bool,
    vmin: float,
    vmax: float,
    title: str,
) -> Path:
    """Write one isometric PNG. Color is inferno, interpolated across each face."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    eye, right, camera_up = _camera(upward)
    # Every boundary face. The depth buffer keeps the one nearest the camera,
    # so the package tops and the board face show and the internal copper does not.
    faces = triangles
    corners = nodes[faces]
    screen = _project(corners, right, camera_up)
    depth = corners @ eye
    painted, extent = _raster(screen, temperature[faces], depth)
    slab = _raster_slab(nodes, right, camera_up, eye, upward, extent, painted.shape)
    image = np.where(np.isfinite(painted), painted, slab)

    norm = Normalize(vmin=vmin, vmax=vmax, clip=True)
    color = plt.get_cmap("inferno")(norm(np.nan_to_num(image, nan=vmin)))
    color[~np.isfinite(image)] = (1.0, 1.0, 1.0, 1.0)
    # The board edge is stored as a sentinel below the temperature scale.
    edge = np.isfinite(image) & (image < vmin - 0.5)
    color[edge] = (0.77, 0.78, 0.80, 1.0)

    fig, ax = plt.subplots(figsize=(8.2, 6.6), dpi=120)
    fig.patch.set_facecolor("white")
    ax.imshow(color, origin="upper", interpolation="bilinear")
    ax.axis("off")
    ax.set_title(title, color="#1c2833", fontsize=12, pad=8)
    bar = fig.colorbar(
        ScalarMappable(norm=norm, cmap="inferno"), ax=ax, fraction=0.046, pad=0.02,
    )
    bar.set_label("°C")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _raster(screen: np.ndarray, vertex_t: np.ndarray, depth: np.ndarray, width: int = 1280):
    """Gouraud temperature image. Nearer faces (larger depth) win."""
    flat = screen.reshape(-1, 2)
    minx, miny = flat.min(axis=0)
    maxx, maxy = flat.max(axis=0)
    span = max(maxx - minx, maxy - miny, 1e-9)
    height = max(32, int(round(width * (maxy - miny) / (maxx - minx))))
    scale = (width - 1) / max(maxx - minx, 1e-9)
    pix = np.empty_like(screen)
    pix[..., 0] = (screen[..., 0] - minx) * scale
    pix[..., 1] = (maxy - screen[..., 1]) * (height - 1) / max(maxy - miny, 1e-9)
    image = np.full((height, width), np.nan, dtype=np.float32)
    nearer = np.full((height, width), -np.inf, dtype=np.float32)
    for tri, temp, dist in zip(pix, vertex_t, depth):
        _paint(image, nearer, tri, temp, dist)
    return image, (minx, miny, maxx, maxy, width, height)


def _paint(image, nearer, tri, temp, dist) -> None:
    lo = np.floor(tri.min(axis=0)).astype(int)
    hi = np.ceil(tri.max(axis=0)).astype(int)
    lo[0] = max(lo[0], 0)
    lo[1] = max(lo[1], 0)
    hi[0] = min(hi[0], image.shape[1] - 1)
    hi[1] = min(hi[1], image.shape[0] - 1)
    if hi[0] < lo[0] or hi[1] < lo[1]:
        return
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    v0, v1, v2 = tri
    den = (v1[1] - v2[1]) * (v0[0] - v2[0]) + (v2[0] - v1[0]) * (v0[1] - v2[1])
    if abs(float(den)) < 1e-8:
        return
    w0 = ((v1[1] - v2[1]) * (gx - v2[0]) + (v2[0] - v1[0]) * (gy - v2[1])) / den
    w1 = ((v2[1] - v0[1]) * (gx - v2[0]) + (v0[0] - v2[0]) * (gy - v2[1])) / den
    w2 = 1.0 - w0 - w1
    inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
    if not np.any(inside):
        return
    value = w0 * temp[0] + w1 * temp[1] + w2 * temp[2]
    z = w0 * dist[0] + w1 * dist[1] + w2 * dist[2]
    view = nearer[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
    keep = inside & (z > view)
    block = image[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
    block[keep] = value[keep]
    view[keep] = z[keep]


def _raster_slab(nodes, right, camera_up, eye, upward: bool, extent, shape):
    """Board sides in a sentinel color, using the same pixels as the surface."""
    minx, miny, maxx, maxy, width, height = extent
    image = np.full(shape, np.nan, dtype=np.float32)
    nearer = np.full(shape, -np.inf, dtype=np.float32)
    x0, x1 = float(nodes[:, 0].min()), float(nodes[:, 0].max())
    y0, y1 = float(nodes[:, 1].min()), float(nodes[:, 1].max())
    z0, z1 = 0.0, 1.6
    quads = [
        [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
        [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
    ]
    scale_x = (width - 1) / max(maxx - minx, 1e-9)
    scale_y = (height - 1) / max(maxy - miny, 1e-9)
    sentinel = -1.0e6
    for quad in quads:
        pts = np.asarray(quad, dtype=float)
        normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if float(normal @ eye) <= 0.0:
            continue
        screen = _project(pts, right, camera_up)
        pix = np.column_stack((
            (screen[:, 0] - minx) * scale_x,
            (maxy - screen[:, 1]) * scale_y,
        ))
        dist = pts @ eye
        for idx in ([0, 1, 2], [0, 2, 3]):
            _paint(image, nearer, pix[idx], np.full(3, sentinel), dist[idx])
    return image
