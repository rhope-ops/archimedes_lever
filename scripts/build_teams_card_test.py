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
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_teams_card  # noqa: E402


SAMPLE_README = """![Sample: Demo Tool](docs/assets/demo.png)

# SampleApp
<p><b>SampleApp · Demo Operations (AFI 33-332)</b></p>

<!-- site:intro -->
Track synthetic tasks across local folders with zero external services on Anax engine-v72.
<!-- /site:intro -->

> Have concerns? Ask in the Teams channel **Rhope-Ops**.

[**Open the script**](paste/SampleApp-script.txt) · [**Open the app**](paste/sample-app.txt)
"""

SAMPLE_AGENTS = """# SampleApp: agent instructions

- Repo: example-org/sample-app
- Purpose: Fallback purpose from AGENTS.
"""


class BuildTeamsCardTest(unittest.TestCase):
    """Tests for rendering, writing, and checking Teams Start Here cards."""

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

    def test_template_exists_with_required_placeholders(self):
        """Default TEAMS_CARD.md template exists and contains every Standard Q4 placeholder."""
        tpl_path = build_teams_card.default_template_path()
        self.assertTrue(tpl_path.is_file())
        text = tpl_path.read_text(encoding="utf-8")
        for token in (
            "{{APP_NAME}}", "{{VERSION}}", "{{ENGINE}}", "{{AUTHORITY}}",
            "{{PURPOSE}}", "{{REQUIREMENTS}}", "{{QUICK_START}}", "{{LINKS}}", "{{SUPPORT_NOTE}}",
        ):
            self.assertIn(token, text)

    def test_render_prefers_bookmarkable_paste_and_public_raw_link(self):
        """Prefers paste/<slug>.txt over legacy scripts and emits Teams Files + raw URL for public repo."""
        self._write("README.md", SAMPLE_README)
        self._write("VERSION", "0.9.1\n")
        self._write("AGENTS.md", SAMPLE_AGENTS)
        self._write("go.md", "# Test round\n")

        card = build_teams_card.render_teams_card(self.root)
        self.assertNotIn("{{", card)
        self.assertNotIn("> Template:", card)
        self.assertIn("# SampleApp — Start Here", card)
        self.assertIn("**Version:** `0.9.1` · **Engine:** `engine-v72` · **Authority:** AFI 33-332", card)
        self.assertIn("## Requirements", card)
        self.assertIn("No admin rights", card)
        self.assertIn("Files > Anax/bundles/sample-app.txt", card)
        self.assertIn("https://raw.githubusercontent.com/example-org/sample-app/main/paste/sample-app.txt", card)
        self.assertIn("https://github.com/example-org/sample-app/blob/main/go.md", card)
        self.assertIn("Ask in the Teams channel **Rhope-Ops**.", card)
        self.assertIn("Windows PowerShell ISE", card)

    def test_render_private_repo_uses_blob_url_and_normalizes_support(self):
        """Private repo (.check readme-scripts relative) emits blob URL (no raw 404) and Rhope-Ops support."""
        readme = SAMPLE_README.replace("Ask in the Teams channel **Rhope-Ops**.", "Speak with your local POC.")
        self._write("README.md", readme)
        self._write("VERSION", "0.9.3\n")
        self._write("AGENTS.md", SAMPLE_AGENTS)
        self._write(".check", "preset: dod\nreadme-scripts: 1 relative\n")

        card = build_teams_card.render_teams_card(self.root)
        self.assertIn("https://github.com/example-org/sample-app/blob/main/paste/sample-app.txt", card)
        self.assertNotIn("raw.githubusercontent.com", card)
        self.assertIn("Ask in the Teams channel **Rhope-Ops**.", card)
        self.assertNotIn("local POC", card)

    def test_render_without_site_intro_or_paste_link(self):
        """Falls back to first prose paragraph after heading, KIT_VERSION, and README Quick Start."""
        self._write("README.md", "# PlainTool\n\n**Short Tagline**\n\nRun local checks on synthetic files.\n")
        self._write("KIT_VERSION", "1.1.0\n")

        card = build_teams_card.render_teams_card(self.root)
        self.assertIn("# PlainTool — Start Here", card)
        self.assertIn("**Version:** `1.1.0`", card)
        self.assertIn("Run local checks on synthetic files.", card)
        self.assertIn("Open the repository page in a browser.", card)
        self.assertNotIn("Windows PowerShell ISE", card)

    def test_render_falls_back_to_agents_purpose_and_unreleased(self):
        """Uses AGENTS.md Purpose when README has no prose and marks missing VERSION as unreleased."""
        self._write("README.md", "# EmptyTool\n")
        self._write("AGENTS.md", SAMPLE_AGENTS)

        card = build_teams_card.render_teams_card(self.root)
        self.assertIn("**Version:** `unreleased`", card)
        self.assertIn("Fallback purpose from AGENTS.", card)

    def test_cli_output_and_check_roundtrip(self):
        """CLI --output writes the card; --check passes when synced and fails when stale or missing."""
        self._write("README.md", SAMPLE_README)
        self._write("VERSION", "0.9.1\n")
        self._write("AGENTS.md", SAMPLE_AGENTS)
        out_file = self.root / "docs/TEAMS_CARD.md"

        with redirect_stderr(io.StringIO()):
            rc_missing = build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file), "--check"])
        self.assertEqual(rc_missing, 1)

        with redirect_stdout(io.StringIO()):
            rc_write = build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file)])
        self.assertEqual(rc_write, 0)
        self.assertTrue(out_file.is_file())

        with redirect_stdout(io.StringIO()):
            rc_pass = build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file), "--check"])
        self.assertEqual(rc_pass, 0)

        out_file.write_text("# stale\n", encoding="utf-8")
        with redirect_stderr(io.StringIO()):
            rc_stale = build_teams_card.main(["--repo-root", str(self.root), "--output", str(out_file), "--check"])
        self.assertEqual(rc_stale, 1)

    def test_cli_overrides_repo_url_support_and_private(self):
        """CLI --repo-url, --support, and --private override extracted values."""
        self._write("README.md", "# Demo\n\nSynthetic utility.\n\n[**Open**](paste/demo.txt)\n")
        self._write("AGENTS.md", "- Repo: example-org/demo\n")
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = build_teams_card.main([
                "--repo-root", str(self.root),
                "--repo-url", "https://github.com/example-org/demo",
                "--support", "Contact the unit coordinator.",
                "--private",
            ])
        self.assertEqual(rc, 0)
        output = buf.getvalue()
        self.assertIn("https://github.com/example-org/demo/blob/main/paste/demo.txt", output)
        self.assertIn("Contact the unit coordinator.", output)

    def test_private_rewrites_raw_url_and_repo_url_fallback_and_lock_json(self):
        """Rewrites raw URLs under --private, preserves dot-folders, derives slug from --repo-url, parses ANAX_LOCK."""
        self._write(
            "README.md",
            "# Tool\n\nSynthetic helper.\n\n[**Run**](https://raw.githubusercontent.com/example-org/tool/main/paste/tool.txt)\n",
        )
        self._write("ANAX_LOCK", '{"ref": "engine-v72"}\n')
        card = build_teams_card.render_teams_card(self.root, visibility="private")
        self.assertIn("https://github.com/example-org/tool/blob/main/paste/tool.txt", card)
        self.assertNotIn("raw.githubusercontent.com", card)
        self.assertIn("**Engine:** `engine-v72`", card)
        self.assertEqual(
            build_teams_card.resolve_script_link("./.anax/paste.txt", "example-org/tool", True),
            "https://github.com/example-org/tool/blob/main/.anax/paste.txt",
        )
        self._write("README.md", "# Tool\n\nSynthetic helper.\n\n[**Run**](./paste/tool.txt)\n")
        card2 = build_teams_card.render_teams_card(
            self.root, repo_url="https://github.com/example-org/tool", visibility="public"
        )
        self.assertIn("https://raw.githubusercontent.com/example-org/tool/main/paste/tool.txt", card2)
        self._write("AGENTS.md", "- Repo: old-org/old-app\n")
        card3 = build_teams_card.render_teams_card(
            self.root, repo_url="HTTPS://GITHUB.COM/example-org/override-tool.git/", visibility="public"
        )
        self.assertIn("https://raw.githubusercontent.com/example-org/override-tool/main/paste/tool.txt", card3)
        self.assertNotIn("old-org/old-app", card3)


if __name__ == "__main__":
    unittest.main()
