# Handoff: fleet standard execution (for Gemini Hydrogen)

Updated: 2026-12-05 12:59 CT by Claude. Branch: `claude/project-thread-48ys66`, PR #377 (docs only; merge as Lane A).

## Approved (the Administrator, 2026-12-05)

- Text T1-T7: [2026-12-05-fleet-standard-text.md](2026-12-05-fleet-standard-text.md) (approved 12:59 CT). Apply it exactly.
- Decisions D1-D5: [../reviews/2026-12-05-fleet-standard-merged.md](../reviews/2026-12-05-fleet-standard-merged.md).
- Other: Kanon -> 0.9.2, all other apps -> 0.9.0 (Ion is 2.0.1 now: check Anax has no version compare first); kit -> 1.0.0, tag `kit-v1.0.0` (`v1.0.0` exists). No constrained builds; add the T5 check only. "RADE" -> "Anax" everywhere. Future releases MINOR/PATCH only.

## Fleet

archimedes_lever (kit), anax, archon, ion, kanon, schima, nomos, poros, chrysos (last 3 nearly blank: bring up to kit). Not archimedes_plugins.

## Order

0. Wait: Wave 4 (v26 sync) finishes; the Administrator runs current rounds in ion, kanon, archon, schima; intake the results e-mails (round skill) and add defects to the fix list.
1. Kit PRs: T1/T2 AGENTS.md (Lane B); nipr_guard: drop engine/paste AMSI exemption, here-string + split-base64 + Assembly::Load checks, runspace one-door (Lane B); D4 deletions incl. deliver.py/check.sh edits + small skill-format check; T7 CI fallback + paths-ignore/concurrency; tone layer in check_instructions + instructions skill; usaf-only UI rule; cleanup (D5); kit-v tag support in drift/check_lock/kit_package; KIT_VERSION 1.0.0 + one-time release_guard reset.
2. Anax: runspace helper; T3 header + T5 CLM check in the build; rebuild bundles in the same release as the guard change.
3. Fleet PRs (8 repos): sync to kit-v1.0.0, VERSION file, T4 LICENSE in private apps, rules text, remove "Public repo" lines, apps move runspace calls to the helper, kit.config.json fleet list.
4. Next device round per app releases everything (one combined round; Ion first).

## Process

- Fresh Claude reviewer on each PR; the Administrator merges Lane B. Budget: $66 Gemini tokens total. Gemini env: "archimedes_lever (Gemini)"; models gemini-4-hydrogen (MEDIUM) for work, gemini-4-neon for review.
- Open item for the Administrator: turn off the admin bypass on the main ruleset in ion, archon, schima.
