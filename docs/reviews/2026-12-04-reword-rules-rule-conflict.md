# Rule conflict check: 4 reworded defaults (2026-12-04)

Changed lines (AGENTS.md defaults; full text in the pull request): "Start of session", "Assumptions", "Delivery" (lane A part), "Unattended work". Reason: the rule subtraction test (docs/reviews/2026-12-04-rule-subtraction-tests.md) showed each old line failing with or without its text. The Administrator asked for the rewording (project thread, 2026-12-04 08:10 CT).

Reviewer: fresh `reviewer` subagent, Sonnet (one tier below the author: the Administrator was near the usage limit and the coordinator asked for Sonnet subagents). Two rounds; round 1 found that the new "Start of session" text dropped the kit-clone handoff file, fixed before round 2.

Round 2 findings: MAJOR 0, MINOR 3 (recorded, no text change):
1. "Start of session" no longer says "do what its output lines say" (docs/DECISIONS.md 2026-11-25 R1-R3) and drops the SessionStart hook sentence. "Caps and audit" still covers AUDIT DUE.
2. Lane A "merge when green, with no question" next to the hard rule "The Administrator's approval": a docs merge with a live effect still needs the question; the hard rule wins by the order of authority.
3. "Assumptions" and "Decisions" both say to ask on a low-confidence assumption (they agree).

rule-conflict-check: c90cba27e62b
