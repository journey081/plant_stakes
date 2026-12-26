#!/usr/bin/env python3
# Created with AI assistance for Journey018.
"""US Letter parameter map for src/plant_stake.scad.

Writes docs/parameters.pdf, docs/parameters.png, and per-page docs/parameters-N.png.
Pure vector, 0.5 in margins, lower-right title block Journey018 | AI-assisted.

Usage (from the repository root):

    python tools/sheet_plant_stake.py
"""
from __future__ import annotations

import ast
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import iso_hlr  # noqa: E402
import paramdraw  # noqa: E402

SCAD_PATH = ROOT / "src" / "plant_stake.scad"
OUT = ROOT / "docs" / "parameters.png"

_SCAD_ASSIGN = re.compile(r"^([a-z][a-z0-9_]*)\s*=\s*([^;]+);", re.M)


def _load_scad_defaults(path: Path) -> tuple[dict[str, object], dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    vals: dict[str, object] = {}
    raws: dict[str, str] = {}
    for m in _SCAD_ASSIGN.finditer(text):
        name, raw = m.group(1), m.group(2).strip()
        if raw.startswith('"') and raw.endswith('"'):
            vals[name] = raw[1:-1]
            raws[name] = raw
        elif raw == "true":
            vals[name] = True
            raws[name] = raw
        elif raw == "false":
            vals[name] = False
            raws[name] = raw
        else:
            try:
                vals[name] = float(raw) if ("." in raw or "e" in raw.lower()) else int(raw)
                raws[name] = raw
            except ValueError:
                continue
    return vals, raws


CFG, RAW = _load_scad_defaults(SCAD_PATH)

head_width_mm = float(CFG["head_width_mm"])
head_height_mm = float(CFG["head_height_mm"])
head_corner_r_mm = float(CFG["head_corner_r_mm"])
thickness_mm = float(CFG["thickness_mm"])
spike_length_mm = float(CFG["spike_length_mm"])
spike_top_width_mm = float(CFG["spike_top_width_mm"])
spike_tip_width_mm = float(CFG["spike_tip_width_mm"])
rib_width_mm = float(CFG["rib_width_mm"])
rib_height_mm = float(CFG["rib_height_mm"])
inlay_depth_mm = float(CFG["inlay_depth_mm"])
raised_height_mm = float(CFG["raised_height_mm"])
qr_module_mm = float(CFG["qr_module_mm"])
qr_quiet_modules = int(CFG["qr_quiet_modules"])
qr_n = int(CFG["qr_n"])
common_text_size_mm = float(CFG["common_text_size_mm"])
version_text = str(CFG["version_text"])

total_height_mm = spike_length_mm + head_height_mm
qr_pad_mm = (qr_n + 2 * qr_quiet_modules) * qr_module_mm


def _load_qr_matrix(path: Path) -> list[list[int]]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"qr_matrix\s*=\s*(\[.*?\]);", text, flags=re.S)
    if not match:
        raise RuntimeError("qr_matrix missing from plant_stake.scad")
    return ast.literal_eval(match.group(1))


QR_MATRIX = _load_qr_matrix(SCAD_PATH)


def draw_qr_modules(ax, x0: float, y0: float) -> None:
    """Draw dark modules. Matrix row 0 is the top of the code."""
    n = len(QR_MATRIX)
    for r, row in enumerate(QR_MATRIX):
        for c, bit in enumerate(row):
            if not bit:
                continue
            ax.add_patch(Rectangle(
                (x0 + (c + qr_quiet_modules) * qr_module_mm,
                 y0 + (n - 1 - r + qr_quiet_modules) * qr_module_mm),
                qr_module_mm, qr_module_mm,
                facecolor="#111111", edgecolor="none", zorder=4,
            ))

PARAM_C = paramdraw.PARAM_C
DERIVED_C = paramdraw.DERIVED_C
NOTE_C = paramdraw.NOTE_C
EDGE_C = "#1a1a1a"
FILL_C = "#d9d9d9"
MONO = paramdraw.MONO
SANS = paramdraw.SANS

SHEET_TITLE = "plant_stakes/  -  plant_stake.scad  parameter map"
SHEET_SUB = (
    "Two-color PETG plant stake for Bambu Lab A1. Lengths in mm. "
    "Created with AI assistance for Journey018. "
    f"Version {version_text}."
)


def fmt(v: float, nd: int = 2) -> str:
    s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
    if "." not in s:
        s += ".0"
    return s


def dim_h(ax, x0, x1, y, text, color=PARAM_C, fs=7.2, side="above"):
    ax.annotate("", xy=(x1, y), xytext=(x0, y),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.75, mutation_scale=8))
    va = "bottom" if side == "above" else "top"
    off = 0.8 if side == "above" else -0.8
    ax.text((x0 + x1) / 2, y + off, text, ha="center", va=va, fontsize=fs,
            family=MONO, color=color, zorder=9,
            bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=0.92))


def dim_v(ax, y0, y1, x, text, color=PARAM_C, fs=7.0, side="right"):
    ax.annotate("", xy=(x, y1), xytext=(x, y0),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.75, mutation_scale=8))
    ha = "left" if side == "right" else "right"
    off = 0.8 if side == "right" else -0.8
    ax.text(x + off, (y0 + y1) / 2, text, ha=ha, va="center", fontsize=fs,
            family=MONO, color=color, zorder=9,
            bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=0.92))


def draw_front(ax):
    hw = head_width_mm / 2.0
    ax.add_patch(FancyBboxPatch(
        (-hw, spike_length_mm), head_width_mm, head_height_mm,
        boxstyle=f"round,pad=0,rounding_size={head_corner_r_mm}",
        facecolor="#222222", edgecolor=EDGE_C, lw=1.0, zorder=2,
    ))
    ax.fill(
        [-spike_tip_width_mm / 2, spike_tip_width_mm / 2, spike_top_width_mm / 2, -spike_top_width_mm / 2],
        [0, 0, spike_length_mm, spike_length_mm],
        facecolor="#222222", edgecolor=EDGE_C, lw=1.0, zorder=2,
    )
    ax.text(0, spike_length_mm + head_height_mm - 8.0, "San Marzano\nTomato",
            ha="center", va="top", fontsize=8, color="white", family=SANS, weight="bold", zorder=3)
    ax.text(0, spike_length_mm + head_height_mm - 26.0, "Solanum\nlycopersicum\n'San Marzano'",
            ha="center", va="top", fontsize=6.2, color="#f2f2f2", family=SANS, zorder=3)
    pad = qr_pad_mm
    qr_y = spike_length_mm + 3.4
    ax.add_patch(Rectangle((-pad / 2, qr_y), pad, pad, facecolor="#f2f2f2",
                           edgecolor="#f2f2f2", lw=0.4, zorder=3))
    draw_qr_modules(ax, -pad / 2, qr_y)


def draw_back(ax):
    hw = head_width_mm / 2.0
    # Rigid view of the back: X is mirrored relative to the front.
    ax.add_patch(FancyBboxPatch(
        (-hw, spike_length_mm), head_width_mm, head_height_mm,
        boxstyle=f"round,pad=0,rounding_size={head_corner_r_mm}",
        facecolor="#333333", edgecolor=EDGE_C, lw=1.0, zorder=2,
    ))
    ax.fill(
        [-spike_tip_width_mm / 2, spike_tip_width_mm / 2, spike_top_width_mm / 2, -spike_top_width_mm / 2],
        [0, 0, spike_length_mm, spike_length_mm],
        facecolor="#333333", edgecolor=EDGE_C, lw=1.0, zorder=2,
    )
    ax.add_patch(Rectangle((-rib_width_mm / 2, 8.0), rib_width_mm, total_height_mm - 16.0,
                           facecolor="#555555", edgecolor="#111", lw=0.6, zorder=3))
    # Back view mirrors X, so the model +X label appears on the viewer's left.
    ax.text(-12.0, spike_length_mm + head_height_mm / 2, version_text,
            ha="center", va="center", fontsize=6.5, color="#f2f2f2", family=MONO, zorder=4, rotation=-90)


def key_rows():
    rows = [
        ("KEY — USER PARAMETERS", SANS, 11.5, "bold", "#222"),
        ("NAME = value     user setting (edit in src/plant_stake.scad)", MONO, 8.0, "normal", PARAM_C),
        ("NAME = value     derived value (computed, do not edit)", MONO, 8.0, "normal", DERIVED_C),
    ]
    names = [
        "color_part", "inlay_style", "qr_style",
        "head_width_mm", "head_height_mm", "head_corner_r_mm", "thickness_mm",
        "side_margin_mm", "top_margin_mm", "bottom_margin_mm",
        "spike_length_mm", "spike_top_width_mm", "spike_tip_width_mm", "neck_height_mm",
        "enable_back_rib", "rib_width_mm", "rib_height_mm", "rib_inset_mm",
        "show_version", "version_text", "version_size_mm", "version_depth_mm",
        "inlay_depth_mm", "raised_height_mm", "overlap_mm",
        "text_font", "common_text_size_mm", "sci_text_size_mm",
        "common_line_gap_mm", "sci_line_gap_mm", "text_block_gap_mm", "qr_gap_mm",
        "common_line1", "common_line2", "sci_line1", "sci_line2", "sci_line3",
        "qr_module_mm", "qr_quiet_modules", "qr_n", "qr_url",
    ]
    for name in names:
        raw = RAW.get(name, "")
        if len(raw) > 42:
            raw = raw[:39] + "..."
        if name == "qr_url":
            rows.append((f"{name:<22} {RAW.get(name, '')}", MONO, 7.2, "normal", PARAM_C))
        else:
            rows.append((f"{name:<22} {raw}", MONO, 7.6, "normal", PARAM_C))
    rows.append(("Derived", SANS, 10.0, "bold", "#222"))
    rows.append((f"{'total_height_mm':<22} {fmt(total_height_mm)}     spike_length_mm + head_height_mm", MONO, 7.6, "normal", DERIVED_C))
    rows.append((f"{'qr_pad_mm':<22} {fmt(qr_pad_mm)}     (qr_n + 2*quiet) * qr_module_mm", MONO, 7.6, "normal", DERIVED_C))
    rows.append(("Front face is +Z. Flip face-down to print. Back rib keeps the front flat.", SANS, 8.0, "normal", NOTE_C))
    rows.append(("QR quiet zone is 4 modules on every side. Default ECC is M.", SANS, 8.0, "normal", NOTE_C))
    return rows


def write_page_pngs(pdf: Path) -> None:
    docs = pdf.parent
    for old in docs.glob("parameters-*.png"):
        old.unlink()
    if shutil.which("pdftoppm") is None:
        return
    subprocess.check_call(["pdftoppm", "-png", "-r", "120", str(pdf), str(docs / "parameters")])
    # pdftoppm writes parameters-1.png ...


def sheet():
    sh = paramdraw.Sheet(None, None, SHEET_TITLE, SHEET_SUB)

    ax = sh.page("A  Front", (-48, 52), (-18, total_height_mm + 22), letter="A")
    draw_front(ax)
    dim_h(ax, -head_width_mm / 2, head_width_mm / 2, total_height_mm + 8.0,
          f"head_width_mm = {fmt(head_width_mm)}")
    dim_v(ax, spike_length_mm, total_height_mm, 36.0,
          f"head_height_mm = {fmt(head_height_mm)}")
    dim_v(ax, 0.0, spike_length_mm, -38.0,
          f"spike_length_mm = {fmt(spike_length_mm)}", side="left")
    dim_h(ax, -spike_tip_width_mm / 2, spike_tip_width_mm / 2, -8.0,
          f"spike_tip_width_mm = {fmt(spike_tip_width_mm)}", side="below")
    ax.text(-46, total_height_mm + 16.0, f"common_text_size_mm = {fmt(common_text_size_mm)}",
            fontsize=7.0, family=MONO, color=PARAM_C, ha="left")

    axb = sh.page("B  Back", (-48, 52), (-18, total_height_mm + 22), letter="B")
    draw_back(axb)
    dim_v(axb, 0.0, total_height_mm, 36.0, f"total_height_mm = {fmt(total_height_mm)}", color=DERIVED_C)
    dim_h(axb, -rib_width_mm / 2, rib_width_mm / 2, total_height_mm + 8.0,
          f"rib_width_mm = {fmt(rib_width_mm)}")
    axb.text(-46, -12.0, f'version_text = "{version_text}"', fontsize=7.0, family=MONO, color=PARAM_C)

    axc = sh.page("C  Side section", (-28, 24), (-8, 20), letter="C", orientation="landscape")
    # Draw the section larger than life so labels stay readable: 1 unit = 1 mm, window is wide.
    axc.add_patch(Rectangle((2, 2), thickness_mm, 10.0, facecolor="#222", edgecolor=EDGE_C, lw=1.0))
    axc.add_patch(Rectangle((2, 2), inlay_depth_mm, 10.0, facecolor="#f2f2f2", edgecolor="#888", lw=0.6))
    axc.add_patch(Rectangle((2 + thickness_mm, 5.0), rib_height_mm, 4.0, facecolor="#444", edgecolor=EDGE_C, lw=0.8))
    dim_h(axc, 2.0, 2.0 + thickness_mm, 14.4, f"thickness_mm = {fmt(thickness_mm)}")
    axc.annotate(
        f"inlay_depth_mm = {fmt(inlay_depth_mm)}",
        xy=(2.0 + inlay_depth_mm / 2.0, 2.0),
        xytext=(2.0, -1.6),
        fontsize=7.0, family=MONO, color=PARAM_C, ha="left", va="top",
        arrowprops=dict(arrowstyle="-", color=PARAM_C, lw=0.6),
        bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"),
    )
    axc.annotate(
        f"rib_height_mm = {fmt(rib_height_mm)}",
        xy=(2.0 + thickness_mm + rib_height_mm, 7.0),
        xytext=(10.5, 9.5),
        fontsize=7.0, family=MONO, color=PARAM_C, ha="left", va="center",
        arrowprops=dict(arrowstyle="-", color=PARAM_C, lw=0.6),
        bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"),
    )
    axc.text(2.0, 12.6, "front  +Z", fontsize=7.0, family=SANS, color=NOTE_C)
    axc.annotate(
        f"raised_height_mm = {fmt(raised_height_mm)}",
        xy=(2.0, 8.4),
        xytext=(-5.4, 8.4),
        fontsize=7.0, family=MONO, color=PARAM_C, ha="left", va="center",
        arrowprops=dict(arrowstyle="-", color=PARAM_C, lw=0.6),
        bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"),
    )

    axd = sh.page("D  QR detail", (-30, 30), (-32, 30), letter="D")
    pad = qr_pad_mm
    axd.add_patch(Rectangle((-pad / 2, -pad / 2), pad, pad, facecolor="#f4f4f4", edgecolor=EDGE_C, lw=1.0))
    draw_qr_modules(axd, -pad / 2, -pad / 2)
    inner = qr_n * qr_module_mm
    axd.add_patch(Rectangle((-inner / 2, -inner / 2), inner, inner, facecolor="none",
                            edgecolor=PARAM_C, lw=0.8, ls=(0, (2, 1.5))))
    dim_h(axd, -pad / 2, pad / 2, pad / 2 + 3.6, f"qr_pad_mm = {fmt(qr_pad_mm)}", color=DERIVED_C)
    axd.annotate(
        f"qr_module_mm = {fmt(qr_module_mm)}",
        xy=(-inner / 2 + qr_module_mm / 2, -inner / 2),
        xytext=(-8.0, -pad / 2 - 5.5),
        fontsize=7.2, family=MONO, color=PARAM_C, ha="center",
        arrowprops=dict(arrowstyle="-", color=PARAM_C, lw=0.6),
        bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"),
    )
    axd.text(10.0, -pad / 2 - 5.5, f"qr_quiet_modules = {qr_quiet_modules}\nqr_n = {qr_n}",
             ha="left", va="center", fontsize=7.2, family=MONO, color=PARAM_C)

    iso_specs = [
        ("E  Top isometric  (Front, vector hidden-line)", "E",
         {"rotx_deg": 58.0, "rotz_deg": 22.0, "flip_x_180": False, "crease_deg": 28.0},
         "Top Front: flat face, lettering, QR pad, tapered spike."),
        ("F  Bottom isometric  (Back, vector hidden-line)", "F",
         {"rotx_deg": 52.0, "rotz_deg": 28.0, "flip_x_180": True, "crease_deg": 28.0},
         "Bottom Back, rigid 180 deg flip about X: rib and version."),
    ]
    # Black body carries the front inlay pockets, back rib, and embossed version.
    # The assembled two-color mesh is coplanar on the front and hides those edges.
    hlr_list = iso_hlr.iso_hlr_from_scad(
        SCAD_PATH,
        [spec[2] for spec in iso_specs],
        extra_args=["-D", 'color_part="black"'],
    )
    for (title, letter, _cam, caption), hlr in zip(iso_specs, hlr_list):
        x0, x1, y0, y1 = hlr["bounds"]
        pad_x = max(8.0, (x1 - x0) * 0.18)
        pad_y_bot = max(10.0, (y1 - y0) * 0.24)
        pad_y_top = max(8.0, (y1 - y0) * 0.22)
        axi = sh.page(title, (x0 - pad_x, x1 + pad_x), (y0 - pad_y_bot, y1 + pad_y_top),
                      letter=letter, orientation="landscape")
        iso_hlr.draw_iso_hlr(axi, hlr, show_hidden=True)
        axi.text(0.03, 0.04, caption + "  Solid = visible.  Dashed = hidden.  Pure vector HLR.",
                 transform=axi.transAxes, fontsize=6.4, family=SANS, color=NOTE_C,
                 ha="left", va="bottom", zorder=20,
                 bbox=dict(boxstyle="square,pad=0.22", fc="white", ec="none", alpha=0.92))

    rows = key_rows()
    # Split key across pages so lines never crowd.
    chunks = [rows[:28], rows[28:]]
    for i, chunk in enumerate(chunks, start=1):
        axk = sh.page_free(f"KEY ({i} of {len(chunks)})", letter=f"Key {i}")
        y = 0.98
        for text, fam, fs, weight, color in chunk:
            axk.text(0.02, y, text, fontsize=fs, family=fam, weight=weight, color=color, va="top", ha="left")
            y -= 0.034 if weight != "bold" else 0.040

    OUT.parent.mkdir(parents=True, exist_ok=True)
    png, pdf = sh.save(OUT)
    write_page_pngs(pdf)
    print(png)
    print(pdf)
    print("pages", sh.pdf_pages)
    return png, pdf


if __name__ == "__main__":
    sheet()
