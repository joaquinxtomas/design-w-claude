# Delivery formats

## PNG + PSD + .jsx

`scripts/build_psd.py spec.json` does all three (Pillow layers → psd-tools PSD → generated .jsx → check). Do not write PSDs another way: a wrong preview shows as black in other apps, and transparency saved as a mask is awkward to edit. Notes:

- Text y is the baseline (as in Photoshop), so the .jsx lands where the preview shows it; it may still need a nudge of a few px, say so.
- The .jsx hides the pixel text layer with the same name and adds "<name> (editable)" above it; it rescales if the PSD was resized and lists fonts Photoshop does not have.
- A spec keeps `path` and `font` relative to its own folder: copy the photo, logo and fonts next to it, so the saved style works later and on another computer.
- Pillow has no tracking: the script draws letter by letter keeping the font's kerning. `stroke` thickening is not used: a whole title keeps one weight.
- Worn or stamped letters: `wear(layer)` from the script, as a `custom` layer.

Writing a .jsx by hand (a new document from scratch, shapes): `#target photoshop`, set `app.preferences.rulerUnits = Units.PIXELS` and `typeUnits = TypeUnits.PIXELS` (restore them at the end), `doc.artLayers.add()` → `kind = LayerKind.TEXT`, `textItem.font` = PostScript name, `position` = [x, baseline], `\r` = line break, tracking in thousandths of an em. It cannot be tested without Photoshop.

## HTML route (complex typography)

For ligatures, OpenType features, mixed styles in one line or variable fonts: render each layer as an HTML page with a transparent background in headless Chromium (Playwright, `omitBackground: true`, 1080 px viewport) and pass the PNGs as `image` layers in the spec. For each one, put a `text` layer with the same name and `"opacity": 0` right before it: the PSD keeps the HTML pixels and the .jsx still replaces them with real text. The check cannot read that text: read it on the PNG.

## Figma (official connector)

1. Get the file link (or create a file) and open a connector session; load the Figma skill it requires before writing.
2. Photos must be in the file: upload them with the connector, or ask the user to drag them in.
3. Check fonts with `figma.listAvailableFontsAsync()` before using them.
4. Build: frame at the format size with `clipsContent`; "Photo" rectangle with an image fill; "Darken" gradient; text in auto layout; logo as a component + instance. Use the brand's variables if the file has them.
5. Screenshot the frame, fix only what is off. There is no PSD to measure: go through the clear areas in `formats.md` and the review checklist by eye.
6. Writing needs a paid Figma plan (Professional, Education, Organization or Enterprise) and edit access to the file; outside the user's drafts, also a Full seat.

## Sizes and safe zones

See `formats.md`.
