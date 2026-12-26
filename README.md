# Plant stakes

Parameterized OpenSCAD garden stakes with printed plant names and QR codes. Each stake is a two-color PETG part for a **Bambu Lab A1** with a **0.4 mm nozzle**: black PETG body, white PETG lettering and QR.

Created with AI assistance for Journey018.

Version **20261226-01**.

## What it prints

Default stake, San Marzano Tomato:

- Head **52.0 × 85.0 mm**, corner radius 3.0 mm
- Soil spike **100.0 mm**, 14.0 mm wide at the shoulder, 3.2 mm at the tip
- Body thickness **3.6 mm**
- Back stiffening rib **4.0 × 1.6 mm**, so the front face stays flat
- Overall height **185.0 mm**
- Flush white inlay **0.6 mm** (3 layers at 0.2 mm)
- QR module **0.90 mm**, 4-module quiet zone, error correction M

The standalone model is `src/plant_stake.scad`. It compiles on its own with the San Marzano Tomato name, scientific name, and a real QR matrix for `https://journey081.github.io/plants/san-marzano-tomato/`.

`color_part` selects the export:

- `"all"` — both colors for inspection
- `"black"` — black PETG body, watertight
- `"white"` — white PETG lettering and QR, watertight

`inlay_style`:

- `"flush"` (default) — white inlay set into the front face
- `"raised"` — white lettering and QR stand 0.4 mm above the front

`qr_style`:

- `"white_pad_black_modules"` (default) — white quiet-zone pad with black modules, dark-on-light
- `"white_modules_on_black"` — white modules directly on the black body

Front face is +Z. Flip the part in the slicer so the front prints face-down on the bed. The back rib and the `20261226-01` version label stay on the top side of that print.

## 0.4 mm nozzle notes

- QR modules are at least 0.80 mm, default 0.90 mm (more than 2× nozzle diameter).
- Quiet zone is 4 modules on every side.
- Common and scientific names use Liberation Sans Bold at about 4.8 mm. Measured bold stem width at 4.8 mm is about 0.96 mm.
- Long catalog names wrap: `Pink Allusion Arrowhead Vine` becomes two lines. The 65-character URL `https://journey081.github.io/plants/pink-allusion-arrowhead-vine/` encodes as a 37×37 QR at ECC M.

## Bambu Studio multi-color import

1. Export a pair locally (meshes are not committed):

```bash
openscad --backend=manifold --render=force -D 'color_part="black"' -o san-marzano-tomato_black.stl src/plant_stake.scad
openscad --backend=manifold --render=force -D 'color_part="white"' -o san-marzano-tomato_white.stl src/plant_stake.scad
```

2. In Bambu Studio, add the black STL, then add the white STL as a modifier/part of the same object (or load both and assemble). Assign black PETG to the body and white PETG to the lettering/QR.
3. Flip the object so the text face lies on the textured PEI plate.
4. Suggested PETG settings: 0.20 mm layers, 0.4 mm nozzle, nozzle about 255 °C, bed about 70 °C, 4 walls, 5 top and bottom layers. Use the flush 0.6 mm inlay so the first three layers carry the white artwork.

## Generator

```bash
python3 -m pip install -r requirements.txt

# one catalog plant
python3 tools/generate_stakes.py --plants-js data/plants-data.js --slug san-marzano-tomato

# refresh the catalog from journey081/plants
python3 tools/generate_stakes.py --fetch --all

# several slugs, or a custom label
python3 tools/generate_stakes.py --plants-js data/plants-data.js --slugs san-marzano-tomato,habanero-pepper
python3 tools/generate_stakes.py --common "Patio Basil" --sci "Ocimum basilicum" --url "https://example.com/basil/"

# inventory CSV
python3 tools/generate_stakes.py --plants-js data/plants-data.js --csv examples/sample_inventory.csv

# optional local mesh export (gitignored)
python3 tools/generate_stakes.py --plants-js data/plants-data.js --slug san-marzano-tomato --export-stl --export-3mf
```

Wrappers and `manifest.json` are written to `out/`. CSV columns: `slug`, optional `qty`, optional `common` / `sci` / `url` overrides.

## QR scan verification

Decoded from the rendered inspection PNGs with zxing-cpp. Both styles decoded without inverting the image.

| Preview | Style | Decoded string |
| --- | --- | --- |
| `renders/preview_white_pad_black_modules.png` | white pad, black modules | `https://journey081.github.io/plants/san-marzano-tomato/` |
| `renders/preview_white_modules_on_black.png` | white modules on black | `https://journey081.github.io/plants/san-marzano-tomato/` |

The longest catalog URL, `https://journey081.github.io/plants/pink-allusion-arrowhead-vine/`, also decoded from a generated stake preview.

`renders/preview_back.png` lightens the back rib and the embossed `20261226-01` label so both read in the inspection image. The printed back stays black PETG.

## Parameter drawings

US Letter, 0.5 in margins, lower-right title block `Journey018 | AI-assisted`, pure vector (no embedded images). Includes front and back hidden-line isometrics. The back isometric is a rigid 180° flip about X.

```bash
python3 tools/sheet_plant_stake.py
```

Outputs: `docs/parameters.pdf`, `docs/parameters.png`, and `docs/parameters-1.png` ….

## Checks

```bash
pytest -q
```

CI renders the default stake with the OpenSCAD Manifold backend, runs pytest, and fails if any `.stl` or `.3mf` file is committed.

## Layout

```
src/plant_stake.scad          standalone default stake
src/plant_stake_geom.scad     shared geometry modules
tools/generate_stakes.py      catalog, CSV, and custom generator
tools/iso_hlr.py              pure-vector hidden-line isometric renderer
tools/paramdraw.py            US Letter sheet writer
tools/sheet_plant_stake.py    parameter drawing generator
tools/render_previews.py      inspection PNGs and QR decode
data/plants-data.js           catalog snapshot used for tests
examples/sample_inventory.csv
docs/parameters.pdf
renders/
```
