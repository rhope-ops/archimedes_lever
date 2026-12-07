#!/usr/bin/env python3
"""UI before/after screenshots for a pull request that changes an HTML app page (the Administrator, 2026-12-07;
docs/standards/ui-before-after.md). On the dev machine it renders each page twice in headless Edge (or Chrome, or Playwright's
Chromium): "before" from a git ref (default origin/main, extracted with git archive into a temporary folder) and
"after" from the work tree. It writes before-<name>.png and after-<name>.png and prints the Markdown table for the PR
template's "UI changes" section. What it blocks: each page request (the page, its sub-resources, fetch and XHR) that
is not local (file, data, blob, about, loopback) is aborted by page.route, as in scripts/check_app_playwright.py, and
service workers are blocked. What it does not block: WebSocket connections and traffic that page.route does not see
(the browser's own background requests). So it is no air gap: use invented data only, never a gov page.
Usage:
    python3 scripts/ui_shots.py --page app/index.html [--page engine/admin/admin.html] [--before origin/main]
        [--out docs/pr-shots/<branch>] [--width 1280] [--height 800] [--theme light|dark] [--channel msedge]
    python3 scripts/ui_shots.py --test      self-test of the parts that need no browser
Prevents: a UI change merged without a before/after view, or a screenshot taken of a page that reaches the network
Needs: Playwright for Python (pip install playwright) and Microsoft Edge or Chrome, or `playwright install chromium`.
Network: the page's non-local requests are aborted; WebSocket and browser background traffic are not blocked.
Writes: the PNG files in --out (default docs/pr-shots/<branch>/); a temporary folder for the "before" tree.
Credentials: none.
"""
from __future__ import annotations

import argparse
import io
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_app_playwright import is_allowed_request_url  # noqa: E402 - the one air-gap rule for app pages

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHANNELS = ("msedge", "chrome", "chromium")  # headless Edge first: the gov browser


def slug(text: str) -> str:
    """Return a file-name-safe form of a branch or path ("claude/x y" -> "claude-x-y")."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-") or "page"


def git(*args: str) -> str:
    """Run git in the repo root and return its stripped output."""
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def extract_ref(ref: str, dest: pathlib.Path) -> None:
    """Write the tree of a git ref into dest (git archive; no checkout, the work tree is not touched).

    Args:
        ref: the git ref, for example origin/main.
        dest: an empty folder.
    """
    data = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", ref], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar.getmembers():
            target = (dest / member.name).resolve()
            if not target.is_relative_to(dest.resolve()) or member.issym() or member.islnk():
                continue  # never write outside dest, never follow a link
            if sys.version_info >= (3, 12):
                tar.extract(member, dest, filter="data")  # the stdlib's own safe-extract filter
            else:
                tar.extract(member, dest)  # nosec B202 - the member was checked above


def shoot(page_path: pathlib.Path, out: pathlib.Path, args: argparse.Namespace) -> None:
    """Render one HTML file in a headless browser and save a full-page PNG.

    Args:
        page_path: the HTML file.
        out: the PNG path.
        args: width, height, theme and channel.
    """
    from playwright.sync_api import sync_playwright  # imported here: --test needs no Playwright

    with sync_playwright() as pw:
        browser = launch(pw, args.channel)
        page = browser.new_page(viewport={"width": args.width, "height": args.height}, color_scheme=args.theme,
                                service_workers="block")  # a service worker's requests would bypass page.route
        page.route("**/*", lambda route: route.continue_() if is_allowed_request_url(route.request.url) else route.abort())
        page.goto(page_path.resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(out), full_page=True)
        browser.close()


def launch(pw, channel: str | None):
    """Launch headless Edge, Chrome or Chromium (the first that starts when no channel is given).

    Args:
        pw: the Playwright object.
        channel: msedge, chrome, chromium or None.

    Returns:
        The browser.
    """
    errors = []
    for ch in ([channel] if channel else list(CHANNELS)):
        try:
            return pw.chromium.launch(headless=True, channel=None if ch == "chromium" else ch)
        except Exception as err:  # noqa: BLE001 - try the next browser, report all at the end
            errors.append(f"{ch}: {str(err).splitlines()[0]}")
    raise SystemExit("ui_shots: no browser started (" + "; ".join(errors) + ")")


def markdown(rows: list[tuple[str, str, str]], repo: str, branch: str) -> str:
    """Return the PR template's before/after table for (page, before path, after path) rows.

    Args:
        rows: (page, before PNG path or "" for a new page, after PNG path), repo-relative.
        repo: OWNER/NAME for blob links ("" for relative links).
        branch: the branch the PNG files are pushed on.

    Returns:
        Markdown text.
    """
    def link(path: str) -> str:
        """Return the image link: a raw blob URL on the branch, or the path itself."""
        return f"https://github.com/{repo}/blob/{branch}/{path}?raw=true" if repo else path
    lines = ["| Page | Before | After |", "|---|---|---|"]
    lines += [f"| `{p}` | {f'![before]({link(b)})' if b else 'n/a (new page)'} | ![after]({link(a)}) |" for p, b, a in rows]
    return "\n".join(lines)


def shot_name(rel: str) -> str:
    """Return the PNG name part for a page: its repo-relative path without the extension ("app/index.html" -> "app-index")."""
    return slug(pathlib.PurePosixPath(rel).with_suffix("").as_posix())


def shown(path: pathlib.Path) -> str:
    """Return a path relative to the repo root when it is inside it, else the absolute path."""
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def repo_name() -> str:
    """Return OWNER/NAME from the origin URL (https or ssh form), or "" when there is none."""
    try:
        url = git("remote", "get-url", "origin")
    except subprocess.CalledProcessError:
        return ""
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    return m.group(1) if m else ""


def self_test() -> int:
    """Test the parts that need no browser: slug, markdown and a safe extract of HEAD.

    Returns:
        Exit code 0 when every case passes, else 1.
    """
    table = markdown([("app/index.html", "s/before-a.png", "s/after-a.png")], "o/r", "b")
    with tempfile.TemporaryDirectory() as tmp:
        extract_ref("HEAD", pathlib.Path(tmp))
        extracted = (pathlib.Path(tmp) / "AGENTS.md").is_file()
    cases = [
        ("slug makes a safe name", slug("claude/x y") == "claude-x-y"),
        ("markdown links the blob with raw=true", "https://github.com/o/r/blob/b/s/after-a.png?raw=true" in table),
        ("markdown keeps relative links with no repo", "](s/before-a.png)" in markdown([("p", "s/before-a.png", "x")], "", "b")),
        ("extract writes the tree of a ref", extracted),
        ("two index.html pages get two names", shot_name("app/index.html") != shot_name("admin/index.html")),
        ("a new page shows n/a, not a broken link", "n/a (new page)" in markdown([("p", "", "s/after-p.png")], "", "b")),
    ]
    failed = 0
    for label, ok in cases:
        failed += not ok
        print(("ok   " if ok else "FAIL ") + label)
    print("UI SHOTS TEST PASS" if not failed else "UI SHOTS TEST FAIL")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and write the before/after screenshots, or run the self-test.

    Args:
        argv: the command-line arguments (None: sys.argv).

    Returns:
        Exit code 0 on success.
    """
    parser = argparse.ArgumentParser(description="Before/after screenshots of HTML app pages for a pull request")
    parser.add_argument("--page", action="append", default=[], help="repo-relative HTML file (repeatable)")
    parser.add_argument("--before", default="origin/main", help="git ref for the before screenshots")
    parser.add_argument("--out", help="output folder (default docs/pr-shots/<branch>)")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=800)
    parser.add_argument("--theme", choices=("light", "dark"), default="light")
    parser.add_argument("--channel", choices=CHANNELS, help="browser (default: the first of msedge, chrome, chromium)")
    parser.add_argument("--test", action="store_true", help="run the self-test")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    if not args.page:
        parser.error("give at least one --page")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    out = pathlib.Path(args.out) if args.out else ROOT / "docs" / "pr-shots" / slug(branch)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        extract_ref(args.before, pathlib.Path(tmp))
        for rel in args.page:
            # The name holds the whole path (app/index.html and admin/index.html must not share one PNG; Neon review).
            name = shot_name(rel) + ("-dark" if args.theme == "dark" else "")
            before, after = out / f"before-{name}.png", out / f"after-{name}.png"
            has_before = (pathlib.Path(tmp) / rel).is_file()
            if has_before:
                shoot(pathlib.Path(tmp) / rel, before, args)
            else:
                print(f"note: {rel} is new (not in {args.before}): no before screenshot")
            shoot(ROOT / rel, after, args)
            rows.append((rel, shown(before) if has_before else "", shown(after)))
    print(markdown(rows, repo_name(), branch))
    print(f"\nCommit and push {shown(out)}/ on this branch, then paste the table into the PR.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
