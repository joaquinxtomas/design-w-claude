# Companion plugins and skills

This plugin owns the brand, saved styles, the piece and the Photoshop delivery. Others do parts better: use them when they are in the session, match them by purpose (names change), never require them. If one is missing, do the step yourself and, at most once per conversation, say in one line which one would help.

| Companion | Look for skills about | Use it for | When |
| --- | --- | --- | --- |
| Marketing (Anthropic) | brand voice, brand review, draft content, campaign plan | Copy in the brand's voice, checking copy, planning a week or campaign | Brand setup (voice), before designing, batches |
| Design (Anthropic) | design critique, accessibility | Critique of the finished PNG | After the review checklist |
| Adobe (plugin or connector) | photo edits, background removal, resize, fonts | Prepare photos, licensed fonts, per-channel versions | Before designing, after approval |
| Figma (connector) | write to canvas, design systems | Native, editable build in the user's file | Delivery |
| CoDesign (IMG.LY) | resize, layerize, judge, animate | Turn a flat reference into editable layers to study it; animated/mp4 version of an approved piece; extra 8-axis quality gate | Reference study, after approval |
| Anthropic skills: theme-factory, canvas-design, algorithmic-art | palettes, posters, generative art | Palette + font pairing when the brand has none; exploratory directions; original textures | Brand setup, design-from-ideas |

Ponytail (lazy-senior coding mode, MIT) is not needed here: its core rule — reuse what exists before writing new code — is built into design-piece ("Build with the spec"). It is useful in Claude Code if the user also edits this plugin's scripts.

## Joined-up flow

1. Brand (brand-setup) — voice section with Marketing's brand-voice skill if installed.
2. Plan (optional) — Marketing's campaign plan: pieces with goal, copy, date; confirm the list.
3. Copy — draft with Marketing if no final text; quoted user text is never rewritten.
4. Photos — Adobe: match color across a set, remove backgrounds, expand to vertical.
5. Design — design-piece / design-from-ideas; checklist; Design critique if installed.
6. Deliver — PNG + PSD + .jsx, or Figma.
7. Multiply — Adobe or CoDesign resize for other formats; CoDesign animate for a motion version.
8. Save — approved style into the brand (brand-setup).

Say in one short line which companion was used ("copy checked with your brand voice, photos matched with Adobe").

## Adobe connector: what to ask it

Prepares before and multiplies after; it does not design from scratch, deliver layered PSDs or generate images from text.

| Moment | Example request |
| --- | --- |
| Photos | "Match the color of these 8 photos", "remove the background", "expand this photo to 1080×1920" |
| Fonts | "Recommend 3 Adobe Fonts serifs for a premium brand" |
| Formats | "Adapt this story to a 1080×1350 post, a Reel cover and a LinkedIn banner" |
| Video | "Turn this horizontal video into a vertical Reel" |
| Bulk / delivery | "Generate the 40 certificates from this template and sheet", "PDF with the 5 proposals" |

Activation: Settings → Connectors → Adobe (a Creative Cloud sign-in unlocks more tools).
