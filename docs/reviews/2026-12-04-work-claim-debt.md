# Fleet debt: Work claim and behind-main step (2026-12-04)

Changed lines: AGENTS.md "Work claim" and "Batch delivery"; deliver skill step 5.

What each change fails today in fleet repos: no check, cap or hook is new, so no repo fails a check. Each repo gets the text at its next kit sync. The labels `claimed:claude` and `claimed:gemini` do not exist in any repo yet; the issues API creates a missing label on first use. Auto-merge works only where a ruleset requires the `checks` check (the Administrator moved to GitHub Pro on 2026-12-04, so private repos can have one); elsewhere deliver merges when green.

debt-check: a3f03022c778
