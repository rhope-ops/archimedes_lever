#!/usr/bin/env python3
"""Build the README art of the kit and the fleet (banner, button, heading marker) as SVG files, USAF colours only.

Usage:
    python3 scripts/readme_art.py --repo-root FOLDER            # write the banner, the buttons and the marker of that repo
    python3 scripts/readme_art.py --repo-root FOLDER --check    # exit 1 when a file is out of date
    python3 scripts/readme_art.py --status FOLDER [--check]     # the "In testing" line of the README of that repo
    python3 scripts/readme_art.py --test                        # self-test; README ART TEST PASS

Inputs: the banner data of the repo in FOLDER. An app has it in docs/assets/readme/banner.json. The kit has it in "banners" of
docs/brand/social-cards.json. From the kit: the app-element-blue tile of the mark, docs/brand/usaf.json (each colour), and
the Inter fonts.
Banner data: name, label, purpose, mark, and an optional "cover" (a path that hides a loose part of the mark).
Outputs: banner-light.svg, banner-dark.svg, open-script-light.svg, open-script-dark.svg, marker-light.svg, marker-dark.svg.
Why SVG with outlines: the content check cannot read a PNG outside docs/assets/previews/, and GitHub loads no font inside an
SVG image. Thus, each letter is a path.
Needs: fontTools (pip install fonttools) and the Inter fonts in FONT_DIR. A page that shows the files does not need them.
Without them, --check compares only the words and the colours of the files. Its result line says this.
Prevents: README art with old words or with a colour that is not a USAF colour, and an old status line.
Network: none.
Writes: docs/assets/readme/ and README.md of the repo in FOLDER.
Credentials: none.
"""
import argparse
import contextlib
import html
import importlib.util
import io
import json
import pathlib
import re
import tempfile
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path("docs/assets/readme")
TOKENS = ROOT / "docs/brand/usaf.json"
MARKS = ROOT / "docs/brand/marks"
FONT_DIR = pathlib.Path("/usr/share/fonts/opentype/inter")
WIDTH, HEIGHT, PANEL, PAD, RULE = 1280, 320, 400, 56, 6
TILE = 290          # the whole mark fits in its panel; the tile and the panel have the same blue
TEXT_MAX = WIDTH - PANEL - PAD - 40


def can_draw():
    """Return True when fontTools and the Inter fonts are on this computer."""
    return importlib.util.find_spec("fontTools") is not None and (FONT_DIR / "InterDisplay-Bold.otf").is_file()


def find_card(folder):
    """Return the banner data of one repo, from the repo itself: the kit is public, so it holds only its own data.

    Args:
        folder: the repo folder.

    Returns:
        The data in docs/assets/readme/banner.json (an app), else the entry in "banners" of docs/brand/social-cards.json (the kit).

    Raises:
        SystemExit: the repo has no banner data, or the data has no name or purpose.
    """
    own, cards = folder / OUT / "banner.json", folder / "docs/brand/social-cards.json"
    card = None
    if own.is_file():
        card = json.loads(own.read_text(encoding="utf-8"))
    elif cards.is_file():
        card = next(iter(json.loads(cards.read_text(encoding="utf-8")).get("banners", [])), None)
    if not card or not card.get("name") or not card.get("purpose"):
        raise SystemExit("README ART FAIL: %s has no banner data (docs/assets/readme/banner.json with name and purpose)" % folder)
    return card


def allowed_colours():
    """Return the colours that the art may use: the tokens of usaf.json and the colours of the mark."""
    tokens = json.loads(TOKENS.read_text(encoding="utf-8"))
    return {v.upper() for m in ("light", "dark") for v in tokens[m].values()} | {"#00308F", "#FFCD00", "#FFFFFF"}


def plain_faults(card, folder):
    """Compare the files of one repo without a font: each file is there, has the words of the banner data, and has only USAF colours.

    Args:
        card: the banner data from find_card().
        folder: the folder of the six files.

    Returns:
        One line for each fault.
    """
    label = {"banner": "%s: %s" % (card["name"], card["purpose"]), "open-script": "Open the script", "marker": None}
    faults = []
    for part, words in label.items():
        for mode in ("light", "dark"):
            path = folder / ("%s-%s.svg" % (part, mode))
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            if not text:
                faults.append("%s is missing" % path.name)
            elif words and 'aria-label="%s"' % html.escape(words, quote=True) not in text:
                faults.append("%s does not have the words of the banner data" % path.name)
            elif {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", text)} - allowed_colours():
                faults.append("%s has a colour that is not in usaf.json" % path.name)
    return faults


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
        card: the banner data from find_card().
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


def art(card):
    """Return {file name: SVG text} for the banner data of one repo.

    Args:
        card: the banner data from find_card().

    Returns:
        The six SVG texts by file name.
    """
    tokens, out = json.loads(TOKENS.read_text(encoding="utf-8")), {}
    for mode in ("light", "dark"):
        out["banner-%s.svg" % mode] = banner(card, tokens[mode])
        out["open-script-%s.svg" % mode] = button("Open the script", tokens[mode])
        out["marker-%s.svg" % mode] = marker(tokens[mode])
    return out


def status_line(name, folder, build=False):
    """Return the README line "In testing" from the VERSION file and the "Updated:" line of go.md; no round when go.md has none.

    Args:
        name: the app name as the README title shows it.
        folder: the repo folder.
        build: True to add the script build of the "Updated:" line, for a README whose test asks for it (Ion).

    Returns:
        The Markdown line.
    """
    version = (folder / "VERSION").read_text(encoding="utf-8").strip()
    steps = folder / "go.md"
    found = re.search(r"^\W*Updated:.*?\(Round R?0*(\d+)(?:.*?\bbuild ([0-9a-f]{8})\b)?", steps.read_text(encoding="utf-8"), re.M) if steps.is_file() else None
    line = "> **In testing:** %s `%s`%s" % (name, version, ", [Round %s](go.md)" % found[1] if found else "")
    return line + ", script build `%s`" % found[2] if build and found and found[2] else line


def status(folder, check):
    """Write the "In testing" line of the README, or with check only compare it.

    Args:
        folder: the repo folder.
        check: True to write nothing.

    Returns:
        The exit code: 1 when check finds an old line, or when the README has no title or no "In testing" line; else 0.
    """
    readme = folder / "README.md"
    text = readme.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", text, re.M)
    new, found = text, 0
    if title:
        new, found = re.subn(r"^> \*\*In testing:\*\*.*$", lambda m: status_line(title[1], folder, "script build" in m[0]), text, count=1, flags=re.M)
    if not found:
        print('README STATUS FAIL: README.md has no "# " title or no line that starts with "> **In testing:**": add it by hand')
        return 1
    if not check:
        readme.write_text(new, encoding="utf-8")
    print("README STATUS %s" % ("FAIL: run --status without --check" if check and new != text else "PASS"))
    return int(check and new != text)


def data_result(folder):
    """Return the name in the banner data of a test folder, or "error" when find_card() stops."""
    try:
        return find_card(folder)["name"]
    except SystemExit:
        return "error"


def self_test():
    """Check the status line and the font-free check, and, with fontTools and Inter, that new art has only USAF colours and no font.

    Returns:
        The exit code: 0 when all cases pass, else 1.
    """
    quiet = contextlib.redirect_stdout(io.StringIO())
    with tempfile.TemporaryDirectory() as tmp:
        folder = pathlib.Path(tmp)
        (folder / "VERSION").write_text("0.9.0\n", encoding="utf-8")
        lines = [status_line("Demo", folder)]
        (folder / "go.md").write_text("# Demo\n\nUpdated: 2026-01-02 (Round R07, engine, build 0a1b2c3d).\n", encoding="utf-8")
        lines += [status_line("Demo", folder), status_line("Demo", folder, True)]
        readme, codes = folder / "README.md", []
        with quiet:
            readme.write_text("# Demo\n\nNo status here.\n", encoding="utf-8")
            codes += [status(folder, False), status(folder, True)]
            readme.write_text("# Demo\n\n> **In testing:** old\n", encoding="utf-8")
            codes += [status(folder, True), status(folder, False), status(folder, True)]
        card = {"name": "A & B", "purpose": "One line."}
        good = {"banner": '<svg aria-label="A &amp; B: One line." fill="#FFCD00"/>', "open-script": '<svg aria-label="Open the script"/>', "marker": "<svg/>"}
        for part, text in good.items():
            for mode in ("light", "dark"):
                (folder / ("%s-%s.svg" % (part, mode))).write_text(text, encoding="utf-8")
        plain = [plain_faults(card, folder), plain_faults(dict(card, purpose="New."), folder)]
        (folder / "marker-dark.svg").write_text('<svg fill="#FF0000"/>', encoding="utf-8")
        (folder / "marker-light.svg").unlink()
        plain.append(plain_faults(card, folder))
        found = [data_result(folder)]                       # no data: an error, never the data of another repo
        (folder / OUT).mkdir(parents=True)
        for text in ('{"name": "A"}', json.dumps(card)):
            (folder / OUT / "banner.json").write_text(text, encoding="utf-8")
            found.append(data_result(folder))
    if lines != ["> **In testing:** Demo `0.9.0`", "> **In testing:** Demo `0.9.0`, [Round 7](go.md)",
                 "> **In testing:** Demo `0.9.0`, [Round 7](go.md), script build `0a1b2c3d`"]:
        print("README ART TEST FAIL: %s" % lines)
        return 1
    if codes != [1, 1, 1, 0, 0] or [len(p) for p in plain] != [0, 2, 2]:
        print("README ART TEST FAIL: status %s, plain %s" % (codes, plain))
        return 1
    if found != ["error", "error", "A & B"]:
        print("README ART TEST FAIL: banner data %s" % found)
        return 1
    if not can_draw():
        print("README ART TEST PASS (no new art drawn: fontTools or the Inter fonts are not here)")
        return 0
    files, allowed = art(dict(find_card(ROOT), cover="M255 212H279V234H255Z")), allowed_colours()
    used = {c.upper() for text in files.values() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", text)}
    good = len(files) == 6 and used <= allowed and not any("<text" in t or "font-family" in t for t in files.values())
    print("README ART TEST %s" % ("PASS" if good else "FAIL: %s" % sorted(used - allowed)))
    return 0 if good else 1


def main():
    """Parse the command line, then write or check the files.

    Returns:
        The exit code: 1 when a file or the status line is out of date.
    """
    ap = argparse.ArgumentParser(description="Build the README art of one repo (USAF colours).")
    ap.add_argument("--repo-root", type=pathlib.Path, metavar="FOLDER", help="the repo folder: its banner data and its docs/assets/readme/")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 when a file is out of date")
    ap.add_argument("--status", type=pathlib.Path, metavar="FOLDER", help='write the "In testing" line of its README from VERSION and go.md')
    ap.add_argument("--test", action="store_true", help="run the self-test")
    args = ap.parse_args()
    if args.test:
        return self_test()
    if args.status:
        return status(args.status, args.check)
    if not args.repo_root:
        ap.error("--repo-root is needed")
    card, out = find_card(args.repo_root), args.repo_root / OUT
    if args.check and not can_draw():
        faults = plain_faults(card, out)
        print("README ART " + ("FAIL: " + "; ".join(faults) if faults else "PASS (words and colours; fontTools or Inter is not here, so not the shapes)"))
        return int(bool(faults))
    stale = 0
    for name, text in art(card).items():
        path = out / name
        if args.check:
            stale += not path.is_file() or path.read_text(encoding="utf-8") != text
        else:
            out.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print("README ART wrote %s (%d bytes)" % (path, len(text)))
    if args.check:
        print("README ART %s" % ("FAIL: %d files out of date" % stale if stale else "PASS"))
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
