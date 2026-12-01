# Alpha (Archon) mark: independent browser review

Date: 2026-12-01. Subject: the 12 SVG files in `docs/brand/marks/alpha/`, against the Rho family standard v2.15
(Logo Studies canvas, file `project/standard/rho-family-standard.json`: https://claude.ai/artifact/Kwrd4D84GffcrxtZ2qUzBZ).

Sources, kept apart:
- [brief] the author's brief to the reviewer: a fresh `reviewer` agent on the Opus tier, read-only, on origin/main 2d61a7c.
- [report] the reviewer's final report: path geometry worked out in Python with every transform applied (curves sampled at
  0.02 px or finer), each file rendered in Chromium at 2048 px.
- [summary] the reviewer's raw summary file, quoted in full at the end.
- [author] what the author of this record decided about the MINOR findings.

| # | Check | Result | Measured |
|---|---|---|---|
| 1 | Symbol 200 px ± 0.5, centred | PASS | 199.9998 px tall, centre (256.000, 256.000); the FreeSerif U+03B1 outline; outline stroke 4.0 px and clear space 12.0 px per side |
| 2 | Parts inside r 214 + 0.05 | PASS | arms 208.50, stars 205.11, symbol 140.86 (invisible keylines 212.50) |
| 3 | Phrase: lowest ink ≤ 218.05; ends 130° / 50° ± 0.1° | PASS | 217.9988; 129.9998° / 49.9995° |
| 4 | α exceptions: arms ≤ 16.7 px, about 2.3 px at the core; 35 slate stars r 1.5–3.5; nothing past r 166 in 45°–135° | PASS | arms 16.671 / 16.664 px, core 2.315 px; 35 stars; star centres r 120.23–202.52; largest radius in the phrase arc 158.77 |
| 5 | 0 render errors | PASS | 0 in all 12 files, opened directly and as an image |
| 6 | USAF: 0 yellow–white pixels | PASS | 0 [summary]; 4-neighbour count on the 2048 px render, stars white at 75 % [report] |
| 7 | Small-size marks: disc, ring and symbol only | PASS | same attributes and transform as the master |
| 8 | One colour | PASS | black: no colour; white: white only, no phrase |
| 9 | App tiles | PASS | nothing clipped; smallest gap to the edge 72.3 px (plain) and 41.7 px (element); element tiles have no stars or phrase |

`alpha_master.py --check` and `scripts/marks.py --check`: PASS.

MINOR findings [report] and how they were closed [author]:
1. Arm width 16.671 px against "2.08u (16.7 px)": 2.08u is a rounded value (16.671 px = 2.084u). The script header now gives the measured value.
2. Two stars reach ink r 204.52 and 205.11: the band r 118–204 is for star centres. The script header and constant comment now say so.
3. The element tile's arms are faint at 16 and 24 px: the standard uses the plain letter tile at those sizes (app_logo), so no change.

Verdict [report]: MAJOR 0 · MINOR 3 (closed above [author]).

## Raw summary [summary]

```
1 symbol bbox x146.2337-365.7663 y156.0001-355.9999 h199.9998 c(256.000,256.000); == FreeSerif U+03B1; twins identical; raster offsets 4.0/12.0 px per side
2 max ink outside exempt: arm 208.503, keyline 212.503, star 205.108, symbol 140.856
3 phrase max R 217.9988; angles 49.9995..129.9998
4 arm max inscribed 16.671/16.664; core end 2.315; 35 stars #5A5E6A r1.5-3.5; centres 120.227-202.517; ink 118.727-205.108; wedge max R 158.77 (star), arm 155.96
5 0 errors x12, direct and img
6 Y-W adj 0 (AA tol 0..48, crisp); star px 191,203,227
7 small = disc, ring, halo, symbol; same attrs
8 black chroma 0; white non-white 0, phrase band alpha 0
9 min gap ink->tile edge 72.26 (plain), 41.72 (element); element arm at 16px ~0.59 px
checks: alpha_master --check PASS, marks --check PASS, git status clean before/after
```
