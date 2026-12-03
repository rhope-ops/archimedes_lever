# Rule conflict check: improvement sweep 2026-12-03 (kit items K3, K7)

- Scope: branch `claude/improvement-sweep-2026-12-03`, the kit pull request of the fleet improvement sweep (plan `docs/reviews/2026-12-03-fleet-improvement-sweep-plan.md`, approved by the Administrator, 2026-12-03; summary `docs/reviews/2026-12-03-fleet-sweep-summary.md`).
- Hard rules: 0 lines changed. Only two "Defaults" lines changed, so this is the short record of `.claude/skills/rule-change/SKILL.md` "Conflict check" step 4: the changed lines, the result of step 1 of "Steps", and the hash line.
- Author: the sweep session (Opus tier). No fresh reviewer ran for this short record (defaults only); the pull request gets its fresh review.

## Changed rule lines (`python3 scripts/bloat_check.py --rules`)

- Removed: `**Start of session.** Run \`python3 scripts/first_use_check.py\` and \`scripts/session_checkin.sh\`; report git status, read handoff, and check env docs before claiming a missing capability.`
- Added: `**Start of session.** Cached kit mode with a kit script missing: run \`scripts/check.sh --kit-install\` first. The SessionStart hook runs \`scripts/first_use_check.py\`; run \`bash scripts/session_checkin.sh\`, report git status, read handoff, and check env docs before claiming a missing capability.` (K3: ANX-07, KAN-06, ION-06, SCH-14, KIT-12; also the allowed command form of KIT-04.)
- Removed: `**Reporting.** Report actual checks, counts, header-TZ times and links; end turns with preference summary (else status + Decide/Copy/Suggest per \`.claude/skills/rule-change/SKILL.md\`).`
- Added: `**Reporting.** Report actual checks, counts, header-TZ times (kit clone: America/Chicago) and links; end turns with preference summary (else status + Decide/Copy/Suggest per \`.claude/skills/rule-change/SKILL.md\`).` (K7: KIT-06.)

## Step 1 (search of AGENTS.md and docs/DECISIONS.md)

- "Start of session": the 2026-11-18 decision row approved an earlier text of this rule; the new text keeps both start steps (the hook runs the first-use check; the agent runs the check-in) and adds the cached-mode install step that `docs/dev-setup.md` already gives. "Lean instructions" says a hook-enforced rule becomes a pointer: the new text follows it. GEMINI.md "Hooks and guardrails" keeps its own explicit first-use step (Antigravity runs no hooks) and got the same install clause. No conflict.
- "Reporting": the header line `- Time zone:` is a placeholder in the kit clone. GEMINI.md "Account preferences" already uses America/Chicago where that line is a placeholder, and the sweep summary uses it. The new clause gives the same zone; no header value or decision row says otherwise. No conflict.
- Result: 0 conflicts, 0 overlaps, 0 decision rows contradicted.

rule-conflict-check: b442ac858f98
