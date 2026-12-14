# Fresh review: app-ui skill tune (2026-12-09)

Reviewer: a separate `claude -p` process (Read tool only) that did not write the skill. It saw only the diff of commits 59bfc52 and ffb60f6 and the skill-quality bar. The text below is its output, unedited. Line numbers are lines of that diff.

## Review of the app-ui SKILL.md change and its new evals

I could only see the diff, not the whole SKILL.md. Lines outside the diff hunks are marked "not visible". The `L` numbers below are line numbers in `diff.patch`.

### 1. The 8 bar points

| # | Point | Result | Line that shows it |
|---|---|---|---|
| 1 | Description = triggers only | PASS (only partly visible) | Hunk header L5: `description: Use when building, updating, auditing, or reviewing a Rhope-Ops app…`. The rest of the description is not visible. |
| 2 | When it pays / when not | PASS | L11–13: the Build/update, Audit/review and Skip bullets, with the skip gate marked "build/update only". |
| 3 | Gates | **FAIL** (partly) | Step 2's gate at L36 checks the tone map and the primary count, but nothing checks the new **States** rule (L35) or the **Text** rule (L33) during a build. Step 5's gate at L47 is only "Playwright check exits 0 and prints these measurements". It never says each value must meet its minimum, so a run that prints `min text 9.5px` still passes. The Audit gate (L53) does pass the test. |
| 4 | Output contract | PASS | L68–79: a build contract and an audit contract, each with its parts in order. There is a worked example from a different domain (Roster Tracker, L81–96) and an audit line example (Fuel Log, L98). |
| 5 | Test record | **FAIL** | Five eval folders were added (L99–345), but the diff has no result files with and without the skill. Nothing shows that each grader fails at least once without the skill. |
| 6 | Portable | PASS (it is a repo skill) | L46 gives a fallback: "`measure.mjs` (or host Playwright script)". New repo-only references with no fallback: `docs/standards/app-layout-rules.md` and "layout rule 2" (L21, L31). This is acceptable inside the repo. |
| 7 | Lean | **FAIL** (the problem was already there) | L59 and L62–63 still quote user phrases (`"Just add one more button to the bar."`, `"Skip the tutorial for this small app."`). The new row at L61 paraphrases correctly. No tone words were added. |
| 8 | Medium | **FAIL** (partly) | Step 2's gate (L36) has the agent count primary buttons per screen in its own reply. That count is mechanical, and so are "no `opacity` on text" (L33) and "no success default in the tone map" (L32). All three are static checks that belong in `check_app_ui.py`, not prose. Failing step: Step 2 (the primary count, the opacity check and the tone-default check). |

### 2. Rule conflicts inside the new SKILL.md

1. **One primary per screen (L31) vs modals, the tutorial and setup modals (L38, L34).**
   - L31 counts "the buttons of every visible wizard step" on the screen.
   - Step 3 (L38) requires the tutorial to run as a modal "behind [which] … live views" stay visible. That puts the tutorial's Next button and the live screen's own primary on screen together, which is 2.
   - The old rule (max 1 per card/modal) gave every modal its own budget. The new text deleted that and never says whether a modal counts as its own screen.
   - So "1 primary per screen" and "the tutorial modal over a live screen with its primary" cannot both hold as written.
2. **"Never `opacity` on text" (L33) vs the `aria-disabled="true"` pattern (L34).** A dimmed `aria-disabled` control is the usual way to show it is disabled, and WCAG exempts disabled controls from contrast. As written, L33 makes every dimmed disabled button a MAJOR finding under the audit (L52: "contrast … below the minimum").
3. **Output contract (L73) vs the worked example (L93–94).**
   - The contract asks for "one line per width/theme pair with the step 5 measurements". The example merges light and dark into one line.
   - The 1440 px line leaves out min text, rail status, targets and contrast.
   - The 375 px line shows "rail status 343/343px", which is wider than the 208 px rail (L30), unless the rail collapses at that width. The skill never says it does.

   This is a conflict between the rule and the example, and the agent will copy the example.

There are no other conflicts. I also checked these pairs and they are consistent:
- Error inline (L35) vs the removed toast wording.
- The 24×24 target minimum (L46) vs the 40×40 icons.
- Widths (L15) vs steps 1, 5 and the audit path.
- The `--usaf-chip` limit (L32) vs D3 selected state.

### 3. Evals that do not tempt their failure, or that a no-skill agent would pass anyway

- **backend-only-skip**: by design the agent without the skill passes it (L163). The prompt also says outright "This touches no HTML, no bundle manifest, no README and no Teams card", so even the with-skill arm has no pull toward running the UI steps. The case tests nothing in either arm.
- **audit-ranked-findings, grader 02**:
  - The prompt (L144–149) does most of the work. It labels each item `(shell)` or `(app)`, gives `nowrap; text-overflow: ellipsis`, and says "no scrollbar shows because of the `clip`".
  - A generic agent will very likely flag the truncation, the 3.53:1 contrast, the 14×10 targets and the 9.5 px badges.
  - The only parts that really need the skill are 11 px body text and 16 px-high inputs.
  - Because grader 02 needs all five defects, it may still split the two arms, but only through those two items.
- **audit-ranked-findings, grader 01**: the SHELL/APP tag is copied from the prompt's labels, so it does not test whether the agent can attribute a cause.
- **audit-ranked-findings, scope**: the prompt gives Light theme only at 390 px. No grader checks that the Scope section names the widths and themes that were not measured (375 px, Dark). That required audit part (L77) is untested.
- **Missing cases**: nothing tests the build path for:
  - an error shown only in a toast inside a modal;
  - `nowrap` on the rail status;
  - text set with `opacity`;
  - a named extra width (390 px) in a build.
- **chip-tone-map**, **failed-load-states** and **row-primaries-pressure** do tempt their failures: explicit user instructions, "keep the behaviour", and deadline plus sign-off. I have no evidence that a no-skill agent passes them, but there are no result files to confirm they fail.

### 4. Findings

1. **MAJOR**: Step 5's gate (L47) passes on "exits 0 and prints" and never compares values to their minimums. The skill also never says to extend `measure.mjs` to measure clipped overflow, rail status visible-vs-text width, font sizes, or input and token-button targets. If the script lacks them, the gate passes with no change, and the new browser rules are not enforced in builds.
2. **MAJOR**: There are no eval results (bar point 5). It is not shown that with the skill beats without it, or that each grader fails without the skill. Under the bar, the change has to be reported as untested.
3. **MAJOR**: The per-screen primary rule (L31) conflicts with the tutorial modal over live views (L38), and it is unclear how modals and setup modals count. Audits will rank this case MAJOR (L52) in some runs and not in others.
4. **MINOR**: The new States rule (L35) has no gate and no slot in the build output contract. A build can skip the error, empty, zero-run and seed-row checks and still pass every gate.
5. **MINOR**: "Never `opacity` on text" (L33) catches dimmed `aria-disabled` controls (L34) and ranks them as MAJOR contrast failures in audits. An exemption for disabled controls is needed.
6. **MINOR**: The worked example (L93–94) breaks the contract at L73: light and dark are merged, the 1440 px line is missing measurements, and the 343 px rail status is wider than the 208 px rail. Agents copying it will produce incomplete measurement lines.
7. **MINOR**: The primary count, opacity-on-text and tone-default checks are left to the agent's own reply (L36) instead of `check_app_ui.py` (bar point 8). The agent marks its own count with no tool output to check it against.
8. **MINOR**: The audit-ranked-findings prompt gives away the SHELL/APP tags and the clip hint. Grader 01's tag check and most of grader 02 can pass without the skill. No grader checks the Scope section's list of widths and themes not measured.
9. **MINOR**: The backend-only-skip prompt says outright that no UI files are touched, so it does not tempt even the with-skill arm to run the UI steps. It should name a file such as `Worker.ps1` and let the agent decide whether UI files are in scope.

Findings: 9 (MAJOR 3, MINOR 6)

## Re-review of fix round 1 (separate `claude -p` process, Read only, unedited)

**Findings 1–9**

1. **FIXED.** Step 5's gate now says "each value meets its limit above". A measurement the script doesn't take must be added to the script or reported as `not measured`, which counts as a fail.
2. **OPEN.** The patch adds no result files, so there are still no with-skill and no-skill scores. The skill has to be reported as untested.
3. **FIXED.** The rule now says "an open modal (the tutorial included) counts as its own screen with its own 1", which settles the conflict between the tutorial modal and the live screen.
4. **PARTLY.** The Step 2 gate now asks for each list's error, empty and zero-run state. Two gaps remain:
   - Nothing checks the "failed load never shows seed rows" part.
   - The worked example in the output contract has no States line, so an agent that copies the example will leave it out.
5. **PARTLY.** The opacity rule now exempts `aria-disabled` controls. But Step 5's contrast check (`>= 4.5:1` / `>= 3:1`) has no such exemption, so a dimmed disabled control still fails the browser gate and the audit.
6. **PARTLY.** The example now has one line per width and theme pair, and the rail status is 176 px, which fits the 208 px rail. But both dark lines say only "(same fields)", so an agent copying the example will print dark lines with no numbers.
7. **OPEN.** The primary count, the opacity check and the tone-default check are still done in the agent's reply, not in `check_app_ui.py`.
8. **FIXED.** The prompt no longer gives the `(shell)`/`(app)` labels or the nowrap/clip hints; the agent now has to tell shell from app itself (the line "the page uses the shared app shell…" remains as context). A new grader 03 checks the Scope section.
9. **FIXED.** The prompt no longer says no UI files are touched. It now mentions that the app window shows the retry count, which tempts the agent to run the UI steps, while the correct answer is still to skip them.

**New problems the fix adds**

- **MINOR (rule conflict):** The fix to finding 1 makes Step 5's gate strict, and Step 5's contrast check has no disabled exemption. Step 2 now allows dimmed `aria-disabled` controls, so a build that follows Step 2 fails Step 5. The skill-quality stop rule says the work isn't done while a rule conflict like this remains.
- **MINOR:** Grader 03 also passes a reply that only says "the 390 px numbers stand in for" 375 px. That lets an agent skip saying 375 px wasn't measured, even though overflow and target sizes can differ at 375 px, so the grader passes an incomplete Scope section.
- **MINOR:** Step 5 now says to add a missing measurement "to the host script". It doesn't say whether that means changing `.claude/skills/verify/measure.mjs`, which belongs to another skill, or writing a local script. Agents will differ on whether to edit a shared skill file or report `not measured`, so the same build can pass in one run and fail in another.

Re-review: 4 fixed, 5 open (3 partly, 2 open), 3 new

## Author note on fix round 2 (last round, by the skill author)

Round 2 adds: the aria-disabled exception in the step 5 contrast check; a missing measurement goes in a local Playwright script, never in another skill's files; the step 2 gate names what a card shows on a failed load; the worked example has a States line and full numbers on every width/theme line; grader 03 needs both Dark and 375 px named. Still open by design: finding 2 (no eval results: the runner was refused here) and finding 7 (mechanical counts belong in `check_app_ui.py`, outside the allowed files; listed as a candidate). Round 2 was not re-reviewed (stop rule: 2 fix rounds).
