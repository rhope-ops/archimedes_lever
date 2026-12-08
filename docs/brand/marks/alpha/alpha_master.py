#!/usr/bin/env python3
"""Draw the Alpha (Archon) Fulcrum master: alpha as the core of a two-armed galaxy, with slate stars.

Usage:
    python3 docs/brand/marks/alpha/alpha_master.py --write   # write alpha-fulcrum.svg beside this file
    python3 docs/brand/marks/alpha/alpha_master.py --check   # fail when alpha-fulcrum.svg differs from the drawing

The master follows the Rho family standard v2.15 (Logo Studies canvas, project/standard/rho-family-standard.json): disc
r 248, ring r 230, alpha 25u (200 px) tall from the FreeSerif outline, 0.5u outline and 1u clear space, phrase in gold on
the bottom arc with its lowest ink on r 218. Chosen by the Administrator, 2026-12-01 (tentative): Logo Experiments,
round 2, G1 with the ember stars removed. scripts/marks.py derives every other version from the file this writes.
Accepted exceptions, recorded in the Rho family standard v2.15 (accent_parts.alpha; the Administrator, 2026-12-01,
tentative): the arms swell to 16.7 px (2.08u, rounded; measured 16.671) and taper to 0.29u (2.3 px) at the core (the
standard: 1.5u-1.75u, a taper only at a working point); the stars are free slate dots, not on a line that ends on r 186,
with their centres (not their ink) in the band r 118-204; the phrase ends are Core's radials (130 / 50 degrees).
Independent browser review, 2026-12-01: docs/reviews/2026-12-01-alpha-mark-review.md.
Inputs: the FreeSerif font (GNU FreeFont, FONT below). Outputs: alpha-fulcrum.svg (--write only).
Needs: fontTools and numpy (pip install fonttools==4.55.3 numpy==2.5.3) and FreeSerif; a different FreeSerif version can
change the outlines, so --check then fails.
Network: none. Writes: docs/brand/marks/alpha/alpha-fulcrum.svg, only with --write. Credentials: none.
"""
import argparse
import math
import pathlib
import sys

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / "scripts"))
from build_app_html import optimize_svg  # noqa: E402 (the logo optimization standard; the master is written optimized)

FONT = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"  # the standard's symbol and phrase font (Debian fonts-freefont-ttf)
OUT = pathlib.Path(__file__).resolve().parent / "alpha-fulcrum.svg"
C = 256.0  # centre of the 512 px grid
DISC, CREAM, EMBER, SLATE, GOLD = "#15171D", "#F3EEE4", "#E4572E", "#5A5E6A", "#D4AF37"  # standard palettes.fulcrum
PHRASE = "αἰὲν ἀριστεύειν"  # the Administrator's phrase for Archon, 2026-12-01
TEXT_RMAX = 218.0  # standard text.clearance: lowest ink on r 218
TEXT_ENDS = (130.0, 50.0)  # phrase ink ends: Core's radials (standard text.size_rule, core), borrowed for alpha
PITCH = 0.22  # arm spiral r = r0 * exp(-PITCH * theta): about 12 degrees, the pitch of a galaxy's arms
ARM_STARTS = (140.0, 320.0)  # the two arms start on r 206 at these angles (SVG degrees, 90 = south)
ARM_R0, ARM_REND, ARM_STEPS, ARM_WIDTH = 206.0, 40.0, 200, 22.0  # outer and inner radius, samples, widest px
PHRASE_ZONE = (45.0, 135.0, 166.0)  # no part beyond r 166 between these angles: the phrase's arc stays clear
STAR_SEED, STAR_DRAWS = 7, 36  # the star field of the approved drawing (the first draw was an ember star, removed)
STAR_RADII = [1.5, 2, 2, 2.5, 3, 3.5]  # px; drawn with numpy's RandomState so the seed gives the approved positions
STAR_BAND = (118.0, 204.0)  # star centres between these radii (ink may reach 1 star radius further)
RING_R = 230.0  # the ring's centre line: the phrase's end radials are drawn to it (standard text.size_rule)
INSIDE_R = 229.0  # a point due south just inside the ring: the side of each end radial where the phrase lies
TAPER_START, TAPER_SPAN, TAPER_POWER, TAPER_CORE = 0.04, 0.92, 0.7, 0.55  # arm width: sin(pi*(start+span*t))**power, then
# narrowed by up to 55 % toward the core; values of the approved drawing (Logo Experiments, round 2, G1)
MIN_WIDTH = 1.0  # px: the floor of the width formula, so no sample of an arm has zero width
KEYLINE = 8  # 0.5u each side: accent parts sit on a disc-colour copy 4 px wider each side (standard accent_parts.keyline)

if not pathlib.Path(FONT).is_file():
    sys.exit("ALPHA needs the FreeSerif font at %s (Debian: apt-get install fonts-freefont-ttf)" % FONT)
FONT_FILE = TTFont(FONT)
CMAP, GLYPHS, HMTX = FONT_FILE.getBestCmap(), FONT_FILE.getGlyphSet(), FONT_FILE["hmtx"]


class Sampler(BasePen):
    """Collect points along a glyph outline, 12 per segment (for measuring ink, not for drawing)."""

    def __init__(self, glyph_set, steps=12):
        """Start an empty point list; steps = points per outline segment."""
        super().__init__(glyph_set)
        self.pts, self.steps, self.cur = [], steps, None

    def _moveTo(self, pt):
        """Start a contour at pt."""
        self.cur = pt
        self.pts.append(pt)

    def _lineTo(self, pt):
        """Sample a straight segment to pt."""
        self._curve(lambda t: (self.cur[0] + (pt[0] - self.cur[0]) * t, self.cur[1] + (pt[1] - self.cur[1]) * t))
        self.cur = pt

    def _curveToOne(self, p1, p2, p3):
        """Sample a cubic segment."""
        a = self.cur
        self._curve(lambda t: tuple((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * p1[i] + 3 * (1 - t) * t * t * p2[i]
                                    + t ** 3 * p3[i] for i in (0, 1)))
        self.cur = p3

    def _qCurveToOne(self, p1, p2):
        """Sample a quadratic segment."""
        a = self.cur
        self._curve(lambda t: tuple((1 - t) ** 2 * a[i] + 2 * (1 - t) * t * p1[i] + t * t * p2[i] for i in (0, 1)))
        self.cur = p2

    def _curve(self, point_at):
        # Append the segment's points at t = 1/steps .. 1.
        self.pts += [point_at(i / self.steps) for i in range(1, self.steps + 1)]

    def _closePath(self):
        """Close a contour: nothing to add, the outline returns to its start."""


def glyph(ch):
    """Return the font's glyph for one character."""
    return GLYPHS[CMAP[ord(ch)]]


def advance(ch):
    """Return the advance width of one character, in font units."""
    return HMTX[CMAP[ord(ch)]][0]


def outline_points(ch, cache={}):  # noqa: B006 (a deliberate cache)
    """Return the sampled outline of one character as an array of font-unit points."""
    if ch not in cache:
        pen = Sampler(GLYPHS)
        glyph(ch).draw(pen)
        cache[ch] = np.array(pen.pts)
    return cache[ch]


def layout(em, radius, centre_deg):
    """Place the phrase as rigid glyphs on the bottom arc, letters' tops toward the centre.

    Args:
        em: the font size in px per em.
        radius: the baseline radius.
        centre_deg: the angle of the phrase's middle (SVG degrees, 90 = south).

    Returns:
        (placements, ink): one (char, x, y, rotation, scale, half advance) per letter and the ink points in px.
    """
    scale = em / 1000.0
    widths = [advance(c) * scale for c in PHRASE]
    pos, out, inks = -sum(widths) / 2, [], []
    for ch, width in zip(PHRASE, widths, strict=True):
        phi = centre_deg - math.degrees((pos + width / 2) / radius)
        px, py = C + radius * math.cos(math.radians(phi)), C + radius * math.sin(math.radians(phi))
        rot = math.radians(phi - 90)
        if ch != " ":
            out.append((ch, px, py, phi - 90, scale, advance(ch) / 2))
            pts = outline_points(ch)
            lx, ly = (pts[:, 0] - advance(ch) / 2) * scale, -pts[:, 1] * scale
            inks.append(np.stack([px + lx * math.cos(rot) - ly * math.sin(rot), py + lx * math.sin(rot) + ly * math.cos(rot)], 1))
        pos += width
    return out, np.vstack(inks)


def past_radial(ink, deg):
    """Return how far the ink reaches past the radial at deg, toward the outside of the phrase, in px (max)."""
    x2, y2 = C + RING_R * math.cos(math.radians(deg)), C + RING_R * math.sin(math.radians(deg))
    nx, ny = y2 - C, -(x2 - C)
    norm = math.hypot(nx, ny)
    sign = -1 if (INSIDE_R * ny) / norm > 0 else 1  # the south point (C, C + INSIDE_R) is inside
    return float((sign * ((ink[:, 0] - C) * nx + (ink[:, 1] - C) * ny) / norm).max())


def fit(em):
    """Place the phrase at one size: lowest ink on r 218, centred between the two end radials.

    Args:
        em: the font size in px per em.

    Returns:
        (radius, centre angle, left gap, right gap): a gap above 0 means the ink crosses that end radial.
    """
    radius, centre = 200.0, 90.0
    for _ in range(12):
        _, ink = layout(em, radius, centre)
        radius += TEXT_RMAX - np.hypot(ink[:, 0] - C, ink[:, 1] - C).max()
        _, ink = layout(em, radius, centre)
        left, right = past_radial(ink, TEXT_ENDS[0]), past_radial(ink, TEXT_ENDS[1])
        centre += math.degrees((right - left) * 0.5 / radius)
    _, ink = layout(em, radius, centre)
    radius += TEXT_RMAX - np.hypot(ink[:, 0] - C, ink[:, 1] - C).max()
    _, ink = layout(em, radius, centre)
    return radius, centre, past_radial(ink, TEXT_ENDS[0]), past_radial(ink, TEXT_ENDS[1])


def phrase_svg():
    """Solve the phrase size by bisection so its ink ends exactly on the two end radials.

    Returns:
        (the gold <g> of glyph paths, the px per em).
    """
    low, high = 10.0, 140.0
    for _ in range(36):
        mid = (low + high) / 2
        if max(fit(mid)[2:]) > 0:
            high = mid
        else:
            low = mid
    radius, centre, _, _ = fit(low)
    parts = []
    for ch, px, py, rot, scale, half in layout(low, radius, centre)[0]:
        pen = SVGPathPen(GLYPHS)
        glyph(ch).draw(pen)
        parts.append(f'<path transform="translate({px:.3f} {py:.3f}) rotate({rot:.4f}) scale({scale:.5f} {-scale:.5f}) '
                     f'translate({-half:.2f} 0)" d="{pen.getCommands()}"/>')
    return f'<g fill="{GOLD}">' + "".join(parts) + "</g>", low


def symbol_svg():
    """Draw alpha: 200 px tall, its outline box centred on the grid.

    Returns:
        The clear-space path (disc colour, 24 px stroke: 0.5u outline + 1u clear space) and the alpha path (cream, 8 px stroke).
    """
    bounds = BoundsPen(GLYPHS)
    glyph("α").draw(bounds)
    x0, y0, x1, y1 = bounds.bounds
    scale = 200.0 / (y1 - y0)  # standard symbol.height_rule: 25u = 200 px on the outline
    pen = SVGPathPen(GLYPHS)
    glyph("α").draw(pen)
    tr = f"translate(256 256) scale({scale:.6f} {-scale:.6f}) translate({-(x0 + x1) / 2} {-(y0 + y1) / 2})"
    return (f'<path transform="{tr}" d="{pen.getCommands()}" fill="{DISC}" stroke="{DISC}" stroke-width="{24 / scale:.2f}" '
            f'stroke-linejoin="round"/><path transform="{tr}" d="{pen.getCommands()}" fill="{CREAM}" stroke="{CREAM}" '
            f'stroke-width="{8 / scale:.2f}" stroke-linejoin="round"/>')


def polar(radius, deg):
    """Return the point at radius and angle deg (SVG degrees, 90 = south) about the centre."""
    return C + radius * math.cos(math.radians(deg)), C + radius * math.sin(math.radians(deg))


def in_phrase_zone(deg, radius):
    """Return True when a point at (deg, radius) would crowd the phrase."""
    return PHRASE_ZONE[0] <= deg % 360 <= PHRASE_ZONE[1] and radius > PHRASE_ZONE[2]


def arm(start_deg):
    """Return one arm's spine as (deg, radius, t) samples, cut so it starts after its last point in the phrase zone."""
    sweep = math.log(ARM_R0 / ARM_REND) / PITCH
    pts = [(math.degrees(i / (ARM_STEPS - 1) * sweep) + start_deg, ARM_R0 * math.exp(-PITCH * i / (ARM_STEPS - 1) * sweep))
           for i in range(ARM_STEPS)]
    last = max([i for i, (d, r) in enumerate(pts) if in_phrase_zone(d, r)], default=-1)
    pts = pts[last + 1:]
    return [(d, r, i / (len(pts) - 1)) for i, (d, r) in enumerate(pts)]


def filled(points):
    """Return an ember shape on its disc-colour keyline, as SVG."""
    d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in points) + " Z"
    return (f'<path d="{d}" fill="{DISC}" stroke="{DISC}" stroke-width="{KEYLINE}" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="{EMBER}"/>')


def arm_svg(spine):
    """Draw one arm as a filled ribbon: widest in the middle, thin at both ends, thinner toward the core.

    Args:
        spine: the arm's (deg, radius, t) samples from arm().

    Returns:
        The ember ribbon on its keyline, as SVG.
    """
    pts = [polar(r, d) for d, r, _ in spine]
    widths = [max(MIN_WIDTH, ARM_WIDTH * math.sin(math.pi * (TAPER_START + TAPER_SPAN * t)) ** TAPER_POWER * (1 - TAPER_CORE * t))
              for _, _, t in spine]
    left, right = [], []
    for i, (p, w) in enumerate(zip(pts, widths, strict=True)):
        nxt, prv = pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]
        ux, uy = nxt[0] - prv[0], nxt[1] - prv[1]
        norm = math.hypot(ux, uy)
        nx, ny = -uy / norm, ux / norm
        left.append((p[0] + nx * w / 2, p[1] + ny * w / 2))
        right.append((p[0] - nx * w / 2, p[1] - ny * w / 2))
    return filled(left + right[::-1])


def stars_svg():
    """Draw the slate stars: seeded draws in the star band, none in the phrase zone.

    Returns:
        A slate <g> of star circles (the first draw is skipped: it was the ember star the Administrator removed).
    """
    rng, stars, drawn = np.random.RandomState(STAR_SEED), [], 0
    while drawn < STAR_DRAWS:
        radius = math.sqrt(rng.uniform(STAR_BAND[0] ** 2, STAR_BAND[1] ** 2))
        deg = rng.uniform(0, 360)
        if in_phrase_zone(deg, radius + 8):
            continue
        size = rng.choice(STAR_RADII)
        if drawn > 0:  # draw 0 was the ember star the Administrator removed (2026-12-01)
            x, y = polar(radius, deg)
            stars.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{size}"/>')
        drawn += 1
    return f'<g fill="{SLATE}">' + "".join(stars) + "</g>"


def master():
    """Return the complete Fulcrum master SVG text."""
    label = "Alpha, Fulcrum colours: " + PHRASE
    phrase, _ = phrase_svg()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512" role="img" '
            f'aria-label="{label}"><title>{label}</title><circle cx="256" cy="256" r="248" fill="{DISC}"/>'
            f'<circle cx="256" cy="256" r="230" fill="none" stroke="{CREAM}" stroke-width="8"/>{stars_svg()}'
            + "".join(arm_svg(arm(a)) for a in ARM_STARTS) + symbol_svg() + phrase + "</svg>")


def main():
    """Write the master (--write) or check it (default, --check).

    Returns:
        The exit code: 0 = written or equal, 1 = the file differs from the drawing.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write alpha-fulcrum.svg")
    parser.add_argument("--check", action="store_true", help="fail when alpha-fulcrum.svg differs from the drawing")
    args = parser.parse_args()
    text = optimize_svg(master())
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print("ALPHA wrote %s" % OUT.name)
        return 0
    same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
    print("ALPHA CHECK %s" % ("PASS" if same else "FAIL: run --write"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
