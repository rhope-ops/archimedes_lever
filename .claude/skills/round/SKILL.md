---
name: round
description: Use when building/revising a gov-device round bundle, writing round steps (go.md/cards), or logging round e-mail results.
---

# Gov-device test round

AGENTS.md "Data boundary", "NIPR code safety", "Text people read" and "Proof" hold the rules. Read the `instructions` skill and `.claude/skills/round/PROJECT.md` (if it exists) first. PROJECT.md wins over this file.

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
| Clean-up test | (gate) Repo path, in backticks, of the test that runs the round on a stand-in and compares the folders, lists and settings before and after |
| Progress calls | (gate) Words, in backticks, of the code calls that only change a progress bar (default `Write-Progress`) |
| Quote skip | (gate) One regex, in backticks, of quoted words in go.md that are not screen text (keys and text after "type" are skipped already) |
| Exceptions | Each item of the round standard that this app does not follow, with its DEC date |
| Notes | Any app-specific round constraints |

An app records an exception to the round standard only in its `Exceptions` slot, with the Administrator's decision and its date. Example: ion has no results-copy prompt (DEC 2026-12-18: the Administrator copies the results by hand).

## Round standard (every app)
1. Ease first. A round asks the Administrator for at most: 1 paste in (the script), sign-ins, and 1 paste out (the results block). On a second machine (for example the test VM): at most 1 admin block on the PC and 1 line on that machine. Anything the app can do itself, it does.
2. Round mode. The app has a round mode: it runs the round's runs back to back, makes each test condition itself (stop partway, resume, run again in the same window, label on/off), pauses only for a sign-in or a choice that only a person can make, and at the end prints 1 results block (counts and times only) to copy into the e-mail.
3. Charter. go.md opens with: Goal (1 sentence); "What changed since the last round" (each change and where it shows on screen); and a test table: finding -> fix -> how round mode proves it -> pass value. Each open FAIL from the last intake is in the table. A FAIL that this round does not test stands only in `docs/ROUND.md`, as "not tested this round: <reason>", never in go.md. A row that only notes a line "if it shows" is "observe only" and proves nothing.
4. No watching. Each wait ends on a line that the app prints (CI proves the text exists) or on a clock time. Never "watch for", never a progress-bar text. Each quoted screen line or workbook row names its source (file:line in the app); a line that the app does not print yet is added to the app in the same PR, never invented in go.md. No placeholders.
5. Minimum work. Each run proves at least 1 new item. A repeat run is only a timing baseline (same target and settings), and go.md says so. Timing results compare with the earlier rounds' table and state the noise band; 1 run never proves "faster". A round takes at most 30 minutes of the Administrator's attention. Time estimates come from the measured times of earlier rounds on the same target, never a guess.
6. Intake (1 report, same session). Trend table against all earlier rounds; a verdict for each test row (RUN PROVED / FAIL / NOT TESTED) with confidence; root cause or "not proven" plus the next measurement; the changes made (commit and what the Administrator will see); a draft charter for the next round. The intake is not done until each FAIL has a fix, a measurement or a decision request, and the next round is BUILD READY (or the Administrator decided not to run one).
7. Stop rule. If the same step fails 2 times, the round stops and the e-mail names only the Part and step.
8. The page. go.md itself has all steps of the current round, never in a second file. Each script that the person pastes has a clickable link in the step where the person needs it. go.md has no list of files, checks or rounds that are not tested or not run.
9. Clean-up. The last step of each round removes everything that the round made: on the site, in OneDrive, in Documents and Downloads, in Outlook, in the app data, and shortcuts. It moves items to the Recycle Bin or to Deleted Items. The round records each item when it makes it, and removes only recorded items. An app or a list that the round installed goes too. One that was there before the round stays. Only the results stay. The clean-up also runs after a failed step, and when the person stops the round or starts it again. Then the round looks again and prints one line: `Clean-up: nothing of this round stays` or `Clean-up: these items stay: <names>`. The person deletes nothing by hand.

The Administrator approved this section word for word (2026-12-18; item 6 last sentence, 2026-12-19; items 3, 8 and 9: PENDING). Change it only by an approved text edit.

## The gate (`scripts/check_round.py`)

`scripts/check.sh` runs it ("round") when go.md, `docs/ROUND.md`, a `docs/ROUND-<N>.md` or a file under `rounds/` changed against origin/main, and when the round `PROJECT.md` or a `Round sources` file changed while go.md has a size line. It reads the current round text: go.md from the start to the second `## Round` heading. A project can keep the parts that only a maintainer reads (goal, test table, results template) in `docs/ROUND.md` (the Administrator, 2026-12-22). Then the gate reads both files as one round, and each rule applies to both. `docs/ROUND.md` starts with the round heading and the `Updated:` line of go.md. The numbered steps and the `Size:` line stay in go.md. It fails when:

- a backtick quote is not in the `Round sources` files (`...` and `<site>` in a quote match any text; keys, text after "type", paths and the results template are skipped);
- the text says "watch for" or "progress bar", a pass value is "if it shows" without "observe only", or a quote is a string of a `Progress calls` call (`-Activity`, `-Status` and the rest);
- there is no `Goal:` line, no "What changed since the last round" line, or no test table (header with "Finding" and "Pass value"); a row has no pass value; a tested row names no result key (`UPPER_KEY` in backticks), or a key is not in the fenced block of the "Results block" section;
- an angle-bracket placeholder other than `<site>` is outside that fenced block and outside backtick quotes;
- the line `Size: N minutes, M steps` is missing, N is above 30, M is above 40, or M is not the count of numbered steps;
- go.md is not the page of the newest round: a `docs/ROUND-<N>.md`, a go.md or script under `rounds/`, or a `Round sources` file has a higher round number; go.md does not name the build of each file of its round; a numbered step of `docs/ROUND-<N>.md` is not in go.md; a numbered step of a guide `rounds/<name>/go.md` of this round is not in go.md; or go.md says that there is no round and does not say "Round <N> passed" for the newest round. When go.md says both, the round is closed, and its files can stay as a record;
- go.md and `docs/ROUND.md` differ in the round number, the `Updated:` line, the size or the results template, or `docs/ROUND.md` has a numbered step.
- a `.txt` script that go.md names, or a script of this round, has no clickable link in a numbered step; a step says "Copy raw file" with no link; or a line of go.md is about something that is not tested or not run (item 8);
- the round sources do not print both closing lines of item 9, the results template has no Clean-up line, the `Clean-up test` slot names no test file that exists, or go.md tells the person to delete items later.

The gate proves that the clean-up text and its test exist. The test proves the clean-up on a stand-in. Only the closing line of a round on the work computer proves it on the real site. Say so in the report.

Gate: `python3 scripts/check_round.py` prints `ROUND PASS`.

## Build a round bundle

1. Change the source files, never the bundle. Build it with the command in `PROJECT.md` or AGENTS.md "Commands".
2. If a bundle of this round is on main, raise its revision with the project tool. A bundle on main never changes under the same revision.
3. Put each step that a script can do into the round. Collect or send only text, data and picture files, never a script file.
4. Build the clean-up with the round, not after it (item 9). Save the record of an item before the item is made, so that a stop in between leaves no unknown item. Write the clean-up test: it runs the shipped steps on a stand-in, once to the end and once with a stop in the middle, and fails when an item stays or when an item of the person is gone.
5. Run `scripts/check.sh` on the head commit.

## Write the steps for the person

The `instructions` skill holds the step form. A round adds:

1. Open with the charter ("Round standard" item 3) and the line `Size: N minutes, M steps`. Take N from measured times on the same target.
2. Say what the round writes or changes before anything runs.
3. Copy each screen line and workbook row from the code of the bundle and name its source (file:line). If the app does not print the line, add it to the app in the same pull request. If you cannot change the app here, write the step without the quote and name the line and file that must print it. A deadline, a request to quote it anyway, or a promise that a developer adds it later does not change this.
4. Say what to send back (file names, subject line) and what to do if a step fails.
5. Give a fresh agent only the steps and ask it to say back each action. Rewrite each step that it cannot say back.

## Get the results

1. Results come only in an e-mail that the Administrator sends by hand to their own address. Do not ask for them in any other way. Search for it when they say it is sent. Do not watch the mailbox on a timer. Open a message only when its subject names the round.
2. Read the body and the attachments (hard rule 4 allows both). Do not read or repeat the sender or recipient lines. Never commit the content.
3. Stop if a value is not masked. Tell the Administrator. Do not copy the value.
4. List the open pull requests. Stop if one already holds the results of this round.
5. Write the intake report in the same session ("Round standard" item 6) with a table `Test row | Result key | Value | Verdict | Confidence` and the layout defects. Use counts, field names and status codes only: no names, paths, IDs or device file names. Leave out workstation checks, folder lists and raw `WINDOW` and `SCALE` lines. Never log or save `LanguageMode`.
6. For each FAIL, look for the same fault in sibling code of this repo, and list the other apps to check. Design a fix only for a step that failed.
7. Merge the report by its lane. Then move every processed round e-mail and each rhope-ops work notice to the Gmail trash, and report the count trashed and the count left (0 expected) before the turn ends (`docs/rules/rounds.md`).
8. Build the next round at once, without being asked, from the draft charter, and report BUILD READY with its link. Stop only for a decision that is the Administrator's.

## Release a round

1. Replace the old `.txt` link in `README.md`. In a private repo use a relative path such as `paste/Name.txt`, because raw.githubusercontent.com returns 404 there, and tell the person to click **Copy raw file**. `go.md` links a script only when `README.md` links the same script.
2. Put the round in go.md, in the same pull request as the round script. The person opens go.md on the work computer and starts each round from there. go.md has the round number, the build, all numbered steps, and the link to each script in its step. A page such as `docs/ROUND-16.md` or `rounds/<name>/go.md` does not replace it. Do not leave go.md for a later pull request or for another session.
3. Deliver it as one pull request (`deliver` skill).
4. After the merge, open go.md on main: `git fetch origin main`, then `git show origin/main:go.md`. Compare its round number, its build, its steps and its links with the round script on main. If one of them is not correct, the round is not BUILD READY. Correct go.md first.
5. Tell the Administrator that the round is BUILD READY (built, checks passed, fresh review passed, go.md on main opened and correct), with the link from `PROJECT.md`. It is RUN PROVED only after the device round passes. Never write "ready" alone.
