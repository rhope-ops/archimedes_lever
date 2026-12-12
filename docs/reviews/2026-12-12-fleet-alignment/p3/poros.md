# Prompt audit: poros (own layer)

Scope: snapshot `/tmp/claude-0/s/867911002025/scratchpad/p3/poros` (main; kit lock 1.7.1, mode cached; frozen). Target: current Claude model. Same method as kanon.md. Nothing edited or run. AGENTS.md and `.claude/` are guard files: each edit needs the Administrator's request. "after unfreeze" = needs a kit sync first.

Own layer found: AGENTS.md "Commands" and "Project rules", docs/SPEC.md (starter spec; no Project rule points to it), scripts/check.local.sh. No `.claude/skills/*/PROJECT.md`, no project skill or agent.

## Word counts

| File | Words | Loaded |
|---|---|---|
| CLAUDE.md | 1 | always |
| AGENTS.md (whole) | 1291 | always |
| AGENTS.md own part (Commands 77 + Project rules 71) | 148 | always |
| docs/SPEC.md | 270 | on demand |

Shouting scan: none.

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| P1 | AGENTS.md:6 (Lint) | claims a check that does not exist | Says scripts/check.sh runs `ruff`, `pylint`, `shellcheck`, `PSScriptAnalyzer`. check.sh has no pylint (grep: 0 hits; only the 2026-11-25 audit note names it). shellcheck findings are WARN only and never fail (check.sh header, 1c). PSScriptAnalyzer runs in check.local.sh, not check.sh. An agent reports "lint passed, incl. pylint" and is wrong. | Name only what runs (diff). | high | MINOR |
| P2 | AGENTS.md:3,11 | leftover scaffold | Two HTML comments ("Fill in when the project has them...", "Add rules for this project below...") load every session and tell the agent to fill in sections that are filled. | Delete both lines. | high | MINOR |
| P3 | AGENTS.md:7 (Production data) | duplicate | Restates hard rule 4 and the kit wording "treat every target as production". The only own fact: SharePoint Lists, not provisioned yet. | `Production data: DoD365 SharePoint Lists, not provisioned yet (treat every data target as production).` | medium | MINOR |
| P4 | docs/SPEC.md:5,15,28 | stale / contradiction | The starter spec plans a "Windows PowerShell 5.1 WinForms desktop shell and/or self-contained offline HTML UI". AGENTS.md Purpose and Project rule "Platform" fix the platform as a self-contained HTML UI plus a PowerShell 5.1 WebBridge, delivered through Anax. An agent that reads SPEC.md first may build a WinForms desk. (Poros-WebBridge.ps1 is the only app script in scripts/gov.) | Align the three lines with the Platform rule; the Administrator approves content. | medium | MINOR |
| P5 | AGENTS.md:4 (Build) | missing precondition | `build_app_html.py` and `build_teams_card.py` are kit scripts that the repo does not track (cached mode); no hint that `scripts/check.sh --kit-install` must run first. | Add "(run `scripts/check.sh --kit-install` once first)". | medium | MINOR |
| P6 | AGENTS.md:5 (Test) | duplicate | The parenthesis lists check.sh contents, which the header of scripts/check.sh owns and which will drift. | Point to the header. | medium | MINOR |
| P7 | AGENTS.md:12 (Platform) | duplicate | Same sentence as the Purpose line and kit hard rule 6 (identical in nomos and chrysos). | Optional shortening. No diff. | low | MINOR |

## Network calls in check.local.sh and tests

Identical to nomos: `anax_stub.py build --check` reaches raw.githubusercontent.com once per lock (FAIL, not SKIP, when there is no network and no cache); `--kit-install` reaches github.com; tests/ps/Test-PorosPrereqCheck.ps1 uses `https://usaf.dps.mil/sites/example` only as a string for the slug match and states "Network: none". No call reaches a gov host; no step is meant to skip off a gov device. Missing pwsh or PSScriptAnalyzer is SKIP locally and FAIL when `CI` is set.

## Proposed diff (not applied)

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
 ## Commands
 
-<!-- Fill in when the project has them. Give exact commands. -->
-- Build: `python3 scripts/build_app_html.py`, `python3 scripts/anax_stub.py build`, and `python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md` (use `--check` to verify HTML/bundles/card).
-- Test: `scripts/check.sh` (kit checks, personal-data scan, NIPR guard, and `scripts/check.local.sh`).
-- Lint: `scripts/check.sh` (includes `ruff`, `pylint`, `shellcheck`, `PSScriptAnalyzer`, and `scripts/nipr_guard.py`).
-- Production data: DoD365 SharePoint Lists (not provisioned yet; agents treat every data target as production and keep all government data inside DoD365).
+- Build (run `scripts/check.sh --kit-install` once first): `python3 scripts/build_app_html.py`, `python3 scripts/anax_stub.py build`, and `python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md` (use `--check` to verify HTML/bundles/card).
+- Test: `scripts/check.sh` (full lane) or `--fast`; what each runs: the header of `scripts/check.sh`. Project tests: `scripts/check.local.sh`.
+- Lint: `scripts/check.sh` runs `ruff` and `scripts/nipr_guard.py`; `shellcheck` findings are warnings only; PSScriptAnalyzer 1.23.0 runs in `scripts/check.local.sh` (SKIP when pwsh or the module is missing, FAIL when `CI` is set).
+- Production data: DoD365 SharePoint Lists, not provisioned yet (treat every data target as production).
 
 ## Project rules
 
-<!-- Add rules for this project below. Date each decision by the Administrator, for example "(the Administrator, 26-11-09)". -->
 - **Platform (the Administrator, 26-12-01):** ... (unchanged)
```

P1 and P2 are high confidence; P3, P5, P6 ride on the same lines. P4 has no diff. Nothing here is marked "after unfreeze".
