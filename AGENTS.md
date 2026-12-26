# AGENTS.md

Brian's cross-project standing rules live in the private repo `journey081/agent-rules` (`RULES.md`). Follow them together with this file.

## Credit
- Documentation credits AI-assisted work to Journey018.
- Keep `journey081` unchanged in URLs and clone addresses.

## CAD
- Commit `.scad` sources, inspection PNG renders, README, and US Letter parameter drawings.
- Never commit `.stl`, `.3mf`, `.off`, `.amf`, or `.obj`.
- CI is render-only. Confirm Manifold `Status: NoError` with no ERROR lines.
- Version labels use `yyyymmdd-##`. Current label: `20261226-01`.
- Measurable `.scad` parameters are decimals; counts are ints; flags are bools.

## Parameter drawings
- Generate drawings only with `python3 tools/sheet_plant_stake.py`.
- US Letter, 0.5 inch margins, lower-right title block.
- Include pure-vector hidden-line isometrics of the front and back. The back view is a rigid 180° flip about X.
- After regenerating, inspect every `docs/parameters-*.png` page for overlapping or clipped labels.

## Plant catalog
- Do not modify `journey081/plants`. Read `assets/plants-data.js` locally or with `--fetch`.
- QR URLs are `https://journey081.github.io/plants/<slug>/` and must decode.
