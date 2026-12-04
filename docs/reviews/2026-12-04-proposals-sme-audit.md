# SME audit: why sessions do not propose better ways of working

Date: 2026-12-04 (America/Chicago) · Auditor: Claude (one session, self-audit; no independent review yet)

## 1. Mode, inputs, evidence

Mode: full. The target has many parts that interact (AGENTS.md, 13 repo skills, 1 agent, 5 user-level skills, the Administrator's account preferences).

- Lens: systems, product/UX (the Administrator as user), domain (agent workflow design), handover.
- Scope: this repo's AGENTS.md and `.claude/skills/`, the `reviewer` agent, the user-level skills `skill-quality`, `deeper-version`, `turn-summary`, `spec`, `sme-perspective`, and the account preferences as this session sees them.
- Posture: dual-mode.
- Deliverable: this report + Decision Sheet.

Question: a session asked to examine the skills did not propose that long prose procedures (for example `deliver`) should become scripts. Why, and how does the Administrator get proposals like that every time?

Evidence read:

| Source | How read |
|---|---|
| AGENTS.md | full |
| `.claude/skills/audit/SKILL.md`, `rule-change/SKILL.md`, `.claude/agents/reviewer.md` | full |
| `.claude/skills/deliver/SKILL.md` | numbered steps and every line with "script" or "Suggest" (grep) |
| Other 10 repo skills | line counts only (1,002 lines for all 13) |
| User-level `skill-quality`, `deeper-version`, `turn-summary`, `spec` | full (`spec` to its output contract) |
| `docs/reviews/2026-11-26-faster-fixes-plan.md`, `docs/reviews/2026-11-26-rule-tests.md`, `docs/LOG.md` row 84, `docs/DECISIONS.md` 2026-11-26 row | grep hits |
| The earlier "Skill quality audit" session (2026-12-02) | session record only (effort level, repos). Its first prompt was not read: the event list returns newest first and the start is many pages back. |

Commands:

| Command | Result |
|---|---|
| `python3 scripts/bloat_check.py --rules` | RULES PASS; 34 rule bullets (WARN: guide 28); session load ~4,426 tokens (cap 5,500) |
| `ls scripts` | 59 entries; no deliver or handoff script |
| `grep -n "argparse\|def main" scripts/*.py` | 34 of 50 `.py` files are CLIs |
| `grep -n -i "script\|suggest" .claude/skills/deliver/SKILL.md` | no "Suggest" line; every "script" hit names a check script |

## 2. Severity rules

- **BLOCKER:** causes data loss, a security or privacy breach, or wrong results in normal use; or makes handover impossible. Fix before release.
- **MAJOR:** fails under a realistic but less common case, or costs the owner real work each time. Fix soon.
- **MINOR:** small risk or friction. Fix when nearby.
- **OPPORTUNITY:** not a defect; a cheaper or better way.

## 3. Findings (Confirmed)

| # | Severity | Subsystem | Evidence | Fix |
|---|---|---|---|---|
| 1 | MAJOR | Rule routing | `rule-change/SKILL.md:10-14` "Where it belongs" offers: a hook/check/test, a skill, a project rule, a preference, a decision. It has no "a script that a skill calls". AGENTS.md:58 says "procedures become skills". So the system's own map sends every procedure to prose. | Add a tier between 1 and 2: "Its steps are the same each time: a script in `scripts/`; the skill calls it and keeps only the judgment steps." Change AGENTS.md:58 to "procedures become skills; their fixed steps become scripts". |
| 2 | MAJOR | Trigger placement | The only rule that asks for a script is `audit/SKILL.md:49` ("When it runs a 2nd time, propose a script for it under Suggest"). `audit` loads on a slow run, a baseline, AUDIT DUE or a release (its description, line 3), not on a delivery. `deliver/SKILL.md` has no Suggest trigger (grep). Phase times were reported since 2026-11-26 (`rule-tests.md` rows 37-38), and no deliver script exists in `scripts/`. | Move the trigger to `deliver` step 8: "If this delivery ran a step by hand that the last delivery also ran by hand, add a Suggest item for a script." |
| 3 | MAJOR | Skill review bar | `skill-quality/SKILL.md:18-24`: the 7 points check the description, when-it-pays, gates, output contract, tests, portability and length. No point asks whether a step belongs in code. A review against this bar passes a correct prose procedure of 20+ steps. | Add point 8, "Medium": "Each step that gives the same result every time is a script call, not prose. List each step that fails." Add an eval case: a skill with 10 fixed shell steps; the grader checks for a script proposal. |
| 4 | MAJOR | Proposal gates | Each gate is reasonable; together they suppress unasked ideas: `rule-change/SKILL.md:25` (Suggest only after a correction, a repeat or a measured cost; "A review finding alone is not a reason"); `:24` and `turn-summary` (at most 3); `deeper-version` and `spec` ("Not unasked"); `audit/SKILL.md:53` (full audit "only when the Administrator asks"); the preference "Do what I asked, to its done criteria, and no more". The preference GAP line asks only for "common practices or standards the work lacks", which points to checklists, not redesign. | Add one required slot to reviews of skills, rules and workflows (not to every turn): "Redesign: at least 1 item (remove, merge, or move to code), or 'none' with the reason". A required slot is checkable; a permission is not. |
| 5 | MINOR | Audit scope | `audit/SKILL.md:125` item 10 "steps a person repeats by hand that a script could do": agent-run steps are not named. | Change to "steps a person or an agent repeats". |
| 6 | OPPORTUNITY | `deliver` CLI | A script for the fixed steps of `deliver` (steps 0-8) saves tokens and API calls and makes each delivery the same. It does not cut most of the lead time: push+checks 41%, fix 29%, review 20%, start/skill loads/handoff under 4% (`faster-fixes-plan.md:12`, `LOG.md` row 84). This session's earlier recommendation did not check this. | Pilot only after finding 2 is fixed; measure tokens and tool calls over 3 deliveries before and after. |

## 4. Not reproduced and unverified

- **Not reproduced:** "`deliver` has 21 steps" (this session's earlier claim). The file has 21 numbered lines in 4 lists; the main path is steps 0-8 (9 steps), plus the small-change path, brand steps and release steps.
- **[Unverified]** The earlier session used `skill-quality` as its bar and so did not look for medium changes. Settles it: that session's first prompt and its skill calls. That session ran at effort "medium" (session record).
- **[Unverified]** "60% fewer tokens" (the post the Administrator quoted). Settles it: tokens per delivery before and after a pilot (`scripts/token_log.py`).
- **[Unverified]** No session ever proposed a deliver script. Suggest lines live in chat and pull-request text, which `docs/` does not hold. Settles it: a search of pull-request bodies for "Suggest" and "script".

## 5. Unconstrained challenge

- **Assumption: "if asked to examine, Claude will propose."** (Attacks finding 3.) A model grades against the rubric it is given. "Examine my skills" plus a loaded 7-point bar gives a 7-point grade. Redesign needs its own question ("which steps would a senior engineer delete or replace with code?") and its own output slot.
- **Over-investment in limits on proposals, under-investment in making them.** (Attacks finding 4.) 34 rule bullets (guide 28) and several skills govern when, how many and in what form a proposal may appear; no skill generates them.
- **Cheaper than any rule: find script candidates from data.** (Attacks finding 2.) `scripts/skill_use.py` already reads saved session events and counts calls. Extend it to print Bash command sequences that repeat in 3 or more sessions. A repeated sequence is a script candidate by count, not by model initiative.
- **Blank-sheet review on a schedule.** (Attacks `audit/SKILL.md:53`.) Run this skill in blank-sheet posture against the kit after each kit release, as the fleet audit already runs at each release.

## 6. Quality of life

- The Administrator: proposals arrive without the Administrator having to know what to ask for.
- Maintainer: fewer prose steps to keep in sync with scripts; a script fails loudly, a skipped prose step does not.

## 7. Remediation plan

| Wave | Change (kit repo, then sync) | Exit check |
|---|---|---|
| 1 | Findings 1, 2, 5: `rule-change` tier, `deliver` step 8 trigger, `audit` item 10, AGENTS.md:58 | `bloat_check.py --rules` passes; the rule-conflict record exists; a fresh agent given only `deliver` and the new `rule-change` proposes a script, and without the change does not |
| 2 | Finding 3: `skill-quality` point 8 and its eval case | `claude plugin eval` with and without the change: the new grader fails in the no-skill arm and passes with it |
| 3 | Finding 4: the "Redesign" slot in skill and workflow reviews | Re-run the earlier skill audit prompt; the reply has a Redesign slot with at least 1 item |
| 4 | Section 5: repeated-sequence report in `skill_use.py` | On the last 10 kit sessions it prints the delivery sequence as a candidate |
| 5 | Finding 6: `deliver` script pilot | Tokens and tool calls for 3 deliveries before and after |

## 8. Decision Sheet

1. Add the "script" tier to `rule-change` and AGENTS.md:58? **A. Yes, in the kit (Recommended)** · B. No.
2. Add point 8 "Medium" to `skill-quality`? **A. Yes, with an eval case (Recommended)** · B. Rule only, no eval · C. No.
3. How to get redesign ideas? **A. Required Redesign slot in skill/workflow reviews only (Recommended)** · B. Relax the Suggest gate for all turns · C. No change.
4. Build the repeated-sequence report? **A. Yes, before the deliver script (Recommended)** · B. Skip; build the deliver script now.
5. `deliver` script? **A. Pilot after waves 1 and 4 (Recommended)** · B. Now · C. No.
6. Confirm the cause? **A. Paste the earlier session's first prompt so the cause can be checked (Recommended)** · B. Accept as unverified.

## 9. Verdict

**Go.** No blockers: the current setup is safe to keep using. Fix findings 1-4 in one kit change.
