# Formats and safe zones

Checked: 2026-12. `scripts/check_piece.py` uses these same numbers (`--format <name>`). Keep text, logos and faces inside the clear area; photos and backgrounds fill the whole canvas.

| Piece | `--format` | Size | Keep clear |
| --- | --- | --- | --- |
| Story | `story` | 1080×1920 | 250 px top and bottom |
| Reel | `reel` | 1080×1920 | 270 px top, 672 px bottom, 65 px each side |
| Vertical ad (story or Reel) | `ad-vertical` | 1080×1920 | 270 px top, 672 px bottom, 65 px each side |
| Reel cover | `reel-cover` | 1080×1920 | 285 px top and bottom, so it survives the feed (4:5) and grid (3:4) crops |
| Portrait post, carousel (default) | `post` | 1080×1350 | 34 px each side: the profile grid crops to 3:4 |
| Tall post | `post-tall` | 1080×1440 | Nothing extra: same shape as the grid |
| Square post | `square` | 1080×1080 | The grid tile is 3:4, so check how it looks on the profile |

- **A Reel is not a story.** Caption, account and buttons cover much more of the bottom. The Reel margins are the ones Meta publishes for ads; there is no official figure for organic Reels, so they are the safe default. A Reels ad with a disclaimer needs the bottom 40% (768 px) clear.
- **Ask or infer whether a vertical piece is a story, a Reel or an ad** before placing the text at the bottom. If the user does not say, use story and mention it.
- In a carousel every slide takes the shape of the first one.
- The brand's own margins apply on top of these; use the larger of the two.
- Platforms change these numbers. If the piece is a paid campaign, confirm them in Ads Manager's preview.
