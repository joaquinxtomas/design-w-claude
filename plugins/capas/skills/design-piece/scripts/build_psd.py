"""Helpers to build layered design pieces and save them as PNG + PSD.

Typical use (import from another script):

    import sys; sys.path.insert(0, "<folder of this file>")
    from build_psd import canvas, tracked, centered_text, darken, wear, save

    layers = [("Photo", photo_rgba), ("Darken", darken(1080, 1920)), ("Headline", headline_layer)]
    save(layers, "piece_preview.png", "piece.psd")

Requirements: pip install pillow numpy "psd-tools>=1.28"
Each layer is a canvas-sized RGBA image; list order is bottom to top.

save() also writes <piece>.layers.json next to the PSD: the text drawn on each layer and its box,
which check_piece.py compares with the brief and the canvas. It is a working file, do not deliver it.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def canvas(w=1080, h=1920):
    """Transparent layer the size of the piece."""
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def _advances(draw, text, font, spacing):
    """Advance of each character: its width, the kerning with the next one and the extra spacing."""
    out = []
    for i, ch in enumerate(text):
        w = draw.textlength(ch, font=font)
        if i + 1 < len(text):
            nxt = text[i + 1]
            w = draw.textlength(ch + nxt, font=font) - draw.textlength(nxt, font=font) + spacing
        out.append(w)
    return out


def tracked(draw, x, y, text, font, color, spacing=0, stroke=0):
    """Draw one line of text, keeping the font's kerning. spacing = extra px between letters.
    Returns the final x."""
    image = getattr(draw, "_image", None)
    if image is not None:
        x0, y0, x1, y1 = draw.textbbox((x, y), text, font=font, stroke_width=stroke)
        x1 += spacing * max(len(text) - 1, 0)
        image.info.setdefault("drawn", []).append({"text": text, "box": [round(v) for v in (x0, y0, x1, y1)]})
    if not spacing:                       # whole line at once: exact kerning and ligatures
        draw.text((x, y), text, font=font, fill=color, stroke_width=stroke, stroke_fill=color)
        return x + draw.textlength(text, font=font)
    for ch, w in zip(text, _advances(draw, text, font, spacing)):
        draw.text((x, y), ch, font=font, fill=color, stroke_width=stroke, stroke_fill=color)
        x += w
    return x


def tracked_width(draw, text, font, spacing=0):
    if not spacing:
        return draw.textlength(text, font=font)
    return sum(_advances(draw, text, font, spacing))


def centered_text(draw, canvas_width, y, text, font, color, spacing=0, stroke=0):
    x = (canvas_width - tracked_width(draw, text, font, spacing)) / 2
    return tracked(draw, x, y, text, font, color, spacing, stroke)


def darken(w, h, color=(28, 18, 12), base=0.30, center_y=None, strength=0.30, band=420, left=0.18):
    """Dark veil with a denser band behind the text and extra darkening on the left."""
    center_y = h / 2 if center_y is None else center_y
    y = np.arange(h)[:, None]
    x = np.arange(w)[None, :]
    a = base + np.exp(-((y - center_y) / band) ** 2) * strength + np.clip(1 - x / (w * 0.95), 0, 1) ** 1.2 * left
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = (np.clip(a, 0, 0.85) * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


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
    out = Image.fromarray(a.astype(np.uint8), "RGBA")
    out.info.update(layer.info)
    return out


def save(layers, png_out, psd_out=None):
    """layers: list of (name, RGBA image), bottom to top. Returns the flattened preview."""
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
        drawn = {}
        for name, im in layers:
            box = im.getchannel("A").getbbox()
            if box is None:
                print(f"skipped empty layer: {name}")
                continue
            # from an array, alpha is stored as real transparency; from a PIL image it becomes a layer mask
            layer = psd.create_pixel_layer_from_array(np.asarray(im.convert("RGBA").crop(box)), name=name,
                                                      left=box[0], top=box[1], compression=Compression.RLE)
            layer.name = name             # adds the Unicode name; without it "Título" breaks on Windows
            if im.info.get("drawn"):
                drawn[name] = im.info["drawn"]
        psd.save(psd_out)                 # also writes the flattened image other apps show as preview
        Path(psd_out).with_suffix(".layers.json").write_text(
            json.dumps(drawn, ensure_ascii=False, indent=1), encoding="utf-8")
    return preview
