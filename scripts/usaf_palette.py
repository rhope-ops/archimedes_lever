#!/usr/bin/env python3
"""Build and check the USAF Light and USAF Dark app tokens: docs/brand/usaf.json is the source, docs/brand/usaf.css is built from it.

Usage:
    python3 scripts/usaf_palette.py            # check: every colour is #RRGGBB, both themes have the same names, every
                                               # contrast pair meets its minimum in both themes, the CSS is current,
                                               # and no app CSS/HTML file imports fulcrum tokens
    python3 scripts/usaf_palette.py --write    # rebuild docs/brand/usaf.css from the JSON, then check
    python3 scripts/usaf_palette.py --test     # self-test; prints USAF TEST PASS

Inputs: docs/brand/usaf.json (name, version, date, source, rules, light, dark, contrast pairs [fore, back, minimum]).
Outputs: "USAF PASS" and exit 0, or one line per finding and exit 1; with --write, docs/brand/usaf.css.
The values were locked on 2026-11-30 (docs/reviews/2026-11-30-theme-impeccable.md). The Anax
engine keeps its own copy of the names in engine/ui-tokens.json; this file is the kit's copy for pages.
Standard library only; the contrast maths is the one in scripts/fulcrum_palette.py (WCAG 2.x).
Prevents: the app colours drift: a theme misses a name, a value is not a colour, a pair fails its contrast minimum, the
CSS is stale against the JSON, or an app CSS/HTML file uses fulcrum tokens (<anax>/docs/standards/app-ui-standard.md)
Network: none.
Writes: docs/brand/usaf.css with --write only (the self-test: temporary files).
Credentials: none.
"""
import argparse
import contextlib
import io
import json
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = "docs/brand/usaf.json"
OUTPUT = "docs/brand/usaf.css"
THEMES = ("light", "dark")
REQUIRED_KEYS = ("name", "version", "date", "source", "rules", "light", "dark", "contrast")
HEX = re.compile(r"^#[0-9A-F]{6}$")
# WCAG 2.x relative luminance: the sRGB threshold and the flare term of the contrast ratio.
SRGB_LINEAR_LIMIT = 0.03928
FLARE = 0.05


def luminance(hex_colour):
    """Return the WCAG relative luminance of a #RRGGBB colour."""
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= SRGB_LINEAR_LIMIT else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(fore, back):
    """Return the WCAG contrast ratio of two #RRGGBB colours."""
    light, dark = sorted((luminance(fore), luminance(back)), reverse=True)
    return (light + FLARE) / (dark + FLARE)


def css_name(token):
    """Return the CSS custom property for a token name: Ink -> --usaf-ink, OnBlue -> --usaf-on-blue."""
    return "--usaf-" + re.sub(r"(?<!^)(?=[A-Z])", "-", token).lower()


def findings(tokens):
    """Return a list of problems in the token file (empty when it is right).

    Args:
        tokens: the parsed JSON.

    Returns:
        One text line per problem.
    """
    out = ["missing key: %s" % k for k in REQUIRED_KEYS if k not in tokens]
    if out:
        return out
    light, dark = tokens["light"], tokens["dark"]
    if set(light) != set(dark):
        out.append("themes differ in names: %s" % sorted(set(light) ^ set(dark)))
    for theme in THEMES:
        out += ["%s %s: not #RRGGBB: %s" % (theme, k, v) for k, v in tokens[theme].items() if not HEX.match(str(v))]
    if out:
        return out
    for pair in tokens["contrast"]:
        if not (isinstance(pair, list) and len(pair) == 3):
            out.append("contrast entry is not [fore, back, minimum]: %s" % (pair,))
            continue
        fore, back, minimum = pair
        for theme in THEMES:
            t = tokens[theme]
            if fore not in t or back not in t:
                out.append("contrast pair names an unknown colour: %s on %s" % (fore, back))
                continue
            ratio = contrast(t[fore], t[back])
            if ratio < minimum:
                out.append("%s %s on %s: %.2f, needs %s" % (theme, fore, back, ratio, minimum))
    return out


def render_css(tokens):
    """Return the CSS text: light values on :root, dark values for a dark system setting and for data-theme="dark".

    Args:
        tokens: the parsed JSON.

    Returns:
        The CSS file text.
    """
    def block(theme):
        # One declaration per token, in the JSON order.
        return "".join("  %s: %s;\n" % (css_name(k), v) for k, v in tokens[theme].items())
    head = ("/* %s %s (%s). Built by scripts/usaf_palette.py from %s; do not edit by hand.\n   Rules: %s */\n"
            % (tokens["name"], tokens["version"], tokens["date"], SOURCE, tokens["rules"]))
    return (head + ":root {\n" + block("light") + "  color-scheme: light;\n}\n"
            "@media (prefers-color-scheme: dark) {\n:root:not([data-theme=\"light\"]) {\n" + block("dark")
            + "  color-scheme: dark;\n}\n}\n:root[data-theme=\"dark\"] {\n" + block("dark") + "  color-scheme: dark;\n}\n")


_FULCRUM_RE = re.compile(r'fulcrum\.css|--fulcrum-|fulcrum\.json|--fm-|\.fm-fulcrum\b', re.I)
_SCAN_GLOBS = [
    "app/**/*.css", "app/**/*.html",
    "engine/**/*.css", "engine/**/*.html",
    "src/**/*.css", "src/**/*.html",
    "*.css", "*.html",
]
_EXCLUDE_PREFIXES = ("docs/brand/fulcrum", "docs/previews/")


def app_fulcrum_findings(root):
    """Return findings for app CSS/HTML files that import or reference fulcrum tokens (<anax>/docs/standards/app-ui-standard.md §1).

    Args:
        root: the repo root (a Path).

    Returns:
        One text line per problem.
    """
    out, seen = [], set()
    for pattern in _SCAN_GLOBS:
        for path in sorted(root.glob(pattern)):
            rel = str(path.relative_to(root))
            if rel in seen:
                continue
            seen.add(rel)
            if any(rel.startswith(p) for p in _EXCLUDE_PREFIXES):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                if _FULCRUM_RE.search(line):
                    out.append("%s:%d: fulcrum reference in app file (use USAF 1.3.0 tokens; "
                               "<anax>/docs/standards/app-ui-standard.md): %s" % (rel, i, line.strip()[:80]))
                    break
    return out


def run(root, write, app_root=None):
    """Check the token file (and rebuild the CSS first with write); also check app files for fulcrum references; return the exit code.

    Args:
        root: the repo root that holds docs/brand/.
        write: True to rebuild the CSS before the check.
        app_root: the app to scan for fulcrum references (default: root). check.sh passes the app when it runs the
            copy that the app's Anax lock pins (.anax-cache/<commit>/scripts/usaf_palette.py; its tokens sit next to it).

    Returns:
        0 when every check passes, else 1.
    """
    if app_root is not None and (not str(app_root).strip() or not pathlib.Path(app_root).is_dir()):
        print("USAF FAIL --app-root %s is not a folder: nothing would be scanned" % app_root)
        return 1
    tokens = json.loads((root / SOURCE).read_text(encoding="utf-8"))
    problems = findings(tokens)
    css = root / OUTPUT
    if write and not problems:
        css.write_text(render_css(tokens), encoding="utf-8")
    if not problems and (not css.is_file() or css.read_text(encoding="utf-8") != render_css(tokens)):
        problems.append("%s is stale: run python3 scripts/usaf_palette.py --write" % OUTPUT)
    problems.extend(app_fulcrum_findings(pathlib.Path(app_root).resolve() if app_root is not None else root))
    for line in problems:
        print("USAF FAIL " + line)
    if not problems:
        print("USAF PASS: %d colours per theme, %d contrast pairs in both themes" % (
            len(tokens["light"]), len(tokens["contrast"])))
    return 1 if problems else 0


def self_test():
    """Check the real file, then seeded defects in a copy, and print USAF TEST PASS or the failures.

    Returns:
        0 when every check passes, else 1.
    """
    real = json.loads((ROOT / SOURCE).read_text(encoding="utf-8"))
    checks = [("the real token file passes", findings(real) == []),
              ("css name", css_name("OnBlue") == "--usaf-on-blue" and css_name("Ink") == "--usaf-ink")]
    bad = json.loads(json.dumps(real))
    bad["light"]["Gray"] = "#CCCCCC"  # muted text too light on white
    checks.append(("a weak pair fails", any("Gray on White" in f for f in findings(bad))))
    bad = json.loads(json.dumps(real))
    del bad["dark"]["Amber"]
    checks.append(("a missing name fails", any("themes differ" in f for f in findings(bad))))
    bad = json.loads(json.dumps(real))
    bad["dark"]["Ink"] = "white"
    checks.append(("a non-hex value fails", any("not #RRGGBB" in f for f in findings(bad))))
    bad = json.loads(json.dumps(real))
    bad["contrast"].append(["Ink", "White"])
    checks.append(("a short contrast entry is reported", any("not [fore, back" in f for f in findings(bad))))
    quiet = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(quiet):
        d = pathlib.Path(tmp)
        (d / "docs/brand").mkdir(parents=True)
        (d / SOURCE).write_text(json.dumps(real), encoding="utf-8")
        checks.append(("a missing css fails", run(d, write=False) == 1))
        checks.append(("--write builds a current css", run(d, write=True) == 0))
        checks.append(("css has both themes", '[data-theme="dark"]' in (d / OUTPUT).read_text(encoding="utf-8")))
        with (d / OUTPUT).open("a", encoding="utf-8") as css:
            css.write("/* hand edit */\n")
        checks.append(("a stale css fails", run(d, write=False) == 1))
        checks.append(("this repo's css is current", run(ROOT, write=False) == 0))
        # app_fulcrum_findings: catch fulcrum in app files, allow USAF tokens, skip excluded paths
        (d / "app").mkdir()
        (d / "app/bad.css").write_text("body { color: var(--fulcrum-primary); }\n", encoding="utf-8")
        checks.append(("fulcrum in app css is caught", len(app_fulcrum_findings(d)) > 0))
        (d / "app/bad.css").write_text("body { color: var(--usaf-ink); }\n", encoding="utf-8")
        checks.append(("clean usaf css passes", app_fulcrum_findings(d) == []))
        (d / "docs/brand/fulcrum.css").write_text(":root { --fulcrum-primary: #000; }\n", encoding="utf-8")
        checks.append(("docs/brand/fulcrum.css is excluded", app_fulcrum_findings(d) == []))
        (d / "docs/previews").mkdir()
        (d / "docs/previews/preview.html").write_text("<link rel='stylesheet' href='fulcrum.css'>\n", encoding="utf-8")
        checks.append(("docs/previews/ is excluded", app_fulcrum_findings(d) == []))
        (d / "app/bad.html").write_text("<link rel='stylesheet' href='fulcrum.css'>\n", encoding="utf-8")
        checks.append(("fulcrum import in app html is caught", len(app_fulcrum_findings(d)) > 0))
        (d / "app/bad.html").unlink()
        (d / "app/fm.css").write_text("body { background: var(--fm-page); }\n", encoding="utf-8")
        checks.append(("--fm- token in app css is caught", len(app_fulcrum_findings(d)) > 0))
        (d / "app/fm.css").write_text(".fm-fulcrum { display: flex; }\n", encoding="utf-8")
        checks.append((".fm-fulcrum class in app css is caught", len(app_fulcrum_findings(d)) > 0))
        (d / "app/fm.css").unlink()
        (d / "engine/admin").mkdir(parents=True)
        (d / "engine/admin/anax-admin.html").write_text("<link rel='stylesheet' href='fulcrum.css'>\n", encoding="utf-8")
        checks.append(("fulcrum in engine/admin html is caught", len(app_fulcrum_findings(d)) > 0))
        (d / "engine/admin/anax-admin.html").unlink()
        app = d / "other_app"  # --app-root: the tokens stay at d, the scan reads the app
        run(d, write=True)  # a current css at d, so only the app scan decides
        (app / "app").mkdir(parents=True)
        (app / "app/x.css").write_text("body { color: var(--fulcrum-primary); }\n", encoding="utf-8")
        checks.append(("--app-root scans the app", run(d, write=False, app_root=app) == 1))
        (app / "app/x.css").write_text("body { color: var(--usaf-ink); }\n", encoding="utf-8")
        checks.append(("--app-root clean app passes", run(d, write=False, app_root=app) == 0))
        checks.append(("--app-root that is not a folder fails", run(d, write=False, app_root=d / "no_such_app") == 1))
        checks.append(("an empty --app-root fails", run(d, write=False, app_root="") == 1))
    failed = [name for name, ok in checks if not ok]
    print("USAF TEST %s" % ("PASS" if not failed else "FAIL: " + ", ".join(failed)))
    return 0 if not failed else 1


def main():
    """Parse the command line and run the check, the rebuild or the self-test.

    Returns:
        The exit code: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="rebuild docs/brand/usaf.css, then check")
    parser.add_argument("--test", action="store_true", help="self-test")
    parser.add_argument("--app-root", help="scan this app for fulcrum references (default: this repo)")
    args = parser.parse_args()
    if args.test:
        return self_test()
    return run(ROOT, args.write, args.app_root)


if __name__ == "__main__":
    sys.exit(main())
