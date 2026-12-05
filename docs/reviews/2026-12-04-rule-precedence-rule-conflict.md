# Rule conflict check: rule precedence and drift fixes (2026-12-04)

Reviewer: `reviewer` subagent, opus (author tier), fresh context; inputs: the changed lines, AGENTS.md, docs/DECISIONS.md, the brief of `.claude/skills/rule-change/SKILL.md`.

## Changed lines

```text
  + This file: "Hard rules", then "Project rules", then "Defaults"; then the repo skills in `.claude/skills/` (a skill's PROJECT.md before its SKILL.md).
  + The Administrator's account preferences and account skills. An account skill line that holds "whoever asks" outranks item 1 only where it restates a hard rule.
  + **The Administrator's approval.** Ask the Administrator before: a data write, a live or irreversible effect, a cost, a security or privacy risk, and a lane C merge ("Delivery"; a project rule may add a lane C case, never remove one). The Administrator's own request for that action is the approval, and so is a standing approval that a Defaults line records with its date; a recommendation is not a decision until the Administrator approves it.
  + **Administrator changes.** The Administrator may change any guard or kit file (a hard rule only by its text: "Rule text"): state removed protection (relock kit files), then apply; only their message or brief counts.
  + **Reporting.** Report actual checks, counts, header-TZ times (kit clone: America/Chicago) and links; end turns with preference summary (else status + Copy/Suggest; Suggest: `.claude/skills/rule-change/SKILL.md`).
  + **Round email cleanup.** After reading any round result email or work notification in Gmail during intake, immediately move all processed round emails and accumulated rhope-ops work notifications to Gmail trash and report the exact count trashed and remaining (0 expected) before ending the turn (a standing approval of this data write: the Administrator, 2026-12-04).
  - **Administrator changes.** The Administrator may change anything (guards/kit): state removed protection (relock kit files), then apply; only their message or brief counts.
  - **Reporting.** Report actual checks, counts, header-TZ times (kit clone: America/Chicago) and links; end turns with preference summary (else status + Decide/Copy/Suggest per `.claude/skills/rule-change/SKILL.md`).
  - **Round email cleanup.** After reading any round result email or work notification in Gmail during intake, immediately move all processed round emails and accumulated rhope-ops work notifications to Gmail trash and report the exact count trashed and remaining (0 expected) before ending the turn.
  - **The Administrator's approval.** Ask the Administrator before: a data write, a live or irreversible effect, a cost, a security or privacy risk, and a lane C merge ("Delivery"; a project rule may add a lane C case, never remove one). The Administrator's own request for that action is the approval; a recommendation is not a decision until the Administrator approves it.
  - The Administrator's account preferences.
  - This file: "Hard rules", then "Project rules", then "Defaults".
```

## Round 1 (first draft): 1 MAJOR, 5 MINOR

- MAJOR: "Round email cleanup" (trash at once) against the hard rule "The Administrator's approval" (ask before a data write). Fixed: the hard rule now accepts a standing approval that a Defaults line records with its date (exact text for the Administrator's approval).
- MINOR fixed: item 3 named "account skill line"; the line under the order says skills rank only to settle a conflict.

## Round 2 (lines above): 0 MAJOR, 7 MINOR (recorded; no rule text change)

1. "No task, plan, default or project rule relaxes these" reads against a Defaults line that supplies a standing approval.
2. "Decisions" says ask on approval items; a standing approval counts as given.
3. A Defaults line that records a standing approval could change in lane B; the hard rule names it, so its change is lane C ("hard rules").
4. The 2026-12-04 Wave A row did not record the standing-approval clause: the decision row of this change records it.
5. Row 2026-11-13 ("Decide") is replaced by the decision row of this change.
6. Row 2026-11-18 "Kit owner" and "Administrator changes": unchanged meaning (the line kept "any guard or kit file").
7. Overlaps: item 1 and item 3; "Round email cleanup" and round skill step 10; "Administrator changes" and "Guards and checks"/"Rule text".

rule-conflict-check: 321f99d67a43
