---
name: round
description: Use when building/revising a gov-device round bundle, writing round steps (go.md/cards), or logging round e-mail results.
---

# Gov-device test round

AGENTS.md "Data boundary", "NIPR code safety" and "Instructions people follow" hold the rules. This skill holds the steps. Read `.claude/skills/instructions/SKILL.md` and `.claude/skills/round/PROJECT.md` (if it exists) first. PROJECT.md wins over this file.

## Project add-on (`.claude/skills/round/PROJECT.md`)

Each app repo keeps a 5-line `PROJECT.md` slot table under `.claude/skills/round/PROJECT.md`:

| Slot | Value |
|---|---|
| Build script | Command that builds the round paste bundle |
| Paste path | Repo-relative `.txt` bundle path |
| README link | Link shown to the Administrator when ready |
| Test site / mode | Placeholder `<site>` and round mode (`Full` / `Constrained`) |
| Notes | Any app-specific round constraints |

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
2. Start with one line on what the round does and an estimate of the time.
3. Say what the round writes or changes, before anything runs.
4. Write one action in each step. Name the exact button or field to select and the exact text to type.
5. Copy each screen name from the code of the bundle, not from memory.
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
7. Write the results file in the repo: the round, the build, a table of app-step results (`Step | Mode (Full/Constrained) | Result | Notes`) and layout defects, and the findings. Omit workstation-check rows and counts, local folder inventories, raw `WINDOW`/`SCALE` host lines, and never log or save `LanguageMode` (the ConstrainedLanguage check is screen-only). Use counts, field names and status codes only. Do not write names, paths, IDs or file names from the device.
8. Design a fix only for a step that failed.
9. Merge the results file by its delivery lane.
10. Immediately after intake, move every processed round result e-mail and accumulated rhope-ops work notification to Gmail trash; report the exact count trashed and the remaining count (0 expected) before ending the turn (AGENTS.md "Round email cleanup").

## Release a round

1. Replace the old `.txt` link in `README.md` with a link to the new bundle (in private repos use a relative repo-root path such as `paste/Name.txt` — never `raw.githubusercontent.com`, which returns HTTP 404 — and tell the user to click **Copy raw file** on GitHub). Link only `README.md` scripts in `go.md`.
2. Push the branch and run the full lane once.
3. Start a fresh review of the diff. Open one pull request for the round.
4. Merge by its delivery lane.
5. Verify that origin/main has the commit.
6. Tell the Administrator the round is BUILD READY (built, checks passed, fresh review passed), never "ready" alone. It becomes RUN PROVED only when the Administrator's device round passes. Give the link that the project add-on of this skill names.
