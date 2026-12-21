# SEO for the pages this skill builds

Checked: 2026-12 against Google Search Central. Search rules change: if this date is more than six months old, or the user asks about something not covered here, check Google's documentation before stating it.

## What matters, in order

1. The page can be found and read: public, not blocked, text in the HTML, works on a phone.
2. It answers a real search better than what is already there, with first-hand content: the actual menu, prices, work, photos, place.
3. Title, headings and links say plainly what the page is.
4. For a local business, a complete **Google Business Profile** that links to the page. Only the owner can claim it: always list it in the delivery.
5. Speed and stability. Good means, for at least 75% of visits: main content in 2.5 s or less (LCP), response in 200 ms or less (INP), layout shift of 0.1 or less (CLS). It is measured on the published page with PageSpeed Insights, not in the workspace.

No one can promise a position or a date. Say so if the user wants to promise it to a client.

## The search the page answers

Choose one main search per page, as people type it: what + where ("pastas en Colegiales"), a service + area, or the name of the business. Use it in the title, the `h1` or first lines, and nowhere by force. Two pages for the same search compete with each other: merge them.

## Head of the page

| Element | Rule |
| --- | --- |
| `<title>` | Unique per page. What it is + place or detail + name. Put the important part first, since long titles are cut. There is no official character limit; about 60 is a practical guide |
| `meta description` | One or two sentences with real information: what, where, hours, price range. Google may show other text from the page. About 150 characters is a practical guide, not a rule |
| `<html lang>` | The language of the text: `es-AR`, `en` |
| `canonical` | The page's own final address (live pages) |
| Link preview | `og:title`, `og:description`, `og:image` (1200×630, full address), `og:url`. It is what WhatsApp and Instagram show |
| `robots` | `noindex` on demos and tests, never on the live page. Do not also block it in robots.txt, or the `noindex` cannot be read |
| Icon | `rel="icon"` with the brand's mark |

## In the page

- One `h1` with the subject. `h2` per section, `h3` inside, no skipped levels.
- Links with words that say where they go.
- `alt` describes what the photo shows, in the page's language; `alt=""` for decoration. It is for people who cannot see it, not a place for keywords.
- Image files with readable names: `ravioles-de-osobuco.webp`.
- Name, address and phone written the same everywhere: page, Google Business Profile, Instagram.

## Structured data (JSON-LD)

It makes the page eligible for richer results and removes ambiguity; it does not raise the position by itself. Mark up only what is visible on the page.

- **Local business:** use the most specific type (`Restaurant`, `BarOrPub`, `HairSalon`…). Google requires `name` and `address`; add `telephone`, `url`, `image`, `openingHoursSpecification`, `geo`, `priceRange` and, for restaurants, `servesCuisine`, `menu` and `acceptsReservations` when they are known.
- Closing after midnight goes in one entry: opens 18:00, closes 02:00.
- Other useful types when they apply: `Product`, `Event`, `Article`, `BreadcrumbList`.
- **Do not** add ratings of the business to its own page: Google does not show stars for them. **Do not** add `FAQPage` expecting a result: Google stopped showing it in May 2026. Questions on the page are still useful for readers.

```html
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"Restaurant","name":"…","url":"https://…","telephone":"+54 11 …",
 "address":{"@type":"PostalAddress","streetAddress":"…","addressLocality":"…","addressRegion":"…","addressCountry":"AR"},
 "servesCuisine":"…","menu":"https://…/#carta","acceptsReservations":true,
 "openingHoursSpecification":[{"@type":"OpeningHoursSpecification","dayOfWeek":["Thursday","Friday","Saturday"],"opens":"18:00","closes":"02:00"}]}
</script>
```

Check it with Google's Rich Results Test once the page is online.

## AI answers (AI Overviews, AI Mode)

Google says it uses the same systems as Search: no special file, markup or writing style is needed. `llms.txt`, splitting the text into small pieces, or rewriting it "for AI" do nothing for Google. What helps is the same: original, current, clearly organized content, and a complete business profile.

## When publishing

1. `noindex` removed, final domain in `canonical`, `og:url` and structured data. HTTPS, and one version of the address (with or without www) that the other redirects to.
2. Replacing an old site: redirect each old address to its new equivalent (301).
3. More than a few pages: `sitemap.xml`.
4. Client verifies the site in **Search Console**, submits the page, and adds the link to Google Business Profile and Instagram.
5. After about a month, look at Search Console: searches that bring people, and pages with many views and few clicks (improve title and description).

## Never

Hidden text, repeated keywords, bought links or reviews, or dozens of near-identical pages. They can get the client's site penalized.
