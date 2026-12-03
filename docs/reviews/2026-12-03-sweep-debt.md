# Fleet debt: improvement sweep 2026-12-03 (kit pull request)

- Scope: the kit items K1, K2, K3, K5, K7, K8, K9 of `docs/reviews/2026-12-03-fleet-sweep-summary.md`.
- Measured: 2026-12-03, on the local clones of the 13 fleet repos (head of each clone at the sweep), with the scripts of this branch.

## What each change fails today, per repo

| Change | Fails today | Fix plan |
|---|---|---|
| AGENTS.md "Start of session" and "Reporting" (defaults) | Nothing: text only | Projects take the text at the next kit-update. |
| `scripts/nipr_guard.py` stricter forms (K2: iex at a pipeline end, `-ExecutionPolicy` prefixes, colon and quoted values, `InvokeCommand.InvokeScript`/`NewScriptBlock`, TLS `Tls` and 48/192/768, backtick-continued and splatted `Add-Type`, test exemption only under `tests/`, NIPR-6 marker `SECURITY-REVIEWER:`) | 0 findings in 36-3003.z, 65-601.z, anax, archon, ion, kanon, schima, sofos-source and spar (old guard 0, new guard 0 in each; `python3 scripts/nipr_guard.py --root <repo>`). A first draft of the iex pattern flagged 4 comment lines in ion paste files ("zero iex/ScriptBlock"); the final pattern needs a command boundary after iex and flags none. | None needed. A new NIPR-6 comment uses `# SECURITY-REVIEWER: <reason>` (the form every DoD repo uses today). |
| `scripts/check_blocks.py --settings`: the content-check matcher must match every outbound tool (K1, KIT-07) | All 11 projects with a `.claude/settings.json` (36-3003.z, 65-601.z, anax, archon, ion, kanon, no-more-beyond, schima, sofos-source, spar, transcription_assistant): 9 names missing (Workflow and 8 artifact tools) | The next kit-update syncs the kit's hook entries into `.claude/settings.json` (`scripts/sync_merge.py`); the check then passes. Until a project syncs, it has the old `check_blocks.py` too, so nothing fails early. |
| `scripts/check_blocks.py --test`: a hook whose kit script is missing exits 0 with a kit-install line (K3) | Self-test of this repo's settings only (the kit); 4 hook commands in 9 projects and 2 in no-more-beyond and transcription_assistant have the old form | Same kit-update sync of the hook entries. |
| `scripts/bloat_check.py`: GEMINI.md account-skills pin (K8) | Kit only (`is_kit`); passes on this branch | None. |
| `scripts/check_content_scan.py`: `.check` that `git show` cannot read at a ref reads as an unknown tier (K5) | Nothing on a readable repo; only a failed `git show` now fails closed | None. |
| AGENTS.md hard rules "IMMUTABLE NIPR code safety", "Data boundary", "No reconnaissance", "Gov platform": the `.check` setting may come from a preset such as `preset: dod` (K4, the Administrator: "proceed with #2") | Nothing: 8 repos (36-3003.z, 65-601.z, anax, archon, ion, kanon, schima, spar) use `preset: dod`, sofos-source uses `dod-security: on`; the scripts already read the preset, and `python3 scripts/nipr_guard.py --root <repo>` gives NIPR GUARD PASS in all 9 (2026-12-03, after the merges) | Projects take the text at the next kit-update. |
| AGENTS.md hard rule "Role titles" without the DoD examples (KIT-13) | Nothing: text only | Projects take the text at the next kit-update. |
| `.claude/settings.json`: 9 read-only allow rules (K6) | Nothing: an allow rule removes a prompt and fails no check (`scripts/check_blocks.py --settings` checks deny rules and hook matchers) | Projects take them at the next kit-update (`scripts/sync_merge.py`). |

debt-check: 73805c2a9937
