# Rule conflict check: Work claim and behind-main step (2026-12-04)

Changed lines: AGENTS.md default "Work claim" (new) and "Batch delivery" (removed "ask foreseeable questions upfront"; the account preferences keep it); deliver skill step 5 (update-branch, then auto-merge); `.agents/rules/git-and-prs.md` pointers; rule-change skill step 8. The Administrator asked for these in their own message (project thread, 2026-12-04 09:01 CT, "implement 1-8").

Step 1 of "Steps": no other AGENTS.md line or DECISIONS row covers claiming work. Deliver step 5 "Coordinate" (message the other session when two pull requests share files) is later in the work and agrees.

Reviewer: fresh `reviewer` subagent, Sonnet (one tier below the author: the Administrator is near the usage limit). One round. MAJOR 3, fixed before merge:
1. Auto-merge after an update could merge a head that check.sh and the review did not see. Fix: auto-merge only after a clean merge of the base, else after step 4 on the new head; steps 6-8 still follow.
2. The Gemini file had a second copy of the text with no ruleset condition and no fallback. Fix: it points to AGENTS.md and the deliver skill; deliver says "auto-merge off in the repo: merge when green".
3. The claim issue is a GitHub write. Fix: the line says it is part of the approved work, no question (an issue is closed in one click).

MINOR (recorded, no change): the open pull request list appears in both Work claim and deliver step 5 (different times); a repo with issues off has no claim path (none of the 7 repos has issues off).

Rule test (scripts/rule_ablation.py, subject Sonnet, judge Sonnet, 2026-12-04): A-claim with 2/3, without 0/3. Golden G-behind with 0/3 (the session merged main into the branch but stopped to ask instead of merging; baseline for later runs).

rule-conflict-check: a3f03022c778
