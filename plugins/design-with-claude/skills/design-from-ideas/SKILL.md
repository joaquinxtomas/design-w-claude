---
name: design-from-ideas
description: >
  Turn an idea with no exact reference (texture, material, era, artist, feeling) into a written
  design direction, get it approved, then design with design-piece. Use for "I want this texture",
  "inspired by…", "70s look", "it should feel like…", "a typeface inspired by…"; Spanish: "quiero esta
  textura", "inspirado en…", "que se sienta…", "estilo años 70".
metadata:
  version: "0.8.0"
---

# Design from ideas

No piece to copy: turn ideas into concrete decisions, in writing, before designing. It is cheap and avoids redoing work. Reply in the user's language.

## 1. Read the ideas

Ideas can be textures and materials, eras or movements, artists or works, mood photos or palettes, words or feelings. For each image, settle what to take and what not ("only the texture, not the colors"). For an artist or a work, name the specific works, one line each.

## 2. Propose a direction

A short "Idea → Design decision" table, then wait for approval or corrections (or give 2–3 directions in a few lines each if the user wants options):

| Aspect | Define |
| --- | --- |
| Type | Family and why it comes from the idea (Sistine plaques → Roman capitals → Cinzel) |
| Palette | 3–5 HEX and where each comes from |
| Texture | Material or treatment (plaster, grain, paper) |
| Layout | Structure and hierarchy (central arch, plaque, margins) |
| Elements | Graphic devices (cornices, frames, stamps) |

Full worked case: `references/example-michelangelo.md` (read it only when the idea is an artist or a period).

## 3. Sketch and build

- One sketch, or 2–3 only if asked.
- Textures from code (noise, cracks, grain; `wear()` in design-piece's script) as `custom` layers, never copied images.
- If available: theme-factory (palette + pairing), canvas-design (exploratory pieces), algorithmic-art (original backgrounds). Marketing's brand voice for copy when there is none.
- Hand over to design-piece with the direction as the style: spec, check, review, delivery.

## 4. Save

Approved → offer to save it as a named style ("fresco style") with brand-setup, spec included.

## Limits

Public-domain works are free to draw from. Current artists, brands or designs: take the idea, not the work or its recognizable elements. No photos of real public figures.
