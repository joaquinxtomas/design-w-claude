# Capas

Brand design for social media with Claude: load a brand once, ask for a piece in a few words, and get it back with editable layers for Photoshop or Figma.

```
/plugin install capas --marketplace joaquinxtomas/design-w-claude
```

Skills:
- `brand-setup` — builds the brand kit (logo, fonts, colors, tone, links) from files, its website or its Instagram, and saves approved styles.
- `design-piece` — designs a piece from a brief, checks it, and delivers PNG, layered PSD, a Photoshop `.jsx` with editable text, or a Figma frame.
- `design-from-ideas` — turns an idea into a design direction, gets approval, then designs.
- `render-3d` — renders inflated 3D titles with Blender as a transparent PNG.
- `design-folder` — keeps one folder per brand on your computer so Claude Code has the full context.

Connectors (each user signs in with their own account): Figma, Adobe.

Scripts: `skills/design-piece/scripts/build_psd.py` and `check_piece.py` (need `pillow numpy "psd-tools>=1.28"`), `skills/render-3d/scripts/` (need `pillow numpy scipy bpy`).

See the repository README for the full guide, in English and Spanish.
