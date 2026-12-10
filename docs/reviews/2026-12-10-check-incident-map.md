# Check to incident map (row 1d), 2026-12-10

Source: the `Prevents:` text in the header of each script in `scripts/` and `scripts/git-hooks/` on kit main, as of 2026-12-10. The Administrator chose this source on 2026-12-10, via the coordinator, because no incident list exists.

The "Prevents text" column is copied from the script header, joined to one line (up to 3 continuation lines; `check.sh` and `check_sh_test.sh` are cut after the first sentence). The "Incident" column is blank on purpose: the Administrator fills it in. A blank row is a question for the Administrator, not a removal. This PR removes no check.

Scope: 61 scripts with a `Prevents:` header. Out of scope: `scripts/nipr_guard.py` (NIPR). Partly about NIPR, so kept in: `scripts/build_app_html.py`, `scripts/check_app_playwright.py`, `scripts/fleet_guard.py`, `scripts/git-hooks/pre-commit`. 19 files have no `Prevents:` header and are not in the table (mostly `*_test.py`).

| Check | Prevents text | Incident |
|---|---|---|
| `scripts/ag_setup.sh` | an Antigravity session that misses the repo skills or a check tool, or pushes with no name list. | |
| `scripts/anax_stub.py` | App repos running unverified engine downloads or duplicating bootstrap fetchers. | |
| `scripts/build_app_html.py` | Hand-edited HTML drift, duplicated 1,000+ LOC shell boilerplate, base64 URIs (NIPR-5), and broken theme/tutorial/button styling across Rhope-Ops desktop WebUIs. | |
| `scripts/build_site.py` | the site page and the README state the same fact in two hand-written copies that drift apart, so the page shows a stale or wrong fact | |
| `scripts/build_teams_card.py` | internal repo/dev leaks in Teams announcements, lowercase script paths, raw table syntax breaking Teams channel posts, and drifting onboarding instructions across the DoD365 fleet. | |
| `scripts/check.sh` | a change that reaches main or a pull request with a check not run, or a check that fails and is not seen. | |
| `scripts/check_app_layout.py` | cramped, misaligned and uneven screens coming back after the fleet layout rework (2026-12-09). | |
| `scripts/check_app_layout_probe.js` | horizontal overflow, uneven rows of controls, row buttons of unequal width, table text off the button centre line, inputs without a visible label, two primary buttons on one screen, and High Contrast (forced colors) states that lose their shape (selected rows, switches, progress bars). | |
| `scripts/check_app_playwright.py` | JS/CSS layout regressions, Sun+Moon double icon bugs, missing 128px tutorial hero, focus-trap escapes, outbound non-local requests (NIPR air-gap breach), and overflowing long pub-title/email/error strings (G10). | |
| `scripts/check_app_playwright_probe.js` | JS/CSS visual regressions, contrast defects, missing tutorial hero, and text-overflow clipping. | |
| `scripts/check_app_ui.py` | recurring UX/UI drift (duplicate buttons, emoji buttons, shortcut labels, floating X, tiny tutorial logos, missing deploy entries, stale round links, or skipped E2E steps) across current and future Rhope-Ops apps. | |
| `scripts/check_blocks.py` | .claude/settings.json lacks a deny rule for a destructive git command or a protected file read, or a template placeholder stays in a project | |
| `scripts/check_content.py` | a secret or personal datum (email, phone, ID number, key, listed name or term) reaches a commit, a push or an outgoing tool call | |
| `scripts/check_content_scan.py` | a secret or personal datum in a text, a file or a commit goes unseen, or a broken project finder falls back to no check | |
| `scripts/check_fleet_reuse.py` | Downstream repos hand-rolling app HTML without app/src manifests, duplicating JS ZIP/CRC32 code, forking HttpListener/ZipArchive/PII maskers in PowerShell, or keeping legacy bundler forks. | |
| `scripts/check_instructions.py` | a step that a person follows has too many actions, a vague word, a pointer or a filler cue, so the reader cannot do it right the first time | |
| `scripts/check_lock.py` | a kit-owned file is changed inside a project without the Administrator, or a project runs a kit version that no one can name | |
| `scripts/check_settings.py` | a `.check` code, audit or security setting is misread, so a cap or an adopted rule differs from what the Administrator set | |
| `scripts/check_sh_test.sh` | a change to check.sh that breaks a lane, the stamp, the SKIP lines, the shards or the package mode without a failing test | |
| `scripts/checkin_clones.sh` | a session that works on several repos (project folder = a parent of the clones) starts with no push check in the clones, because scripts/session_checkin.sh ran only in the project folder; and a session with no name denylist pushes with the name check off (the Administrator, 26-12-08: option A). | |
| `scripts/code_standard.py` | code without a header, function comment, size limit or safety label is added, so the code grows hard to read and edit | |
| `scripts/deliver.py` | an agent types the same delivery commands by hand in every session (deliver steps 0, 1, 5-6), which costs tokens, and a merge without a "Review:" or "Hand steps:" line in the pull request text; and a minutes-cap stall that blocks a merge because Actions cannot post the required status (T7 fallback, docs/plans/2026-12-05-fleet-standard-text.md) | |
| `scripts/drift.py` | a project's AGENTS.md sections drift from the kit baseline without anyone seeing it | |
| `scripts/first_use_check.py` | work that starts in a repo that still has template placeholders, or with no name denylist (so every push is blocked), and a resumed session that starts a new plan review. | |
| `scripts/fleet_guard.py` | a PowerShell file or paste without the marking header, with non-ASCII bytes that PS 5.1 misreads, with a NIPR banned pattern, or that PS 5.1 cannot parse; a lesson with no named check | |
| `scripts/fleet_harvest.py` | a project's handoff or DECISIONS row in the fleet format cannot be read, so the fleet page shows a missing or wrong status for it | |
| `scripts/fulcrum_palette.py` | the design colours drift: a role names an unknown colour, a pair fails its contrast minimum, or the CSS is stale against the JSON | |
| `scripts/git-hooks/pre-commit` | a commit that adds a PowerShell file or paste without the header, with non-ASCII bytes, with a NIPR banned pattern or with a PS 5.1 parse error | |
| `scripts/kit_config.py` | a script holds its own copy of the kit repo or fleet page address, so a change of address leaves a stale one | |
| `scripts/kit_package.py` | a check that runs a kit script copy other than the one the lock names (an old or edited package, or a project copy left behind) | |
| `scripts/log_check.py` | a project log or a DECISIONS row is malformed or its approval quote is missing, so the story record is wrong or an approval is not shown | |
| `scripts/marks.py` | a generated mark that the maker would overwrite, e.g. the delta ring reverting to 90 arcs (--check, run by scripts/check.sh "generated marks"). | |
| `scripts/merge_rows.py` | a merge conflict in a shared table that every parallel session edits at the top, and the silent return of a row that a branch edited (what git's `union` merge does) | |
| `scripts/merge_rows_test.py` | a merge driver that conflicts on two top-row additions, brings back an edited row, or that git never calls | |
| `scripts/move_kit_pins.py` | an app that keeps an old patch pin after a sync, so the kit workflow pins check fails (kit v1.14.0 fleet test). | |
| `scripts/new_app.py` | New app repos starting with duplicated HTML/WebBridge/bundler boilerplate or failing fleet gates. | |
| `scripts/pr_guard.py` | a pull request too large to review well, or one with no stated acceptance criteria | |
| `scripts/preview_guard.py` | a UI preview sent to the Administrator as a text file, which cannot show the design | |
| `scripts/preview_guard_test.py` | a guard that blocks a report it should allow, or lets a text render of a screen go as a preview | |
| `scripts/readme_script_check.py` | a README that lists old scripts, or a current round that only go.md links (2026-12-01: ion README had 4 .txt links and the current round was linked only from go.md; schima had 3); a script block in other words than Kanon's (2026-12-01: ion, schima and archon each had their own wording, and the Administrator asked for the same block more than once). | |
| `scripts/release_guard.py` | two sessions in parallel that pick the same version (2026-12-01: PR 299 took 23.0.0 while another branch also planned 23.0.0 and had to move to 24.0.0 in a 14-file merge conflict). | |
| `scripts/schima_stub.py` | App repos forking Flow XML/ZIP packagers or running unverified packager downloads. | |
| `scripts/session_checkin.sh` | a session starts with the git hooks path unset, a stale origin/main, or an unseen kit, denylist or audit notice, so a guard is off Self-test of the hooks-path setup (temporary repos, no network): bash scripts/session_checkin.sh --test | |
| `scripts/shell_lists_test.py` | a shell change that breaks list states, view memory, CSV formula guard, bulk confirm or diagnostics scrubbing, and a non-ASCII byte in a shell file (apps build their HTML and pastes from it; the fleet guard FG-ASCII refuses it). | |
| `scripts/skill_slice_guard.py` | a skill read in shell slices that miss steps, because the full file is never loaded | |
| `scripts/skill_slice_guard_test.py` | a guard that blocks a command it should allow, or allows a slice of a SKILL.md it should block | |
| `scripts/skill_use.py` | a skill that no session loads stays in the kit and costs tokens in every session, because nothing else records skill loads | |
| `scripts/stage_teams_bundles.py` | Manual per-repo file copying or unverified SHA-256 bundles reaching Publish-AnaxUpdate.ps1 -ManifestPath. | |
| `scripts/stop_check.py` | a turn ends with uncommitted or unpushed work, so the work is lost when the session or its clone is gone | |
| `scripts/sync_baseline.py` | a project that drifts from the kit: an old copy of a kit file, a missing kit lock, and a docs/DECISIONS.md with no approval-quote marker (so the T6 check would read every old row). | |
| `scripts/sync_fleet.sh` | a session per app per release doing the sync, pin and relock by hand (133 such PRs, 2026-12-06 to 12-10). | |
| `scripts/sync_merge.py` | a sync replaces a project's own settings, log table or ignore lines instead of adding the kit's part, so project content is lost | |
| `scripts/synced_hooks_test.py` | a kit hook that depends on a kit-only file blocks or breaks every tool call in a synced project | |
| `scripts/tile_check.py` | a repo keeps an old or retired app tile and nobody sees it (2026-12-01: six Brand zips and five repos had the 30 Nov tiles; docs/reviews/2026-12-01-app-tile-audit.md). | |
| `scripts/timeline.py` | story events (decisions, misses, lessons) that stay hidden in a long Markdown log table that no one reads | |
| `scripts/token_log.py` | token use and cost per session that no one can see (no log, or a log lost with the container) | |
| `scripts/ui_shots.py` | a UI change merged without a before/after view, or a screenshot taken of a page that reaches the network | |
| `scripts/usaf_palette.py` | the app colours drift: a theme misses a name, a value is not a colour, a pair fails its contrast minimum, the CSS is stale against the JSON, or an app CSS/HTML file uses fulcrum tokens (docs/standards/app-ui-standard.md) | |
| `scripts/worker_guard.py` | a worker or reviewer subagent that pushes to main, force-pushes, rewrites history or deletes a branch by mistake. | |
| `scripts/workflow_pins.py` | a caller template pinned at another tag than kit_tag, or one that passes an input the pinned workflow lacks | |
| `scripts/writer_check.sh` | two agents write the same repo or the same files at once, and one overwrites or conflicts with the other | |

Files with no `Prevents:` header: `scripts/build_teams_card_test.py`, `scripts/check_content_test.py`, `scripts/check_instructions_test.py`, `scripts/check_lock_cli_test.py`, `scripts/check_settings_test.py`, `scripts/code_standard_test.py`, `scripts/deliver_test.py`, `scripts/drift_cli_test.py`, `scripts/drift_test.py`, `scripts/fleet_guard_test.py`, `scripts/fleet_harvest_test.py`, `scripts/fleet_test.sh`, `scripts/git-hooks/pre-push`, `scripts/kit`, `scripts/release_guard_test.py`, `scripts/shell_lists_test.js`, `scripts/social_preview.py`, `scripts/sync_test.py`, `scripts/token_log_test.py`.
