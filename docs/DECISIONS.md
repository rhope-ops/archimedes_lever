# Decisions: archimedes_lever (kit)

The Administrator's decisions for the kit. Public. Agents read on demand, not at start: a row binds the task or thing it names, and only a line in `AGENTS.md` binds every session. Times are America/Chicago. Earlier pre-`kit-v1.0.0` history is preserved in git history (`v26.0.0` and earlier). Central log: `log/LOG.md` in `rhope-ops/logs` (`Project: kit`).

## Decisions

Newest first. "By" = the Administrator for a decision; "Agent" for a recommendation not yet approved.

<!-- approval-quote-exempt-from: Scope: the kit. Central log -->

| Date | Decision | By | Replaces |
|---|---|---|---|
| 2026-12-05 | Scope: the kit (`kit-v1.0.0`) and all fleet repos. Fleet standard (`T1`–`T7`, `D1`–`D5`) and 7-wave fleet overhaul (`DEC 1`–`DEC 25`): 9 hard rules + 9 defaults in `AGENTS.md`, `docs/standards/app-ui-standard.md` (USAF Light & Dark 1.3.0 only, `Button Style: Default | Icons`, aligned red `✕`, no dead clicks, WebBridge lifecycle, Two-Lock uninstall, Publisher `Rhope-Ops`), zero-AMSI `scripts/nipr_guard.py` (`AMSI_EXEMPT_DIRS = {"tests"}` only, zero `Add-Type`/DPI allowlist, runspace one-door helper, here-string/base64/Assembly::Load/NonPublic/CreateNoWindow/Hidden/`'Bypass'` checks), D4 deletions (`rule_ablation.py`, `.claude/rule-tests.md`, `rule-change`, `check_review_record.py`+workflow, `bloat_check.py`+test), `T7` CI minutes-cap fallback in `deliver.py`, `instructions-tone: office`, `code-header-dod: on` (`T3`), unified round skill, cached/`--fleet` sync with `kit-v1.0.0` tags, D5 cleanup, and one-time `26.0.0 -> 1.0.0` `release_guard.py` reset. | the Administrator: "APPROVED T1-T7 by the Administrator, 2026-12-05 12:59 CT" and "Execute the approved 7-wave fleet overhaul checklist on origin/main in rhope-ops/archimedes_lever" (2026-12-05) | `v26.0.0` 13+24 rule set, `engine/`/`paste/` AMSI exemptions, D4 retired scripts |
| 2026-12-04 | Scope: archimedes_lever. The repo is the Administrator's fleet repo, not a starter kit or a template: `scripts/bootstrap.sh`, blank templates, and template-repo flag stay removed. | the Administrator: "let's redesign the kit as i no longer want it to be a starter kit at all ... lets do all but #2" (2026-12-04) | Starter-kit template mode |
| 2026-12-04 | Scope: the kit and every kit-synced repo. Standing approval for round e-mail cleanup: after intake, move processed round e-mails and rhope-ops work notifications to Gmail trash and report the count. | the Administrator: "get everything done per your recommendations" (2026-12-04 14:41 CT) | Project-rule-only trashing |
| 2026-12-03 | Scope: the kit and private app repos (`kanon`, `ion`, `schima`, `archon`). `readme-scripts: <N> relative` mode in `scripts/readme_script_check.py` enforces relative repo-root `.txt` links in private repos (never `raw.githubusercontent.com`). | the Administrator: "ensure that future updates via rounds / normal pushes don't break what you just fixed" (2026-12-03) | `raw.githubusercontent.com`-only link check |
| 2026-11-30 | Scope: the kit. Central log `log/LOG.md` in `rhope-ops/logs` (`Project: kit`); local `docs/LOG.md` retired. | the Administrator (2026-11-30) | Local `docs/LOG.md` |
| 2026-11-19 | Scope: the kit. Fleet choices saved on the fleet page count as the Administrator's approval only after the applying session shows them in full and the Administrator confirms in their own message. | the Administrator (2026-11-19) | Implicit fleet-page approval |
