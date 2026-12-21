#!/usr/bin/env python3
"""Derive every version of each brand mark from its hand-drawn Fulcrum master.

Usage:
    python3 scripts/marks.py --write                 # rewrite every derived SVG in docs/brand/marks/<mark>/
    python3 scripts/marks.py --optimize              # rewrite each master at the logo optimization standard (vertices, decimals)
    python3 scripts/marks.py --check                 # fail when a derived SVG differs from what --write would write
    python3 scripts/marks.py --png DIR               # also render PNG files into DIR (needs node and Playwright)
    python3 scripts/marks.py --test                  # self-test; prints MARKS TEST PASS

Inputs: docs/brand/marks/marks.json (one entry per mark: name, tile centre) and docs/brand/marks/<mark>/<mark>-fulcrum.svg,
the master drawn and reviewed on the Logo Studies canvas to the Rho family standard. Only the master is drawn by hand.
Outputs, beside the master: <mark>-usaf.svg (colour swap), <mark>-usaf-light.svg (the same for a light page),
<mark>-black.svg and <mark>-white.svg (one colour; white has no
phrase), <mark>-small-fulcrum.svg and <mark>-small-usaf.svg (disc, ring and symbol only, for displays under 64 px), and
<mark>-app-blue.svg and <mark>-app-white.svg (plain letter tiles: blue = 16 and 24 px icons; white = the same on a light
ground; which tile each place uses: marks.json "tiles"), and <mark>-app-element-blue.svg and <mark>-app-element-white.svg (the symbol with the mark's own
element and no dots: blue = the default icon at 32 px and up; white = the same on a light ground), and
<mark>-app-hc-black.svg and <mark>-app-hc-white.svg (the plain letter tile in one colour, for a Windows contrast theme).
The element tiles fill a run of round-capped arc strokes (a tapering ring, as in Delta) as one path of their outlines.
PNG (--png): the full marks at 512 and 1024 px, the small marks at 16, 24, 32 and 48 px, the tiles at 16 to 512 px.
Prevents: a generated mark that the maker would overwrite, e.g. the delta ring reverting to 90 arcs (--check, run by
scripts/check.sh "generated marks").
Network: none. Writes: docs/brand/marks/ (--write) and DIR (--png) only. Credentials: none.
"""
import argparse
import json
import math
import pathlib
import re
import subprocess
import sys
import tempfile

from svg_optimize import optimize_svg  # the logo optimization standard (docs/standards/logo-optimization.md)

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARKS = ROOT / "docs/brand/marks"
DISC, RING, ACCENT, DOTS, GOLD = "#15171D", "#F3EEE4", "#E4572E", "#5A5E6A", "#D4AF37"
USAF = {DISC: "#00308F", RING: "#FFFFFF", ACCENT: "#FFCD00", GOLD: "#FFCD00", DOTS: "#FFFFFF"}
# USAF light (preview, the Administrator, 2026-12-03): the USAF mark for a light page. White disc, USAF-blue ring and symbol;
# the element takes the white tile's accent (dark gold #B8860B since 2026-12-07), because USAF gold on white is too faint (1.4 to 1).
USAF_LIGHT = {DISC: "#FFFFFF", RING: "#00308F", ACCENT: "#B8860B", GOLD: "#B8860B", DOTS: "#00308F"}
# Tile palettes (the Administrator, 2026-11-30, universal theme; replaces the cream tile): (background, letter, edge, accent).
# blue = the 16 and 24 px icon; white = the same on a light ground (roles: marks.json "tiles"). The white tile has a thin grey edge so it
# shows on a white taskbar or page. The accent colours the mark's own element on the element tiles.
# The white tile's accent is dark gold #B8860B (the Administrator, 2026-12-07, Family review item 2): #00539F against the #00308F
# letter was 1.5 : 1, so at 32 px the accent and the letter merged; the gold is 3.55 : 1 to the letter and 3.25 : 1 to white.
TILES = {"blue": ("#00308F", "#FFFFFF", None, "#FFCD00"), "white": ("#FFFFFF", "#00308F", "#C9D2DD", "#B8860B")}
# The plain letter tiles (app-blue, app-white) carry a 1u outline in place of 0.5u, so the 16 and 24 px icons do not fall to
# 1 px strokes (the Administrator, 2026-12-07, Family review item 3). The symbol's outline strokes are doubled.
PLAIN_OUTLINE_GROW = 2.0
TILE_SCALE = 1.92274 * 0.84  # Core's family scale (0.96137 of the 256 grid), 16 % smaller so the symbol has clear space
ELEMENT_SCALE = 1.13  # the element tile: the mark without disc, ring, dots and phrase, scaled about the centre
# High-contrast tiles (the Administrator, 2026-11-30, every app; later the same day: the plain letter tile, no element,
# and the only logo in a contrast theme): the plain tile in one colour, the system text colour; (ground, letter and edge).
# hc-black = black on a light contrast theme; hc-white = white on a dark one.
HC_TILES = {"hc-black": ("#FFFFFF", "#000000"), "hc-white": ("#000000", "#FFFFFF")}
HC_EDGE_WIDTH = 20  # a heavier edge: in a contrast theme the outline is the tile
TILE_CORNER = 96
HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512" role="img" aria-label="%s">'
SIZES = {"full": (512, 1024), "small": (16, 24, 32, 48), "app": (16, 24, 32, 48, 64, 128, 256, 512)}


def body(svg):
    """Return the content between the outer <svg ...> and </svg>, without the <title>."""
    inner = re.sub(r"^\s*<svg[^>]*>|</svg>\s*$", "", svg)
    return re.sub(r"<title>.*?</title>", "", inner, count=1, flags=re.S)


def swap(text, mapping):
    """Replace each colour of mapping in fill and stroke attributes (case-insensitive)."""
    def one(m):
        # Swap one colour attribute; colours outside the mapping stay.
        return '%s="%s"' % (m.group(1), mapping.get(m.group(2).upper(), m.group(2)))
    return re.sub(r'\b(fill|stroke)="(#[0-9A-Fa-f]{6})"', one, text)


def page(label, inner):
    """Return a complete SVG file with an accessible label."""
    return optimize_svg(HEAD % label + "<title>%s</title>" % label + inner + "</svg>\n")


def text_group(inner):
    """Split off the phrase: the gold <g>, or each gold <path> when there is no group.

    Args:
        inner: the master's content without the outer <svg> and <title>.

    Returns:
        A tuple (inner without the phrase, the phrase).
    """
    found, rest = [], inner
    while True:  # each gold group: cut to its own </g>, counting nested groups
        m = re.search(r'<g [^>]*fill="%s"[^>]*>' % GOLD, rest)
        if not m:
            break
        depth, pos = 0, m.start()
        for t in re.finditer(r"<(/?)g\b[^>]*?(/?)>", rest[m.start():]):
            depth += 0 if t.group(2) else (-1 if t.group(1) else 1)
            if depth == 0:
                pos = m.start() + t.end()
                break
        if pos == m.start():
            raise ValueError("a gold <g> without its </g>")
        found.append(rest[m.start():pos])
        rest = rest[:m.start()] + rest[pos:]
    loose = r'<path [^>]*fill="%s"[^>]*?(?:/>|>(?:</path>)?)' % GOLD
    found += re.findall(loose, rest)
    return re.sub(loose, "", rest), "".join(found)


def symbol_pair(inner):
    """Return the symbol's clear-space path and the symbol path: two neighbouring paths with the same outline,
    filled disc then ring (the standard's 1u clear space under the symbol). Fails when there is not exactly one."""
    elems = re.findall(r"<path\b[^>]*?(?:/>|>(?:</path>)?)", inner)
    outline = lambda e: re.sub(r' (?:fill|stroke|stroke-width)="[^"]*"|\s*/?>(?:</path>)?$', "", e)  # noqa: E731 (shape only)
    pairs = [(a, b) for a, b in zip(elems, elems[1:], strict=False)
             if 'fill="%s"' % DISC in a and 'fill="%s"' % RING in b and outline(a) == outline(b)]
    if len(pairs) != 1:
        raise ValueError("expected one symbol pair (the same path filled disc, then ring), found %d" % len(pairs))
    return pairs[0]


def defs_of(inner, used_by=None):
    """Return the <defs> block of the master, or an empty string.

    Args:
        inner: the master's content without the outer <svg> and <title>.
        used_by: when given, return the block only if this text refers to one of its ids (url(#id)).

    Returns:
        The <defs> block or "".
    """
    m = re.search(r"<defs>.*?</defs>", inner, flags=re.S)
    if not m:
        return ""
    if used_by is not None:
        ids = set(re.findall(r"""(?<![\w-])id\s*=\s*["']([^"']+)["']""", m.group(0)))
        refs = set(re.findall(r"""url\(\s*["']?#([^)"'\s]+)""", used_by))
        refs |= set(re.findall(r"""href\s*=\s*["']#([^"']+)["']""", used_by))
        if not ids & refs:
            return ""
    return m.group(0)


def disc_and_ring(inner):
    """Return the disc circle and the ring circle of the master."""
    circles = re.findall(r'<circle cx="256" cy="256" r="(?:248|230)"[^>]*>(?:</circle>)?', inner)
    if len(circles) != 2:
        raise ValueError("expected the disc (r 248) and the ring (r 230)")
    return "".join(circles)


def black(name, inner):
    """Return the black one-colour file (standard one_colour): white disc and keylines, every other part black."""
    out = swap(inner, {DISC: "#FFFFFF", RING: "#000000", ACCENT: "#000000", GOLD: "#000000", DOTS: "#000000"})
    return page("%s, one colour (black)" % name, out)


def white(key, name, inner):
    """Return the white one-colour file: every part white on a transparent ground, no phrase (Core, 2026-11-29).

    A mask shows each ink part and hides the disc and the keylines, so the parts never touch.

    Args:
        key: the mark's folder name, used in the mask id.
        name: the mark's display name.
        inner: the master's content without the outer <svg> and <title>.

    Returns:
        The complete SVG text.
    """
    inner, _ = text_group(inner)
    defs = defs_of(inner)
    mask_inner = swap(inner.replace(defs, "") if defs else inner,
                      {DISC: "#000000", RING: "#FFFFFF", ACCENT: "#FFFFFF", GOLD: "#FFFFFF", DOTS: "#FFFFFF"})
    mid = "m-%s-notext-white" % key
    out = ('<defs>%s<mask id="%s" maskUnits="userSpaceOnUse" x="0" y="0" width="512" height="512">%s</mask></defs>'
           '<rect width="512" height="512" fill="#FFFFFF" mask="url(#%s)"></rect>') % (
               re.sub(r"^<defs>|</defs>$", "", defs), mid, mask_inner, mid)
    return page("%s, one colour (white)" % name, out)


DOT_PATH = re.compile(r'd="M[\d. ]+(?: a3\.00 3\.00 0 1 0 -?6\.00 0)+ Z(?: M[\d. ]+(?: a3\.00 3\.00 0 1 0 -?6\.00 0)+ Z)*"')


def usaf_swap(inner, mapping=USAF):
    """Return the USAF colour swap (mapping: USAF or USAF_LIGHT): every dot (slate, or a path of 0.75u dots) is at 75 %."""
    def tag(m):
        # Set one dot element to 75 % opacity (standard palettes.usaf.dots_opacity).
        t = m.group(0)
        if 'fill="%s"' % DOTS in t or DOT_PATH.search(t):
            t = re.sub(r' fill-opacity="[^"]*"', "", t)
            t = t[:-1] + ' fill-opacity="0.75">' if not t.endswith("/>") else t[:-2] + ' fill-opacity="0.75"/>'
        return t
    return swap(re.sub(r"<(?:g|circle|path)\b[^>]*>", tag, inner), mapping)


def tile_square(bg, edge, width=12):
    """Return the rounded-square path of a tile, filled with bg, and its edge line (width px) when edge is given."""
    c, e, k = TILE_CORNER, 512 - TILE_CORNER, TILE_CORNER * 0.55228475  # cubic quarter circle (no arcs: the app converters)
    square = ("M{c} 0 H{e} C{a} 0 512 {b} 512 {c} V{e} C512 {a} {a} 512 {e} 512 H{c} C{b} 512 0 {a} 0 {e} V{c} "
              "C0 {b} {b} 0 {c} 0 Z").format(c=c, e=e, a=round(e + k, 4), b=round(c - k, 4))
    out = '<path d="%s" fill="%s"></path>' % (square, bg)
    return out + ('<path d="%s" fill="none" stroke="%s" stroke-width="%s"></path>' % (square, edge, width) if edge else "")


def tile(name, inner, centre, palette):
    """Return the plain letter tile: the symbol only (no clear space) on a rounded square, at the family scale.

    Args:
        name: the mark's display name.
        inner: the master's content without the outer <svg> and <title>.
        centre: the [x, y] centre of the symbol on the 512 px mark grid (Sigma: the centre of its bowl).
        palette: "blue" or "white" (TILES), or "hc-black" or "hc-white" (HC_TILES: ground, letter and edge in one colour).

    Returns:
        The complete SVG text.
    """
    if palette in HC_TILES:
        bg, letter = HC_TILES[palette]
        edge, width = letter, HC_EDGE_WIDTH
    else:
        bg, letter, edge, _ = TILES[palette]
        width = 12
    _, sym = symbol_pair(inner)
    sym = swap(sym, {RING: letter})
    if palette in TILES:
        sym = re.sub(r'stroke-width="([\d.]+)"', lambda g: 'stroke-width="%s"' % round(float(g.group(1)) * PLAIN_OUTLINE_GROW, 4), sym)
    out = ('%s%s<g transform="translate(256.0 256.0) scale(%s) translate(-%.2f -%.2f)">%s</g>'
           % (defs_of(inner, sym), tile_square(bg, edge, width), round(TILE_SCALE, 5), centre[0], centre[1], sym))
    return page("%s app logo, %s tile" % (name, palette), out)


def strip_dots(inner):
    """Return inner without its dots: elements filled with the dots colour and paths of 0.75u dots."""
    inner = re.sub(r'<g [^>]*fill="%s"[^>]*>(?:(?!<g\b).)*?</g>' % DOTS, "", inner, flags=re.S)
    inner = re.sub(r'<(circle|path)\b[^>]*fill="%s"[^>]*?(?:/>|>(?:</\1>)?)' % DOTS, "", inner)
    return re.sub(r'<path\b[^>]*%s[^>]*?(?:/>|>(?:</path>)?)' % DOT_PATH.pattern, "", inner)


# A tapering ring is drawn in the master as many short round-capped arc strokes. Small icons show those as a grainy ring, so the
# element tile fills their outlines as one path (the Administrator, 2026-12-02, Delta: "use them--these look so good in comparison").
ARC_STROKE = re.compile(r'<path d="M(-?[\d.]+) (-?[\d.]+) A([\d.]+) [\d.]+ 0 ([01]) ([01]) (-?[\d.]+) (-?[\d.]+)" fill="none" '
                        r'stroke="(#[0-9A-Fa-f]{6})" stroke-width="([\d.]+)" stroke-linecap="round"></path>')
ARC_RUN = re.compile(r"(?:%s){2,}" % re.sub(r"\((?!\?)", "(?:", ARC_STROKE.pattern))  # two or more strokes in a row
RING_TOL = 0.01  # the largest distance, in the 512 grid, between an outline step and the true circle


def arc_centre(p0, p1, r, large, sweep):
    """Return the centre, radius, start angle and sweep angle of a circular SVG arc (the SVG endpoint-to-centre rule).

    Args:
        p0: the start point (x, y).
        p1: the end point (x, y).
        r: the radius (grows to fit the two points, as SVG says).
        large: True for the large-arc flag.
        sweep: True for the sweep flag (the way of rising angles).

    Returns:
        ((cx, cy), r, a0, da); da is positive the way of rising angles.
    """
    mx, my = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    d2 = mx * mx + my * my
    r = max(r, math.sqrt(d2))
    f = math.sqrt(max(0.0, r * r / d2 - 1)) * (-1 if large == sweep else 1)
    cx, cy = (p0[0] + p1[0]) / 2 + f * my, (p0[1] + p1[1]) / 2 - f * mx
    a0 = math.atan2(p0[1] - cy, p0[0] - cx)
    da = (math.atan2(p1[1] - cy, p1[0] - cx) - a0) % (2 * math.pi)
    return (cx, cy), r, a0, da if sweep else da - 2 * math.pi


def circle_points(c, r, a0, da):
    """Return points on a circle from angle a0 over da (both ends), each step within RING_TOL of the circle."""
    step = 2 * math.acos(max(0.0, 1 - RING_TOL / r)) if r > RING_TOL else math.pi / 2
    n = max(1, math.ceil(abs(da) / step))
    return [(c[0] + r * math.cos(a0 + da * i / n), c[1] + r * math.sin(a0 + da * i / n)) for i in range(n + 1)]


def arc_outline(m):
    """Return the outline of one round-capped arc stroke as a closed sub-path text ("M x y L ... Z").

    Args:
        m: an ARC_STROKE match.

    Returns:
        The outer edge forward, the end cap, the inner edge back and the start cap, every number to 0.01.
    """
    p0, p1 = (float(m.group(1)), float(m.group(2))), (float(m.group(6)), float(m.group(7)))
    c, r, a0, da = arc_centre(p0, p1, float(m.group(3)), m.group(4) == "1", m.group(5) == "1")
    hw, a1, turn = float(m.group(9)) / 2, a0 + da, math.copysign(math.pi, da)
    pts = (circle_points(c, r + hw, a0, da) + circle_points(p1, hw, a1, turn)[1:-1]
           + circle_points(c, r - hw, a1, -da) + circle_points(p0, hw, a0 + math.pi, turn)[1:-1])
    return "M" + " L".join("%.2f %.2f" % p for p in pts) + " Z"


def fill_arc_strokes(text):
    """Return text with each run of round-capped arc strokes of one colour replaced by one filled path of their outlines."""
    def run(group):
        """Return one filled path for a run of arc strokes of one colour, or the run as it is when its colours differ."""
        found = list(ARC_STROKE.finditer(group.group(0)))
        if len({m.group(8) for m in found}) != 1:
            return group.group(0)
        return '<path d="%s" fill="%s"></path>' % (" ".join(arc_outline(m) for m in found), found[0].group(8))
    return ARC_RUN.sub(run, text)


def balance(key, text, bg, accent):
    """Return element tile text with the mark's accent weight evened out (the Administrator, 2026-12-07, Family review item 1).

    One accent budget for the 32 px tile: sigma's gear ring was the heaviest, so its keyed centre grows from r 162 to r 174
    (a thinner ring); epsilon's dividers and alpha's spiral arms nearly vanished at 32 px, so they thicken (keyline and
    accent strokes); core's thumbprint keeps every second ridge at twice the width. Other marks are unchanged. Since
    2026-12-08 (the Administrator: "update them everywhere") the sigma, epsilon and alpha masters carry the same weights,
    so for them this is a no-op that keeps an older master from slipping back into the tiles.

    Args:
        key: the mark's folder name (lower-case display name).
        text: the element tile's SVG text.
        bg: the tile ground colour (also the keyline colour).
        accent: the tile's accent colour.

    Returns:
        The SVG text with the mark's weight changes applied.
    """
    if key == "sigma":
        text = text.replace('<circle cx="256" cy="256" r="162" fill="%s">' % bg, '<circle cx="256" cy="256" r="174" fill="%s">' % bg, 1)
    elif key == "epsilon":
        text = text.replace('<g fill="%s" stroke="%s" stroke-width="8"' % (bg, bg), '<g fill="%s" stroke="%s" stroke-width="13"' % (bg, bg), 1)
        text = text.replace('<g fill="%s">' % accent, '<g fill="%s" stroke="%s" stroke-width="5" stroke-linejoin="round">' % (accent, accent), 1)
        text = text.replace('stroke-width="20.0"', 'stroke-width="25.0"', 1)
        i = text.find('<g fill="none" stroke="%s" stroke-linejoin="round" stroke-linecap="round">' % accent)
        j = text.find('stroke-width="12', i) if i >= 0 else -1
        if j > 0:
            text = text[:j] + 'stroke-width="17' + text[j + len('stroke-width="12'):]
    elif key == "core":
        # Core's thumbprint (the Administrator, 2026-12-07: P1 Whorl print): at 32 px the 11 px ridges merge into a texture,
        # so the tile cut keeps every second ridge (group "a") and doubles its width.
        text = re.sub(r'<g data-ridges="b"[^>]*>.*?</g>', "", text, count=1, flags=re.S)
        text = re.sub(r'(<g data-ridges="a"[^>]*><path d="[^"]*" stroke="%s" stroke-width=")[\d.]+(">)' % bg, r"\g<1>18.4\g<2>", text, count=1)
        text = re.sub(r'(stroke="%s" stroke-width=")[\d.]+("></path></g>)' % accent, r"\g<1>8.4\g<2>", text, count=1)
    elif key == "alpha":
        text = re.sub(r'fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round"/>' % (bg, bg),
                      'fill="%s" stroke="%s" stroke-width="14" stroke-linejoin="round"/>' % (bg, bg), text)
        text = text.replace('fill="%s"/>' % accent, 'fill="%s" stroke="%s" stroke-width="6" stroke-linejoin="round"/>' % (accent, accent))
    return text


def element_tile(name, inner, palette, scale):
    """Return the element tile: the mark without its disc, ring, dots and phrase (the symbol and the mark's own
    element), on a rounded square. The Administrator, 2026-11-30: the default app icon at 32 px and up.

    Args:
        name: the mark's display name.
        inner: the master's content without the outer <svg> and <title>.
        palette: "blue" or "white" (TILES).
        scale: the size of the mark on the tile, about the centre (marks.json element_scale, else ELEMENT_SCALE).

    Returns:
        The complete SVG text.
    """
    bg, letter, edge, accent = TILES[palette]
    rest, _ = text_group(inner)
    rest = strip_dots(rest.replace(disc_and_ring(inner), ""))
    rest = re.sub(r'<g [^>]*>\s*</g>', "", rest)  # groups left empty by the dots cut
    if DOTS in rest:
        raise ValueError("%s: a dot is left in the element tile (a dots group shape strip_dots does not cut)" % name)
    # Key each id to this tile, so several tiles on one page never share a mask or clip id.
    suffix = "-%s-el-%s" % (re.sub(r"\W+", "", name.lower()), palette)
    for ident in set(re.findall(r'\bid="([^"]+)"', rest)):
        rest = re.sub(r'\bid="%s"' % re.escape(ident), 'id="%s%s"' % (ident, suffix), rest)
        rest = rest.replace("url(#%s)" % ident, "url(#%s%s)" % (ident, suffix))
        rest = rest.replace('href="#%s"' % ident, 'href="#%s%s"' % (ident, suffix))
    defs = defs_of(rest)
    body = fill_arc_strokes(swap(rest.replace(defs, "") if defs else rest, {DISC: bg, RING: letter, ACCENT: accent, GOLD: accent}))
    out = ('%s%s<g transform="translate(256 256) scale(%s) translate(-256 -256)">%s</g>'
           % (defs, tile_square(bg, edge), scale, body))
    return balance(name.lower(), page("%s app logo, %s element tile" % (name, palette), out), bg, accent)


def derive(key, entry, master):
    """Return every derived version of one mark.

    Args:
        key: the mark's folder name.
        entry: its marks.json entry (name, tile_centre).
        master: the text of its Fulcrum master SVG.

    Returns:
        A dict of file name to SVG text.
    """
    name, inner = entry["name"], body(master)
    usaf = usaf_swap(inner)
    kept = disc_and_ring(inner) + "".join(symbol_pair(inner))
    small = defs_of(inner, kept) + kept
    files = {
        "usaf": page("%s, USAF colours" % name, usaf),
        "usaf-light": page("%s, USAF colours, light" % name, usaf_swap(inner, USAF_LIGHT)),
        "black": black(name, inner),
        "white": white(key, name, inner),
        "small-fulcrum": page("%s, small-size mark, Fulcrum colours" % name, small),
        "small-usaf": page("%s, small-size mark, USAF colours" % name, swap(small, USAF)),
    }
    for palette in TILES:
        files["app-" + palette] = tile(name, inner, entry["tile_centre"], palette)
        files["app-element-" + palette] = element_tile(name, inner, palette, entry.get("element_scale", ELEMENT_SCALE))
    for palette in HC_TILES:
        files["app-" + palette] = tile(name, inner, entry["tile_centre"], palette)
    return {"%s-%s.svg" % (key, k): v for k, v in files.items()}


def plan(marks_dir=MARKS):
    """Return {path: text} for every derived file of every mark in marks.json."""
    entries = json.loads((marks_dir / "marks.json").read_text(encoding="utf-8"))["marks"]
    out = {}
    for key, entry in entries.items():
        master = (marks_dir / key / ("%s-fulcrum.svg" % key)).read_text(encoding="utf-8")
        for fname, text in derive(key, entry, master).items():
            out[marks_dir / key / fname] = text
    return out


def optimize_masters(marks_dir=MARKS):
    """Rewrite each Fulcrum master at the logo optimization standard; return the names of the masters that changed.

    A master that already holds the standard is left alone (optimize_svg returns a fixed point).
    """
    changed = []
    for master in sorted(marks_dir.glob("*/*-fulcrum.svg")):
        text = master.read_text(encoding="utf-8")
        new = optimize_svg(text)
        if new != text:
            master.write_text(new, encoding="utf-8")
            changed.append(master.name)
    print("MARKS optimized %d masters%s" % (len(changed), ": " + ", ".join(changed) if changed else ""))
    return changed


def write(marks_dir=MARKS):
    """Write every derived file; return the number written."""
    files = plan(marks_dir)
    for path, text in files.items():
        path.write_text(text, encoding="utf-8")
    print("MARKS wrote %d files" % len(files))
    return len(files)


def budget_findings(marks_dir=MARKS):
    """Return one line for each mark file over its size budget (marks.json "size_budget": full, element, plain)."""
    budget = json.loads((marks_dir / "marks.json").read_text(encoding="utf-8"))["size_budget"]
    over = []
    for path in sorted(marks_dir.glob("*/*.svg")):
        kind = "element" if "-app-element-" in path.name else "plain" if ("-small-" in path.name or "-app-" in path.name) else "full"
        size = path.stat().st_size
        if size > budget[kind]:
            over.append("%s is %d bytes, over the %s budget of %d" % (path.name, size, kind, budget[kind]))
    return over


def check(marks_dir=MARKS):
    """Return the list of derived files that are missing or differ from the master."""
    files = plan(marks_dir)
    stale = [str(p.relative_to(marks_dir)) for p, t in files.items()
             if not p.is_file() or p.read_text(encoding="utf-8") != t]
    stale += ["%s (master is not optimized: run --optimize)" % m.relative_to(marks_dir)
              for m in sorted(marks_dir.glob("*/*-fulcrum.svg")) if optimize_svg(m.read_text(encoding="utf-8")) != m.read_text(encoding="utf-8")]
    stale += budget_findings(marks_dir)
    stale += ["%s (not derived from a master: remove it)" % p.relative_to(marks_dir) for p in sorted(marks_dir.glob("*/*.svg"))
              if p not in files and not p.name.endswith("-fulcrum.svg")]
    print("MARKS CHECK %s" % ("PASS" if not stale else "FAIL: stale, run --write: " + ", ".join(stale)))
    return stale


RENDER_JS = """const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
for(const job of JSON.parse(fs.readFileSync(process.argv[1],'utf8'))){const [src,dst,px]=job;
await p.setViewportSize({width:px,height:px});
await p.setContent('<html><body style="margin:0;background:transparent">'+fs.readFileSync(src,'utf8')
.replace(/width="512" height="512"/,'width="'+px+'" height="'+px+'"')+'</body></html>');
await p.screenshot({path:dst,omitBackground:true,clip:{x:0,y:0,width:px,height:px}});}
await b.close();})();"""


def render(out_dir, marks_dir=MARKS):
    """Render the PNG files of every mark with node and Playwright.

    Args:
        out_dir: the folder for the PNG files (made when missing).
        marks_dir: the folder that holds the marks.

    Returns:
        The node exit code (0 = every PNG written).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for svg in sorted(marks_dir.glob("*/*.svg")):
        kind = "app" if "-app-" in svg.name else "small" if "-small-" in svg.name else "full"
        jobs += [[str(svg), str(out_dir / ("%s-%d.png" % (svg.stem, px))), px] for px in SIZES[kind]]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(jobs, f)
    try:
        code = subprocess.run(["node", "-e", RENDER_JS, f.name], check=False).returncode
    except FileNotFoundError:
        code = 1
    finally:
        pathlib.Path(f.name).unlink()
    print("MARKS rendered %d PNG files into %s" % (len(jobs), out_dir) if code == 0 else "MARKS render failed")
    return code


def core_balance_ok():
    """Return True when balance() cuts Core's ridges for the tile: group a widened, group b dropped.

    Fails if the shape of the Core master's ridge groups changes, so the cut would no longer apply.

    Returns:
        True when the cut applies, else False.
    """
    ridges = ('<g data-ridges="a" fill="none"><path d="M1 1" stroke="#00308F" stroke-width="12.2"></path>'
              '<path d="M1 1" stroke="#FFCD00" stroke-width="4.2"></path></g>'
              '<g data-ridges="b" fill="none"><path d="M2 2" stroke="#00308F" stroke-width="12.2"></path>'
              '<path d="M2 2" stroke="#FFCD00" stroke-width="4.2"></path></g>')
    cored = balance("core", ridges, "#00308F", "#FFCD00")
    return 'd="M2 2"' not in cored and 'stroke-width="18.4"' in cored and 'stroke-width="8.4"' in cored


def stale_is_found(d):
    """Return True when check() names one mark that differs from what its master gives; the mark is put back.

    Args:
        d: a folder of written marks with the mark "t".

    Returns:
        True or False (above).
    """
    stale = d / "t" / "t-black.svg"
    good_text = stale.read_text(encoding="utf-8")
    stale.write_text(good_text + "<!-- -->", encoding="utf-8")
    found = check(d)
    stale.write_text(good_text, encoding="utf-8")
    return len(found) == 1


def self_test():
    """Derive a tiny synthetic mark and check each rule.

    Returns:
        0 on pass, 1 on fail.
    """
    master = page("T, Fulcrum colours", (
        '<defs><clipPath id="c"><path d="M5 5"></path></clipPath></defs>'
        '<circle cx="256" cy="256" r="248" fill="%s"></circle>'
        '<circle cx="256" cy="256" r="230" fill="none" stroke="%s" stroke-width="8.0"></circle>'
        '<g fill="%s" fill-opacity="1.0"><circle cx="70" cy="256" r="3.0"></circle></g>'
        '<path d="M1 1" fill="%s"></path>'
        '<path d="M2 2" fill="%s" stroke="%s"></path><path d="M2 2" fill="%s" stroke="%s"></path>'
        '<g fill="%s" aria-hidden="true"><g><path d="M3 3"></path></g><path d="M4 4"></path></g>') % (
            DISC, RING, DOTS, ACCENT, DISC, DISC, RING, RING, GOLD))
    files = derive("t", {"name": "T", "tile_centre": [256, 256]}, master)
    usaf, black, white = files["t-usaf.svg"], files["t-black.svg"], files["t-white.svg"]
    small, light = files["t-small-fulcrum.svg"], files["t-app-white.svg"]
    element, element_white = files["t-app-element-blue.svg"], files["t-app-element-white.svg"]
    hc_black = files["t-app-hc-black.svg"]
    hc_colours = set(re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', hc_black))
    checks = [
        DISC not in usaf and 'fill-opacity="0.75"' in usaf and "#FFCD00" in usaf,
        'fill="#FFFFFF"' in black and 'd="M3 3"' in black and RING not in black and "<mask" not in black,
        'd="M3 3"' not in white and 'd="M4 4"' not in white and white.count("<g") == white.count("</g>"),
        'fill="#FFFFFF" mask="url(#m-t-notext-white)"' in white,
        'd="M1 1"' not in small and 'r="3.0"' not in small and small.count('d="M2 2"') == 2,
        light.count('d="M2 2"') == 1 and 'fill="#FFFFFF"' in light and 'stroke="#C9D2DD"' in light and RING not in light,
        'd="M1 1" fill="#FFCD00"' in element and 'r="3.0"' not in element and 'd="M3 3"' not in element,
        'r="248"' not in element and 'r="230"' not in element and DISC not in element and element.count('d="M2 2"') == 2,
        'd="M1 1" fill="#B8860B"' in element_white and 'stroke="#C9D2DD"' in element_white,
        'id="c-t-el-blue"' in element and 'id="c"' not in element,
        hc_colours == {"#FFFFFF", "#000000"} and 'stroke-width="20"' in hc_black and 'r="3.0"' not in hc_black,
        'd="M1 1"' not in hc_black and hc_black.count('d="M2 2"') == 1 and "element" not in hc_black,
        len(files) == 12,
        DISC not in files["t-usaf-light.svg"] and 'r="248" fill="#FFFFFF"' in files["t-usaf-light.svg"]
        and 'd="M1 1" fill="#B8860B"' in files["t-usaf-light.svg"] and 'fill-opacity="0.75"' in files["t-usaf-light.svg"]
        and 'stroke="#00308F"' in files["t-usaf-light.svg"] and 'fill="#00308F" fill-opacity="0.75"' in files["t-usaf-light.svg"]
        and RING not in files["t-usaf-light.svg"],
        "clipPath" not in small and "clipPath" not in light and "clipPath" in black,
        defs_of("<defs><clipPath id='c'></clipPath></defs>", "<path clip-path=\"url( '#c' )\"/>") != "",
        defs_of('<defs><g id = "c"></g></defs>', '<use href="#c"/>') != "",
    ]
    arc = '<path d="M%s A100 100 0 0 1 %s" fill="none" stroke="#FFCD00" stroke-width="%s" stroke-linecap="round"></path>'
    two = arc % ("356 256", "326.71 326.71", "8") + arc % ("326.71 326.71", "256 356", "6")
    filled = fill_arc_strokes(two)
    checks += [filled.count("<path") == 1 and filled.count("M") == 2 and filled.count(" Z") == 2 and "stroke" not in filled,
               'fill="#FFCD00"' in filled and filled.startswith('<path d="M360.00 256.00 L'),
               fill_arc_strokes(arc % ("356 256", "326.71 326.71", "8")).count("stroke-linecap") == 1, core_balance_ok()]
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        (d / "t").mkdir()
        (d / "t" / "t-fulcrum.svg").write_text(master, encoding="utf-8")
        (d / "marks.json").write_text(json.dumps({"size_budget": {"full": 10**6, "element": 10**6, "plain": 10**6},
                                                 "marks": {"t": {"name": "T", "tile_centre": [256, 256]}}}), encoding="utf-8")
        checks.append(len(check(d)) == 12)
        write(d)
        checks += [check(d) == [], stale_is_found(d)]
        (d / "marks.json").write_text(json.dumps({"size_budget": {"full": 10, "element": 10, "plain": 10},
                                                 "marks": {"t": {"name": "T", "tile_centre": [256, 256]}}}), encoding="utf-8")
        checks.append(len(budget_findings(d)) == 13)  # 12 derived files + the master, all over a 10-byte budget
        (d / "t" / "t-fulcrum.svg").write_text(master.replace("</svg>", '<path d="M0 0 L1 0 L2 0 L3 0 L3 3 Z"/></svg>'), encoding="utf-8")
        checks.append(any("master is not optimized" in f for f in check(d)))
    print("MARKS TEST %s" % ("PASS" if all(checks) else "FAIL %s" % checks))
    return 0 if all(checks) else 1


def main():
    """Parse the command line and run the chosen steps.

    Returns:
        The exit code: 0 on success, 1 on failure.
    """
    ap = argparse.ArgumentParser(description="Derive every mark version from its Fulcrum master.")
    ap.add_argument("--write", action="store_true", help="rewrite the derived SVG files")
    ap.add_argument("--check", action="store_true", help="fail when a derived SVG is stale")
    ap.add_argument("--optimize", action="store_true", help="rewrite the masters at the logo optimization standard")
    ap.add_argument("--png", type=pathlib.Path, help="render PNG files into this folder")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    args = ap.parse_args()
    if args.test:
        return self_test()
    if not (args.write or args.check or args.png or args.optimize):
        ap.error("give --write, --check, --png or --test")
    code = 0
    if args.optimize:
        optimize_masters()
    if args.write:
        write()
    if args.check and check():
        code = 1
    if args.png and render(args.png) != 0:
        code = 1
    return code


if __name__ == "__main__":
    sys.exit(main())
