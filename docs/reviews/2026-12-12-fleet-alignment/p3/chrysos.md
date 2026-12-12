# Prompt audit: chrysos (own layer)

Scope: snapshot `/tmp/claude-0/s/867911002025/scratchpad/p3/chrysos` (main; kit lock 1.7.1, mode cached; frozen). Target: current Claude model. Same method as kanon.md. Nothing edited or run. AGENTS.md and `.claude/` are guard files: each edit needs the Administrator's request. "after unfreeze" = needs a kit sync first.

Own layer found: AGENTS.md "Commands" and "Project rules", `.claude/skills/round/PROJECT.md` (the only file here outside `.check.lock` besides settings.json), docs/SPEC.md (starter spec; no Project rule points to it), scripts/check.local.sh. The kit `round` SKILL.md is byte-identical to the one in nomos (kit-owned, skipped).

## Word counts

| File | Words | Loaded |
|---|---|---|
| CLAUDE.md | 1 | always |
| AGENTS.md (whole) | 1307 | always |
| AGENTS.md own part (Commands 91 + Project rules 71) | 162 | always |
| .claude/skills/round/PROJECT.md | 119 | with the round skill |
| docs/SPEC.md | 299 | on demand |

Shouting scan: none.

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| C1 | .claude/skills/round/PROJECT.md:9 | instruction with no tool | "raise its revision first (SKILL.md ... step 4)". Chrysos has no revision tool (no bundle_revision.py; scripts/ holds only anax_stub.py and check scripts), no revision field in scripts/paste_bundles.json (`round: false`, bundle `out` is `paste/Chrysos.ps1`), and no rounds. The agent cannot follow the line and may invent a process or stall. Same defect in the kit skill step 4, which says "with the project tool". | Replace with the real rule: a changed bundle is rebuilt in the same commit; no revision step until the project has a tool. | medium | MAJOR |
| C2 | round/PROJECT.md:1-9 (whole file) | duplicate | "These notes win over SKILL.md" restates AGENTS.md order of authority; "the bundles in paste/ are generated: never edit them by hand" repeats kit round SKILL step 3 and is enforced by `anax_stub.py build --check` in check.local.sh ("bundles up to date"). Unique content: which sources trigger a rebuild, and "say so in the PR when the engine cannot be fetched". | Cut to those two facts (diff). | medium | MINOR |
| C3 | AGENTS.md:6 (Lint) | claims a check that does not exist | Says check.sh runs `pylint`; no pylint in check.sh (0 hits; only the 2026-11-25 audit note names it). shellcheck is warning-only. The SKIP/FAIL-in-CI note on PSScriptAnalyzer is correct and useful; keep it. | Remove `pylint`; say shellcheck is warning-only. | high | MINOR |
| C4 | AGENTS.md:3,11 | leftover scaffold | Two HTML comments ("Fill in when the project has them...", "Add rules for this project below...") load every session. | Delete both lines. | high | MINOR |
| C5 | docs/SPEC.md:5,15,28 | stale / contradiction | Plans a "WinForms desktop shell and/or offline HTML UI"; AGENTS.md Purpose and Project rule "Platform" fix an HTML UI plus a PowerShell 5.1 WebBridge. | Align the three lines with the Platform rule (the Administrator approves content). | medium | MINOR |
| C6 | AGENTS.md:4 (Build) | missing precondition | `build_app_html.py` and `build_teams_card.py` are kit scripts not tracked in the repo (cached mode); no hint that `scripts/check.sh --kit-install` must run first. | Add the hint. | medium | MINOR |
| C7 | AGENTS.md:5 (Test) | duplicate | The parenthesis restates the check.sh header. | Point to the header; keep "Fast lane: `--fast`". | medium | MINOR |
| C8 | AGENTS.md:12 (Platform) | duplicate | Same sentence as Purpose and kit hard rule 6 (identical in nomos and poros). | Optional shortening. No diff. | low | MINOR |

## Network calls in check.local.sh and tests

Identical to nomos and poros: `anax_stub.py build --check` reaches raw.githubusercontent.com once per lock (FAIL when there is no network and no cache); `--kit-install` reaches github.com; tests/ps/Test-ChrysosPrereqCheck.ps1 uses `https://usaf.dps.mil/sites/example` only as a string and says "Network: none". No call reaches a gov host. Missing pwsh or PSScriptAnalyzer: SKIP locally, FAIL when `CI` is set (AGENTS.md:6 says so for PSScriptAnalyzer only).

## Proposed diff (not applied)

```diff
--- a/.claude/skills/round/PROJECT.md
+++ b/.claude/skills/round/PROJECT.md
-# Round: Chrysos project notes
-
-These notes win over `.claude/skills/round/SKILL.md` for this project.
-
-## Rebuild the bundles after a source change
-
-- After you change a file that a bundle holds (`scripts/gov/*.ps1`, `schemas/lists/*.json`) or `scripts/paste_bundles.json`, run `python3 scripts/anax_stub.py build` in the same commit. The bundles in `paste/` are generated: never edit them by hand.
-- The build needs the locked Anax engine (`scripts/anax.lock.json`). When the engine cannot be fetched, say so in the pull request: `scripts/check.local.sh` ("bundles up to date") fails until the bundles are rebuilt.
-- A bundle on main never changes under the same revision: when a source change changes a bundle that is on main, raise its revision first (SKILL.md "Build a round bundle", step 4).
+# Round: Chrysos project notes
+
+- After you change `scripts/gov/*.ps1`, `schemas/lists/*.json` or `scripts/paste_bundles.json`, run `python3 scripts/anax_stub.py build` in the same commit.
+- The build needs the locked Anax engine (`scripts/anax.lock.json`). When it cannot be fetched, say so in the pull request: `scripts/check.local.sh` ("bundles up to date") fails until the bundles are rebuilt.
+- Chrysos has no revision tool yet, so skip SKILL.md step 4 until it has one.
--- a/AGENTS.md
+++ b/AGENTS.md
 ## Commands
 
-<!-- Fill in when the project has them. Give exact commands. -->
-- Build: `python3 scripts/build_app_html.py`, ...
+- Build (run `scripts/check.sh --kit-install` once first): `python3 scripts/build_app_html.py`, ... (rest unchanged)
-- Lint: `scripts/check.sh` (runs ruff, pylint, shellcheck, `scripts/nipr_guard.py`, and, through `scripts/check.local.sh`, PSScriptAnalyzer ...: SKIP when pwsh or the module is missing, FAIL in CI).
+- Lint: `scripts/check.sh` (runs ruff and `scripts/nipr_guard.py`; shellcheck findings are warnings only; through `scripts/check.local.sh`, PSScriptAnalyzer on `scripts/gov/*.ps1` and `tests/ps/*.ps1`: SKIP when pwsh or the module is missing, FAIL in CI).
 ## Project rules
 
-<!-- Add rules for this project below. Date each decision by the Administrator, for example "(the Administrator, 26-11-09)". -->
```

C1 is an "after unfreeze" candidate only for the kit half (kit round SKILL step 4 and the slot-table contract live in kit text); the chrysos-side line can change now. C3 and C4 are high confidence. C5 to C8 have no diff.
