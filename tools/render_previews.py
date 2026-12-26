#!/usr/bin/env python3
# Created with AI assistance for Journey018.
"""Render inspection PNGs and decode the QR codes on the default stake.

Writes:
  renders/preview_white_pad_black_modules.png
  renders/preview_white_modules_on_black.png
  renders/preview_back.png
  renders/preview_exploded.png
  renders/qr_decode.json
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import zxingcpp
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SCAD = ROOT / "src" / "plant_stake.scad"
OUT = ROOT / "renders"
EXPECTED = "https://journey081.github.io/plants/san-marzano-tomato/"


def find_openscad() -> str:
    env = os.environ.get("OPENSCAD")
    if env:
        return env
    for name in ("openscad-nightly", "openscad", "/tmp/squashfs-root/AppRun"):
        found = shutil.which(name) if not str(name).startswith("/") else (name if Path(name).is_file() else None)
        if found:
            return found
    raise RuntimeError("OpenSCAD not found")


def render(png: Path, extra: list[str], camera: str) -> None:
    png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "xvfb-run", "-a", find_openscad(),
        "--backend=manifold", "--render=force",
        "--imgsize=900,1500",
        "--colorscheme=Tomorrow",
        f"--camera={camera}",
        "--viewall",
        *extra,
        "-o", str(png),
        str(SCAD),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    log = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0 or "ERROR" in log:
        raise RuntimeError(log)


def _fit_content(png: Path) -> None:
    """Crop empty margins so the back rib and version fill the frame."""
    im = Image.open(png).convert("RGB")
    bg = im.getpixel((2, 2))
    mask = Image.new("L", im.size, 0)
    px = im.load()
    mp = mask.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y] != bg:
                mp[x, y] = 255
    bbox = mask.getbbox()
    if not bbox:
        return
    pad = 24
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(im.width, bbox[2] + pad)
    y1 = min(im.height, bbox[3] + pad)
    im.crop((x0, y0, x1, y1)).save(png)


def _back_with_version_inset(png: Path) -> None:
    """Face-on back plus a contrast zoom so the embossed version can be read."""
    from PIL import ImageEnhance, ImageOps

    im = Image.open(png).convert("RGB")
    gray = im.convert("L")
    px = gray.load()
    xs, ys = [], []
    for y in range(gray.height):
        for x in range(gray.width):
            if px[x, y] < 200:
                xs.append(x)
                ys.append(y)
    if not xs:
        return
    # Head is the wide band. Zoom the version, which sits beside the rib.
    widths = []
    for y in range(min(ys), max(ys) + 1):
        row = [x for x in range(min(xs), max(xs) + 1) if px[x, y] < 200]
        if row and max(row) - min(row) > 200:
            widths.append(y)
    if not widths:
        return
    y0, y1 = min(widths), max(widths)
    mid = (y0 + y1) // 2
    # Version sits beside the rib. Crop that strip and stretch the emboss.
    cx = (min(xs) + max(xs)) // 2
    crop = gray.crop((cx - 150, mid - 110, cx - 20, mid + 110))
    zoom = ImageOps.autocontrast(crop)
    zoom = ImageEnhance.Contrast(zoom).enhance(10.0)
    zoom = zoom.resize((zoom.width * 3, zoom.height * 3), Image.Resampling.NEAREST).convert("RGB")
    canvas = Image.new("RGB", (im.width + zoom.width + 36, max(im.height, zoom.height + 40)), (255, 255, 255))
    canvas.paste(im, (0, 0))
    canvas.paste(zoom, (im.width + 18, 40))
    canvas.save(png)


def decode(png: Path) -> dict:
    im = Image.open(png)
    hits = [r.text for r in zxingcpp.read_barcodes(im)]
    inverted = False
    if EXPECTED not in hits:
        inv = ImageOps.invert(im.convert("RGB"))
        hits_inv = [r.text for r in zxingcpp.read_barcodes(inv)]
        if hits_inv:
            hits = hits_inv
            inverted = True
    return {"file": png.name, "decoded": hits, "inverted_for_decode": inverted, "ok": EXPECTED in hits}


def exploded(front_png: Path, dest: Path) -> None:
    """Color-separated view: black body and white inlay side by side."""
    black = OUT / "_black.png"
    white = OUT / "_white.png"
    render(black, ["-D", 'color_part="black"'], "0,92.5,280,0,92.5,0")
    render(white, ["-D", 'color_part="white"'], "0,92.5,280,0,92.5,0")
    a = Image.open(black).convert("RGBA")
    b = Image.open(white).convert("RGBA")

    def punch_white(im: Image.Image) -> Image.Image:
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, bch, _a = px[x, y]
                if r > 245 and g > 245 and bch > 245:
                    px[x, y] = (36, 36, 36, 255)
        return im

    a = punch_white(a)
    b = punch_white(b)
    canvas = Image.new("RGB", (a.width + b.width + 24, max(a.height, b.height)), (36, 36, 36))
    canvas.paste(a.convert("RGB"), (0, 0))
    canvas.paste(b.convert("RGB"), (a.width + 24, 0))
    canvas.save(dest)
    black.unlink(missing_ok=True)
    white.unlink(missing_ok=True)
    del front_png


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    front_cam = "0,92.5,280,0,92.5,0"
    back_cam = "0,92.5,-280,0,92.5,0"
    pad = OUT / "preview_white_pad_black_modules.png"
    inv = OUT / "preview_white_modules_on_black.png"
    back = OUT / "preview_back.png"
    expl = OUT / "preview_exploded.png"
    render(pad, ["-D", 'qr_style="white_pad_black_modules"'], front_cam)
    render(inv, ["-D", 'qr_style="white_modules_on_black"'], front_cam)
    # Slight tilt so the back rib and version label catch the light.
    # Lighten the rib and version for this inspection PNG only. Print geometry stays black.
    render(back, ["-D", "inspect_back=true"], back_cam)
    exploded(pad, expl)
    report = {
        "expected": EXPECTED,
        "white_pad_black_modules": decode(pad),
        "white_modules_on_black": decode(inv),
    }
    (OUT / "qr_decode.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["white_pad_black_modules"]["ok"]:
        raise SystemExit("default QR style did not decode")


if __name__ == "__main__":
    main()
