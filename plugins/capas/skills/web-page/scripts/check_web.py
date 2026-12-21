"""Measure a web page before showing it. Exit code 1 if something fails.

    python3 check_web.py web/index.html --mode demo --cta "Reservar" \
        --must "Av. Siempreviva 742" --must "11 5555-0000" --shots web/capturas

    page      a local .html file or an http(s) address
    --mode    demo: must have noindex, pending marks are allowed. live: the opposite
    --cta     words of the main button; must be visible on the first phone screen
    --must    a fact that has to be in the visible text (repeatable)
    --shots   folder for full-page screenshots at 375, 768 and 1440 px

It only opens the page and scrolls: it never clicks, types or sends anything.
It does not judge design or copy, does not check that external links work (it lists them), and cannot
measure real speed: use PageSpeed Insights on the published page.

Requirements: pip install playwright && playwright install chromium   (or Google Chrome installed)
"""
import argparse
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

SIZES = ((375, 812), (768, 1024), (1440, 900))
PENDING = re.compile(r"\[(?:FOTO|DATO|PHOTO|PENDING|PENDIENTE|TODO|TBD)\b[^\]]*\]|lorem ipsum", re.I)
BUSINESS = re.compile(r"Restaurant|BarOrPub|Cafe|Bakery|Winery|Brewery|Store|Shop|Salon|Business|Dentist|Clinic|Hotel|"
                      r"Lodging|Attorney|Repair|Agent|Gym|HealthClub|DaySpa|Plumber|Electrician")
results = []


def report(status, what, detail=""):
    results.append(status)
    print(f"{status:<5} {what}" + (f": {detail}" if detail else ""))


def expect(ok, what, detail="", status="FAIL"):
    report("OK" if ok else status, what, "" if ok else detail)


def some(items, n=4):
    items = list(dict.fromkeys(items))
    return "; ".join(items[:n]) + (f" (+{len(items) - n} more)" if len(items) > n else "")


def flat(s):
    return re.sub(r"\s+", " ", s or "").strip().casefold()


# Facts about the document that do not depend on the screen size.
FACTS = r"""() => {
  const meta = k => document.querySelector(`meta[name="${k}" i],meta[property="${k}" i]`)?.content?.trim() || "";
  const name = e => (e.getAttribute("aria-label") || e.innerText || e.textContent || "").trim()
      || [...e.querySelectorAll("img[alt],svg title")].map(i => i.alt || i.textContent).join(" ").trim() || e.title || "";
  const tag = e => e.outerHTML.replace(/\s+/g, " ").slice(0, 70);
  return {
    lang: document.documentElement.lang, title: document.title.trim(), description: meta("description"),
    robots: (meta("robots") + " " + meta("googlebot")).toLowerCase(), viewport: meta("viewport"),
    og: ["og:title", "og:description", "og:image"].filter(k => !meta(k)), ogImage: meta("og:image"),
    canonical: document.querySelector('link[rel="canonical"]')?.href || "",
    icon: !!document.querySelector('link[rel~="icon"]'), main: !!document.querySelector("main"),
    headings: [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")].map(h => [+h.tagName[1], h.textContent.trim().slice(0, 50)]),
    noAlt: [...document.images].filter(i => !i.hasAttribute("alt")).map(i => i.getAttribute("src") || tag(i)),
    badAlt: [...document.images].filter(i => /\.(jpe?g|png|webp|avif|gif)$/i.test(i.alt)).map(i => i.alt),
    broken: [...document.images].filter(i => i.complete && !i.naturalWidth).map(i => (i.getAttribute("src") || tag(i)).slice(0, 80)),
    noSize: [...document.images].filter(i => !(i.hasAttribute("width") && i.hasAttribute("height"))).length,
    links: [...document.querySelectorAll("a")].map(a => ({href: a.getAttribute("href"), url: a.href, name: name(a), html: tag(a)})),
    buttons: [...document.querySelectorAll("button")].filter(b => !name(b)).map(tag),
    ids: [...document.querySelectorAll("[id]")].map(e => e.id),
    fields: [...document.querySelectorAll("input:not([type=hidden]):not([type=submit]):not([type=button]),select,textarea")]
      .filter(f => !f.labels?.length && !f.getAttribute("aria-label") && !f.getAttribute("aria-labelledby")).map(tag),
    forms: document.forms.length,
    ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent),
    all: document.body.textContent, text: document.body.innerText,
  };
}"""

# What the visitor gets at one screen size.
LAYOUT = r"""async () => {
  const W = document.documentElement.clientWidth, out = {wide: [], small: [], tiny: [], low: [], unknown: 0};
  const label = e => `${e.tagName.toLowerCase()}${e.id ? "#" + e.id : e.classList[0] ? "." + e.classList[0] : ""} "${(e.innerText || e.getAttribute("aria-label") || "").trim().replace(/\s+/g, " ").slice(0, 28)}"`;
  const shown = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.checkVisibility({opacityProperty: true, visibilityProperty: true}); };
  out.overflow = document.documentElement.scrollWidth - W;
  const all = [...document.body.querySelectorAll("*")];
  if (out.overflow > 1) out.wide = all.filter(e => shown(e) && e.getBoundingClientRect().right + scrollX > W + 1).map(label).slice(-3);
  const inText = a => a.tagName === "A" && getComputedStyle(a).display === "inline" &&
      a.parentElement.textContent.trim().length > a.textContent.trim().length + 3;
  for (const e of document.querySelectorAll("a[href],button,select,input:not([type=hidden]),[role=button],[role=tab]")) {
    if (!shown(e) || inText(e)) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 24 || r.height < 24) out.small.push(`${label(e)} ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  const cv = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
  const rgba = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1);
    const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3]));
  const lum = c => { const v = c.slice(0, 3).map(x => (x /= 255) <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4);
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  document.documentElement.style.scrollBehavior = "auto";
  for (const e of all) {
    if (["SCRIPT", "STYLE", "NOSCRIPT", "OPTION"].includes(e.tagName) || e.closest("svg")) continue;
    const node = [...e.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
    if (!node || !shown(e)) continue;
    const s = getComputedStyle(e), px = parseFloat(s.fontSize);
    if (px < 12) out.tiny.push(`${label(e)} ${px}px`);
    e.scrollIntoView({block: "center", inline: "nearest"});
    const range = document.createRange(); range.selectNodeContents(node);
    const r = range.getClientRects()[0]; if (!r) continue;
    const stack = document.elementsFromPoint(r.left + r.width / 2, r.top + r.height / 2), at = stack.indexOf(e);
    if (at < 0) { out.unknown++; continue; }
    const layers = []; let known = true, solid = false;
    for (const b of stack.slice(at)) {
      const t = getComputedStyle(b);
      if (["IMG", "VIDEO", "CANVAS", "PICTURE", "IFRAME", "svg"].includes(b.tagName) || t.backgroundImage !== "none") { known = false; break; }
      const c = rgba(t.backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] === 1) { solid = true; break; }
    }
    if (!known || s.backgroundClip === "text") { out.unknown++; continue; }
    let bg = [255, 255, 255]; for (const c of layers.reverse()) bg = over(c, bg);
    const a = lum(over(rgba(s.color), bg)), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const need = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
    if (ratio < need) out.low.push(`${label(e)} ${ratio.toFixed(1)}:1 (needs ${need})`);
  }
  scrollTo(0, 0);
  out.fat = [...document.images].filter(i => shown(i) && i.naturalWidth > 600 && i.naturalWidth > i.getBoundingClientRect().width * 3.2)
    .map(i => `${(i.getAttribute("src") || "").slice(0, 50)} is ${i.naturalWidth} px, shown at ${Math.round(i.getBoundingClientRect().width)}`);
  return out;
}"""

SCROLL = """async () => {
  document.documentElement.style.scrollBehavior = "auto";
  for (let y = 0; y < document.body.scrollHeight; y += innerHeight * 0.7) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); }
  scrollTo(0, 0); await new Promise(r => setTimeout(r, 150));
}"""

SHIFT = """window.__shift = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__shift += e.value; })
  .observe({type: "layout-shift", buffered: true});"""


def open_browser(p):
    try:
        return p.chromium.launch()
    except Error:
        return p.chromium.launch(channel="chrome")


def check_structured_data(blocks, visible, links):
    if not blocks:
        report("WARN", "structured data", "none; a business, product or event page should have it")
        return
    items = []
    for raw in blocks:
        try:
            data = json.loads(raw)
        except ValueError as e:
            report("FAIL", "structured data", f"invalid JSON ({e})")
            return
        for d in data if isinstance(data, list) else [data]:
            if isinstance(d, dict):
                items += d["@graph"] if isinstance(d.get("@graph"), list) else [d]
    kinds = [" ".join(k) if isinstance(k, list) else str(k) for k in (i.get("@type", "?") for i in items)]
    report("OK", f"structured data ({', '.join(kinds)})")
    digits = re.sub(r"\D", "", visible + " ".join(l["href"] or "" for l in links))
    for item, kind in zip(items, kinds):
        if "FAQPage" in kind:
            report("WARN", "FAQPage", "Google no longer shows it; harmless, but expect nothing from it")
        if not BUSINESS.search(kind):
            continue
        missing = [k for k in ("name", "address") if not item.get(k)]
        expect(not missing, f"{kind} required fields", "missing " + ", ".join(missing))
        if item.get("name") and flat(str(item["name"])) not in flat(visible):
            report("FAIL", f"{kind} name", f"'{item['name']}' is not in the visible text")
        street = item["address"].get("streetAddress") if isinstance(item.get("address"), dict) else None
        if street and flat(street) not in flat(visible):
            report("FAIL", f"{kind} address", f"'{street}' is not in the visible text")
        phone = re.sub(r"\D", "", str(item.get("telephone", "")))
        if phone and phone[-8:] not in digits:
            report("FAIL", f"{kind} telephone", "is not on the page")
        if item.get("aggregateRating") or item.get("review"):
            report("WARN", f"{kind} ratings", "Google does not show stars for a business's reviews on its own page")
        if not item.get("openingHoursSpecification") and not item.get("openingHours"):
            report("WARN", f"{kind} hours", "missing")


def check_document(f, raw, a):
    live = a.mode == "live"
    noindex = "noindex" in f["robots"] or "none" in f["robots"].replace(",", " ").split()
    if live:
        expect(not noindex, "indexable", "has noindex: it will not appear in Google")
    else:
        expect(noindex, "demo is noindex", 'add <meta name="robots" content="noindex">')
    expect(f["lang"], "language", "<html> has no lang")
    expect(f["title"] and flat(f["title"]) not in ("document", "untitled", "home", "inicio", "index"), "title", "missing or generic")
    if len(f["title"]) > 65:
        report("WARN", "title length", f"{len(f['title'])} characters, may be cut in results")
    expect(f["description"], "description", "missing")
    if len(f["description"]) > 170:
        report("WARN", "description length", f"{len(f['description'])} characters, may be cut in results")
    expect("width=device-width" in f["viewport"].replace(" ", ""), "phone viewport", "meta viewport missing")
    if re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0*)?\b", f["viewport"]):
        report("FAIL", "zoom", "the viewport blocks zooming")
    expect(not f["og"], "link preview", "missing " + ", ".join(f["og"]), "WARN")
    if live:
        expect(f["canonical"].startswith("http"), "canonical", "missing", "WARN")
        if f["ogImage"] and not f["ogImage"].startswith("http"):
            report("FAIL", "og:image", "needs the full address (https://…)")
    expect(f["icon"], "icon", "no favicon", "WARN")
    expect(f["main"], "main landmark", "no <main>", "WARN")

    levels = [h[0] for h in f["headings"]]
    expect(levels.count(1) == 1, "one h1", f"there are {levels.count(1)}", "FAIL" if not levels.count(1) else "WARN")
    jumps = [f"h{x} → h{y} '{f['headings'][i + 1][1]}'" for i, (x, y) in enumerate(zip(levels, levels[1:])) if y > x + 1]
    expect(not jumps, "heading order", some(jumps), "WARN")
    h1 = next((t for n, t in f["headings"] if n == 1), "")
    if h1 and raw is not None and flat(h1)[:15] not in flat(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>", "", raw))):
        report("WARN", "content", "the h1 is not in the HTML file, it is written by JavaScript")

    expect(not f["noAlt"], "image descriptions", "no alt on " + some(f["noAlt"]))
    if f["badAlt"]:
        report("WARN", "image descriptions", "file names used as alt: " + some(f["badAlt"]))
    expect(not f["broken"], "images load", some(f["broken"]))
    expect(not f["noSize"], "image sizes", f"{f['noSize']} without width and height (the page jumps while loading)", "WARN")

    ids = set(f["ids"]) | {"", "top"}
    dead = [l["html"] for l in f["links"] if l["href"] is None or l["href"].strip() in ("", "#") or l["href"].startswith("javascript:")]
    lost = [l["href"] for l in f["links"] if (l["href"] or "").startswith("#") and l["href"][1:] not in ids]
    expect(not dead, "links have a destination", some(dead))
    expect(not lost, "links inside the page", "no such section: " + some(lost))
    mute = [l["html"] for l in f["links"] if not l["name"]] + f["buttons"]
    expect(not mute, "links and buttons have a name", some(mute))
    vague = [l["name"] for l in f["links"] if re.fullmatch(r"(click|clic|hacé clic|haz clic)?\s*(aquí|acá|here)|(ver|leer|read|learn|más|more|info| )+", flat(l["name"]))]
    if vague:
        report("WARN", "link text", "says little out of context: " + some(vague))
    expect(not f["fields"], "form labels", some(f["fields"]))
    if f["forms"] and not live:
        report("WARN", "forms", f"{f['forms']} in a demo: make sure they do not send")

    pending = PENDING.findall(f["all"])
    if pending:
        report("FAIL" if live else "WARN", "pending", some(pending, 10))
    for fact in a.must:
        expect(flat(fact) in flat(f["text"]), f"fact '{fact}'", "not in the visible text")
    check_structured_data(f["ld"], f["text"], f["links"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--mode", choices=("demo", "live"), required=True)
    ap.add_argument("--cta")
    ap.add_argument("--must", action="append", default=[])
    ap.add_argument("--shots")
    a = ap.parse_args()
    remote = re.match(r"https?://", a.page)
    path = None if remote else Path(a.page).resolve()
    if path and not path.is_file():
        ap.error(f"no such file: {path}")
    url = a.page if remote else path.as_uri()
    raw = path.read_text(encoding="utf-8", errors="replace") if path else None

    with sync_playwright() as p:
        browser = open_browser(p)
        external = []
        for n, (w, h) in enumerate(SIZES):
            ctx = browser.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce",
                                      device_scale_factor=1, is_mobile=w < 700, has_touch=w < 700)
            page = ctx.new_page()
            page.add_init_script(SHIFT)
            errors, failed, blocked, sizes = [], [], [], {}
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0]))
            page.on("requestfailed", lambda r: (failed if r.url.startswith("file:") or remote else blocked).append(r.url))
            page.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            page.on("requestfinished", lambda r: sizes.__setitem__(r.url, r))
            page.goto(url, wait_until="load", timeout=45000)
            page.evaluate("() => document.fonts.ready.then(() => 1)")

            if n == 0 and a.cta:
                seen = page.evaluate("""([words, h]) => [...document.querySelectorAll("a,button,[role=button]")].some(e => {
                    const r = e.getBoundingClientRect(), t = (e.innerText || e.getAttribute("aria-label") || "").toLowerCase();
                    return t.includes(words.toLowerCase()) && r.width > 0 && r.top >= 0 && r.bottom <= h && e.checkVisibility({visibilityProperty: true, opacityProperty: true}); })""", [a.cta, h])
                expect(seen, f"'{a.cta}' on the first phone screen", "not visible without scrolling")
            page.evaluate(SCROLL)
            if n == 0:
                facts = page.evaluate(FACTS)
                check_document(facts, raw, a)
                external = [l["url"] for l in facts["links"] if re.match(r"https?:|tel:|mailto:", l["url"] or "")]
                expect(not errors, "JavaScript", some(errors))
                expect(not failed, "files load", some(failed))
                if blocked:
                    report("WARN", "outside files not loaded here", some(blocked))
                heavy, total = [], 0
                for u, r in sizes.items():
                    if u.startswith("file:"):
                        f = Path(page.evaluate("u => decodeURIComponent(new URL(u).pathname)", u))
                        size = f.stat().st_size if f.is_file() else 0
                    elif u.startswith("data:"):
                        continue
                    else:
                        size = r.sizes()["responseBodySize"]
                    total += size
                    if size > 400_000:
                        heavy.append(f"{u.rsplit('/', 1)[-1][:40]} {size // 1000} KB")
                expect(not heavy, "file weight", some(heavy), "WARN")
                expect(total < 2_000_000, f"page weight {total / 1e6:.1f} MB", "heavy for a phone; aim under 2 MB", "WARN")
            v = page.evaluate(LAYOUT)
            tag = f"{w} px"
            expect(v["overflow"] <= 1, f"{tag} fits the screen", f"{v['overflow']} px too wide: {some(v['wide'])}")
            expect(not v["low"], f"{tag} contrast", some(v["low"]))
            if v["unknown"]:
                report("WARN", f"{tag} text over images or gradients", f"{v['unknown']} to check by eye")
            if w < 700:
                expect(not v["small"], f"{tag} touch size", "under 24x24: " + some(v["small"]))
                expect(not v["tiny"], f"{tag} text size", "under 12 px: " + some(v["tiny"]), "WARN")
            if v["fat"]:
                report("WARN", f"{tag} oversized images", some(v["fat"]))
            shift = page.evaluate("window.__shift")
            expect(shift <= 0.1, f"{tag} layout shift", f"{shift:.2f} (good is 0.1 or less)", "WARN")
            if a.shots:
                Path(a.shots).mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(Path(a.shots) / f"{w}.png"), full_page=True)
            ctx.close()
        browser.close()

    if external:
        print("\nOutside links, check each by hand:")
        for u in dict.fromkeys(external):
            print("  " + u)
    bad, warn = results.count("FAIL"), results.count("WARN")
    print(f"\n{'FAIL' if bad else 'PASS'}: {bad} to fix, {warn} to look at")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
