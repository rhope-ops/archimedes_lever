# Rule conflict check: fewer decision stops (2026-12-04)

- Changed lines (AGENTS.md defaults): "Decisions", "Fresh review", "Lean instructions". Full list: `python3 scripts/bloat_check.py --rules`.
- Reviewer: a fresh `reviewer` subagent, given the diff and the brief of `.claude/skills/rule-change/SKILL.md` "Conflict check" step 1.

Result: 2 MAJOR, 3 MINOR. All fixed on this branch:
- MAJOR 1: PREFERENCES.md stop list asked before every merge to the default branch, against the merge lanes (the Administrator, 2026-11-18). Fixed: "a merge that the repo's rules (or my Git rules) send to me".
- MAJOR 2: Engineering scope "do not ask a question" against the stop list that still named the Engineering scope stops. Fixed: "For the Engineering scope stops: stop and report, with no question."
- MINOR: "Assumptions ... ask on low ones" was not in the "Decisions" ask list. Fixed: "a low-confidence assumption" added.
- MINOR: reviewer scope and `Friction:` had no test result. Fixed: marked untested, with test prompts, in the test record.
- MINOR: no conflict record. Fixed: this file.
- Re-review (fresh `reviewer`): 2 MAJOR, 1 MINOR. "Decisions" had put back "only" (dropped 2026-12-01) and dropped "content" with no decision row: "only" removed again, row added. The account stop list had lost "a cost" and "a security or privacy risk": both added. The change note now lists the low-confidence assumption.
- Checked and OK: "Decisions" against the hard rule "The Administrator's approval" (it points to that rule); no line refers to the held size gate.

rule-conflict-check: 1b026fc35d70
