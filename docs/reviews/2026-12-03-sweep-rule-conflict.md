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

## Second check: hard-rule texts K4 and KIT-13 (the Administrator: "proceed with #2", 2026-12-03)

- Changed lines: the 4 DoD hard rules ("IMMUTABLE NIPR code safety", "Data boundary", "No reconnaissance", "Gov platform") gain the clause "(a line of its own, or set by a preset such as `preset: dod`)"; "Role titles" drops the DoD examples. The two "Defaults" lines above are unchanged since the first check. Full list: `python3 scripts/bloat_check.py --rules`.
- Reviewer: a fresh reviewer subagent on the same model tier, given only the changed lines, the whole AGENTS.md, docs/DECISIONS.md and the brief of `.claude/skills/rule-change/SKILL.md` "Conflict check" step 1.

Findings:

- MAJOR C1: "IMMUTABLE NIPR code safety (cannot be changed)" says the line never changes, while "Rule text" says a hard rule or a "(cannot be changed)" rule changes when the Administrator approves its exact text; this change edits that line. Fix options: drop "IMMUTABLE"/"(cannot be changed)" and let "Rule text" govern, or add to "Rule text" that an IMMUTABLE line changes only in its scope, with approved text. Goes to the Administrator before the merge.
- MINOR O1: the scope clause is repeated in 4 lines; define "DoD repo" once.
- MINOR O2: "Handoff" says "DoD/NIPR repos", a term the hard rules do not define.
- MINOR O3: "Data boundary" repeats part of "Secrets and personal data" (names, e-mails, IDs) and has an exception that the other does not name.
- MINOR D1: the 2026-12-03 "proceed with #2" row changes a line that says it cannot be changed (same as C1).
- MINOR D2: the new allow `Bash(scripts/session_checkin.sh*)` does not match the form "Start of session" tells agents to run (`bash scripts/session_checkin.sh`); that form is already allowed by the existing `Bash(bash scripts/session_checkin.sh*)`, so no prompt follows.
- MINOR D3: rows 2026-11-23 and 2026-11-25 set "the Maintainer" as the role word; no row records the move to "the Administrator".
- MINOR D4: row 2026-11-18 says the SessionStart hook prints only RESUMED on resume or compact, so the first-use check output may not show then.

MINOR findings are recorded and do not change rule text again (`.claude/skills/rule-change/SKILL.md` step 3).

rule-conflict-check: 73805c2a9937
