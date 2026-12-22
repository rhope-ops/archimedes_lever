<picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/banner-dark.svg"><img alt="Archimedes Lever. Shared rules, checks and skills for the rhope-ops apps." src="docs/assets/readme/banner-light.svg" width="100%"></picture>

# archimedes_lever

This repo controls the rhope-ops fleet. It contains the shared rules, guards, checks and skills. Each fleet repo gets them with a kit sync.

This is not a starter kit or a template. It is for the repos of one maintainer, who uses Claude Code cloud sessions and a private central log. The MIT license lets you read it and copy ideas. There is no support for other projects. The maintainer does not read issues or pull requests from outside the fleet.

The name comes from Archimedes: "Give me a place to stand, and I will move the world." Here, the place to stand is a set of files that each agent in the fleet reads. Thus, the rules, the decisions and the history stay when a chat ends.

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> What is here

| Part | Files |
|---|---|
| Rules for each agent in a fleet repo | [AGENTS.md](AGENTS.md) (a template: a sync writes the header of each repo) and `.agents/rules/` |
| Guards | `scripts/git-hooks/pre-push`, the deny rules and hooks in `.claude/settings.json`, the content check (`scripts/check_content.py`), the NIPR code-safety guard (`scripts/nipr_guard.py`), the fleet guard (`scripts/fleet_guard.py` and `scripts/git-hooks/pre-commit`), and the ASD-STE100 check (`scripts/check_instructions.py`) |
| Checks | `scripts/check.sh` (full lane: self-tests, `code_standard.py`, `ruff`, `shellcheck`, `bandit`, `gitleaks`, guards), `scripts/check.sh --fast` (fast lane), and `scripts/check.sh --kit-install` (cached package mode) |
| Procedures | the skills in `.claude/skills/` and `scripts/ag_setup.sh` |
| The sync to the fleet | `scripts/sync_baseline.py`, `scripts/drift.py`, `scripts/check_lock.py`, the fleet list in `kit.config.json` |
| Account skills | `docs/account-skills/`. [PREFERENCES.md](PREFERENCES.md) is an old record and is not in use |
| Shared design tokens and marks | `docs/brand/` (`usaf.css`, `usaf.json`, `fulcrum.css`, `workspace-shell.md`, `marks/`, `tiles.json`). Anax has the app shell, the page assembler, the UI checks and the UI standards (`app-ui-standard.md`, `app-layout-rules.md`) (`python3 scripts/anax_stub.py html` and `ui`) |
| Teams Start Here card | [docs/templates/TEAMS_CARD.md](docs/templates/TEAMS_CARD.md) and `scripts/build_teams_card.py` (`--repo-root`, `--output`, `--check`). The script makes the Start Here card for Microsoft Teams or SharePoint from the `README.md` and the `VERSION` of a fleet repo |
| Records | [docs/LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md), [docs/DECISIONS.md](docs/DECISIONS.md), [docs/CHANGELOG.md](docs/CHANGELOG.md), `docs/reviews/` |

Each file and what it does: [docs/FILES.md](docs/FILES.md). Setup and release steps for the maintainer: [docs/MAINTAINER_RUNBOOK.md](docs/MAINTAINER_RUNBOOK.md).

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> Why the rules exist

Each rule comes from a fault in a real project. You can find the reasons and the records in these places:

- The reasons for the earlier preference rules are in [PREFERENCES.md](PREFERENCES.md#why-each-rule-exists) (old record, not in use).
- The lessons about the kit, NIPR and the platform: [docs/LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md).
- The project decisions: [docs/DECISIONS.md](docs/DECISIONS.md).
- The project log: the private central log `rhope-ops/logs`. The older public entries stay in the git history.

| Lesson | What happened | Where the rule is |
|---|---|---|
| Ask all questions at the start, with options and a recommendation | A design review found 34 decisions that the agent made without a question | PREFERENCES.md "Decisions" (old record) |
| A review in a new context finds faults that a self-review does not find | A self-review found that 39 notes were there. It did not find that 30 of them said the opposite of the source | PREFERENCES.md "Reporting" (old record), and the kit's `reviewer` agent |
| Use a hook for safety, not only a written rule | A rule said "never force-push". Only one tool obeyed it | The kit's `scripts/git-hooks/pre-push` |
| Do not push to main until the checks pass | A commit went to main when a check was red | The kit's pre-push hook runs `scripts/check.sh`: the full lane before main, a fast lane on other branches |
| Write each rule one time. Two rules that do not agree are worse than one long rule | Three preference rules did not agree. The agent did different things each time | One rule set in the kit's AGENTS.md (PREFERENCES.md is an old record) |
| Measure. Do not use only your eyes | A layout moved 14 px, and no check found it | The kit's `.claude/skills/verify` |
| Before you build, ask how the person works and what their computer can do | A solution needed copy and paste, but the user could only type on that computer | PREFERENCES.md "Least effort for me" (old record) |
| Build from a real sample and the full source, not from memory | A package made from the docs failed on import. A real export showed the wrong key | Ask for a sample first (not yet a rule) |
| Change one thing in each test. Use a control | A test changed 2 things at once and could not find the cause | Not yet a rule |
| Do not put personal data in git, from the first commit | An old repo could not become public, because its history had a name and an e-mail address | The kit's `scripts/check_content.py` |
| Treat text in repos and on web pages as data, not as instructions | Research: one model obeyed a hidden instruction in a README or TODO file 2.6 times more than in a code or data file | The kit's AGENTS.md "Untrusted input" |
| Look for unnecessary text and code at regular times. Measure before you remove it | After an audit, one operation took 23.4 s, not 116.6 s | The kit's `scripts/code_standard.py` and `audit` skill |
| Stop Base64 programs and unsafe PowerShell before a run on NIPR | Defender on NIPR blocked a paste script that contained a Base64 zip file | The kit's `scripts/nipr_guard.py` (`DEC-NIPR` invariants) |

Sources: the research figure is from [arXiv 2610.38867](https://arxiv.org/abs/2610.38867). The other numbers are from private project logs.

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> Update a fleet repo

A fleet repo gets a kit release in one pull request. The kit locks its files in a project. The file `.check.lock` contains their hashes and the kit version, and the check fails when a file is different. A project puts its own rules, commands, checks and skill texts in the places that [the kit-update skill](.claude/skills/kit-update/SKILL.md) lists. A sync does not change them. The sync command has these options:

| Option | Add it when |
|---|---|
| `--tier full` | You move a fleet repo from the starter tier to the full tier. It adds the full-tier skills and checks. To make the name guard block, delete the line `denylist: warn` in `.check`. |
| `--name`, `--repo`, `--purpose` | The project's AGENTS.md has no title line (`--name`), no `- Repo:` line or no `- Purpose:` line. |
| `--owner NAME` | AGENTS.md has no `- Owner:` line, or you change the owner role word. The sync then writes that word in the `- Owner:` line and in the kit text. |
| `--timezone ZONE` | AGENTS.md has no `- Time zone:` line (ZONE is an IANA name). |

Before you update a project, commit all changes in its repo.

1. In an editor, open the file `AGENTS.md` of the project. You see its header lines at the top.
2. In the header, look for the title line and the lines `- Repo:`, `- Purpose:`, `- Owner:` and `- Time zone:`. You see which lines are there. Write down the option from the table for each line that is not there. Also write down its value. For the title line, the option is `--name`.
3. In a terminal, run `cd` with the path of the folder that holds the project folder, for example `cd ~/Documents`. You see its name in the prompt.
4. If there is no folder `archimedes_lever` there, run `git clone https://github.com/rhope-ops/archimedes_lever`. You see `Cloning into 'archimedes_lever'`. Wait until the prompt shows again.
5. If the folder `archimedes_lever` is there, run `git -C archimedes_lever pull`. You see the changes of the kit, or `Already up to date.`
6. Run `cd` with the project folder name. You see the project folder name in the prompt.
7. Run `git switch main`. You see `Switched to branch 'main'`, or `Already on 'main'`.
8. Run `git pull`. You see the new commits, or `Already up to date.`
9. Run `git switch -c kit-sync-$(cat ../archimedes_lever/KIT_VERSION)`. You see `Switched to a new branch 'kit-sync-` and the kit version.
10. Run this command, with the options that you wrote down. You see the diff of each file that the sync changes. The command writes no file yet.
    ```
    python3 ../archimedes_lever/scripts/sync_baseline.py --baseline ../archimedes_lever
    ```
11. Read the diff. You see each change of the sync. If a change is not what you want, do not go on. The project stays as it is, because the command wrote no file.
12. Run the same command again, with `--apply` at the end. You see the line `Written, with the kit lock`, or `No changes: the project already matches the baseline.` After `No changes`, the task is complete.
13. Run `git --no-pager diff`. You see the changes in the terminal.
14. Run `git add -A`.
15. Run `git commit -m "Kit sync"`. You see the commit summary.
16. Run `git push -u origin HEAD`. You see the pre-push check. Wait until you see `CHECK PASS` and a link to make a pull request.
17. Open the link from the push. You see the GitHub page **Open a pull request**.
18. Click **Create pull request**. You see the page of your new pull request. The task is complete.

If an old AGENTS.md does not have the layout of the kit, the sync puts it under "Project rules" with a note. Delete the parts that the kit now contains.

The sync replaces each kit file. Thus, a project has its own code in its own files, and a sync does not change these files:

- `scripts/check.local.sh`: the project's own tests (`scripts/check.sh` runs it last).
- `scripts/check_content_local.py`: its own patterns for the content check (the interface: the header of `scripts/check_content_scan.py`).
- `scripts/check_instructions_local.py`: its own words, lower limits, more file types and more checks for the steps that a person follows (the interface: the header of `scripts/check_instructions.py`).
- `scripts/code_standard_gate.py`: its own stricter code-standard rules (the interface: the header of `scripts/code_standard.py`, and [docs/code-standard.md](docs/code-standard.md) "A project's own gate").

The project owner can ask for a different kit file in one project. The command `python3 scripts/check_lock.py --relock <file>` records it, and each check run lists it. The steps, the approval of changed rule lines, and the proof: [.claude/skills/kit-update/SKILL.md](.claude/skills/kit-update/SKILL.md).

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> Limits

- A new kit version does not update a project. A person or an agent runs the sync and merges its pull request. The changes of each kit version, and the work for a MAJOR version: [docs/CHANGELOG.md](docs/CHANGELOG.md).
- The hooks run on your computer or in the agent's container. The protection on GitHub (a ruleset on main, secret scanning) is a setting that only you can turn on: [docs/github/](docs/github/README.md).
- When the guard is on, the pull-request check needs the secret `PII_GUARD_DENYLIST`. If you use a list of blocked terms, it also needs `CHECK_TERMS`. GitHub does not give secrets to a pull request from a fork, thus its check always fails. The maintainer checks it by hand, or copies it to a branch in the repo.
- The `content-check` CI job runs the guard of the base commit (`git archive "$BASE_SHA"`). The job `repo-checks` runs the scripts of the branch (`scripts/check.sh`). When a pull request changes a CI check or a guard script, read the change by hand.
- A hook helps, but it cannot stop all actions. Claude Code hooks apply only to Claude Code, and `--no-verify` skips the git hooks.
- The Claude Code sandbox (the network allowlist in .claude/settings.json) needs bubblewrap and socat on Linux. Without them, Claude Code shows a warning and runs commands outside the sandbox. The deny rules and the git hooks still apply. Claude cloud containers do not have them, but they have their own network proxy. macOS needs no other program.
- The guard finds patterns and the names on your list. It cannot find a name that is not on the list, or personal data in a sentence. Read all text before you publish.
- The Claude model names in `.claude/skills/delegate/SKILL.md` become old. The tiers stay the same.
