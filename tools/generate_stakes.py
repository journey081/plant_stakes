#!/usr/bin/env python3
# Created with AI assistance for Journey018.
"""Generate plant-stake OpenSCAD wrappers and optional Manifold mesh exports.

Reads the journey081/plants catalog (assets/plants-data.js), builds a real QR
matrix for https://journey081.github.io/plants/<slug>/, wraps common and
scientific names to fit the stake head, and writes per-plant .scad files.

Usage (from the repository root):

    python tools/generate_stakes.py --plants-js data/plants-data.js --slug san-marzano-tomato
    python tools/generate_stakes.py --fetch --all --out out
    python tools/generate_stakes.py --csv examples/sample_inventory.csv --export-stl
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import qrcode
from qrcode.constants import (
    ERROR_CORRECT_H,
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCAD = ROOT / "src" / "plant_stake.scad"
DEFAULT_PLANTS = ROOT / "data" / "plants-data.js"
PLANTS_URL = "https://raw.githubusercontent.com/journey081/plants/main/assets/plants-data.js"
BASE_URL = "https://journey081.github.io/plants/{slug}/"

# OpenSCAD Liberation Sans Bold renders wider than fontTools advance widths.
# Calibrated from "San Marzano" at size 6.0: OpenSCAD 50.83 mm vs advances.
OPENSCAD_WIDTH_SCALE = 50.83 / 37.01

ECC_MAP = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H,
}

HEAD_WIDTH_MM = 52.0
USABLE_WIDTH_MM = 50.0
COMMON_SIZE_MM = 4.8
SCI_SIZE_MM = 4.8
QR_MODULE_MM = 0.90
QR_QUIET = 4
QR_MODULE_MIN_MM = 0.80


def find_openscad() -> str:
    env = os.environ.get("OPENSCAD")
    if env:
        return env
    for name in ("openscad-nightly", "openscad", "/tmp/squashfs-root/AppRun"):
        found = shutil.which(name) if not name.startswith("/") else (name if Path(name).is_file() else None)
        if found:
            return found
    raise RuntimeError("OpenSCAD binary not found. Set OPENSCAD.")


def parse_plants_js(text: str) -> list[dict]:
    """Parse window.PLANTS_DATA = [...]; into a list of plant dicts."""
    match = re.search(r"window\.PLANTS_DATA\s*=\s*(\[.*\])\s*;", text, flags=re.S)
    if not match:
        raise ValueError("plants-data.js does not contain window.PLANTS_DATA = [...]")
    raw = match.group(1)
    # The catalog is JSON-compatible once trailing commas are removed.
    raw = re.sub(r",\s*([\]}])", r"\1", raw)
    data = json.loads(raw)
    if not isinstance(data, list) or not data:
        raise ValueError("PLANTS_DATA is empty")
    return data


def load_plants(*, plants_js: Path | None, fetch: bool) -> list[dict]:
    if fetch:
        with urllib.request.urlopen(PLANTS_URL, timeout=30) as resp:
            text = resp.read().decode("utf-8")
        return parse_plants_js(text)
    path = plants_js or DEFAULT_PLANTS
    return parse_plants_js(path.read_text(encoding="utf-8"))


def plants_by_slug(plants: list[dict]) -> dict[str, dict]:
    return {p["slug"]: p for p in plants}


def plant_url(slug: str) -> str:
    return BASE_URL.format(slug=slug)


def qr_matrix(url: str, ecc: str = "M") -> tuple[int, list[list[int]]]:
    qr = qrcode.QRCode(error_correction=ECC_MAP[ecc], border=0, box_size=1)
    qr.add_data(url)
    qr.make(fit=True)
    rows = [[1 if cell else 0 for cell in row] for row in qr.get_matrix()]
    n = len(rows)
    if any(len(row) != n for row in rows):
        raise RuntimeError("QR matrix is not square")
    return n, rows


def quiet_zone_ok(n: int, quiet: int = QR_QUIET) -> bool:
    return quiet >= 4 and n >= 21


_FONT = None


def _font():
    global _FONT
    if _FONT is None:
        from fontTools.ttLib import TTFont

        path = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
        if not path.is_file():
            path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        _FONT = TTFont(str(path))
    return _FONT


def text_width_mm(text: str, size_mm: float) -> float:
    font = _font()
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    upem = font["head"].unitsPerEm
    width = 0
    for ch in text:
        name = cmap.get(ord(ch)) or cmap.get(ord("?"))
        width += hmtx[name][0]
    return (width / upem) * size_mm * OPENSCAD_WIDTH_SCALE


def wrap_lines(text: str, size_mm: float, max_lines: int, usable_mm: float = USABLE_WIDTH_MM) -> list[str]:
    text = " ".join((text or "").split())
    if not text:
        return []
    if text_width_mm(text, size_mm) <= usable_mm:
        return [text]
    words = text.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if text_width_mm(candidate, size_mm) <= usable_mm:
            current = candidate
            continue
        if current:
            lines.append(current)
        current = word
        if text_width_mm(current, size_mm) > usable_mm:
            # Keep the token; caller may shrink size. Do not split mid-word.
            lines.append(current)
            current = ""
    if current:
        lines.append(current)
    if len(lines) <= max_lines and all(text_width_mm(line, size_mm) <= usable_mm + 0.05 for line in lines):
        return lines
    # Shrink until the wrapped lines fit, but keep stroke-capable size.
    size = size_mm
    while size > 4.6:
        size = round(size - 0.1, 1)
        retry = wrap_lines_at(text, size, max_lines, usable_mm)
        if retry is not None:
            return retry
    return lines[:max_lines]


def wrap_lines_at(text: str, size_mm: float, max_lines: int, usable_mm: float) -> list[str] | None:
    words = text.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        if text_width_mm(word, size_mm) > usable_mm:
            return None
        candidate = word if not current else f"{current} {word}"
        if text_width_mm(candidate, size_mm) <= usable_mm:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) <= max_lines:
        return lines
    return None


def fit_text_size(lines: list[str], start_size: float, usable_mm: float = USABLE_WIDTH_MM) -> float:
    size = start_size
    while size > 4.6 and any(text_width_mm(line, size) > usable_mm for line in lines):
        size = round(size - 0.1, 1)
    return size


def choose_module_mm(n: int, head_width: float = HEAD_WIDTH_MM) -> float:
    pad_modules = n + 2 * QR_QUIET
    module = QR_MODULE_MM
    while module > QR_MODULE_MIN_MM and pad_modules * module > head_width - 4.0:
        module = round(module - 0.05, 2)
    if pad_modules * module > head_width - 2.0:
        raise ValueError(f"QR pad does not fit head: n={n} module={module}")
    return module


def scad_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def scad_matrix(rows: list[list[int]]) -> str:
    body = ",\n".join("        [" + ",".join(str(c) for c in row) + "]" for row in rows)
    return "[\n" + body + "\n    ]"


def write_wrapper(
    path: Path,
    *,
    common_lines: list[str],
    sci_lines: list[str],
    url: str,
    qr_n: int,
    matrix: list[list[int]],
    module_mm: float,
    common_size: float,
    sci_size: float,
    ecc: str,
    inlay_style: str,
    qr_style: str,
) -> None:
    common = (common_lines + ["", ""])[:2]
    sci = (sci_lines + ["", "", ""])[:3]
    geom = ROOT / "src" / "plant_stake_geom.scad"
    rel = os.path.relpath(geom, path.parent)
    text = f"""// Generated plant stake wrapper. Created with AI assistance for Journey018.
// QR URL: {url}
// ECC: {ecc}
color_part = "all";
inlay_style = {scad_string(inlay_style)};
qr_style = {scad_string(qr_style)};
head_width_mm = 52.0;
head_height_mm = 85.0;
head_corner_r_mm = 3.0;
thickness_mm = 3.6;
side_margin_mm = 1.8;
top_margin_mm = 6.0;
bottom_margin_mm = 3.4;
spike_length_mm = 100.0;
spike_top_width_mm = 14.0;
spike_tip_width_mm = 3.2;
neck_height_mm = 6.0;
enable_back_rib = true;
rib_width_mm = 4.0;
rib_height_mm = 1.6;
rib_inset_mm = 8.0;
inspect_back = false;
show_version = true;
version_text = "20261226-01";
version_size_mm = 3.6;
version_depth_mm = 0.6;
inlay_depth_mm = 0.6;
raised_height_mm = 0.4;
overlap_mm = 0.02;
text_font = "Liberation Sans:style=Bold";
common_text_size_mm = {common_size:.1f};
sci_text_size_mm = {sci_size:.1f};
common_line_gap_mm = 1.6;
sci_line_gap_mm = 1.5;
text_block_gap_mm = 1.8;
qr_gap_mm = 2.4;
common_line1 = {scad_string(common[0])};
common_line2 = {scad_string(common[1])};
sci_line1 = {scad_string(sci[0])};
sci_line2 = {scad_string(sci[1])};
sci_line3 = {scad_string(sci[2])};
qr_module_mm = {module_mm:.2f};
qr_quiet_modules = {QR_QUIET};
qr_n = {int(qr_n)};
qr_url = {scad_string(url)};
qr_matrix =
    {scad_matrix(matrix)};
include <{rel}>
plant_stake();
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def export_mesh(scad_path: Path, out_path: Path, color_part: str, openscad: str) -> None:
    cmd = [
        openscad,
        "--backend=manifold",
        "--render=force",
        "--export-format=binstl" if out_path.suffix == ".stl" else "--export-format=3mf",
        "-D",
        f'color_part="{color_part}"',
        "-o",
        str(out_path),
        str(scad_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    log = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0 or "ERROR" in log or "Status:     NoError" not in log:
        raise RuntimeError(f"OpenSCAD export failed for {scad_path} ({color_part}):\n{log}")


def resolve_record(
    *,
    slug: str | None,
    common: str | None,
    sci: str | None,
    url: str | None,
    catalog: dict[str, dict],
) -> dict:
    rec = dict(catalog.get(slug, {})) if slug else {}
    if slug and slug not in catalog and not (common and url):
        raise SystemExit(f"Unknown slug: {slug}")
    out_slug = slug or re.sub(r"[^a-z0-9]+", "-", (common or "custom").lower()).strip("-")
    return {
        "slug": out_slug,
        "common": common or rec.get("common") or out_slug,
        "sci": sci or rec.get("sci") or "",
        "url": url or (plant_url(slug) if slug else ""),
        "qty": 1,
    }


def records_from_csv(path: Path, catalog: dict[str, dict]) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "slug" not in reader.fieldnames:
            raise SystemExit("CSV must include a slug column")
        for raw in reader:
            slug = (raw.get("slug") or "").strip()
            if not slug:
                continue
            rec = resolve_record(
                slug=slug,
                common=(raw.get("common") or "").strip() or None,
                sci=(raw.get("sci") or "").strip() or None,
                url=(raw.get("url") or "").strip() or None,
                catalog=catalog,
            )
            qty_raw = (raw.get("qty") or "1").strip() or "1"
            rec["qty"] = int(qty_raw)
            rows.append(rec)
    return rows


def generate_one(rec: dict, out_dir: Path, args, openscad: str | None) -> dict:
    common_lines = wrap_lines(rec["common"], COMMON_SIZE_MM, 2)
    sci_lines = wrap_lines(rec["sci"], SCI_SIZE_MM, 3) if rec["sci"] else []
    common_size = fit_text_size(common_lines, COMMON_SIZE_MM)
    sci_size = fit_text_size(sci_lines, SCI_SIZE_MM) if sci_lines else SCI_SIZE_MM
    if not rec["url"]:
        raise SystemExit(f"No URL for {rec['slug']}")
    n, matrix = qr_matrix(rec["url"], args.ecc)
    module = choose_module_mm(n)
    scad_path = out_dir / f"{rec['slug']}.scad"
    write_wrapper(
        scad_path,
        common_lines=common_lines,
        sci_lines=sci_lines,
        url=rec["url"],
        qr_n=n,
        matrix=matrix,
        module_mm=module,
        common_size=common_size,
        sci_size=sci_size,
        ecc=args.ecc,
        inlay_style=args.inlay_style,
        qr_style=args.qr_style,
    )
    result = {
        "slug": rec["slug"],
        "qty": rec.get("qty", 1),
        "url": rec["url"],
        "qr_n": n,
        "quiet_modules": QR_QUIET,
        "module_mm": module,
        "common_lines": common_lines,
        "sci_lines": sci_lines,
        "scad": str(scad_path),
    }
    if args.export_stl or args.export_3mf:
        if openscad is None:
            openscad = find_openscad()
        if args.export_stl:
            black = out_dir / f"{rec['slug']}_black.stl"
            white = out_dir / f"{rec['slug']}_white.stl"
            export_mesh(scad_path, black, "black", openscad)
            export_mesh(scad_path, white, "white", openscad)
            result["black_stl"] = str(black)
            result["white_stl"] = str(white)
        if args.export_3mf:
            mf = out_dir / f"{rec['slug']}.3mf"
            export_mesh(scad_path, mf, "all", openscad)
            result["3mf"] = str(mf)
    return result


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Generate multi-color PETG plant stakes")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--plants-js", type=Path, default=None, help="Local plants-data.js path")
    src.add_argument("--fetch", action="store_true", help=f"Fetch catalog from {PLANTS_URL}")
    ap.add_argument("--slug", help="Generate one catalog slug")
    ap.add_argument("--slugs", help="Comma-separated catalog slugs")
    ap.add_argument("--all", action="store_true", help="Generate every catalog plant")
    ap.add_argument("--csv", type=Path, help="Inventory CSV with slug[,qty,common,sci,url]")
    ap.add_argument("--common", help="Custom common name")
    ap.add_argument("--sci", help="Custom scientific name")
    ap.add_argument("--url", help="Custom QR URL")
    ap.add_argument("--out", type=Path, default=ROOT / "out", help="Output directory (gitignored)")
    ap.add_argument("--ecc", default="M", choices=sorted(ECC_MAP), help="QR error correction")
    ap.add_argument("--inlay-style", default="flush", choices=("flush", "raised"))
    ap.add_argument(
        "--qr-style",
        default="white_pad_black_modules",
        choices=("white_pad_black_modules", "white_modules_on_black"),
    )
    ap.add_argument("--export-stl", action="store_true", help="Export paired black/white STL files")
    ap.add_argument("--export-3mf", action="store_true", help="Export a multi-body 3MF")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    plants = load_plants(plants_js=args.plants_js, fetch=args.fetch)
    catalog = plants_by_slug(plants)
    records: list[dict] = []
    if args.csv:
        records = records_from_csv(args.csv, catalog)
    elif args.all:
        records = [
            resolve_record(slug=p["slug"], common=None, sci=None, url=None, catalog=catalog)
            for p in plants
        ]
    elif args.slugs:
        for slug in [s.strip() for s in args.slugs.split(",") if s.strip()]:
            records.append(resolve_record(slug=slug, common=None, sci=None, url=None, catalog=catalog))
    elif args.slug or args.common or args.url:
        records.append(
            resolve_record(
                slug=args.slug,
                common=args.common,
                sci=args.sci,
                url=args.url,
                catalog=catalog,
            )
        )
    else:
        raise SystemExit("Specify --slug, --slugs, --all, --csv, or --common/--url")

    args.out.mkdir(parents=True, exist_ok=True)
    openscad = None
    manifest = []
    for rec in records:
        manifest.append(generate_one(rec, args.out, args, openscad))
        print(f"wrote {rec['slug']}  QR {manifest[-1]['qr_n']}x{manifest[-1]['qr_n']}  {rec['url']}")
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
