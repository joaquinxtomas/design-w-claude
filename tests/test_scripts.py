"""Run with: pip install pytest pillow numpy psd-tools fonttools scipy && pytest tests"""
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


@pytest.fixture(scope="module")
def ttf(tmp_path_factory):
    f = tmp_path_factory.mktemp("f") / "f.ttf"
    f.write_bytes(ImageFont.load_default(20).font_bytes)
    return str(f)


def spec(tmp, ttf, title={}, sub={}, extra=(), **top):
    s = {"format": "story", "brief": {"Título": "ABRIMOS TARDE", "Bajada": "Hoy desde las 12"}, "layers": [
        {"type": "fill", "name": "Foto", "color": "#283C32"},
        {"type": "text", "name": "Título", "text": "ABRIMOS\nTARDE", "font": ttf, "size": 150, "leading": 1.1,
         "color": "#FFFFFF", "x": 540, "y": 900, "align": "center", **title},
        {"type": "text", "name": "Bajada", "text": "Hoy desde las 12", "font": ttf, "size": 50,
         "color": "#FFFFFF", "x": 540, "y": 1250, "align": "center", **sub}, *extra], **top}
    f = tmp / "p.json"
    f.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    return f


def run(f):
    r = subprocess.run([sys.executable, SKILLS / "design-piece/scripts/build_psd.py", f], capture_output=True, text=True)
    assert "Traceback" not in r.stderr, r.stderr
    return r.returncode, r.stdout


def fails(out, words):
    return any(words in l and l.startswith("FAIL ") for l in out.splitlines())


def test_piece_from_spec(tmp_path, ttf):
    code, out = run(spec(tmp_path, ttf))
    assert code == 0 and "WARN " not in out, out
    p = PSDImage.open(tmp_path / "p.psd")
    assert p.size == (W, H) and [l.name for l in p] == ["Foto", "Título", "Bajada"]
    diff = np.abs(np.asarray(p.topil().convert("RGB"), int) - np.asarray(Image.open(tmp_path / "p.png"), int))
    assert diff.max() <= 2
    for l in p:                                             # real transparency, no layer masks
        assert not l.has_mask()
        assert l.tagged_blocks.get_data(Tag.UNICODE_LAYER_NAME) == l.name
        assert sorted(c.id for c in l._record.channel_info) == [-1, 0, 1, 2]
    assert (tmp_path / "p.psd").stat().st_size < 1_000_000
    assert (tmp_path / "p.jsx").read_text(encoding="utf-8").isascii()


def test_kerning_is_kept(ttf):
    d, f = ImageDraw.Draw(b.canvas()), ImageFont.truetype(ttf, 150)
    assert b._line_width(d, "AVATAR", f, 0) == d.textlength("AVATAR", font=f)
    _, plain = b.text_layer(W, H, "AVATAR", ttf, 150, x=100, y=500)
    _, wide = b.text_layer(W, H, "AVATAR", ttf, 150, x=100, y=500, tracking=100)
    assert wide["box"][2] - plain["box"][2] == pytest.approx(75, abs=2)


@pytest.mark.parametrize("kw, expected", [
    (dict(title={"y": 200}), "safe zone: out by"),
    (dict(title={"x": 900}), "probably cut"),
    (dict(title={"x": 330}, margin=200), "Título margin"),
    (dict(title={"color": "#465A50"}), "contrast"),
    (dict(sub={"y": 880}), "overlaps Título"),
    (dict(extra=[{"type": "rect", "name": "Tapa", "box": [300, 800, 300, 300], "color": "#000000"}]), "covered by layers above"),
    (dict(title={"text": "ABRIMOS\nTADRE"}), "the brief says"),
])
def test_bad_pieces_fail(tmp_path, ttf, kw, expected):
    code, out = run(spec(tmp_path, ttf, **kw))
    assert code == 1 and fails(out, expected), out


def test_reel_is_stricter_than_story(tmp_path, ttf):
    low = {"y": 1500}
    assert run(spec(tmp_path, ttf, sub=low))[0] == 0
    assert run(spec(tmp_path, ttf, sub=low, format="reel"))[0] == 1


def test_missing_brief_and_small_photo_warn(tmp_path, ttf):
    Image.new("RGB", (300, 500), (20, 30, 25)).save(tmp_path / "foto.jpg")
    f = spec(tmp_path, ttf)
    s = json.loads(f.read_text(encoding="utf-8"))
    del s["brief"]
    s["layers"][0] = {"type": "photo", "name": "Foto", "path": "foto.jpg"}      # relative to the spec
    f.write_text(json.dumps(s), encoding="utf-8")
    code, out = run(f)
    assert code == 0 and "WARN  brief" in out and "photo enlarged 3.84x" in out, out


def test_logo_is_checked_and_button_may_hold_text(tmp_path, ttf):
    Image.new("RGBA", (200, 100), (255, 200, 0, 255)).save(tmp_path / "logo.png")
    logo = {"type": "image", "name": "Logo", "path": "logo.png", "x": 440, "y": 1820}
    assert fails(run(spec(tmp_path, ttf, extra=[logo]))[1], "Logo safe zone")
    f = spec(tmp_path, ttf, sub={"color": "#000000", "shadow": {}})
    s = json.loads(f.read_text(encoding="utf-8"))
    s["layers"].insert(2, {"type": "rect", "name": "Botón", "box": [290, 1180, 500, 110], "color": "#FFFFFF", "key": True})
    f.write_text(json.dumps(s), encoding="utf-8")
    code, out = run(f)
    assert code == 0 and "OK    Botón safe zone" in out, out


def test_rect_is_exact_and_smooth():
    for radius in (0, 40):
        im = b.rect(W, H, [100, 200, 300, 120], "#F2B632", radius)
        assert im.getbbox() == (100, 200, 400, 320) and im.getpixel((250, 260)) == (242, 182, 50, 255)
    corner = np.asarray(im.crop((100, 200, 140, 240)).getchannel("A"))
    assert ((corner > 0) & (corner < 255)).sum() > 30


def test_html_text_route(tmp_path, ttf):
    """An invisible text layer feeds the .jsx while an image with the same name has the pixels."""
    im = Image.new("RGBA", (500, 120), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), "ABRIMOS", font=ImageFont.truetype(ttf, 90), fill="white")
    im.save(tmp_path / "t.png")
    code, out = run(spec(tmp_path, ttf, title={"opacity": 0},
                         extra=[{"type": "image", "name": "Título", "path": "t.png", "x": 290, "y": 800}]))
    assert code == 0 and "WARN  Título text" in out and "OK    Título in .jsx" in out, out


def test_jsx_runs_and_replaces_text(tmp_path, ttf):
    """Run the script in Node against a minimal stand-in for Photoshop."""
    run(spec(tmp_path, ttf))
    code = (tmp_path / "p.jsx").read_text(encoding="utf-8").replace("#target photoshop", "")
    fake = """
var Units={PIXELS:1},TypeUnits={PIXELS:1},LayerKind={TEXT:1},Justification={LEFT:"l",CENTER:"c",RIGHT:"r"},ElementPlacement={PLACEBEFORE:1},alerts=[];
function UnitValue(v){this.v=v} function SolidColor(){this.rgb={}} function alert(m){alerts.push(m)}
var L=["Bajada","T\u00edtulo","Foto"].map(function(n){return {name:n,visible:true}});
L.add=function(){var l={textItem:{},visible:true,move:function(p){var a=L.indexOf(l);L.splice(a,1);L.splice(L.indexOf(p),0,l)}};L.unshift(l);return l};
var app={documents:[1],preferences:{rulerUnits:0,typeUnits:0},activeDocument:{width:{as:function(){return 540}},artLayers:L}};
%s
console.log(JSON.stringify([L.map(function(l){return [l.name,l.visible,l.textItem&&l.textItem.contents,l.textItem&&l.textItem.size.v]}),alerts]));""" % code
    out = subprocess.run(["node", "-e", fake], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [[["Bajada (editable)", True, "Hoy desde las 12", 25], ["Bajada", False, None, None],
                                       ["Título (editable)", True, "ABRIMOS\rTARDE", 75], ["Título", False, None, None],
                                       ["Foto", True, None, None]], []]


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
        "  - Headlines: ", "  - Headlines: Chicle").replace(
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
