---
name: web-page
description: >
  This skill should be used whenever the user wants to plan, write, design, build or improve a web page
  for a brand: "landing page", "website for a restaurant", "structure this page", "what sections should
  it have", "write the copy for the site", "page SEO", "title and meta description", "structured data",
  "sitemap", "demo page to pitch a client", "review this page"; in Spanish: "armá una landing", "página
  web para", "estructurá la página", "qué secciones pongo", "escribí los textos de la web", "SEO de la
  página", "hacé una demo para un cliente", "revisá esta página". Load it before writing any page. It
  goes brief → structure → content → SEO → design → automatic check, using the brand's kit, and delivers
  one light HTML page ready to publish. For banners and social pieces use design-piece.
metadata:
  version: "0.8.0"
---

# Web page

A page exists so that one kind of visitor can do one thing. Decide that first; structure, words, SEO and looks follow from it. Never start from the look.

Always reply in the user's language (the original user writes in Spanish). The page is written in the language of its visitors.

## 1. Brief

Load the brand as design-piece does: Design System artifact, then brand.md, then the design folder. If there is none, run brand-setup first with the client's website, Instagram or files.

Know these before going on. Look for the answers in the material; ask only for what is missing and changes the page, in one message:

```
Visitor:   who arrives, from where (Instagram, Google, Maps, an ad), on what device
Action:    the ONE thing they should do (reserve, write on WhatsApp, buy, get directions, sign up)
Questions: the 3 to 5 things they need to know before doing it
Facts:     address, hours, prices, menu or services, links, each with its source
Scope:     one landing page, or a site with several pages
Status:    live site for a client, or demo to pitch (see "Demos")
Where:     plain HTML (default), or the platform the client already uses
```

**Real facts only.** Every address, price, dish, review, figure or award comes from a source the user can check. What is missing is written `[DATO PENDIENTE: horario del domingo]` or `[FOTO: fachada]` (in the page's language) and listed in the delivery. Never fill a gap with something plausible.

## 2. Structure

Read `references/structure.md`. Propose the order of the sections in a table (section, question it answers, content, action) **before writing code**, with one line on what was left out and why. For a site with several pages, propose the page map too.

Wait for the user's OK unless they asked to go straight to the page. If a demo or a deadline makes waiting pointless, take the best structure and say so.

## 3. Content

Read `references/content.md`. Write the real text of every section in the brand's voice before designing: no lorem ipsum, no boxes to fill later. If the Marketing plugin is installed, use its brand-voice skills for long copy. Text the user or client gave in quotes stays verbatim.

## 4. SEO

Read `references/seo.md`. Decide the search the page should answer, then write title, description, headings, link preview and structured data from the same facts that are visible on the page. For keyword research or auditing a whole existing site, use the Marketing plugin's SEO skill if installed.

## 5. Design and build

- Set the direction from the brand: type, color, photos, and one idea that belongs to this business alone. If the brand is only a mood, use design-from-ideas. If a frontend design skill is available, load it too.
- **Phone first**, 375 px wide; then widen. The main action is visible without scrolling and stays within reach.
- Deliver `index.html` with CSS inside and, if needed, a little JavaScript: no frameworks or libraries unless the user's platform needs them. The text must be in the HTML itself, not written by JavaScript.
- Semantic tags (`header`, `nav`, `main`, `section`, `footer`), one `h1`, labels on every form field, visible keyboard focus, `prefers-reduced-motion` respected.
- Images: real size, `width` and `height` set, WebP or AVIF, `loading="lazy"` below the first screen and never on the main image. Serve fonts from the site's own files (woff2, only the weights used, `font-display: swap`) and check that their license covers web use.
- Header images, banners and the link preview image come from design-piece.
- When the user wants to compare looks first, make 2 or 3 directions of the first screen only, not whole pages.
- Editing an existing page: change what was asked and keep the rest of the file as it is.

## 6. Check before delivering

1. **Measure it:**

   ```
   python3 scripts/check_web.py web/index.html --mode demo --cta "Reservar" --must "Av. Siempreviva 742" --shots web/capturas
   ```

   `--mode live` for a page that will be published. One `--must` per fact that has to be on the page, copied from the source. It opens the page at 375, 768 and 1440 px and never clicks or sends anything. Fix every `FAIL`, look at each `WARN`, run it again.
2. **Look at it.** Open the screenshots of the three sizes and go through `references/review.md`. Fix, then show.

## 7. Deliver

The page, the screenshots, and in a few lines: what is still pending (`[DATO PENDIENTE]`, `[FOTO]`), any fact that did not match between sources, and what only the client can do (domain, Google Business Profile, Search Console). In the Claude app, if the page is for an agreed client, it can also be published as a private artifact so the user gets a link; follow the artifact tool's rules.

With a design folder, save the page in the brand's `web/` and add a line to historial.md. If the user's project already has its own folders (for example `clientes/<name>/web/`), use those and do not create a second structure.

Once approved, offer to save the page's structure and direction as a named style, as design-piece does.

## Demos: a page for a business that has not hired the user yet

A demo shows what is possible without passing for the real site:

- `noindex`, and a small visible line such as "Propuesta de diseño, no es el sitio oficial".
- Forms do not send. Reservation, WhatsApp and map buttons go to the business's own official links.
- No invented reviews, awards, prices or dishes. A doubtful price stays pending.
- The business's photos only in the private demo; ask for permission before publishing anything.
- Do not register or use a domain that looks like the business's own.
- The best pitch material is a short phone-size recording or two screenshots, made with the business's real content.

When the client says yes: remove `noindex` and the demo line, replace what was pending, get the photos and font licenses, and run the check with `--mode live`.
