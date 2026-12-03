# Plan: account skills upgrade in the kit (2026-12-03)

Source: a cloud session that upgraded 10 account skills and added skill-quality, each tested with `claude plugin eval` (with-skill vs no-skill; 4 rounds; fresh-context reviews).

Decisions (the Administrator, 2026-12-03): kit now, fleet repos at the next kit-update wave; port the tested fixes into the kit skills `cleanroom` and `instructions` and keep kit-only rules; Gemini lists every copied skill.

Steps:
1. Replace 6 copies in docs/account-skills; add sme-perspective and skill-quality (commit 132f49f; role word "the Administrator" in commit a9a5aa5). Content check: pass.
2. GEMINI.md: list 8 account skills; skills pin = a9a5aa5; preferences pin unchanged. docs/FILES.md lists the new copies.
3. Port fixes into .claude/skills/cleanroom and .claude/skills/instructions (Role titles: "the Administrator").
4. Change note, decision row, full lane, fresh review, pull request. Merge: ask the Administrator first.

Open: the copies keep the account wording "the user" (74 lines), as the earlier copies did; the kit's "Role titles" rule says "the Administrator". The Administrator decides.
