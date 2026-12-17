"""Build a layered piece from a JSON spec: PNG preview + layered PSD + Photoshop .jsx (editable text)
+ an automatic check (contrast, safe zone, overflow, upscaled photos).

    pip install pillow numpy psd-tools fonttools
    python3 build_psd.py spec.json            # writes <out>.png, <out>.psd, <out>.jsx, prints the check

Spec (layers bottom to top; colors "#RRGGBB" or "#RRGGBBAA"; px on the real canvas):
{
  "format": "story" | "post" | "square" | "reel-cover",   or  "size": [w, h]
  "safe": 250, "margin": 64,                    optional; defaults from the format
  "out": "/path/piece-name",
  "layers": [
    {"type": "fill",     "name": "Background", "color": "#1C120C"},
    {"type": "photo",    "name": "Photo", "path": "photo.jpg", "focus": [0.5, 0.4]},      cover-crop around focus
    {"type": "gradient", "name": "Darken", "color": "#000000", "stops": [[0, 0.35], [0.5, 0.1], [1, 0.8]]},
                                                 stops = [position 0-1, opacity 0-1] along "axis" ("y" default, or "x")
    {"type": "rect",     "name": "Pill", "box": [x, y, w, h], "color": "#F4ECD8", "radius": 40},
    {"type": "image",    "name": "Logo", "path": "logo.png", "x": 540, "y": 1600, "w": 220, "anchor": "center"},
                                                 anchor: "topleft" (default) | "center"; give w or h (keeps ratio)
    {"type": "text",     "name": "Headline", "text": "OPEN\nLATE TODAY", "font": "/path/Font.ttf",
     "size": 120, "fit": 952, "color": "#FFFFFF", "x": 64, "y": 900, "align": "left",
     "tracking": -20, "leading": 1.0, "ps_name": "Font-Bold"}
  ]
}
Text: x/y = anchor point and BASELINE of the first line (the same numbers Photoshop uses). align left|center|right
(x is the left edge, center or right edge). tracking in thousandths of an em, as in Photoshop. leading = line
height as a multiple of size. fit = max line width in px: the size shrinks until every line fits. ps_name is read
from the font when omitted.

Python use (custom layers such as textures): import this file and call render(spec, extra={...}) or the helpers
(canvas, photo_fill, gradient, rect, image_layer, text_layer, wear, save, check, side_by_side).
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FORMATS = {"story": (1080, 1920, 250), "post": (1080, 1350, 0), "square": (1080, 1080, 0), "reel-cover": (1080, 1440, 45)}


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
    ImageDraw.Draw(layer).rounded_rectangle((x, y, x + bw, y + bh), radius=radius, fill=rgba(color))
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
    for i, (ln, lw) in enumerate(zip(lines, widths)):
        lx = x if align == "left" else x - lw / 2 if align == "center" else x - lw
        _draw_line(d, lx, y + i * size * leading, ln, f, rgba(color), sp)
    meta = dict(name=name, text=text, ps_name=ps_name_ or ps_name(font), size=size, color=color, x=x, y=y,
                align=align, tracking=tracking, leading=size * leading, bbox=layer.getbbox())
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
    preview = Image.new("RGBA", (w, h))
    for _, im in layers:
        preview.alpha_composite(im)
    preview.convert("RGB").save(png_out)
    if psd_out:
        from psd_tools import PSDImage
        from psd_tools.api.layers import PixelLayer
        psd = PSDImage.new("RGB", (w, h))
        for name, im in layers:
            box = im.getbbox()
            if box:
                psd.append(PixelLayer.frompil(im.crop(box), psd, name, box[1], box[0]))
        psd.save(psd_out)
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
""" % ("[\n  " + ",\n  ".join(json.dumps(x, ensure_ascii=False) for x in specs) + "]", size[0]), encoding="utf-8")


def _lum(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ [0.2126, 0.7152, 0.0722]


def check(layers, texts, safe=250, margin=48, notes=()):
    """Automatic review: contrast of each text against what is under it, safe zone, margins, overflow."""
    w, h = layers[0][1].size
    out = list(notes)
    names = [n for n, _ in layers]
    for t in texts:
        box = t["bbox"]
        if not box:
            out.append(f"{t['name']}: empty")
            continue
        below = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        for n, im in layers[:names.index(t["name"])]:
            below.alpha_composite(im)
        x0, y0, x1, y1 = box
        region = np.array(below.crop((max(x0 - 8, 0), max(y0 - 8, 0), min(x1 + 8, w), min(y1 + 8, h))).convert("RGB")).reshape(-1, 3)
        lt, lb = _lum(rgba(t["color"])[:3]), _lum(region)
        ratio = (np.maximum(lt, lb) + 0.05) / (np.minimum(lt, lb) + 0.05)
        worst = float(np.percentile(ratio, 10))  # the darkest/lightest 10% of the background decides
        need = 3.0 if t["size"] >= 48 else 4.5
        out.append(f"{t['name']}: contrast {worst:.1f}:1 " + ("ok" if worst >= need else f"LOW (need {need}:1): darken/lighten behind it"))
        if x0 < margin or x1 > w - margin:
            out.append(f"{t['name']}: outside the {margin} px side margin (x {x0}-{x1})")
        if safe and (y0 < safe or y1 > h - safe):
            out.append(f"{t['name']}: outside the safe zone ({safe} px top/bottom; y {y0}-{y1})")
        if x0 <= 0 or y0 <= 0 or x1 >= w or y1 >= h:
            out.append(f"{t['name']}: touches the canvas edge (cut off?)")
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if a["bbox"] and b["bbox"] and not (a["bbox"][2] <= b["bbox"][0] or b["bbox"][2] <= a["bbox"][0]
                                                or a["bbox"][3] <= b["bbox"][1] or b["bbox"][3] <= a["bbox"][1]):
                out.append(f"{a['name']} and {b['name']} overlap: move one or reduce size/leading")
    return out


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
    """Build every layer of a spec. extra: {layer name: RGBA image} for custom layers ("type": "custom")."""
    if "size" in spec:
        w, h = spec["size"]; safe = spec.get("safe", 0)
    else:
        w, h, safe = FORMATS[spec.get("format", "story")]
        safe = spec.get("safe", safe)
    layers, texts, notes = [], [], []
    for L in spec["layers"]:
        t, name = L["type"], L.get("name", L["type"].title())
        if t == "fill":
            im = Image.new("RGBA", (w, h), rgba(L["color"]))
        elif t == "photo":
            im, s = photo_fill(L["path"], w, h, L.get("focus", (0.5, 0.5)))
            if s > 1.05:
                notes.append(f"{name}: photo upscaled {s:.2f}x (soft): ask for the original or upscale it")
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
        if L.get("shadow"):  # soft drop shadow under this layer: {"blur": 18, "offset": [0, 8], "opacity": 0.45}
            sh = L["shadow"]
            a = im.getchannel("A").filter(ImageFilter.GaussianBlur(sh.get("blur", 18))).point(lambda v: int(v * sh.get("opacity", 0.45)))
            s_im = canvas(w, h); s_im.paste(Image.new("RGBA", (w, h), (0, 0, 0, 255)), tuple(sh.get("offset", (0, 8))), a)
            layers.append((name + " shadow", s_im))
        layers.append((name, im))
    return layers, texts, notes, (w, h), safe


def build(spec, extra=None):
    layers, texts, notes, size, safe = render(spec, extra)
    out = spec["out"]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    save(layers, out + ".png", out + ".psd")
    if texts:
        write_jsx(texts, out + ".jsx", size)
    report = check(layers, texts, safe, spec.get("margin", 48), notes)
    print(f"wrote {out}.png / .psd" + (" / .jsx" if texts else ""))
    print("check:\n  " + "\n  ".join(report))
    for t in texts:
        print(f"  {t['name']}: {t['ps_name']} {t['size']} px")
    return layers, texts, report


if __name__ == "__main__":
    build(json.load(open(sys.argv[1])))
