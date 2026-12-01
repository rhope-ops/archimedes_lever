# Alpha (Archon) mark: independent browser review

Date: 2026-12-01. Reviewer: a fresh `reviewer` agent (Opus), read-only, on origin/main 2d61a7c.
Subject: the 12 SVG files in `docs/brand/marks/alpha/`, against the Rho family standard v2.15 (Logo Studies canvas).
Method: path geometry worked out in Python with every transform applied (curves sampled at 0.02 px or finer), and each file rendered in Chromium at 2048 px.

| # | Check | Result | Measured |
|---|---|---|---|
| 1 | Symbol 200 px ± 0.5, centred | PASS | 199.9998 px tall, centre (256.000, 256.000); the FreeSerif U+03B1 outline; outline stroke 4.0 px and clear space 12.0 px per side |
| 2 | Parts inside r 214 + 0.05 | PASS | arms 208.50, stars 205.11, symbol 140.86 (invisible keylines 212.50) |
| 3 | Phrase: lowest ink ≤ 218.05; ends 130° / 50° ± 0.1° | PASS | 217.9988; 129.9998° / 49.9995° |
| 4 | α exceptions: arms ≤ 16.7 px, about 2.3 px at the core; 35 slate stars r 1.5–3.5; nothing past r 166 in 45°–135° | PASS | arms 16.671 / 16.664 px, core 2.315 px; 35 stars; star centres r 120.23–202.52; largest radius in the phrase arc 158.77 |
| 5 | 0 render errors | PASS | 0 in all 12 files, opened directly and as an image |
| 6 | USAF: 0 yellow–white pixels | PASS | 0 (4-neighbour count, 2048 px); stars white at 75 % |
| 7 | Small-size marks: disc, ring and symbol only | PASS | same attributes and transform as the master |
| 8 | One colour | PASS | black: no colour; white: white only, no phrase |
| 9 | App tiles | PASS | nothing clipped; smallest gap to the edge 72.3 px (plain) and 41.7 px (element); element tiles have no stars or phrase |

`alpha_master.py --check` and `scripts/marks.py --check`: PASS.

MINOR findings and how they were closed:
1. Arm width 16.671 px against "2.08u (16.7 px)": 2.08u is a rounded value (16.671 px = 2.084u). The script header now gives the measured value.
2. Two stars reach ink r 204.52 and 205.11: the band r 118–204 is for star centres. The script header and constant comment now say so.
3. The element tile's arms are faint at 16 and 24 px: the standard uses the plain letter tile at those sizes (app_logo), so no change.

Verdict: MAJOR 0 · MINOR 3 (all closed above).
