"""Create (or complete) the design folder: root CLAUDE.md, templates, and one folder per brand.
Safe to re-run: never overwrites files that already exist. The only thing it updates are the font,
color and tone lines of each brand's CLAUDE.md, copied from its brand.md (lines marked
<!-- brand.md -->; remove the mark from a line to keep it as you wrote it).

Usage: python3 init_design_folder.py "<root path>" ["Brand A" "Brand B" ...]
       Without brands, it refreshes those lines in every brand folder. Run it after editing a brand.md.
"""
import re, sys, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TPL = HERE / "templates"
BRAND_TPL = HERE.parent / "brand-setup" / "references" / "brand-template.md"
SUBDIRS = ["logos", "fuentes", "fotos", "referencias/instagram", "referencias/web", "referencias/cliente", "estilos", "3d", "web", "piezas"]


def write_if_missing(path: Path, text: str):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print("created", path)


MARK = "<!-- brand.md -->"


def field(md, label):
    """Value of '- Label...: value' in brand.md, without the parts still to fill in."""
    m = re.search(rf"^\s*- {label}[^:\n]*:[ \t]*(.*)$", md, re.M)
    if not m or m.group(1).startswith("(e.g."):
        return ""
    value = re.sub(r"\s*\([^()]*___[^()]*\)", "", m.group(1))
    return ", ".join(p.strip() for p in value.split(",") if p.strip() and "___" not in p and "[real name]" not in p)


def refresh_rules(folder: Path):
    """Copy fonts, colors and tone from brand.md to the brand's CLAUDE.md."""
    brand, claude = folder / "brand.md", folder / "CLAUDE.md"
    if not (brand.exists() and claude.exists()):
        return
    md = brand.read_text(encoding="utf-8")
    fonts = [f"{es} {v}" for es, v in (("títulos", field(md, "Headlines")), ("textos", field(md, "Body"))) if v]
    values = {"Tipografías": "; ".join(fonts), "Colores principales": field(md, "Colors"), "Tono": field(md, "Tone")}
    old = claude.read_text(encoding="utf-8")
    lines = old.splitlines()
    for i, line in enumerate(lines):
        for label, value in values.items():
            if line.startswith(f"- {label}:") and ("{{" in line or MARK in line):
                lines[i] = f"- {label}: {value or '(pendiente: completar en brand.md)'} {MARK}"
    new = "\n".join(lines) + "\n"
    if new != old:
        claude.write_text(new, encoding="utf-8")
        print("updated", claude)


def main():
    root = Path(sys.argv[1]).expanduser()
    brands = sys.argv[2:]
    root.mkdir(parents=True, exist_ok=True)
    write_if_missing(root / "CLAUDE.md", (TPL / "root-CLAUDE.md").read_text(encoding="utf-8"))
    (root / "_plantillas").mkdir(exist_ok=True)
    for src, name in ((TPL / "brand-CLAUDE.md", "CLAUDE.md"), (BRAND_TPL, "brand.md")):
        if src.exists():
            write_if_missing(root / "_plantillas" / name, src.read_text(encoding="utf-8"))
    today = datetime.date.today().isoformat()
    for b in brands:
        d = root / b
        for s in SUBDIRS:
            (d / s).mkdir(parents=True, exist_ok=True)
        claude = (TPL / "brand-CLAUDE.md").read_text(encoding="utf-8").replace("{{BRAND}}", b)
        write_if_missing(d / "CLAUDE.md", claude)
        if BRAND_TPL.exists():
            write_if_missing(d / "brand.md", BRAND_TPL.read_text(encoding="utf-8").replace("[Brand name]", b))
        write_if_missing(d / "referencias" / "fuentes.md",
                         f"# Fuentes — {b}\n\n"
                         "Links de la marca y lo aprendido de cada uno. Ver brand-setup/references/sources.md.\n\n"
                         "## Marca (mandan)\n- \n\n## Inspiración (solo ideas)\n- \n\n"
                         "<!-- Un bloque por link: ## nombre — link — marca|inspiración / Revisado: AAAA-MM-DD / tipografías, colores, reglas, tono, revisar cuándo -->\n")
        write_if_missing(d / "historial.md", f"# Historial — {b}\n\n{today} — Carpeta creada.\n\n## Ideas\n- \n")
        write_if_missing(d / "pendientes-code.md",
                         f"# Pendientes para Claude Code — {b}\n\n"
                         "Formato de cada tarea:\n\n"
                         "- [ ] **Qué**: …  **Con qué**: rutas de entrada  **Entregar**: qué archivos y dónde  **Skill**: …\n")
    for d in ([root / b for b in brands] or sorted(p for p in root.iterdir() if p.is_dir() and p.name != "_plantillas")):
        refresh_rules(d)
    print("ok:", root)


if __name__ == "__main__":
    main()
