# Created with AI assistance for Journey018.
"""Prototype checks for plant stakes: drawings, generator, Manifold, QR decode."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

import pytest
import zxingcpp
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

PDF = ROOT / "docs" / "parameters.pdf"
LETTER = {(612.0, 792.0), (792.0, 612.0)}
SCAD = ROOT / "src" / "plant_stake.scad"


def _openscad() -> str:
    import os
    import shutil

    env = os.environ.get("OPENSCAD")
    if env:
        return env
    for name in ("openscad-nightly", "openscad", "/tmp/squashfs-root/AppRun"):
        found = shutil.which(name) if not name.startswith("/") else (name if Path(name).is_file() else None)
        if found:
            return found
    pytest.skip("OpenSCAD not available")


def pdf_text(data: bytes) -> bytes:
    """Return raw PDF bytes plus decompressed Flate streams."""
    chunks = [data]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, flags=re.S):
        blob = match.group(1)
        try:
            chunks.append(zlib.decompress(blob))
        except zlib.error:
            continue
    return b"\n".join(chunks)


def media_boxes(data: bytes):
    boxes = []
    for match in re.finditer(rb"/MediaBox\s*\[(.*?)\]", data, flags=re.S):
        nums = [float(tok) for tok in re.findall(rb"[+-]?(?:\d+\.\d*|\.\d+|\d+)", match.group(1))]
        boxes.append(tuple(nums))
    return boxes


def test_parameters_pdf_letter_vector_and_pages():
    assert PDF.is_file()
    data = PDF.read_bytes()
    assert data.startswith(b"%PDF-")
    boxes = media_boxes(data)
    assert boxes
    for x0, y0, x1, y1 in boxes:
        assert (x0, y0) == (0.0, 0.0)
        assert (x1, y1) in LETTER
    assert b"/Subtype /Image" not in data
    text = pdf_text(data)
    assert b"Journey018" in text
    assert b"AI-assisted" in text
    pages = sorted((ROOT / "docs").glob("parameters-*.png"))
    assert len(pages) == len(boxes)
    for page in pages:
        assert page.stat().st_size > 0
    assert (ROOT / "docs" / "parameters.png").is_file()


def test_generator_parses_catalog_csv_and_long_slug(tmp_path):
    import generate_stakes as gen

    plants = gen.load_plants(plants_js=ROOT / "data" / "plants-data.js", fetch=False)
    assert len(plants) == 51
    catalog = gen.plants_by_slug(plants)
    assert "pink-allusion-arrowhead-vine" in catalog
    rows = gen.records_from_csv(ROOT / "examples" / "sample_inventory.csv", catalog)
    slugs = {r["slug"] for r in rows}
    assert {"san-marzano-tomato", "habanero-pepper", "pink-allusion-arrowhead-vine"} <= slugs

    n, matrix = gen.qr_matrix("https://journey081.github.io/plants/pink-allusion-arrowhead-vine/")
    assert n >= 21
    assert len(matrix) == n and len(matrix[0]) == n
    assert gen.quiet_zone_ok(n, 4)
    # Quiet zone is added around the module matrix, not stored inside it.
    assert gen.QR_QUIET == 4

    out = tmp_path / "out"
    subprocess.check_call(
        [
            sys.executable,
            str(ROOT / "tools" / "generate_stakes.py"),
            "--plants-js",
            str(ROOT / "data" / "plants-data.js"),
            "--csv",
            str(ROOT / "examples" / "sample_inventory.csv"),
            "--out",
            str(out),
        ]
    )
    manifest = json.loads((out / "manifest.json").read_text())
    pink = next(item for item in manifest if item["slug"] == "pink-allusion-arrowhead-vine")
    assert pink["url"] == "https://journey081.github.io/plants/pink-allusion-arrowhead-vine/"
    assert pink["quiet_modules"] == 4
    assert (out / "pink-allusion-arrowhead-vine.scad").is_file()
    text = (out / "pink-allusion-arrowhead-vine.scad").read_text()
    assert "Arrowhead Vine" in text
    assert "qr_n = 37" in text


def _render(scad: Path, out: Path, defines: list[str]) -> str:
    cmd = [
        "xvfb-run", "-a", _openscad(),
        "--backend=manifold", "--render=force",
        *defines,
        "-o", str(out),
        str(scad),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    log = (proc.stdout or "") + (proc.stderr or "")
    assert proc.returncode == 0, log
    assert "ERROR" not in log, log
    assert "Status:     NoError" in log, log
    return log


@pytest.mark.parametrize("inlay", ["flush", "raised"])
@pytest.mark.parametrize("qr_style", ["white_pad_black_modules", "white_modules_on_black"])
@pytest.mark.parametrize("part", ["all", "black", "white"])
def test_manifold_watertight_color_parts(tmp_path, inlay, qr_style, part):
    out = tmp_path / f"{inlay}_{qr_style}_{part}.stl"
    _render(
        SCAD,
        out,
        [
            "-D", f'inlay_style="{inlay}"',
            "-D", f'qr_style="{qr_style}"',
            "-D", f'color_part="{part}"',
        ],
    )
    assert out.is_file() and out.stat().st_size > 0


def test_preview_qr_decodes():
    preview = ROOT / "renders" / "preview_white_pad_black_modules.png"
    assert preview.is_file()
    hits = [r.text for r in zxingcpp.read_barcodes(Image.open(preview))]
    assert "https://journey081.github.io/plants/san-marzano-tomato/" in hits
    inv = ROOT / "renders" / "preview_white_modules_on_black.png"
    hits_inv = [r.text for r in zxingcpp.read_barcodes(Image.open(inv))]
    assert "https://journey081.github.io/plants/san-marzano-tomato/" in hits_inv
