"""Run with: pip install pytest pillow numpy psd-tools scipy && pytest tests"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont
from psd_tools import PSDImage
from psd_tools.constants import Tag

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "plugins/capas/skills"
sys.path.insert(0, str(SKILLS / "design-piece/scripts"))
import build_psd as b          # noqa: E402
import check_piece             # noqa: E402

W, H = 1080, 1920


def font(size):
    return ImageFont.load_default(size)


def layer(text, y, size=110, color=(255, 255, 255, 255), x=None, spacing=0):
    im = b.canvas(W, H)
    d = ImageDraw.Draw(im)
    if x is None:
        b.centered_text(d, W, y, text, font(size), color, spacing)
    else:
        b.tracked(d, x, y, text, font(size), color, spacing)
    return im


def piece(tmp, headline=None, sub=None, extra=(), back=(40, 60, 50, 255)):
    layers = [("Foto", Image.new("RGBA", (W, H), back)),
              ("Título", headline or layer("ABRIMOS TARDE", 800)),
              ("Bajada", sub or layer("Hoy desde las 12", 1000, 50)), *extra]
    b.save(layers, tmp / "p.png", tmp / "p.psd")
    return tmp / "p.psd"


def check(psd, *args, fmt="story", title="ABRIMOS TARDE"):
    r = subprocess.run([sys.executable, SKILLS / "design-piece/scripts/check_piece.py", psd, "--format", fmt,
                        "--text", f"Título={title}", "--text", "Bajada=Hoy desde las 12", *args],
                       capture_output=True, text=True)
    assert "Traceback" not in r.stderr, r.stderr
    return r.returncode, r.stdout


def test_psd_preview_names_and_size(tmp_path):
    p = PSDImage.open(piece(tmp_path))
    assert p.size == (W, H)
    assert [l.name for l in p] == ["Foto", "Título", "Bajada"]
    diff = np.abs(np.asarray(p.topil().convert("RGB"), int) - np.asarray(Image.open(tmp_path / "p.png"), int))
    assert diff.max() <= 2
    for l in p:                                             # real transparency, no layer masks
        assert not l.has_mask()
        assert l.tagged_blocks.get_data(Tag.UNICODE_LAYER_NAME) == l.name
        assert sorted(c.id for c in l._record.channel_info) == [-1, 0, 1, 2]
    assert (tmp_path / "p.psd").stat().st_size < 1_000_000


def test_kerning_is_kept():
    d, f = ImageDraw.Draw(b.canvas()), font(150)
    assert b.tracked_width(d, "AVATAR", f) == d.textlength("AVATAR", font=f)
    assert b.tracked_width(d, "AVATAR", f, 10) == pytest.approx(d.textlength("AVATAR", font=f) + 50, abs=1)


def test_good_piece_passes(tmp_path):
    psd = piece(tmp_path)
    (tmp_path / "p.jsx").write_text('t.contents = "ABRIMOS\\rTARDE"; u.contents = "Hoy desde las 12";', encoding="utf-8")
    code, out = check(psd, "--png", tmp_path / "p.png", "--jsx", tmp_path / "p.jsx")
    assert code == 0 and "WARN" not in out, out


@pytest.mark.parametrize("kw, expected", [
    (dict(headline=layer("ABRIMOS TARDE", 100)), "safe zone: out by"),
    (dict(headline=layer("ABRIMOS TARDE", 800, x=600)), "probably cut"),
    (dict(headline=layer("ABRIMOS TARDE", 800, color=(70, 90, 80, 255))), "contrast"),
    (dict(sub=layer("Hoy desde las 12", 830, 50)), "overlaps Título"),
    (dict(extra=[("Tapa", layer("ABRIMOS TARDE", 800, color=(0, 0, 0, 255)))]), "covered by layers above"),
    (dict(headline=layer("ABRIMOS TADRE", 800)), "the brief says"),
])
def test_bad_pieces_fail(tmp_path, kw, expected):
    code, out = check(piece(tmp_path, **kw))
    assert code == 1
    assert any(expected in l and l.startswith("FAIL") for l in out.splitlines()), out


def test_reel_is_stricter_than_story(tmp_path):
    psd = piece(tmp_path, sub=layer("Hoy desde las 12", 1400, 50))
    assert check(psd)[0] == 0
    assert check(psd, fmt="reel")[0] == 1


def test_jsx_with_other_text_fails(tmp_path):
    psd = piece(tmp_path)
    (tmp_path / "p.jsx").write_text('t.contents = "ABRIMOS TADRE"; u.contents = "Hoy desde las 12";', encoding="utf-8")
    assert check(psd, "--jsx", tmp_path / "p.jsx")[0] == 1


def test_formats_doc_matches_script():
    doc = (SKILLS / "design-piece/references/formats.md").read_text(encoding="utf-8")
    for name, (w, h, *margins) in check_piece.FORMATS.items():
        row = next(l for l in doc.splitlines() if f"`{name}`" in l and l.startswith("|"))
        assert f"{w}×{h}" in row
        assert all(f"{m} px" in row for m in margins if m), row


def test_3d_rim_grows_round(tmp_path):
    from scipy import ndimage
    f = tmp_path / "f.ttf"
    f.write_bytes(ImageFont.load_default(20).font_bytes)
    cfg = {"font": str(f), "lines": [{"text": ".", "size": 300, "drips": "none"}], "fatten": 0,
           "rim": {"grow": 40, "offset": [0, 0], "radius": 40}, "jitter": {"rotate": 0, "y": 0}, "out_dir": str(tmp_path)}
    (tmp_path / "c.json").write_text(json.dumps(cfg))
    subprocess.run([sys.executable, SKILLS / "render-3d/scripts/inflate_text.py", tmp_path / "c.json"], check=True)
    p = np.load(tmp_path / "pieces.npz")
    letter, rim = p["c0"] > 0, p["r0"] > 0
    far = ndimage.distance_transform_edt(~letter)
    assert rim[(far > 0) & (far < 35)].mean() > 0.97       # a diamond leaves the diagonals out
    assert not rim[far > 45].any()


def test_design_folder_fills_brand_rules(tmp_path):
    script = SKILLS / "design-folder/scripts/init_design_folder.py"
    run = lambda *a: subprocess.run([sys.executable, script, tmp_path / "D", *a], check=True, capture_output=True)
    run("BRAVA")
    claude, brand = tmp_path / "D/BRAVA/CLAUDE.md", tmp_path / "D/BRAVA/brand.md"
    assert "{{" not in claude.read_text(encoding="utf-8") and "pendiente" in claude.read_text(encoding="utf-8")
    t = brand.read_text(encoding="utf-8")
    t = t.replace("primary ___, secondary ___", "primary #AA0011, secondary ___").replace(
        "Headlines: [real name] (preview fallback: ___)", "Headlines: Chicle").replace(
        "- Tone: (e.g. warm, short sentences, no emojis)", "- Tone: cercano, frases cortas")
    brand.write_text(t, encoding="utf-8")
    claude.write_text(claude.read_text(encoding="utf-8") + "\n- Nunca usar amarillo\n", encoding="utf-8")
    run()
    out = claude.read_text(encoding="utf-8")
    for s in ("primary #AA0011", "Chicle", "cercano, frases cortas", "Nunca usar amarillo"):
        assert s in out
    assert "___" not in out
    brand.write_text(t.replace("#AA0011", "#00BB22"), encoding="utf-8")
    run()
    assert "#00BB22" in claude.read_text(encoding="utf-8")
    claude.write_text(claude.read_text(encoding="utf-8").replace("primary #00BB22", "solo negro").replace("<!-- brand.md -->", ""), encoding="utf-8")
    run()
    assert "solo negro" in claude.read_text(encoding="utf-8")      # hand-edited lines are left alone
