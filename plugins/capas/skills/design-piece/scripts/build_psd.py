"""Build a layered piece from a JSON spec: PNG preview + layered PSD + Photoshop .jsx (editable text),
then measure the result with check_piece.py.

    pip install pillow numpy "psd-tools>=1.28" fonttools
    python3 build_psd.py spec.json            # writes <out>.png, <out>.psd, <out>.jsx and prints the check
                                              # exit code 1 if the check finds something to fix

Spec (layers bottom to top; colors "#RRGGBB" or "#RRGGBBAA"; px on the real canvas):
{
  "format": "story",                  a name from ../references/formats.md, or  "size": [w, h]  for anything else
  "margin": 64,                       optional: the brand's side margin; text outside it is reported
  "safe": 250,                        optional: replaces the format's top and bottom clear area
  "out": "piece-name",                optional: the spec's own name by default
  "brief": {"Headline": "OPEN LATE TODAY"},     the exact text of the request per layer, copied from the user's
                                                message and not from "layers": the check compares both
  "layers": [
    {"type": "fill",     "name": "Background", "color": "#1C120C"},
    {"type": "photo",    "name": "Photo", "path": "photo.jpg", "focus": [0.5, 0.4]},      cover-crop around focus
    {"type": "gradient", "name": "Darken", "color": "#000000", "stops": [[0, 0.35], [0.5, 0.1], [1, 0.8]]},
                                                 stops = [position 0-1, opacity 0-1] along "axis" ("y" default, or "x")
    {"type": "rect",     "name": "Pill", "box": [x, y, w, h], "color": "#F4ECD8", "radius": 40},
    {"type": "image",    "name": "Logo", "path": "logo.png", "x": 540, "y": 1600, "w": 220, "anchor": "center"},
                                                 anchor: "topleft" (default) | "center"; give w or h (keeps ratio)
    {"type": "text",     "name": "Headline", "text": "OPEN\nLATE TODAY", "font": "fonts/Font.ttf",
     "size": 120, "fit": 952, "color": "#FFFFFF", "x": 64, "y": 900, "align": "left",
     "tracking": -20, "leading": 1.0, "ps_name": "Font-Bold"}
  ]
}
Any layer: "opacity": 0-1, "shadow": {"blur": 18, "offset": [0, 8], "opacity": 0.45}.
Files are looked up from the folder of the spec, so a saved spec keeps working when its folder moves.
Images smaller than the canvas (logos) are checked like text: safe zone, cut, covered, overlaps. "key": false
turns that off for a decoration; "key": true turns it on for a button.
Text: x/y = anchor point and BASELINE of the first line (the same numbers Photoshop uses). align left|center|right
(x is the left edge, center or right edge). tracking in thousandths of an em, as in Photoshop. leading = line
height as a multiple of size. fit = max line width in px: the size shrinks until every line fits. ps_name is read
from the font when omitted.

Python use (custom layers such as textures): import this file and call build(spec, extra={...}) or the helpers
(canvas, photo_fill, gradient, rect, image_layer, text_layer, wear, save, side_by_side).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from check_piece import FORMATS, check


def rgba(c, alpha=1.0):
    c = c.lstrip("#")
    a = int(c[6:8], 16) if len(c) == 8 else 255
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (int(a * alpha),)


def canvas(w=1080, h=1920):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


# ---------- layers ----------

def photo_fill(path, w, h, focus=(0.5, 0.5)):
    """Cover-crop a photo to the canvas around a focus point. Returns (layer, upscale factor)."""
    im = Image.open(path).convert("RGBA")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(int(im.width * focus[0] - w / 2), 0), im.width - w)
    y = min(max(int(im.height * focus[1] - h / 2), 0), im.height - h)
    return im.crop((x, y, x + w, y + h)), s


def gradient(w, h, color="#000000", stops=((0, 0.3), (1, 0.3)), axis="y"):
    """Veil whose opacity follows the stops ([position 0-1, opacity 0-1]) along the axis."""
    n = h if axis == "y" else w
    pos, op = zip(*sorted(stops))
    a = np.interp(np.linspace(0, 1, n), pos, op)
    a = a[:, None] * np.ones((1, w)) if axis == "y" else np.ones((h, 1)) * a[None, :]
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = rgba(color)[:3]
    arr[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def rect(w, h, box, color, radius=0):
    layer = canvas(w, h)
    x, y, bw, bh = box
    if not radius:
        layer.paste(rgba(color), (round(x), round(y), round(x + bw), round(y + bh)))
        return layer
    k = 4                                 # drawn larger and reduced, for smooth corners
    mask = Image.new("L", (round(bw * k), round(bh * k)), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), radius=radius * k, fill=rgba(color)[3])
    solid = Image.new("RGBA", (round(bw), round(bh)), rgba(color))
    solid.putalpha(mask.resize(solid.size, Image.LANCZOS))
    layer.paste(solid, (round(x), round(y)))
    return layer


def image_layer(w, h, path, x, y, width=None, height=None, anchor="topleft"):
    im = Image.open(path).convert("RGBA")
    if width or height:
        s = width / im.width if width else height / im.height
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    if anchor == "center":
        x, y = x - im.width / 2, y - im.height / 2
    layer = canvas(w, h)
    layer.alpha_composite(im, (round(x), round(y)))
    return layer


def _line_width(draw, text, font, spacing):
    return draw.textlength(text, font=font) + spacing * max(len(text) - 1, 0)


def _draw_line(draw, x, y, text, font, color, spacing):
    if not spacing:
        draw.text((x, y), text, font=font, fill=color, anchor="ls")
        return
    for i, ch in enumerate(text):  # prefix widths keep the font's kerning between letters
        draw.text((x + draw.textlength(text[:i], font=font) + spacing * i, y), ch, font=font, fill=color, anchor="ls")


def ps_name(font_path):
    try:
        from fontTools.ttLib import TTFont
        name = TTFont(font_path, fontNumber=0)["name"].getDebugName(6)
        if name:
            return name
    except Exception:
        pass
    f = ImageFont.truetype(font_path, 10).getname()
    return f"{f[0]}-{f[1]}".replace(" ", "")


def text_layer(w, h, text, font, size=100, color="#FFFFFF", x=0, y=0, align="left", tracking=0,
               leading=1.2, fit=None, ps_name_=None, name="Text", **_):
    """Render text with its baseline at y. Returns (layer, meta); meta feeds the .jsx and the check."""
    lines = text.split("\n")
    probe = ImageDraw.Draw(canvas(1, 1))
    while True:
        f = ImageFont.truetype(font, size)
        sp = tracking / 1000 * size
        widths = [_line_width(probe, ln, f, sp) for ln in lines]
        if not fit or max(widths) <= fit or size <= 8:
            break
        size = max(8, int(size * fit / max(widths)) if max(widths) > fit * 1.05 else size - 1)
    layer = canvas(w, h)
    d = ImageDraw.Draw(layer)
    boxes = []
    for i, (ln, lw) in enumerate(zip(lines, widths)):
        lx = x if align == "left" else x - lw / 2 if align == "center" else x - lw
        ly = y + i * size * leading
        _draw_line(d, lx, ly, ln, f, rgba(color), sp)
        bx = d.textbbox((lx, ly), ln, font=f, anchor="ls")
        boxes.append((bx[0], bx[1], max(bx[2], lx + lw), bx[3]))
    meta = dict(name=name, text=text, ps_name=ps_name_ or ps_name(font), size=size, color=color, x=x, y=y,
                align=align, tracking=tracking, leading=size * leading,
                box=[round(g(v)) for g, v in zip((min, min, max, max), zip(*boxes))])   # also outside the canvas
    return layer, meta


def noise(w, h, scale=40, seed=0):
    r = np.random.default_rng(seed)
    small = r.random((max(2, h // scale), max(2, w // scale)))
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255


def wear(layer, amount=0.4, seed=42):
    """Wear the alpha channel with noise (old paint, stamp, fresco look)."""
    a = np.array(layer).astype(float)
    w, h = layer.size
    n = sum(noise(w, h, s, seed + i) * p for i, (s, p) in enumerate([(120, .5), (30, .3), (6, .2)]))
    a[..., 3] *= (1 - amount) + amount * np.clip((n - 0.18) * 4, 0, 1)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# ---------- outputs ----------

def save(layers, png_out, psd_out=None):
    """layers: list of (name, RGBA canvas-sized image), bottom to top. Returns the flattened preview."""
    w, h = layers[0][1].size
    for name, im in layers:
        if im.size != (w, h):
            raise ValueError(f"layer '{name}' is {im.size}, expected {(w, h)}")
    preview = Image.new("RGBA", (w, h))
    for _, im in layers:
        preview.alpha_composite(im.convert("RGBA"))
    preview.convert("RGB").save(png_out)
    if psd_out:
        from psd_tools import PSDImage
        from psd_tools.constants import Compression
        psd = PSDImage.new("RGB", (w, h), color=255, compression=Compression.RLE)
        for name, im in layers:
            box = im.getchannel("A").getbbox()
            if not box:
                continue
            # from an array, alpha is stored as real transparency; from a PIL image it becomes a layer mask
            layer = psd.create_pixel_layer_from_array(np.asarray(im.convert("RGBA").crop(box)), name=name,
                                                      left=box[0], top=box[1], compression=Compression.RLE)
            layer.name = name             # adds the Unicode name; without it "Título" breaks on Windows
        psd.save(psd_out)                 # also writes the flattened image other apps show as preview
    return preview


def write_jsx(texts, path, size):
    """Photoshop script: on the open PSD, hide each pixel text layer and add a real text layer in its place."""
    specs = [dict(name=t["name"], text=t["text"].replace("\n", "\r"), font=t["ps_name"], size=t["size"],
                  color=t["color"].lstrip("#")[:6], x=round(t["x"], 1), y=round(t["y"], 1),
                  just=t["align"].upper(), tracking=round(t["tracking"]), leading=round(t["leading"], 1))
             for t in texts]
    Path(path).write_text("""#target photoshop
// Editable text for this piece: open its PSD in Photoshop, then File > Scripts > Browse > this file.
(function () {
  if (!app.documents.length) { alert("Open the piece's PSD first, then run this script again."); return; }
  var doc = app.activeDocument, T = %s, missing = [];
  var ru = app.preferences.rulerUnits, tu = app.preferences.typeUnits;
  app.preferences.rulerUnits = Units.PIXELS; app.preferences.typeUnits = TypeUnits.PIXELS;
  var k = doc.width.as("px") / %d;  // same layout if the PSD was resized
  function find(n) { for (var i = 0; i < doc.artLayers.length; i++) if (doc.artLayers[i].name.replace(/\\u0000/g, "") == n) return doc.artLayers[i]; return null; }
  for (var i = 0; i < T.length; i++) {
    var s = T[i], px = find(s.name), l = doc.artLayers.add();
    l.kind = LayerKind.TEXT; l.name = s.name + " (editable)";
    var t = l.textItem; t.contents = s.text;
    t.font = s.font; if (t.font != s.font) missing.push(s.font);
    t.size = new UnitValue(s.size * k, "px");
    var c = new SolidColor(); c.rgb.hexValue = s.color; t.color = c;
    t.tracking = s.tracking; t.useAutoLeading = false; t.leading = new UnitValue(s.leading * k, "px");
    t.justification = Justification[s.just];
    t.position = [new UnitValue(s.x * k, "px"), new UnitValue(s.y * k, "px")];
    if (px) { l.move(px, ElementPlacement.PLACEBEFORE); px.visible = false; }
  }
  app.preferences.rulerUnits = ru; app.preferences.typeUnits = tu;
  if (missing.length) alert("Install these fonts, restart Photoshop and run the script again:\\n" + missing.join("\\n"));
})();
""" % ("[\n  " + ",\n  ".join(json.dumps(x) for x in specs) + "]", size[0]), encoding="utf-8")


def side_by_side(images, out, height=960, gap=24):
    """Reference | result (any number) in one image, same height, for the visual comparison."""
    ims = [(Image.open(i) if isinstance(i, (str, Path)) else i).convert("RGB") for i in images]
    ims = [im.resize((round(im.width * height / im.height), height), Image.LANCZOS) for im in ims]
    sheet = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), height), (40, 40, 40))
    x = 0
    for im in ims:
        sheet.paste(im, (x, 0)); x += im.width + gap
    sheet.save(out)
    return out


# ---------- spec ----------

def render(spec, extra=None):
    """Build every layer of a spec. extra: {layer name: RGBA image} for custom layers ("type": "custom").
    Returns layers, text data, names of the images to check, notes and size."""
    w, h = spec["size"] if "size" in spec else FORMATS[spec.get("format", "story")][:2]
    layers, texts, keys, notes = [], [], [], []
    for L in spec["layers"]:
        t, name = L["type"], L.get("name", L["type"].title())
        if t == "fill":
            im = Image.new("RGBA", (w, h), rgba(L["color"]))
        elif t == "photo":
            im, s = photo_fill(L["path"], w, h, L.get("focus", (0.5, 0.5)))
            if s > 1.05:
                notes.append((name, f"photo enlarged {s:.2f}x, it will look soft: ask for the original or upscale it"))
        elif t == "gradient":
            im = gradient(w, h, L.get("color", "#000000"), L["stops"], L.get("axis", "y"))
        elif t == "rect":
            im = rect(w, h, L["box"], L["color"], L.get("radius", 0))
        elif t == "image":
            im = image_layer(w, h, L["path"], L["x"], L["y"], L.get("w"), L.get("h"), L.get("anchor", "topleft"))
        elif t == "text":
            args = {k: v for k, v in L.items() if k not in ("name", "ps_name", "type")}
            im, meta = text_layer(w, h, ps_name_=L.get("ps_name"), name=name, **args)
            texts.append(meta)
        elif t == "custom":
            im = extra[name]
        else:
            raise ValueError(f"unknown layer type {t}")
        if L.get("opacity", 1) < 1:
            im.putalpha(im.getchannel("A").point(lambda a: int(a * L["opacity"])))
            if t == "text" and not L["opacity"]:
                texts[-1]["box"] = None       # only for the .jsx: another layer with this name has the pixels
        if L.get("shadow"):  # soft drop shadow under this layer: {"blur": 18, "offset": [0, 8], "opacity": 0.45}
            sh = L["shadow"]
            a = im.getchannel("A").filter(ImageFilter.GaussianBlur(sh.get("blur", 18))).point(lambda v: int(v * sh.get("opacity", 0.45)))
            s_im = canvas(w, h); s_im.paste(Image.new("RGBA", (w, h), (0, 0, 0, 255)), tuple(sh.get("offset", (0, 8))), a)
            layers.append((name + " shadow", s_im))
        layers.append((name, im))
        box = im.getchannel("A").getbbox()
        small = box and box[2] - box[0] < w and box[3] - box[1] < h
        if L.get("key", t == "image" and small):
            keys.append(name)
    named = {x["name"] for x in texts}
    return layers, texts, [k for k in keys if k not in named], notes, (w, h)


def load(path):
    """Read a spec; its files are relative to its own folder."""
    path = Path(path).resolve()
    spec = json.loads(path.read_text(encoding="utf-8"))
    spec["out"] = str(path.parent / spec.get("out", path.stem))
    for layer in spec["layers"]:
        for k in ("path", "font"):
            if k in layer:
                layer[k] = str(path.parent / Path(layer[k]).expanduser())
    return spec


def build(spec, extra=None):
    """Write the PNG, PSD and .jsx of a spec and check them. Returns True if there is nothing to fix."""
    layers, texts, keys, notes, size = render(spec, extra)
    out = spec["out"]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    save(layers, out + ".png", out + ".psd")
    if texts:
        write_jsx(texts, out + ".jsx", size)
    print(f"wrote {out}.png, .psd" + (", .jsx" if texts else ""))
    for t in texts:
        print(f"      {t['name']}: {t['ps_name']} {t['size']} px")
    brief = spec.get("brief", {})
    if texts and not brief:
        notes.append(("brief", "the spec has no \"brief\": the text was not compared with the request"))
    for name in brief:
        if name not in {t["name"] for t in texts}:
            notes.append((name, "in the brief but not among the text layers"))
    return check(out + ".psd", "free" if "size" in spec else spec.get("format", "story"),
                 {t["name"]: brief.get(t["name"], t["text"]) for t in texts}, keys, out + ".png",
                 out + ".jsx" if texts else None, drawn={t["name"]: t for t in texts},
                 margin=spec.get("margin", 0), safe=spec.get("safe"), notes=notes)


if __name__ == "__main__":
    sys.exit(0 if build(load(sys.argv[1])) else 1)
