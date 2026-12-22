"""Measure a finished piece. build_psd.py runs this by itself after building; use it directly on a PSD that
came from somewhere else, for example one the user finished in Photoshop. Exit code 1 if something fails.

    python3 check_piece.py piece.psd --format story \
        --text "Headline=OPEN LATE TODAY" --text "Subhead=We open at 12" \
        --key Logo [--png piece.png] [--jsx piece.jsx] [--margin 64]

--text LAYER=TEXT   a text layer and the exact text of the brief (line breaks do not matter)
--key LAYER         another element that must stay visible (logo, button)
--format            see ../references/formats.md; "free" skips size and safe zone

Checks: canvas size; flattened preview present and equal to the PNG; each text or key layer exists,
is not cut by the canvas, stays inside the safe zone and the margin, is not covered and does not overlap
another (text on a button is fine); text contrast against what is really behind it; text equal to the
brief in the PSD and the .jsx.

It does not judge design: hierarchy, line breaks, accents touching the line above and the overall
look still need eyes on the preview.

Requirements: pip install pillow numpy "psd-tools>=1.28"
"""
import argparse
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


def check(psd_path, fmt, texts, keys=(), png=None, jsx=None, drawn=None, margin=0, safe=None, notes=()):
    """Print the report and return True if nothing fails.

    texts: {layer: text of the brief}. drawn: {layer: {"text", "box"}} as rendered, for text that is pixels.
    margin, safe: the brand's side margin and top/bottom clear area, if stricter or different.
    notes: (what, detail) pairs from the builder, shown as warnings.
    """
    results.clear()
    drawn = {k: v for k, v in (drawn or {}).items() if v.get("box")}
    psd = PSDImage.open(psd_path)
    W, H = size = psd.size
    top = bottom = side = 0
    if fmt != "free":
        fw, fh, top, bottom, side = FORMATS[fmt]
        ok = size == (fw, fh)
        report("OK" if ok else "FAIL", "size", f"{W}x{H}" + ("" if ok else f", {fmt} is {fw}x{fh}"))
    if safe is not None:
        top = bottom = safe
    for what, detail in notes:
        report("WARN", what, detail)

    flat = psd.topil()
    flat = flat.convert("RGB") if flat else None
    if flat is None or (len(psd) and max(hi for _, hi in flat.getextrema()) == 0):
        report("FAIL", "PSD preview", "the flattened image is missing or black")
    elif png:
        png = Image.open(png).convert("RGB")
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

    seen = []
    for name in [*texts, *keys]:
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

        bx = drawn[name]["box"] if name in drawn else (x0, y0, x1, y1)
        if x0 == 0 or y0 == 0 or x1 == W or y1 == H or bx[0] < 0 or bx[1] < 0 or bx[2] > W or bx[3] > H:
            report("FAIL", name, "reaches the edge of the canvas, probably cut")
        out = [f"{n} px {where}" for n, where in ((top - y0, "above"), (y1 - (H - bottom), "below"),
                                                  (side - x0, "left"), (x1 - (W - side), "right")) if n > 0]
        if fmt != "free" or safe is not None:
            report("FAIL" if out else "OK", f"{name} safe zone", ("out by " + ", ".join(out)) if out else "")
        if name in texts and min(x0, W - x1) < margin - 2:       # 2 px: round letters may stick out
            report("FAIL", f"{name} margin", f"{min(x0, W - x1)} px from the side, the brand uses {margin}")

        labels = [n for n, mask in seen if name not in texts and not (mask & ~solid).any()]   # text on this button
        above = np.zeros((H, W), bool)
        for n, al in zip(names[i + 1:], alphas[i + 1:]):
            if n not in labels and not any(n == f"{l} shadow" for l in labels):
                above |= al > 128
        covered = (above & solid).sum() / solid.sum()
        if covered > 0.02:
            report("FAIL", name, f"{covered:.0%} covered by layers above")

        for other, mask in seen:
            if other not in labels and (mask & solid).any():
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
        bg = luminance(np.asarray(below)[ring if ring.any() else solid][:, :3])
        ratio = (np.maximum(fg, bg) + 0.05) / (np.minimum(fg, bg) + 0.05)
        worst = float(np.percentile(ratio, 10))      # the hardest-to-read 10% of the surroundings
        need = 3.0 if ink_height(solid) >= LARGE_INK else 4.5
        report("OK" if worst >= need else "FAIL", f"{name} contrast", f"{worst:.1f}:1 (needs {need}:1)")

        want = norm(texts[name])
        have = layers[i].text if layers[i].kind == "type" else drawn.get(name, {}).get("text")
        if have is None:
            report("WARN", f"{name} text", "not recorded, read it on the preview")
        else:
            same = norm(have) == want
            report("OK" if same else "FAIL", f"{name} text", "" if same else f"has '{norm(have)}', the brief says '{want}'")

    if jsx:
        strings = js_strings(Path(jsx).read_text(encoding="utf-8-sig"))
        for name, t in texts.items():
            ok = norm(t) in strings
            report("OK" if ok else "FAIL", f"{name} in .jsx", "" if ok else f"'{norm(t)}' not found as one string")

    bad, warn = results.count("FAIL"), results.count("WARN")
    print(f"\n{'FAIL' if bad else 'PASS'}: {bad} to fix, {warn} to look at")
    return not bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("psd")
    ap.add_argument("--format", default="story", choices=[*FORMATS, "free"])
    ap.add_argument("--text", action="append", default=[], metavar="LAYER=TEXT")
    ap.add_argument("--key", action="append", default=[], metavar="LAYER")
    ap.add_argument("--margin", type=int, default=0)
    ap.add_argument("--png")
    ap.add_argument("--jsx")
    a = ap.parse_args()
    if any("=" not in t for t in a.text):
        ap.error("--text needs LAYER=TEXT")
    texts = dict(t.split("=", 1) for t in a.text)
    sys.exit(0 if check(a.psd, a.format, texts, a.key, a.png, a.jsx, margin=a.margin) else 1)


if __name__ == "__main__":
    main()
