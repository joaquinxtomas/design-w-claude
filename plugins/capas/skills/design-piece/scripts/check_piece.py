"""Measure a finished piece before showing it. Exit code 1 if something fails.

    python3 check_piece.py piece.psd --format story \
        --text "Headline=OPEN LATE TODAY" --text "Subhead=We open at 12" \
        --key Logo [--png piece_preview.png] [--jsx piece.jsx]

--text LAYER=TEXT   a text layer and the exact text of the brief (line breaks do not matter)
--key LAYER         another element that must stay visible (logo, button)
--format            see ../references/formats.md; "free" skips size and safe zone

Checks: canvas size; flattened preview present and equal to the PNG; each text or key layer exists,
is not cut by the canvas, stays inside the safe zone, is not covered and does not overlap another;
text contrast against what is really behind it; text equal to the brief in the PSD and the .jsx.

It does not judge design: hierarchy, line breaks, accents touching the line above and the overall
look still need eyes on the preview.

Requirements: pip install pillow numpy "psd-tools>=1.28"
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from psd_tools import PSDImage

# width, height, clear margins in px: top, bottom, each side
FORMATS = {
    "story":       (1080, 1920, 250, 250, 0),
    "reel":        (1080, 1920, 270, 672, 65),
    "ad-vertical": (1080, 1920, 270, 672, 65),
    "reel-cover":  (1080, 1920, 285, 285, 0),
    "post":        (1080, 1350, 0, 0, 34),
    "post-tall":   (1080, 1440, 0, 0, 0),
    "square":      (1080, 1080, 0, 0, 0),
}
LARGE_INK = 50      # px of ink height; about a 72 px font on a 1080 canvas (24 px on a phone)

results = []


def report(status, what, detail=""):
    results.append(status)
    print(f"{status:<5} {what}" + (f": {detail}" if detail else ""))


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def luminance(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def on_canvas(layer, size):
    full = Image.new("RGBA", size)
    im = layer.topil()
    if im is None:
        return full
    im = im.convert("RGBA")
    if layer.opacity < 255:
        im.putalpha(im.getchannel("A").point(lambda v: v * layer.opacity // 255))
    full.paste(im, (layer.left, layer.top))
    return full


def ink_height(mask):
    """Median height of the rows of ink (one run per line of text)."""
    rows = np.flatnonzero(np.diff(np.concatenate([[0], mask.any(axis=1).astype(int), [0]])))
    return float(np.median(rows[1::2] - rows[::2])) if len(rows) else 0


def js_strings(source):
    out = []
    for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'', source):
        s = m.group(1) if m.group(1) is not None else m.group(2)
        s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda k: chr(int(k.group(1), 16)), s)
        out.append(norm(re.sub(r"\\(.)", lambda k: {"r": " ", "n": " ", "t": " "}.get(k.group(1), k.group(1)), s)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("psd")
    ap.add_argument("--format", default="story", choices=[*FORMATS, "free"])
    ap.add_argument("--text", action="append", default=[], metavar="LAYER=TEXT")
    ap.add_argument("--key", action="append", default=[], metavar="LAYER")
    ap.add_argument("--png")
    ap.add_argument("--jsx")
    a = ap.parse_args()
    if any("=" not in t for t in a.text):
        ap.error("--text needs LAYER=TEXT")
    texts = dict(t.split("=", 1) for t in a.text)

    psd = PSDImage.open(a.psd)
    W, H = size = psd.size
    top = bottom = side = 0
    if a.format != "free":
        fw, fh, top, bottom, side = FORMATS[a.format]
        ok = size == (fw, fh)
        report("OK" if ok else "FAIL", "size", f"{W}x{H}" + ("" if ok else f", {a.format} is {fw}x{fh}"))

    flat = psd.topil()
    flat = flat.convert("RGB") if flat else None
    if flat is None or (len(psd) and max(hi for _, hi in flat.getextrema()) == 0):
        report("FAIL", "PSD preview", "the flattened image is missing or black")
    elif a.png:
        png = Image.open(a.png).convert("RGB")
        if png.size != size:
            report("FAIL", "PNG", f"{png.size[0]}x{png.size[1]}, the PSD is {W}x{H}")
        else:
            diff = np.abs(np.asarray(png, int) - np.asarray(flat, int)).mean()
            report("OK" if diff < 2 else "FAIL", "PNG equals PSD", f"mean difference {diff:.1f} of 255")
    else:
        report("OK", "PSD preview")

    layers = [l for l in psd.descendants() if not l.is_group() and l.is_visible()]
    names = [l.name.rstrip("\0") for l in layers]
    odd = [n for n, l in zip(names, layers) if str(getattr(l.blend_mode, "name", "NORMAL")) != "NORMAL"]
    if odd:
        report("WARN", "contrast is approximate", f"blend modes are ignored on {', '.join(odd)}")
    images = [on_canvas(l, size) for l in layers]
    alphas = [np.asarray(im.getchannel("A")) for im in images]

    sidecar = Path(a.psd).with_suffix(".layers.json")
    drawn = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}

    seen = []
    for name in [*texts, *a.key]:
        if names.count(name) != 1:
            report("FAIL", name, "no visible layer with that name" if name not in names else "layer name is repeated")
            continue
        i = names.index(name)
        solid = alphas[i] > 60
        if not solid.any():
            report("FAIL", name, "the layer is empty")
            continue
        ys, xs = np.nonzero(solid)
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1

        boxes = [d["box"] for d in drawn.get(name, [])]
        if x0 == 0 or y0 == 0 or x1 == W or y1 == H or any(
                b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > H for b in boxes):
            report("FAIL", name, "reaches the edge of the canvas, probably cut")
        out = [f"{n} px {where}" for n, where in ((top - y0, "above"), (y1 - (H - bottom), "below"),
                                                  (side - x0, "left"), (x1 - (W - side), "right")) if n > 0]
        if a.format != "free":
            report("FAIL" if out else "OK", f"{name} safe zone", ("out by " + ", ".join(out)) if out else "")

        above = np.zeros((H, W), bool)
        for al in alphas[i + 1:]:
            above |= al > 128
        covered = (above & solid).sum() / solid.sum()
        if covered > 0.02:
            report("FAIL", name, f"{covered:.0%} covered by layers above")

        for other, mask in seen:
            if (mask & solid).any():
                report("FAIL", name, f"overlaps {other}")
        seen.append((name, solid))

        if name not in texts:
            continue
        below = Image.new("RGBA", size, (255, 255, 255, 255))
        for im in images[:i]:
            below.alpha_composite(im)
        near = np.asarray(Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(17))) > 0
        ring = near & ~(alphas[i] > 0)
        body = alphas[i] > 200
        if not body.any():
            body = solid
        fg = luminance(np.median(np.asarray(images[i])[body][:, :3], axis=0))
        bg = luminance(np.asarray(below)[ring][:, :3])
        ratio = (np.maximum(fg, bg) + 0.05) / (np.minimum(fg, bg) + 0.05)
        worst = float(np.percentile(ratio, 10))      # the hardest-to-read 10% of the surroundings
        need = 3.0 if ink_height(solid) >= LARGE_INK else 4.5
        report("OK" if worst >= need else "FAIL", f"{name} contrast", f"{worst:.1f}:1 (needs {need}:1)")

        want = norm(texts[name])
        have = layers[i].text if layers[i].kind == "type" else " ".join(d["text"] for d in drawn.get(name, [])) or None
        if have is None:
            report("WARN", f"{name} text", "not recorded, read it on the preview")
        else:
            same = norm(have) == want
            report("OK" if same else "FAIL", f"{name} text", "" if same else f"has '{norm(have)}', the brief says '{want}'")

    if a.jsx:
        strings = js_strings(Path(a.jsx).read_text(encoding="utf-8-sig"))
        for name, t in texts.items():
            ok = norm(t) in strings
            report("OK" if ok else "FAIL", f"{name} in .jsx", "" if ok else f"'{norm(t)}' not found as one string")

    bad, warn = results.count("FAIL"), results.count("WARN")
    print(f"\n{'FAIL' if bad else 'PASS'}: {bad} to fix, {warn} to look at")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
