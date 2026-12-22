---
name: design-folder
description: >
  Create or update the design folder on the user's computer (one folder per brand: rules, brand
  record, sources, styles, references, pieces, jobs) so Claude Code has full context. Use for "create
  the design folder", "new brand", "add/save this to the folder", "update the folder", "leave this for
  Claude Code"; Spanish: "creá la carpeta de diseños", "nueva marca", "agregá/guardá esto en la
  carpeta", "actualizá la carpeta", "dejale esto a Claude Code".
metadata:
  version: "0.8.0"
---

# Design folder (context for Claude Code)

Reply in the user's language. One folder holds everything about each brand, kept current from the Claude app, so Claude Code (which cannot read Projects, chats or artifacts) can open a brand's folder and already know everything.

## Structure

```
Claude Diseño/                  ("Claude Design/" in English)
├── CLAUDE.md                   general rules, all brands (templates/root-CLAUDE.md)
├── _plantillas/                brand templates
└── <Brand>/
    ├── CLAUDE.md               short, imperative brand rules (templates/brand-CLAUDE.md)
    ├── brand.md                brand record (brand-setup's brand-template.md)
    ├── historial.md            dated log, newest first; "Ideas" at the end
    ├── pendientes-code.md      jobs for Claude Code, each with inputs and outputs
    ├── logos/ fuentes/ fotos/
    ├── referencias/fuentes.md  brand links + what each taught (brand-setup/references/sources.md)
    ├── referencias/instagram/ web/ cliente/
    ├── estilos/                <style>.md + <style>.json (spec) + <style>.png
    ├── web/                    the brand's page: index.html, fonts, images, capturas/ (screenshots)
    ├── 3d/                     render-3d configs that worked + renders
    └── piezas/YYYY-MM_<campaign>/   PNG, PSD, .jsx, spec.json (Figma links in links.md)
```

File names: lowercase, hyphens, no accents (brand folders may keep the brand's spelling).

## Where to write

- **Folder reachable** (desktop app with a connected folder, local file tools, Claude Code): write directly. Ask the location once ("Documents/Claude Diseño?") and reuse it.
- **Not reachable** (web, phone): build the same tree in the workspace, deliver a .zip to unzip inside the design folder, and say in one line that connecting the folder in the desktop app makes updates land directly.
- New root or brand: `python3 scripts/init_design_folder.py "<root>" "<Brand>" ...` (safe to re-run, never overwrites), then fill brand.md and CLAUDE.md with what is known.
- After editing a brand.md, run it again on the same root: it copies fonts, colors and tone into that brand's CLAUDE.md (only the lines marked `<!-- brand.md -->`).
- A root CLAUDE.md that mentions `design-with-claude` (the plugin's old name): change it to Capas and update its rules from `templates/root-CLAUDE.md`.
- The user's project already has its own folders for clients: use those, do not create a second structure.

## Requests

| Request | Action |
| --- | --- |
| "Create the design folder" | Root + CLAUDE.md + _plantillas/, and one folder per brand already worked on in this account or chat |
| "New brand: X" | Create `X/`; fill brand.md, CLAUDE.md, logos and fonts from brand-setup if it ran |
| "Add this" / "save this in X's folder" | Classify and file it (table below) |
| "Update the folder" | Sync everything decided since the last update |
| "Leave this for Claude Code" | Task in pendientes-code.md: goal, input paths, expected outputs, skill |

| Thing | Destination | Also |
| --- | --- | --- |
| Brand fact | brand.md | A rule ("always/never…") also in the brand's CLAUDE.md |
| Approved style | estilos/<style>.md + .json + .png, with the files its spec uses | One line in CLAUDE.md "Estilos guardados" |
| Delivered piece | piezas/YYYY-MM_<campaign>/ with its spec.json | links.md for Figma |
| Web page or landing | web/ | Its address in brand.md "Sources" once published |
| New link / what a link taught | referencias/fuentes.md (dated block) | brand.md "Sources"; Design System README if it exists |
| Instagram reference | images in referencias/instagram/; notes in fuentes.md | brand.md if it changes the brand |
| 3D title that worked | 3d/<name>.json + render | Its font in fuentes/ |
| New tool or technique | Root CLAUDE.md "Herramientas y técnicas" (or the brand's, if only for it) | |
| Idea for later | historial.md "Ideas" | |

## Every update

- Write the change, then a dated line in historial.md: `2026-11-10 — Estilo "BRAVA Sessions" guardado (estilos/brava-sessions.md).`
- Keep CLAUDE.md files under ~60 lines: rules and pointers; details live in brand.md and estilos/.
- Never store passwords, tokens or private client data the user did not ask to keep.
- Say in one line what was added and where.

Handing off: heavy jobs (GPU 3D, many pieces, running the .jsx in Photoshop, full-resolution Instagram originals) go to pendientes-code.md; tell the user to open the brand's folder in Claude Code and say "hacé los pendientes".
