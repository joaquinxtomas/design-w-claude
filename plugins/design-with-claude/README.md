# design-with-claude (plugin)

Skills:
- `brand-setup` — brand record (Design System artifact or `brand.md`): logo, fonts, colors, tone, sources, saved styles.
- `design-piece` — brief → piece: PNG + layered PSD + Photoshop `.jsx` (editable text), or a Figma frame.
- `design-from-ideas` — idea → written direction → approval → design-piece.
- `render-3d` — inflated 3D titles with Blender, as a transparent PNG.
- `design-folder` — one folder per brand on the user's computer, for Claude Code.

Scripts:
- `skills/design-piece/scripts/build_psd.py spec.json` — PNG + PSD + `.jsx` + automatic check (contrast, safe zone, margins, overlaps, upscaled photos). Needs `pillow numpy psd-tools fonttools`.
- `skills/render-3d/scripts/inflate_text.py` (`pillow numpy scipy`) and `render_inflated.py` (Python 3.11 + `bpy`; GPU when available).
- `skills/design-folder/scripts/init_design_folder.py` — creates the folder tree.

Connectors (each user signs in with their own account): Figma, Adobe.

See the repository README for install and usage.
