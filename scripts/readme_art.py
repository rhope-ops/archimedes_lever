#!/usr/bin/env python3
"""Build the README art of the kit and the fleet (banner, button, heading marker) as SVG files, USAF colours only.

Usage:
    python3 scripts/readme_art.py --repo ion --out <repo folder>/docs/assets/readme    # banner, buttons, marker
    python3 scripts/readme_art.py --repo ion --out DIR --check                         # exit 1 when a file is out of date
    python3 scripts/readme_art.py --test                                               # self-test; README ART TEST PASS

Inputs: docs/brand/social-cards.json (the entry of the repo in "banners", else in "cards"), the mark's
app-element-blue tile in docs/brand/marks/, docs/brand/usaf.json (every colour), and the Inter fonts.
Outputs: banner-light.svg, banner-dark.svg, open-script-light.svg, open-script-dark.svg, marker-light.svg, marker-dark.svg.
Why SVG with outlines: the content check cannot read a PNG outside docs/assets/previews/, and GitHub loads no font inside an
SVG image. So each letter is a path.
Needs: fontTools (pip install fonttools) and the Inter fonts in FONT_DIR. Neither is needed to show the files.
Network: none.
Writes: the files in --out only.
Credentials: none.
"""
import argparse
import html
import json
import pathlib
import re
import tempfile
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = ROOT / "docs/brand/social-cards.json"
TOKENS = ROOT / "docs/brand/usaf.json"
MARKS = ROOT / "docs/brand/marks"
FONT_DIR = pathlib.Path("/usr/share/fonts/opentype/inter")
WIDTH, HEIGHT, PANEL, PAD, RULE = 1280, 320, 400, 56, 6
TILE = 290          # the whole mark fits in its panel; the tile and the panel have the same blue
TEXT_MAX = WIDTH - PANEL - PAD - 40


def outline(text, face, size, left, base):
    """Return (svg path, width) of one line of text, with the kerning of the font left out.

    Args:
        text: the line.
        face: the font file name without ".otf".
        size: the font size in SVG units.
        left: the x where the ink of the first letter starts.
        base: the y of the baseline.

    Returns:
        The "d" text of one path, and the width of the line.
    """
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    font = TTFont(FONT_DIR / (face + ".otf"))
    glyphs, cmap, scale = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    pen, pos = SVGPathPen(glyphs, ntos=lambda n: ("%.1f" % n).rstrip("0").rstrip(".")), left
    if text:
        pos -= font["hmtx"][cmap[ord(text[0])]][1] * scale   # the ink of the first letter starts at left, so that lines align
    for char in text:
        name = cmap[ord(char)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, pos, base)))
        pos += glyphs[name].width * scale
    return pen.getCommands(), pos - left


def wrap(text, face, size, limit):
    """Split text into lines that are not wider than limit."""
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if lines[-1] and outline(trial, face, size, 0, 0)[1] > limit:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def banner(card, tone):
    """Return the banner SVG: the app's own top band (navy, gold rule) with the project's mark in its blue panel.

    Args:
        card: one entry of social-cards.json ("banners" or "cards").
        tone: the "light" or "dark" colours of usaf.json.

    Returns:
        The SVG text.
    """
    name, line = card["name"], card["purpose"]
    lines = wrap(line, "InterDisplay-Medium", 36, TEXT_MAX)
    size = 104
    while outline(name, "InterDisplay-Bold", size, 0, 0)[1] > TEXT_MAX:
        size -= 4
    block = size * .73 + (44 if card.get("label") else 0) + 50 + 46 * (len(lines) - 1) + 36 * .3
    base = (HEIGHT - RULE - block) / 2 + size * .73
    parts = ['<path fill="%s" d="%s"/>' % (tone["BandInk"], outline(name, "InterDisplay-Bold", size, PAD, base)[0])]
    if card.get("label"):
        base += 44
        parts.append('<path fill="%s" d="%s"/>' % (tone["BandMuted"], outline(card["label"], "Inter-Medium", 26, PAD, base)[0]))
    base += 14
    for text in lines:
        base += 46
        parts.append('<path fill="%s" d="%s"/>' % (tone["BandInk"], outline(text, "InterDisplay-Medium", 36, PAD, base)[0]))
    tile = next(MARKS.glob("*/%s-app-element-blue.svg" % card["mark"].split("-")[0])).read_text(encoding="utf-8")
    left, top = WIDTH - PANEL + (PANEL - TILE) / 2, (HEIGHT - RULE - TILE) / 2
    tile = re.sub(r"<title>.*?</title>", "", tile[tile.index("<svg"):])
    if card.get("cover"):   # hide a loose piece of the element between the arms of the letter; the letter stays on top
        at = tile.index('<path transform="translate(')
        tile = tile[:at] + '<path fill="#00308F" d="%s"/>' % card["cover"] + tile[at:]
    tile = re.sub(r"<svg\b[^>]*>", '<svg x="%g" y="%g" width="%d" height="%d" viewBox="0 0 512 512">' % (left, top, TILE, TILE), tile, count=1)
    parts.append('<path fill="#00308F" d="M%d 0H%dV%dH%dZ"/>' % (WIDTH - PANEL, WIDTH, HEIGHT, WIDTH - PANEL))
    label = html.escape("%s: %s" % (name, line), quote=True)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
            '<clipPath id="p"><path d="M%d 0H%dV%dH%dZ"/></clipPath><path fill="%s" d="M0 0H%dV%dH0Z"/>%s'
            '<g clip-path="url(#p)">%s</g><path fill="%s" d="M0 %dH%dV%dH0Z"/></svg>\n'
            % (WIDTH, HEIGHT, WIDTH, HEIGHT, label, WIDTH - PANEL, WIDTH, HEIGHT, WIDTH - PANEL, tone["Band"], WIDTH, HEIGHT,
               "".join(parts), tile.strip(), tone["Gold"], HEIGHT - RULE, WIDTH, HEIGHT))


def button(text, tone):
    """Return the SVG of the one primary button: Blue with OnBlue text, 48 units high."""
    path, width = outline(text, "Inter-SemiBold", 18, 24, 30.5)
    wide = round(width) + 48
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d 48" width="%d" height="48" role="img" aria-label="%s">'
            '<rect width="%d" height="48" rx="6" fill="%s"/><path fill="%s" d="%s"/></svg>\n'
            % (wide, wide, html.escape(text, quote=True), wide, tone["Blue"], tone["OnBlue"], path))


def marker(tone):
    """Return the SVG of the heading marker: the triangle of the README layout, in Blue."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">'
            '<path fill="%s" d="M8 2L15 14H1Z"/></svg>\n' % tone["Blue"])


def art(repo):
    """Return {file name: SVG text} for one repo of social-cards.json.

    Args:
        repo: the "repo" value of the entry.

    Returns:
        The six SVG texts by file name.

    Raises:
        SystemExit: the repo has no entry.
    """
    source = json.loads(CARDS.read_text(encoding="utf-8"))
    card = next((c for c in source["banners"] + source["cards"] if c["repo"] == repo), None)
    if card is None:
        raise SystemExit("README ART FAIL: %s has no entry in docs/brand/social-cards.json" % repo)
    tokens, out = json.loads(TOKENS.read_text(encoding="utf-8")), {}
    for mode in ("light", "dark"):
        out["banner-%s.svg" % mode] = banner(card, tokens[mode])
        out["open-script-%s.svg" % mode] = button("Open the script", tokens[mode])
        out["marker-%s.svg" % mode] = marker(tokens[mode])
    return out


def status_line(name, folder):
    """Return the README line "In testing" from the VERSION file and the "Updated:" line of go.md; no round when go.md has none.

    Args:
        name: the app name as the README title shows it.
        folder: the repo folder.

    Returns:
        The Markdown line.
    """
    version = (folder / "VERSION").read_text(encoding="utf-8").strip()
    steps = folder / "go.md"
    found = re.search(r"^\W*Updated:.*?\(Round R?0*(\d+)", steps.read_text(encoding="utf-8"), re.M) if steps.is_file() else None
    return "> **In testing:** %s `%s`%s" % (name, version, ", [Round %s](go.md)" % found[1] if found else "")


def status(folder, check):
    """Write the "In testing" line of the README, or with check only compare it.

    Args:
        folder: the repo folder.
        check: True to write nothing.

    Returns:
        The exit code: 1 when check finds an old line, else 0.
    """
    readme = folder / "README.md"
    text = readme.read_text(encoding="utf-8")
    new = re.sub(r"^> \*\*In testing:\*\*.*$", lambda _m: status_line(re.search(r"^# (.+)$", text, re.M)[1], folder), text, count=1, flags=re.M)
    if not check:
        readme.write_text(new, encoding="utf-8")
    print("README STATUS %s" % ("FAIL: run --status without --check" if check and new != text else "PASS"))
    return int(check and new != text)


def self_test():
    """Check that Ion's art has only USAF colours (tokens and mark colours), no text element and no font.

    Returns:
        The exit code: 0 when all cases pass, else 1.
    """
    tokens = json.loads(TOKENS.read_text(encoding="utf-8"))
    allowed = {v.upper() for m in ("light", "dark") for v in tokens[m].values()} | {"#00308F", "#FFCD00", "#FFFFFF"}
    files = art("ion")
    used = {c.upper() for text in files.values() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", text)}
    with tempfile.TemporaryDirectory() as tmp:
        folder = pathlib.Path(tmp)
        (folder / "VERSION").write_text("0.9.0\n", encoding="utf-8")
        lines = [status_line("Demo", folder)]
        (folder / "go.md").write_text("# Demo\n\nUpdated: 2026-01-02 (Round R07, engine).\n", encoding="utf-8")
        lines.append(status_line("Demo", folder))
    if lines != ["> **In testing:** Demo `0.9.0`", "> **In testing:** Demo `0.9.0`, [Round 7](go.md)"]:
        print("README ART TEST FAIL: %s" % lines)
        return 1
    good = len(files) == 6 and used <= allowed and not any("<text" in t or "font-family" in t for t in files.values())
    print("README ART TEST %s" % ("PASS" if good else "FAIL: %s" % sorted(used - allowed)))
    return 0 if good else 1


def main():
    """Parse the command line, then write or check the files.

    Returns:
        The exit code: 1 when a file or the status line is out of date.
    """
    ap = argparse.ArgumentParser(description="Build the README art of one repo (USAF colours).")
    ap.add_argument("--repo", help="the repo name in docs/brand/social-cards.json")
    ap.add_argument("--out", type=pathlib.Path, help="the folder for the files")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 when a file is out of date")
    ap.add_argument("--status", type=pathlib.Path, metavar="REPO_FOLDER", help='write the "In testing" line of its README from VERSION and go.md')
    ap.add_argument("--test", action="store_true", help="run the self-test")
    args = ap.parse_args()
    if args.test:
        return self_test()
    if args.status:
        return status(args.status, args.check)
    if not args.repo or not args.out:
        ap.error("--repo and --out are needed")
    stale = 0
    for name, text in art(args.repo).items():
        path = args.out / name
        if args.check:
            stale += not path.is_file() or path.read_text(encoding="utf-8") != text
        else:
            args.out.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print("README ART wrote %s (%d bytes)" % (path, len(text)))
    if args.check:
        print("README ART %s" % ("FAIL: %d files out of date" % stale if stale else "PASS"))
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
