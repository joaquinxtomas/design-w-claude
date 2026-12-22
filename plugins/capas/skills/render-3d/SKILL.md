---
name: render-3d
description: >
  Render a 3D title for a piece (inflated/bubble letters, drips, goo, glossy rim or base) with Blender
  and hand a transparent PNG to design-piece. Use for "3D text", "inflated/puffy letters", "dripping
  text", "glossy 3D title", "like this 3D effect"; Spanish: "texto 3D", "letras infladas", "letras que
  chorrean", "título 3D brillante", "imitá este efecto 3D".
metadata:
  version: "0.8.0"
---

# Render a 3D title

Reply in the user's language. Method: **2D silhouette → height map → mesh → render.** Letters and drips drawn flat first, then inflated, keep drips attached and shapes readable. Never extrude text and attach separate 3D drips (they float).

## 1. Study the reference

- Best image available: the user's high-quality screenshot or the **opened** post (never a grid thumbnail), zoomed on the title.
- Note: font feel, front material and color, rim thickness and color, drips per letter and where, letter bounce, line spacing, share of the canvas.
- Closest free font (`npm pack @fontsource/<name>`; .woff works directly); compare 2–3 candidates side by side (`side_by_side` in design-piece's script). Say it is an approximation.

## 2. Silhouette

Copy `examples/spooky_class.json`, set font, lines, drips, colors, `out_dir` (keys documented at the top of each script).

```
pip install pillow numpy scipy
python3 scripts/inflate_text.py config.json        # → mask.png + pieces.npz
```

Check `mask.png` before rendering:
- **One weight for all letters.** `fatten` is global. Closed counters (P, A, R, B) or a shapeless K → lower `fatten` for all and widen with `width_scale`; never thin single letters.
- Drips: `"auto"` only where the bottom is flat; exact imitation → `[x_frac, length]` per letter. Keep the built-in drip profile.
- Enough `line_gap` so drips do not land on the next line (unless the reference does that).

## 3. Render

```
python3 -m pip install --break-system-packages bpy numpy     # once, ~300 MB
python3 scripts/render_inflated.py config.json preview       # quick: shapes and colors
python3 scripts/render_inflated.py config.json               # final, slower; uses the GPU by itself if there is one
```

If pip finds no `bpy` for this Python, use another version for both commands: each release supports one only (`python3.13` and `python3.11` work).

Tune on the preview, one change at a time: `front` / `rim_material` colors, `world` (tints reflections; dark and on-palette), `height`, `inflate_radius`. Blown highlights → lower light power in the script, not the material color. Tested settings, other looks and known failures: `references/recipes.md`.

## 4. Assemble and review

- `title.png` goes into the design-piece spec as an `image` layer with `"shadow"`; background and text layers around it; deliver PNG + PSD + .jsx.
- `side_by_side([reference, piece])` and check: letter weight, open counters, natural drips, rim thickness, title size and position.
- Say in one line what is approximate (font, background) and the render time.
- Falls short → 1–2 options from `../design-piece/references/tool-recommendations.md` (Illustrator 3D and Materials > Inflate on vectors Claude prepares, Blender connector, Spline, Firefly text effects).
- Design folder (if kept): `3d/<name>.json` + render, the font file in `fuentes/`, one line in `historial.md`.

## Limits

Good: bubble letters, goo and drips, glossy plastic, jelly, candy, chrome-ish rims. Weak: gems, glass, crystal (slow refraction, still fake) and photoreal scenes: say so up front and recommend an alternative. If `bpy` cannot be installed, go to the alternatives; do not fake it in 2D.
