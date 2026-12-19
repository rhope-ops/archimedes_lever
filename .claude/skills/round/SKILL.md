---
name: round
description: Use when building/revising a gov-device round bundle, writing round steps (go.md/cards), or logging round e-mail results.
---

# Gov-device test round

AGENTS.md "Data boundary", "NIPR code safety" and "Text people read" hold the rules. This skill holds the steps. Read `.claude/skills/instructions/SKILL.md` and `.claude/skills/round/PROJECT.md` (if it exists) first. PROJECT.md wins over this file.

## Project add-on (`.claude/skills/round/PROJECT.md`)

Each app repo keeps a `PROJECT.md` slot table under `.claude/skills/round/PROJECT.md`. `scripts/check_round.py` reads the slots marked (gate):

| Slot | Value |
|---|---|
| Build script | Command that builds the round paste bundle |
| Paste path | Repo-relative `.txt` bundle path (gate: the default source of quoted lines) |
| README link | Link shown to the Administrator when ready |
| Test site | Placeholder `<site>` of the test site |
| Round mode switch | How the person starts the app's round mode (the prompt, key or answer, quoted from the code) |
| Round sources | (gate) Repo-relative globs, in backticks, of the files that hold each screen line and workbook row, for example `src/**/*.psm1` |
| Progress calls | (gate) Words, in backticks, of the code calls that only change a progress bar (default `Write-Progress`) |
| Quote skip | (gate) One regex, in backticks, of quoted words in go.md that are not screen text (keys and text after "type" are skipped already) |
| Exceptions | Each item of the round standard that this app does not follow, with its DEC date |
| Notes | Any app-specific round constraints |

An app records an exception to the round standard only in its `Exceptions` slot, with the Administrator's decision and its date. Example: ion has no results-copy prompt (DEC 2026-12-18: the Administrator copies the results by hand).

## Round standard (every app)
1. Ease first. A round asks the Administrator for at most: 1 paste in (the script), sign-ins, and 1 paste out (the results block). On a second machine (for example the test VM): at most 1 admin block on the PC and 1 line on that machine. Anything the app can do itself, it does.
2. Round mode. The app has a round mode: it runs the round's runs back to back, makes each test condition itself (stop partway, resume, run again in the same window, label on/off), pauses only for a sign-in or a choice that only a person can make, and at the end prints 1 results block (counts and times only) to copy into the e-mail.
3. Charter. go.md opens with: Goal (1 sentence); "What changed since the last round" (each change and where it shows on screen); and a test table: finding -> fix -> how round mode proves it -> pass value. Each open FAIL from the last intake is in the table, as tested or as "not tested this round: <reason>". A row that only notes a line "if it shows" is "observe only" and proves nothing.
4. No watching. Each wait ends on a line that the app prints (CI proves the text exists) or on a clock time. Never "watch for", never a progress-bar text. Each quoted screen line or workbook row names its source (file:line in the app); a line that the app does not print yet is added to the app in the same PR, never invented in go.md. No placeholders.
5. Minimum work. Each run proves at least 1 new item. A repeat run is only a timing baseline (same target and settings), and go.md says so. Timing results compare with the earlier rounds' table and state the noise band; 1 run never proves "faster". A round takes at most 30 minutes of the Administrator's attention. Time estimates come from the measured times of earlier rounds on the same target, never a guess.
6. Intake (1 report, same session). Trend table against all earlier rounds; a verdict for each test row (RUN PROVED / FAIL / NOT TESTED) with confidence; root cause or "not proven" plus the next measurement; the changes made (commit and what the Administrator will see); a draft charter for the next round. The intake is not done until each FAIL has a fix, a measurement or a decision request, and the next round is BUILD READY (or the Administrator decided not to run one).
7. Stop rule. If the same step fails 2 times, the round stops and the e-mail names only the Part and step.

The Administrator approved this section word for word (2026-12-18; item 6 last sentence, 2026-12-19). Change it only by an approved text edit.

## The gate (`scripts/check_round.py`)

`scripts/check.sh` runs it ("round") when go.md or a file under `rounds/` changed against origin/main, and when the round `PROJECT.md` or a `Round sources` file changed while go.md has a size line. It reads the current round text: go.md from the start to the second `## Round` heading. It fails when:

- a backtick quote is not in the `Round sources` files (`...` and `<site>` in a quote match any text; keys, text after "type", paths and the results template are skipped);
- the text says "watch for" or "progress bar", a pass value is "if it shows" without "observe only", or a quote is a string of a `Progress calls` call (`-Activity`, `-Status` and the rest);
- there is no `Goal:` line, no "What changed since the last round" line, or no test table (header with "Finding" and "Pass value"); a row has no pass value; a tested row names no result key (`UPPER_KEY` in backticks), or a key is not in the fenced block of the "Results block" section;
- an angle-bracket placeholder other than `<site>` is outside that fenced block and outside backtick quotes;
- the line `Size: N minutes, M steps` is missing, N is above 30, M is above 40, or M is not the count of numbered steps.

Gate: `python3 scripts/check_round.py` prints `ROUND PASS`.

## Build a round bundle

1. Find the build script in the "Commands" list of the agent rules, or in the project add-on of this skill.
2. Change the source files of the round, not the bundle.
3. Run the build script. Never edit a bundle by hand.
4. If a bundle of this round is already on main, raise its revision with the project tool. A bundle on main never changes under the same revision.
5. Put each step that a script can do into the round. Leave to the person only the steps that need a person.
6. Make sure that no script file is collected or sent. A round collects text, data and picture files only.
7. Run `scripts/check.sh` on the head commit.

## Write the steps for the person

1. Run `.claude/skills/instructions/SKILL.md` before you write or change a step.
2. Start with the charter ("Round standard" item 3) and the size line `Size: N minutes, M steps`. Take N from the measured times of earlier rounds on the same target.
3. Say what the round writes or changes, before anything runs.
4. Write one action in each step. Name the exact button or field to select and the exact text to type.
5. Copy each screen line and workbook row from the code of the bundle, not from memory, and name its source (file:line). If the app does not print the line yet, add it to the app in the same pull request first. A deadline, a request to quote it anyway or a promise that a developer adds it later does not change this. When you cannot change the app here, write the step without the quote, and name the line that the app must print and the file that must print it.
6. Say what to send back (file names and subject line) and what to do if a step fails.
7. Give a fresh agent only the steps. Ask it to say back each action.
8. Rewrite each step that the agent cannot say back.

## Get the results

1. Results come only in an e-mail that the Administrator sends by hand to their own address. Do not ask for them in any other way.
2. Search for the e-mail only when the Administrator says it is sent. Do not watch the mailbox on a timer.
3. Open a message only when its subject names the round.
4. Read only the body. Do not read or repeat the sender or recipient lines.
5. Stop if a value in the body is not masked. Tell the Administrator. Do not copy the value.
6. List the open pull requests. Stop if one already holds the results of this round.
7. Write the intake report in the repo, in the same session ("Round standard" item 6): the round, the build, the trend table, a table of test-row results (`Test row | Result key | Value | Verdict | Confidence`), layout defects, root causes or "not proven" with the next measurement, the changes made, and a draft charter for the next round. Omit workstation-check rows and counts, local folder inventories, raw `WINDOW`/`SCALE` host lines, and never log or save `LanguageMode` (AGENTS.md "No reconnaissance": own-session results stay on screen). Use counts, field names and status codes only. Do not write names, paths, IDs or file names from the device.
8. Design a fix only for a step that failed. Gate: each FAIL row has a fix, a measurement or a decision request; until then the intake is not done.
9. Merge the results file by its delivery lane.
10. Immediately after intake, move every processed round result e-mail and accumulated rhope-ops work notification to Gmail trash; report the exact count trashed and the remaining count (0 expected) before ending the turn (AGENTS.md "Round cleanup").
11. Build the next round at once, without being asked: turn the draft charter into the next go.md (with the fixes, in the same PR or the next one) and report BUILD READY with its link. Stop only for a decision that is the Administrator's.

## Release a round

1. Replace the old `.txt` link in `README.md` with a link to the new bundle (in private repos use a relative repo-root path such as `paste/Name.txt` — never `raw.githubusercontent.com`, which returns HTTP 404 — and tell the user to click **Copy raw file** on GitHub). Link only `README.md` scripts in `go.md`.
2. Push the branch and run the full lane once.
3. Start a fresh review of the diff. Open one pull request for the round.
4. Merge by its delivery lane.
5. Verify that origin/main has the commit.
6. Tell the Administrator the round is BUILD READY (built, checks passed, fresh review passed), never "ready" alone. It becomes RUN PROVED only when the Administrator's device round passes. Give the link that the project add-on of this skill names.
