#!/usr/bin/env python3
"""Render a Microsoft Teams pinned post or SharePoint Start Here card from a fleet repo.

Reads a fleet repository's README.md, VERSION (or KIT_VERSION), and optional AGENTS.md
metadata, then fills docs/templates/TEAMS_CARD.md so each app's Teams card stays aligned
with its README Purpose, Quick Start, version, and raw .txt script link.

Input:  --repo-root DIR (default "."), optional --template, --repo-url, --support.
Output: rendered Markdown on stdout, written to --output FILE, or verified with --check
        (exit 0 when up to date, exit 1 when missing or stale).
Run:    python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md
Check:  python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md --check
Standard library only.
Network: none.
Writes: --output file only when --output is given without --check.
Credentials: none.
"""

import argparse
import difflib
import re
import sys
from pathlib import Path

# Default template path relative to the kit root (docs/templates/ holds kit templates).
DEFAULT_TEMPLATE_REL = Path("docs/templates/TEAMS_CARD.md")
# Default output path relative to --repo-root when --check is used without --output.
DEFAULT_OUTPUT_REL = Path("docs/TEAMS_CARD.md")
# Fallback support line when README.md does not declare a support blockquote.
DEFAULT_SUPPORT = "Have concerns? Ask in the Teams channel **Rhope-Ops**."
# Fallback purpose when neither README.md nor AGENTS.md provides one.
DEFAULT_PURPOSE = "See the repository README for the full description."
# Base URLs for resolving repo-relative .txt links into raw GitHub links.
GITHUB_WEB_BASE = "https://github.com"
GITHUB_RAW_BASE = "https://raw.githubusercontent.com"

# Patterns for parsing fleet README.md, AGENTS.md, and template markers.
SITE_INTRO_RE = re.compile(r"<!--\s*site:intro\s*-->(.*?)<!--\s*/site:intro\s*-->", re.DOTALL)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>]+>")
HEADING_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
TXT_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+\.txt)\)")
AGENTS_REPO_RE = re.compile(r"^-\s*Repo:\s*(\S+)\s*$", re.MULTILINE)
AGENTS_PURPOSE_RE = re.compile(r"^-\s*Purpose:\s*(.+?)\s*$", re.MULTILINE)
SUPPORT_QUOTE_RE = re.compile(r"^>\s*((?:Have concerns\?|Need help).+?)\s*$", re.MULTILINE)
TEMPLATE_NOTE_RE = re.compile(r"^>\s*Template:.*(?:\r?\n){1,2}", re.MULTILINE)
EXTERNAL_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


def default_template_path():
    """Return the kit's default TEAMS_CARD.md template path."""
    return Path(__file__).resolve().parent.parent / DEFAULT_TEMPLATE_REL


def read_text_optional(path):
    """Read UTF-8 text from path, or return an empty string if the file does not exist."""
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def parse_agents_metadata(agents_text):
    """Extract Repo and Purpose fields from AGENTS.md header lines.

    Args:
        agents_text: full text of AGENTS.md (may be empty).
    Returns:
        A dict with keys "repo" and "purpose" (empty strings when absent or placeholders).
    """
    repo_match = AGENTS_REPO_RE.search(agents_text)
    purpose_match = AGENTS_PURPOSE_RE.search(agents_text)
    repo = repo_match.group(1).strip() if repo_match else ""
    purpose = purpose_match.group(1).strip() if purpose_match else ""
    if "{{" in repo:
        repo = ""
    if "{{" in purpose:
        purpose = ""
    return {"repo": repo, "purpose": purpose}


def read_version(repo_root):
    """Read the version string from VERSION or KIT_VERSION in repo_root.

    Args:
        repo_root: Path to the repository root directory.
    Returns:
        Trimmed version string, or "unreleased" if no version file exists.
    """
    for name in ("VERSION", "KIT_VERSION"):
        text = read_text_optional(repo_root / name).strip()
        if text:
            return text.splitlines()[0].strip()
    return "unreleased"


def extract_app_name(readme_text, fallback_name):
    """Return the first top-level Markdown heading from README.md, or fallback_name."""
    match = HEADING_RE.search(readme_text)
    if not match:
        return fallback_name
    cleaned = HTML_TAG_RE.sub("", match.group(1)).strip()
    return cleaned or fallback_name


def _clean_prose(text):
    """Strip HTML comments, HTML tags, and collapse whitespace into clean prose."""
    no_comments = HTML_COMMENT_RE.sub("", text)
    no_tags = HTML_TAG_RE.sub("", no_comments)
    lines = [line.strip() for line in no_tags.splitlines() if line.strip()]
    return " ".join(lines).strip()


def _is_skippable_intro_line(stripped):
    """Return True for Markdown lines that are not body prose (badges, rules, headings, quotes)."""
    if stripped.startswith(("![", "---", "***", "___", "#", ">", "|", "<table", "<tr", "</table")):
        return True
    if stripped.startswith("<p><b>") and stripped.endswith("</b></p>"):
        return True
    if stripped.startswith("**") and stripped.endswith("**") and len(stripped) < 80:
        return True
    return False


def extract_purpose(readme_text, agents_purpose=""):
    """Extract the application purpose from README.md, falling back to AGENTS.md.

    Args:
        readme_text: full text of README.md.
        agents_purpose: optional Purpose value parsed from AGENTS.md.
    Returns:
        A single plain-text purpose paragraph.
    """
    intro_match = SITE_INTRO_RE.search(readme_text)
    if intro_match:
        intro = _clean_prose(intro_match.group(1))
        if intro:
            return intro

    body = HTML_COMMENT_RE.sub("", readme_text)
    heading_match = HEADING_RE.search(body)
    after_heading = body[heading_match.end():] if heading_match else body

    paragraph = []
    for raw_line in after_heading.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            if paragraph:
                break
            continue
        if _is_skippable_intro_line(stripped):
            if paragraph:
                break
            continue
        paragraph.append(stripped)

    extracted = _clean_prose("\n".join(paragraph))
    if extracted:
        return extracted
    return agents_purpose or DEFAULT_PURPOSE


def extract_paste_link(readme_text):
    """Return (label, href) for the first .txt Markdown link in README.md, or None."""
    match = TXT_LINK_RE.search(readme_text)
    if not match:
        return None
    label = match.group(1).replace("**", "").strip()
    href = match.group(2).strip()
    return (label or "Open the script", href)


def extract_support_note(readme_text):
    """Return the support blockquote from README.md, or DEFAULT_SUPPORT."""
    match = SUPPORT_QUOTE_RE.search(readme_text)
    if match:
        return match.group(1).strip()
    return DEFAULT_SUPPORT


def resolve_raw_link(href, repo_slug):
    """Convert a repo-relative .txt path into a raw GitHub URL when repo_slug is known.

    Args:
        href: link target from README.md (relative path or full URL).
        repo_slug: GitHub "owner/repo" string, or empty string if unknown.
    Returns:
        Absolute raw GitHub URL if resolvable, otherwise the cleaned href.
    """
    if EXTERNAL_URL_RE.match(href):
        return href
    cleaned = href.lstrip("./")
    if repo_slug and "/" in repo_slug:
        return f"{GITHUB_RAW_BASE}/{repo_slug}/main/{cleaned}"
    return cleaned


def build_quick_start(paste_info, has_go_md):
    """Build ASD-STE100 numbered Quick Start steps aligned with the app's delivery format.

    Args:
        paste_info: tuple (label, href) when README.md links a .txt script, else None.
        has_go_md: True when the repository has a top-level go.md test-round guide.
    Returns:
        Multi-line Markdown numbered list string.
    """
    if paste_info is not None:
        steps = [
            "1. Open the `.txt` script link below and copy all text.",
            "2. Open Windows PowerShell ISE on your work computer.",
            "3. Press `Ctrl+N`, press `Ctrl+V`, and press `F5`.",
            "4. Follow the steps in the window.",
        ]
        if has_go_md:
            steps.append("5. For the step-by-step test round, open `go.md` in the repository.")
        return "\n".join(steps)
    return "\n".join([
        "1. Open the repository link below in a browser.",
        "2. Run the setup and check commands listed on the project page.",
    ])


def build_links_block(paste_info, repo_slug, repo_url, has_go_md):
    """Build the Markdown bullet list of Links for the Teams card.

    Args:
        paste_info: tuple (label, href) for the .txt paste script, or None.
        repo_slug: GitHub "owner/repo" string, or empty string.
        repo_url: explicit or derived repository web URL, or empty string.
        has_go_md: True when the repository has a top-level go.md file.
    Returns:
        Multi-line Markdown bullet list string.
    """
    lines = []
    if paste_info is not None:
        label, href = paste_info
        raw_url = resolve_raw_link(href, repo_slug)
        lines.append(f"- **Script (`.txt`):** [{label}]({raw_url})")
    if repo_url:
        lines.append(f"- **Repository README:** {repo_url}")
        if has_go_md:
            lines.append(f"- **Test round guide:** {repo_url.rstrip('/')}/blob/main/go.md")
    elif has_go_md:
        lines.append("- **Test round guide:** `go.md`")
    if not lines:
        lines.append("- **Repository README:** `README.md`")
    return "\n".join(lines)


def render_teams_card(repo_root, template_path=None, repo_url=None, support_override=None):
    """Render a ready-to-paste Teams card from a fleet repository.

    Args:
        repo_root: Path to the target fleet repository.
        template_path: optional Path to a custom TEAMS_CARD.md template.
        repo_url: optional repository web URL override.
        support_override: optional support note override.
    Returns:
        Rendered Markdown text ending with a single newline.
    """
    root = Path(repo_root).resolve()
    tpl_file = Path(template_path) if template_path else default_template_path()
    template_text = tpl_file.read_text(encoding="utf-8")
    template_text = TEMPLATE_NOTE_RE.sub("", template_text)

    readme_text = read_text_optional(root / "README.md")
    agents_meta = parse_agents_metadata(read_text_optional(root / "AGENTS.md"))
    repo_slug = agents_meta["repo"]
    resolved_url = (repo_url or "").strip() or (f"{GITHUB_WEB_BASE}/{repo_slug}" if repo_slug else "")
    has_go_md = (root / "go.md").is_file()
    paste_info = extract_paste_link(readme_text)

    values = {
        "{{APP_NAME}}": extract_app_name(readme_text, root.name),
        "{{VERSION}}": read_version(root),
        "{{PURPOSE}}": extract_purpose(readme_text, agents_meta["purpose"]),
        "{{QUICK_START}}": build_quick_start(paste_info, has_go_md),
        "{{LINKS}}": build_links_block(paste_info, repo_slug, resolved_url, has_go_md),
        "{{SUPPORT_NOTE}}": (support_override or "").strip() or extract_support_note(readme_text),
    }
    rendered = template_text
    for key, value in values.items():
        rendered = rendered.replace(key, value)
    return rendered.rstrip() + "\n"


def check_or_write(rendered, output_path, check_only):
    """Print, write, or verify the rendered Teams card.

    Args:
        rendered: rendered Markdown string.
        output_path: Path to target output file, or None for stdout.
        check_only: True to compare output_path against rendered without writing.
    Returns:
        Exit code: 0 on success/match, 1 when --check finds a missing or stale file.
    """
    if check_only:
        if output_path is None or not output_path.is_file():
            print(f"TEAMS CARD FAIL: missing file {output_path}", file=sys.stderr)
            return 1
        current = output_path.read_text(encoding="utf-8")
        if current == rendered:
            print(f"TEAMS CARD PASS: {output_path} is up to date")
            return 0
        diff = difflib.unified_diff(
            current.splitlines(keepends=True),
            rendered.splitlines(keepends=True),
            fromfile=str(output_path),
            tofile="expected",
        )
        sys.stderr.writelines(diff)
        print(f"TEAMS CARD FAIL: {output_path} is out of date", file=sys.stderr)
        return 1

    if output_path is None:
        sys.stdout.write(rendered)
        return 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    print(f"TEAMS CARD WRITTEN: {output_path}")
    return 0


def build_parser():
    """Create the CLI argument parser for build_teams_card.py.

    Returns:
        Configured argparse.ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        description="Render a Microsoft Teams pinned post / SharePoint Start Here card from a fleet repo."
    )
    parser.add_argument("--repo-root", default=".", help="Path to the fleet repository root (default: .)")
    parser.add_argument("--output", default=None, help="Output Markdown file path (default: stdout, or docs/TEAMS_CARD.md with --check)")
    parser.add_argument("--check", action="store_true", help="Exit 0 if --output matches rendered card, 1 if missing or stale")
    parser.add_argument("--template", default=None, help="Path to TEAMS_CARD.md template (default: kit docs/templates/TEAMS_CARD.md)")
    parser.add_argument("--repo-url", default=None, help="Override repository web URL")
    parser.add_argument("--support", default=None, help="Override support note text")
    return parser


def main(argv=None):
    """CLI entry point for build_teams_card.py.

    Args:
        argv: optional list of CLI argument strings (defaults to sys.argv[1:]).
    Returns:
        Process exit code (0 on success, 1 on check failure).
    """
    args = build_parser().parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    rendered = render_teams_card(
        repo_root=repo_root,
        template_path=args.template,
        repo_url=args.repo_url,
        support_override=args.support,
    )
    if args.output:
        output_path = Path(args.output)
    elif args.check:
        output_path = repo_root / DEFAULT_OUTPUT_REL
    else:
        output_path = None
    return check_or_write(rendered, output_path, args.check)


if __name__ == "__main__":
    sys.exit(main())
