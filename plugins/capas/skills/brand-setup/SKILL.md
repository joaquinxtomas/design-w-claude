---
name: brand-setup
description: >
  Set up or update a client's brand (logo, fonts, colors, tone, links, saved styles) from files, its
  website or its Instagram, and record it in a Design System artifact or brand.md. Use for "set up /
  load the brand", "brand kit", "design system for a brand", "save this style/template", "add this
  link", "references from @brand", "design of their latest post"; Spanish: "configurá/cargá la marca",
  "kit de marca", "guardá este estilo", "agregá este link", "tomá referencias del Instagram de".
metadata:
  version: "0.8.0"
---

# Brand setup

Load the brand once so every later request starts with full context. Reply in the user's language.

## 1. Gather

Ask for what is missing in one plain message; never block: record gaps as "Pending".

| Material | Ideal | If missing |
| --- | --- | --- |
| Logo | SVG or transparent PNG, light and dark | Use what exists, note the missing version |
| Fonts | .otf/.ttf or exact name | See Fonts |
| Colors | HEX | From the website code, logo or references; confirm |
| References | 3–5 pieces that worked, website, social accounts | design-from-ideas |
| Links | Website, socials, brand manual, inspiration | Ask once |
| Photos | Real, high resolution | Free stock (Unsplash), say so |
| Tone | 4–5 lines | Propose from the references; confirm |

- **Website, socials, inspiration links:** follow `references/sources.md` (sources list + dated source notes in `fuentes.md`; exact fonts, HEX and SVG logo from the site's code; read the notes before browsing again).
- **Instagram** (`@brand`, a post link, "their latest post"): follow `references/instagram-references.md` (user's own browser session, read-only, normal pace, skip pinned posts, screenshots as fallback). Mark findings as approximate and ask for the real files.

## 2. Analyze references

Describe concretely on a 1080-wide canvas: margins, alignment, safe zone (per format: `../design-piece/references/formats.md`); type hierarchy (sizes, line height, tracking, case); photo treatment (veil, gradient, crop); logo and CTA placement. These numbers become the brand's layout rules and the defaults of future specs.

## Fonts

Best: the brand's real font (file or exact name). Otherwise offer, without imposing: fitting free fonts, Adobe Fonts (Adobe connector can search), or identifying it from an image (Photoshop → Type → Match Font). Record the real name and PostScript name for scripts and Figma, plus a free fallback for previews when the real file cannot be used.

## 3. Record

1. **Design System artifact** (preferred, if the artifact tool lists that type): color tokens (contrast checked), font families and type styles, spacing, logos as assets, voice in the README. Follow the type's own instructions.
2. **brand.md** (fallback): `references/brand-template.md`, saved in the connected folder or handed over for the brand's Project.

If the brand will have a web page (web-page), also record the facts it needs with their source: address, hours, phone, booking and map links, and whether the font license covers web use.

Both keep "Sources", "Saved styles" and real font names with fallbacks. Show a short summary to confirm. When proposing options (logos, pairings), give 2–3 labeled choices, apply one as default, let the user pick.

Companions: Marketing's brand-voice skill for the voice section; Adobe for licensed fonts and logo cleanup; theme-factory for palette and pairing when the brand has none (`../design-piece/references/companion-plugins.md`).

## Saving a style

When an approved piece is saved ("save this as 'closed today'"), add to "Saved styles": name, purpose, layout (sizes and positions), fonts and sizes, photo treatment, the minimal request that reproduces it, and the piece's `spec.json` with the files it uses (design folder: `estilos/<style>.json`), so the next piece is a copy of the spec with new text.

## After

- No Project per client yet → recommend it in one line (brand record, logo, fonts, references; fixed rules in the Project instructions).
- Design folder (if the user keeps one): brand.md, CLAUDE.md, logos and fonts in the brand's folder (create it for a new brand), one line in `historial.md`.
