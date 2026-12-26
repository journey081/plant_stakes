#!/usr/bin/env python3
# Created with AI assistance for Journey018.
"""Pure-vector orthographic isometric hidden-line renderer for parameter PDFs.

Projects a watertight triangle mesh (exported from OpenSCAD or loaded from a
binary STL) to 2D orthographic isometric coordinates, extracts silhouette and
sharp crease edges, classifies each segment as visible or hidden using
Shapely STRtree + exact triangle-plane depth testing, and draws pure vector
LineCollections onto a Matplotlib axes (zero raster images, so PDFs keep no
/Subtype /Image entries).

Usage as a library:
    from iso_hlr import export_scad_stl, load_binary_stl, draw_iso_hlr

Requires only numpy, shapely, and matplotlib.
"""
from __future__ import annotations

import math
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from matplotlib.collections import LineCollection
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

VISIBLE_EDGE_C = "#1f1f1f"
VISIBLE_CREASE_C = "#333333"
HIDDEN_EDGE_C = "#8d99a6"


def find_openscad() -> str:
    """Locate an OpenSCAD binary (Manifold-capable build recommended)."""
    env = os.environ.get("OPENSCAD")
    if env:
        return env
    for name in (
        "openscad-nightly",
        "openscad.com",
        "openscad",
        r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
        r"C:\Program Files\OpenSCAD\openscad.com",
    ):
        found = shutil.which(name)
        if found:
            return found
        if Path(name).is_file():
            return name
    raise RuntimeError("OpenSCAD binary not found. Set OPENSCAD env var.")


def export_scad_stl(scad_path: Path, stl_path: Path, extra_args: list[str] | None = None,
                    openscad: str | None = None) -> None:
    """Export a .scad file to binary STL using OpenSCAD's Manifold backend."""
    exe = openscad or find_openscad()
    cmd = [
        exe,
        "--backend=manifold",
        "--render=force",
        "--export-format=binstl",
        *(extra_args or []),
        "-o",
        str(stl_path),
        str(scad_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    log = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0 or "ERROR" in log:
        raise RuntimeError(f"OpenSCAD STL export failed:\n{log}")


def load_binary_stl(path: Path) -> np.ndarray:
    """Load triangles from a binary STL as an (N, 3, 3) float64 array."""
    raw = Path(path).read_bytes()
    if len(raw) < 84:
        raise ValueError(f"File too small to be a binary STL: {path}")
    n_tris = int(np.frombuffer(raw[80:84], dtype="<u4")[0])
    expected = 84 + n_tris * 50
    if len(raw) != expected:
        raise ValueError(f"Binary STL size mismatch for {path}: got {len(raw)}, expected {expected}")
    dtype = np.dtype([
        ("normal", "<f4", (3,)),
        ("verts", "<f4", (3, 3)),
        ("attr", "<u2"),
    ])
    data = np.frombuffer(raw[84:], dtype=dtype, count=n_tris)
    return data["verts"].astype(np.float64)


def _weld_vertices(tris: np.ndarray, tol: float = 1e-4) -> tuple[np.ndarray, np.ndarray]:
    """Merge coincident vertices so adjacent triangles share indices."""
    flat = tris.reshape(-1, 3)
    quant = np.round(flat / tol).astype(np.int64)
    _, unique_idx, inv = np.unique(quant, axis=0, return_index=True, return_inverse=True)
    verts = flat[unique_idx]
    faces = inv.reshape(-1, 3)
    return verts, faces


def _camera_matrix(rotx_deg: float, rotz_deg: float, flip_x_180: bool = False) -> np.ndarray:
    """Orthographic camera rotation matrix matching OpenSCAD's --camera conventions.

    After multiplying p @ R.T:
      - x runs right on the page
      - y runs up on the page
      - z points toward the viewer (+Z = closer)
    """
    rz = math.radians(-rotz_deg)
    rx = math.radians(-rotx_deg)
    cz, sz = math.cos(rz), math.sin(rz)
    cx, sx = math.cos(rx), math.sin(rx)
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    R = Rx @ Rz
    if flip_x_180:
        # Rigid 180-degree rotation about world X (not a mirror) so the bottom
        # face turns upward with true chirality.
        F = np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])
        R = R @ F
    return R


def _extract_feature_edges(
    faces: np.ndarray,
    normals: np.ndarray,
    crease_deg: float = 22.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (silhouette_edges, crease_edges, hidden_candidates) as (M, 2) index arrays.

    An edge is:
      - silhouette: exactly one incident triangle is front-facing (nz > 0)
      - crease: both incident triangles are front-facing and dihedral angle >= crease_deg
      - hidden_candidate: both incident triangles are back-facing and dihedral angle >= crease_deg
    """
    cos_thresh = math.cos(math.radians(crease_deg))
    front = normals[:, 2] > 1e-7

    edge_map: dict[tuple[int, int], list[int]] = defaultdict(list)
    for fi in range(len(faces)):
        a, b, c = int(faces[fi, 0]), int(faces[fi, 1]), int(faces[fi, 2])
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            edge_map[key].append(fi)

    sil: list[tuple[int, int]] = []
    crease: list[tuple[int, int]] = []
    hid: list[tuple[int, int]] = []

    for (u, v), adj in edge_map.items():
        if len(adj) == 1:
            sil.append((u, v))
            continue
        f0, f1 = adj[0], adj[1]
        fr0, fr1 = bool(front[f0]), bool(front[f1])
        if fr0 != fr1:
            sil.append((u, v))
            continue
        dot = float(np.dot(normals[f0], normals[f1]))
        if dot < cos_thresh:
            if fr0:
                crease.append((u, v))
            else:
                hid.append((u, v))

    empty = np.empty((0, 2), dtype=np.int64)
    return (
        np.array(sil, dtype=np.int64) if sil else empty,
        np.array(crease, dtype=np.int64) if crease else empty,
        np.array(hid, dtype=np.int64) if hid else empty,
    )


def _split_edges(
    verts: np.ndarray,
    edges: np.ndarray,
    max_step: float = 0.75,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Subdivide edges into segments of length <= max_step for accurate HLR."""
    if len(edges) == 0:
        empty = np.empty((0, 2, 2), dtype=np.float64)
        return empty, np.empty((0, 3), dtype=np.float64), np.empty((0,), dtype=np.int64)

    p0 = verts[edges[:, 0]]
    p1 = verts[edges[:, 1]]
    seg_len_2d = np.hypot(p1[:, 0] - p0[:, 0], p1[:, 1] - p0[:, 1])
    counts = np.maximum(1, np.ceil(seg_len_2d / max_step).astype(np.int64))

    total = int(counts.sum())
    segs_2d = np.empty((total, 2, 2), dtype=np.float64)
    mids_3d = np.empty((total, 3), dtype=np.float64)
    parent = np.empty((total,), dtype=np.int64)

    pos = 0
    for ei in range(len(edges)):
        n = int(counts[ei])
        a = p0[ei]
        b = p1[ei]
        t = np.linspace(0.0, 1.0, n + 1)
        pts = a[None, :] + (b - a)[None, :] * t[:, None]
        segs_2d[pos:pos + n, 0, :] = pts[:-1, :2]
        segs_2d[pos:pos + n, 1, :] = pts[1:, :2]
        mids_3d[pos:pos + n, :] = 0.5 * (pts[:-1] + pts[1:])
        parent[pos:pos + n] = ei
        pos += n

    return segs_2d, mids_3d, parent


def _classify_visibility(
    mids_3d: np.ndarray,
    parent: np.ndarray,
    edges: np.ndarray,
    tree: STRtree,
    tri_verts: np.ndarray,
    tri_z_params: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray],
    eps: float = 0.12,
) -> np.ndarray:
    """Return boolean array: True if midpoint is visible (unoccluded).

    Triangles that share an endpoint vertex with the tested edge are ignored so
    tangent faces on smooth fillets never self-occlude their own silhouette.
    """
    if len(mids_3d) == 0:
        return np.empty((0,), dtype=bool)

    nx, ny, nz, d_plane, zmin, zmax = tri_z_params
    pts = [Point(float(x), float(y)) for x, y in mids_3d[:, :2]]
    q_pt, q_tri = tree.query(pts, predicate="intersects")

    visible = np.ones(len(mids_3d), dtype=bool)
    if len(q_pt) == 0:
        return visible

    e_idx = parent[q_pt]
    eu = edges[e_idx, 0]
    ev = edges[e_idx, 1]
    tv = tri_verts[q_tri]
    not_incident = ~(
        (tv[:, 0] == eu) | (tv[:, 1] == eu) | (tv[:, 2] == eu) |
        (tv[:, 0] == ev) | (tv[:, 1] == ev) | (tv[:, 2] == ev)
    )
    if not np.any(not_incident):
        return visible

    q_pt = q_pt[not_incident]
    q_tri = q_tri[not_incident]

    mx = mids_3d[q_pt, 0]
    my = mids_3d[q_pt, 1]
    mz = mids_3d[q_pt, 2]

    # Exact plane depth: nx*x + ny*y + nz*z = d_plane  =>  z = (d - nx*x - ny*y) / nz
    nz_sel = nz[q_tri]
    safe = np.abs(nz_sel) > 0.03
    z_hit = np.where(
        safe,
        (d_plane[q_tri] - nx[q_tri] * mx - ny[q_tri] * my) / np.where(safe, nz_sel, 1.0),
        zmax[q_tri],
    )
    z_hit = np.clip(z_hit, zmin[q_tri], zmax[q_tri])
    occluded = z_hit > (mz + eps)
    if np.any(occluded):
        visible[q_pt[occluded]] = False
    return visible


def _merge_runs(segs_2d: np.ndarray, parent: np.ndarray, mask: np.ndarray) -> list[np.ndarray]:
    """Merge consecutive masked sub-segments from the same parent edge."""
    if not np.any(mask):
        return []
    idx = np.flatnonzero(mask)
    out: list[np.ndarray] = []
    start = int(idx[0])
    prev = start
    for cur_v in idx[1:]:
        cur = int(cur_v)
        if cur == prev + 1 and parent[cur] == parent[prev]:
            prev = cur
        else:
            out.append(np.array([segs_2d[start, 0], segs_2d[prev, 1]], dtype=np.float64))
            start = cur
            prev = cur
    out.append(np.array([segs_2d[start, 0], segs_2d[prev, 1]], dtype=np.float64))
    return out


def compute_iso_hlr(
    tris: np.ndarray,
    rotx_deg: float = 48.0,
    rotz_deg: float = 28.0,
    flip_x_180: bool = False,
    crease_deg: float = 22.0,
    max_step: float = 0.75,
    depth_eps: float = 0.12,
) -> dict[str, object]:
    """Compute projected visible and hidden vector segments from mesh triangles."""
    verts_raw, faces = _weld_vertices(tris)
    R = _camera_matrix(rotx_deg, rotz_deg, flip_x_180=flip_x_180)
    verts = verts_raw @ R.T

    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(cross, axis=1)
    keep_f = norms > 1e-10
    normals = np.zeros_like(cross)
    normals[keep_f] = cross[keep_f] / norms[keep_f, None]

    # Build STRtree of front-facing triangles in 2D for occlusion tests.
    front_idx = np.flatnonzero(keep_f & (normals[:, 2] > 1e-6))
    tri_polys = []
    f_verts = []
    f_nx, f_ny, f_nz, f_d, f_zmin, f_zmax = [], [], [], [], [], []
    for fi in front_idx:
        a, b, c = v0[fi], v1[fi], v2[fi]
        # Skip degenerate 2D projections (almost edge-on).
        area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if area2 < 1e-5:
            continue
        tri_polys.append(Polygon([(a[0], a[1]), (b[0], b[1]), (c[0], c[1])]))
        f_verts.append(faces[fi])
        n = normals[fi]
        f_nx.append(n[0])
        f_ny.append(n[1])
        f_nz.append(n[2])
        f_d.append(float(np.dot(n, a)))
        zs = (a[2], b[2], c[2])
        f_zmin.append(min(zs))
        f_zmax.append(max(zs))

    tree = STRtree(tri_polys)
    tri_verts = np.asarray(f_verts, dtype=np.int64)
    tri_z_params = (
        np.asarray(f_nx, dtype=np.float64),
        np.asarray(f_ny, dtype=np.float64),
        np.asarray(f_nz, dtype=np.float64),
        np.asarray(f_d, dtype=np.float64),
        np.asarray(f_zmin, dtype=np.float64),
        np.asarray(f_zmax, dtype=np.float64),
    )

    sil_e, crease_e, hid_e = _extract_feature_edges(faces, normals, crease_deg=crease_deg)

    sil_s, sil_m, sil_p = _split_edges(verts, sil_e, max_step=max_step)
    sil_vis = _classify_visibility(sil_m, sil_p, sil_e, tree, tri_verts, tri_z_params, eps=depth_eps)

    cr_s, cr_m, cr_p = _split_edges(verts, crease_e, max_step=max_step)
    cr_vis = _classify_visibility(cr_m, cr_p, crease_e, tree, tri_verts, tri_z_params, eps=depth_eps)

    # Back-side edges are hidden behind the solid by definition.
    hi_s, _hi_m, hi_p = _split_edges(verts, hid_e, max_step=max_step * 2.0)

    vis_sil = _merge_runs(sil_s, sil_p, sil_vis)
    vis_crease = _merge_runs(cr_s, cr_p, cr_vis)
    hid_segs = (
        _merge_runs(sil_s, sil_p, ~sil_vis)
        + _merge_runs(cr_s, cr_p, ~cr_vis)
        + _merge_runs(hi_s, hi_p, np.ones(len(hi_s), dtype=bool))
    )

    xs = verts[:, 0]
    ys = verts[:, 1]
    return {
        "vis_sil": vis_sil,
        "vis_crease": vis_crease,
        "hid_segs": hid_segs,
        "bounds": (float(xs.min()), float(xs.max()), float(ys.min()), float(ys.max())),
    }


def draw_iso_hlr(
    ax,
    hlr: dict[str, object],
    show_hidden: bool = True,
    sil_lw: float = 1.05,
    crease_lw: float = 0.62,
    hidden_lw: float = 0.36,
) -> tuple[float, float, float, float]:
    """Render computed HLR edge lists as pure vector LineCollections on `ax`."""
    hid_segs = hlr["hid_segs"]
    vis_crease = hlr["vis_crease"]
    vis_sil = hlr["vis_sil"]

    if show_hidden and hid_segs:
        ax.add_collection(
            LineCollection(
                hid_segs,
                colors=HIDDEN_EDGE_C,
                linewidths=hidden_lw,
                linestyles=(0, (3.2, 2.6)),
                capstyle="round",
                zorder=2,
            )
        )
    if vis_crease:
        ax.add_collection(
            LineCollection(
                vis_crease,
                colors=VISIBLE_CREASE_C,
                linewidths=crease_lw,
                capstyle="round",
                zorder=4,
            )
        )
    if vis_sil:
        ax.add_collection(
            LineCollection(
                vis_sil,
                colors=VISIBLE_EDGE_C,
                linewidths=sil_lw,
                capstyle="round",
                zorder=5,
            )
        )
    return hlr["bounds"]


def iso_hlr_from_scad(
    scad_path: Path,
    views: list[dict[str, object]],
    extra_args: list[str] | None = None,
    openscad: str | None = None,
) -> list[dict[str, object]]:
    """Export a .scad once to a temporary binary STL and compute multiple HLR views."""
    with tempfile.TemporaryDirectory() as tmp:
        stl = Path(tmp) / "model.stl"
        export_scad_stl(scad_path, stl, extra_args=extra_args, openscad=openscad)
        tris = load_binary_stl(stl)
    return [compute_iso_hlr(tris, **v) for v in views]
