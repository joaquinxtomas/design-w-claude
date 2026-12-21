# Review checklist (before showing)

Run `scripts/check_piece.py` first. It measures the canvas size, the PSD preview, text equal to the brief, cut or covered text, overlaps, contrast and the safe zone. Then look at the rendered preview, not just the code, for what it cannot measure:

- [ ] The check passes, or each remaining failure is intentional and explained.
- [ ] No text overflows its plaque or button.
- [ ] Accents and diacritics do not collide with the line above (raise line height, or change the word if the user allows).
- [ ] Text reads easily over busy photos; if not, strengthen the darkening behind it even when the contrast passes.
- [ ] Line breaks make sense when read aloud; no lonely word on the last line.
- [ ] Faces and products are not hidden by the text and sit inside the safe zone.
- [ ] Margins and alignment match brand.md or the reference.
- [ ] Clear hierarchy: headline first, then subhead, then call to action.
- [ ] Logo in the right version (light or dark) and not distorted.
- [ ] Clearly named layers in the PSD or in Figma.
- [ ] If a fallback font was used in the preview, say so and give the real name.

When matching a reference, place both side by side in one image and check proportions (headline size relative to width, vertical position of the text block).
