#!/usr/bin/env python3
"""Unit tests for scripts/build_teams_card.py and docs/templates/TEAMS_CARD.md.

Run:    python3 scripts/build_teams_card_test.py
Input:  none (builds temporary synthetic repos in memory/tmp).
Output: unittest results; exit 0 when all cases pass.
Network: none.
Writes: temporary directories only.
Credentials: none.
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_teams_card  # noqa: E402


SAMPLE_README = """![SampleApp: Demo Operations](docs/assets/demo.png)

# SampleApp

<!-- site:intro -->
Track synthetic wing tasks inside DoD365 using plain-English steps (AFI 33-332) on Anax engine-v72.
<!-- /site:intro -->

> Have concerns? Ask in the Teams channel **Rhope-Ops**.
"""

SAMPLE_MANIFEST = {
    "application": {"name": "SampleApp", "productName": "SampleApp", "folder": "SampleApp"},
    "bundles": [{"out": "paste/SampleApp.txt", "title": "SampleApp 0.9.1 — Demo Setup", "apps": []}],
}

SAMPLE_AGENTS = """# SampleApp: agent instructions

- Repo: example-org/sample-app
- Purpose: Fallback purpose from AGENTS.
"""


class BuildTeamsCardTest(unittest.TestCase):
    """Tests for rendering, HTML conversion, and checking Teams Start Here cards."""

    def setUp(self):
        """Create a temporary directory cleaned up after each test."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _write(self, rel_path, text):
        """Write UTF-8 text to a relative path under the temporary repo root."""
        target = self.root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def test_template_exists_with_reverted_data_boundary(self):
        """Default TEAMS_CARD.md template has Data Boundary DoD365+GenAI.mil text and highlights/preview slots."""
        tpl_path = build_teams_card.default_template_path()
        self.assertTrue(tpl_path.is_file())
        text = tpl_path.read_text(encoding="utf-8")
        for token in (
            "{{APP_NAME}}", "{{HEADER_META}}", "{{PURPOSE}}", "{{HIGHLIGHTS}}",
            "{{PREVIEWS}}", "{{REQUIREMENTS}}", "{{QUICK_START}}", "{{SUPPORT_NOTE}}",
        ):
            self.assertIn(token, text)
        self.assertNotIn("{{ENGINE}}", text)
        self.assertNotIn("{{LINKS}}", text)
        self.assertIn("## Data Boundary", text)
        self.assertIn("Keep government data and personal data inside DoD365 and GenAI.mil.", text)

    def test_render_teams_card_with_pitch_highlights_and_previews(self):
        """Strips internal links/engine tags, keeps Data Boundary, and renders highlights + previews."""
        self._write("README.md", SAMPLE_README)
        self._write("VERSION", "0.9.1\n")
        self._write("AGENTS.md", SAMPLE_AGENTS)
        self._write("scripts/paste_bundles.json", json.dumps(SAMPLE_MANIFEST))
        self._write("go.md", "# Internal round guide\n")
        prev = self.root / "docs/assets/previews"
        prev.mkdir(parents=True)
        outside = self.root / "outside.png"
        outside.write_bytes(b"\x89PNG\r\n\x1a\n")
        (prev / "02-sym.png").symlink_to(outside)
        (prev / "01-desk.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (prev / "03-null.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (prev / "my shot (1).png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (prev / "manifest.json").write_text(json.dumps([
            "not-a-dict",
            {"file": "..\\escape.png", "title": "Bad", "caption": "Ignored."},
            {"file": "manifest.json", "title": "NonPng", "caption": "Ignored."},
            {"file": "02-sym.png", "title": "Symlink", "caption": "Ignored."},
            {"file": "my shot (1).png", "title": "Space", "caption": "Ignored."},
            {"file": "01-desk.png", "title": "Main Desk", "caption": "Track unit items in one view."},
            {"file": "03-null.png", "title": None, "caption": None},
        ]), encoding="utf-8")

        card = build_teams_card.render_teams_card(self.root)
        self.assertIn("# SampleApp — Start Here", card)
        self.assertIn("**Version:** `0.9.1` · **Authority:** AFI 33-332", card)
        self.assertIn("## Preview\n\n![SampleApp — Main Desk](assets/previews/01-desk.png)", card)
        self.assertIn("![SampleApp — Preview](assets/previews/03-null.png)", card)
        self.assertNotIn("None", card)
        self.assertNotIn("02-sym.png", card)
        self.assertNotIn("manifest.json", card)
        self.assertNotIn("my shot", card)
        self.assertIn("**Main Desk:** Track unit items in one view.", card)
        self.assertIn("**Files** > `Anax/bundles/SampleApp.txt`", card)
        self.assertIn("## Data Boundary", card)
        self.assertIn("DoD365 and GenAI.mil", card)
        self.assertIn("Ask in the Teams channel **Rhope-Ops**.", card)
        for forbidden in ("go.md", "github.com", "raw.githubusercontent.com", "engine-v72", "external end-user safe"):
            self.assertNotIn(forbidden, card.lower())

    def test_render_normalizes_lowercase_ion_fallback_and_hyphen_stems(self):
        """Normalizes lowercase fallback app names (ion), hyphenated stems (demo-setup), and ./paste links."""
        self._write("README.md", "[**Open the script**](./paste/Ion.TXT) · [**Other**](docs/notes.txt)\n\n"
                    "For the step-by-step test round, open [go.md](go.md).\n\n"
                    "<table><thead><tr><th>Area</th></tr></thead><tbody><tr><td>Col</td></tr></tbody></table>\n\n"
                    "Audit unit folders cleanly.\n")
        self._write("VERSION", "0.9.1\n")
        ion_root = self.root / "ion"
        ion_root.mkdir()
        (ion_root / "README.md").write_text((self.root / "README.md").read_text(encoding="utf-8"), encoding="utf-8")
        (ion_root / "VERSION").write_text("0.9.1\n", encoding="utf-8")

        card = build_teams_card.render_teams_card(ion_root)
        self.assertIn("# ion — Start Here", card)
        self.assertIn("**Files** > `Anax/bundles/Ion.txt`", card)
        self.assertIn("Audit unit folders cleanly.", card)
        self.assertNotIn("go.md", card)
        self.assertNotIn("<thead>", card)
        self.assertEqual(build_teams_card._normalize_bundle_filename("paste/demo-setup.txt", "Demo"), "DemoSetup.txt")
        self.assertEqual(build_teams_card._pick_preferred_bundle(["docs/notes.txt", "scripts/gov/paste/my-tool.TXT"], "Other"), "MyTool.txt")

    def test_render_highlights_from_teams_blocks_or_summary_table(self):
        """Prefers <!-- teams:highlights --> and falls back to filtered Summary table rows."""
        self._write("README.md", "# PlainTool\n\n<table><tr><td><b>Scan:</b></td><td>Scans folders fast.</td></tr>"
                    "<tr><td><b>Docs:</b></td><td>See [README.md](https://github.com/org/repo)</td></tr>"
                    "<tr><td><b>Owner:</b></td><td>Managed by the Administrator.</td></tr>"
                    "<tr><td><b>Kit:</b></td><td>Kit v1.2.0 baseline note.</td></tr>"
                    "<tr><td><b>Verifiable:</b></td><td>open go.md</td></tr></table>\n\nRun local checks.\n")
        self._write("KIT_VERSION", "1.2.0\n")
        card = build_teams_card.render_teams_card(self.root)
        self.assertIn("- **Scan:** Scans folders fast.", card)
        self.assertNotIn("Verifiable", card)
        self.assertNotIn("github.com", card)
        self.assertNotIn("README.md", card)
        self.assertNotIn("Administrator", card)
        self.assertNotIn("Kit v1.2.0", card)

        self._write("README.md", "# PlainTool\n\n<!-- teams:pitch -->Finish work in one click.<!-- /teams:pitch -->\n"
                    "<!-- teams:highlights -->\n- **One click:** Runs automatically.\n<!-- /teams:highlights -->\n")
        card2 = build_teams_card.render_teams_card(self.root)
        self.assertIn("Finish work in one click.", card2)
        self.assertIn("- **One click:** Runs automatically.", card2)

    def test_render_html_with_previews_and_cli_check_roundtrip(self):
        """CLI --html renders preview figures and headings without tables; --output and --check round-trip cleanly."""
        self._write("README.md", SAMPLE_README)
        self._write("VERSION", "0.9.1\n")
        self._write("scripts/paste_bundles.json", json.dumps(SAMPLE_MANIFEST))
        prev = self.root / "docs/assets/previews"
        prev.mkdir(parents=True)
        (prev / "01-overview.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        out_file = self.root / "docs/TEAMS_CARD.md"

        with redirect_stderr(io.StringIO()):
            self.assertEqual(build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file), "--check"]), 1)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file)]), 0)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file), "--check"]), 0)

        html_buf = io.StringIO()
        with redirect_stdout(html_buf):
            self.assertEqual(build_teams_card.main(["--repo-root", str(self.root), "--html"]), 0)
        html_out = html_buf.getvalue()
        self.assertIn("<h2>SampleApp — Start Here</h2>", html_out)
        self.assertIn('<figure><img src="assets/previews/01-overview.png" alt="SampleApp — Overview"></figure>', html_out)
        self.assertIn("<h3>How to Install</h3>", html_out)
        self.assertNotIn("<table", html_out)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(build_teams_card.main(["--repo-root", str(self.root), "--html", "--check"]), 2)

    def test_agents_fallback_default_version_support_and_bundle_preference(self):
        """Covers AGENTS.md Purpose fallback, 0.1.0 default version, --support override, and paste preference."""
        self._write("AGENTS.md", SAMPLE_AGENTS)
        self._write("README.md", "# SampleApp\n\n[notes](docs/notes.txt)\n\n[**Open the script**](paste/sample-app.txt)\n")
        out_file = self.root / "docs/TEAMS_CARD.md"

        with redirect_stdout(io.StringIO()):
            rc = build_teams_card.main([
                "--repo-root", str(self.root),
                "--support", "Ask in Teams channel SupportHub.",
                "--output", str(out_file),
            ])
        self.assertEqual(rc, 0)
        card = out_file.read_text(encoding="utf-8")
        self.assertIn("Fallback purpose from AGENTS.", card)
        self.assertIn("**Version:** `0.1.0`", card)
        self.assertIn("**Files** > `Anax/bundles/SampleApp.txt`", card)
        self.assertIn("Ask in Teams channel SupportHub.", card)


if __name__ == "__main__":
    unittest.main()
