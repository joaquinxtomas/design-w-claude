---
name: design-piece
description: >
  Design a graphic piece for a brand from a short brief and deliver PNG + layered PSD + Photoshop .jsx
  (editable text), or a Figma frame. Use for "design a story/post/flyer/banner", "this week's stories",
  "recreate this with another photo", "variations", "PNG and PSD"; Spanish: "diseñá/armá una historia",
  "hacé un post", "armá un flyer", "las historias de la semana", "entregá PNG y PSD". Load it before
  designing any piece instead of improvising.
metadata:
  version: "0.8.0"
---

# Design a piece

Claude builds the base; the user decides and finishes. Context once, short requests always. Reply in the user's language.

## 1. Context

- Brand: its Design System artifact (tokens, fonts, logos, README), else brand.md (Project or design folder). Missing and unclear → offer brand-setup; if the user wants to go on, note assumptions.
- Use the brand's own font files and logos; never swap a font silently. A named saved style is applied as is.
- Inspiration from a listed source → its block in the source notes first (`../brand-setup/references/sources.md`). Instagram (`@brand`, "like their latest post") → `../brand-setup/references/instagram-references.md`, then design.
- Reel, vertical ad or story? They have different clear areas: infer it from the request, ask only if it changes where the text goes.
- An idea without a reference ("inspired by…", "this texture") → design-from-ideas. A 3D title → render-3d, then place its PNG here. A web page → web-page.
- Never ask again for what the Project or folder already has.

## 2. Brief

Know these; ask only for what is missing and changes the result, in one question. Quoted text is verbatim.

```
Goal · Exact text (headline / subhead / CTA) · Image (attached, brand, stock) · Style (reference or saved)
Format: story (default) · reel · ad-vertical · reel-cover · post · post-tall · square (references/formats.md)
Delivery: PNG + PSD + .jsx (default) or Figma
```

## 3. Build with the spec (default route)

Write a JSON spec and run `scripts/build_psd.py spec.json` (spec format at the top of the script). One command gives PNG, PSD with named layers, the `.jsx` that makes the text editable, and the measured check. Layers: fill, photo (cover crop with focus), gradient veil, rect/pill, image (logo), text (baseline, tracking, fit-to-width, shadow), custom.

- Always fill `brief` with the exact text **copied from the user's message**, not from the layers: the check compares both.
- Keep it lean: saved style → spec JSON → script helpers in Python (custom textures as `custom` layers) → new code only for what none of those do. Iterate by editing the spec values and re-running, never by rewriting the build.
- Legibility over photos: a gradient veil behind the text first, a soft shadow if still needed.
- Real font file when available; otherwise the brand's preview fallback, and the real PostScript name in `ps_name`.
- Figma delivery, or HTML rendering for complex typography: `references/delivery-formats.md`.
- Deps once: `pip install pillow numpy "psd-tools>=1.28" fonttools`. Free fonts: `npm pack @fontsource/<name>`.

## 4. Review

Two steps, on every version:

1. **Measured.** The build prints the check: text equal to the brief, cut, covered or overlapping elements, contrast, safe zone, margins, enlarged photo, and PNG, PSD and `.jsx` in agreement. Fix every `FAIL` and look at each `WARN`. If a failure is intentional, keep it and say so in one line; never change `brief` to make it pass.
2. **Seen.** The script does not judge design: look at the PNG and score it with `references/review-checklist.md`. Matching a reference: `side_by_side([ref, png], out)` from the script. If a design-critique skill is installed, run it and fix what it finds. Do not show a piece below the bar.

A PSD the user finished in Photoshop can be measured too: `scripts/check_piece.py piece.psd --format story --text "Headline (editable)=…"`.

## 5. Deliver

PNG + PSD + .jsx (always together: PSD text written outside Photoshop is pixels; the .jsx adds real text layers in place and warns about missing fonts). One line on use: open the PSD → File → Scripts → Browse → the .jsx. Say which fallback font the preview used, if any.

If something is approximate (font, 3D, photo), end with "To get closer": at most 2 options from `references/tool-recommendations.md`. On the first delivery, offer in one line to save the result as a named style.

## 6. Iterate and batch

- Apply all notes together, change only what was asked (edit the spec, re-run).
- Approved → offer to save it as a style (brand-setup).
- Batch ("this week's 5 stories"): confirm text and photo per piece in a table, build one, get it approved, then one spec per piece from it.
- Companions (Marketing copy and planning, Adobe photos and variants, Design critique, Figma, CoDesign): `references/companion-plugins.md`. Use them when installed, never require them, say in one line which one was used.
- Design folder (if the user keeps one): files to `piezas/YYYY-MM_<campaign>/` (spec.json included), approved style to `estilos/`, heavy work to `pendientes-code.md`, one line in `historial.md`.

## Limits

No realistic photos or complex illustrations (use brand photos, stock or Firefly). Take ideas, never copy third-party works. Confidential client material is not uploaded without confirmation.
