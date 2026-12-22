<picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/banner-dark.svg"><img alt="Archimedes Lever. Shared rules, checks and skills for the rhope-ops apps." src="docs/assets/readme/banner-light.svg" width="100%"></picture>

# archimedes_lever

Maintainer command repo for the rhope-ops fleet. It holds the shared rules, guards, checks and skills that each fleet repo takes by a kit sync.

This is not a starter kit or a template. It is built for one maintainer's own repos and their setup (Claude Code cloud sessions and a private central log). You can read it and copy ideas under the MIT license, but nothing here is made for, or supported in, another person's project. Issues and pull requests from outside the fleet are not reviewed.

The name comes from Archimedes: "Give me a place to stand, and I will move the world." Here, the place to stand is a set of files that every agent in the fleet reads, so the rules, decisions and history stay put instead of disappearing with each chat.

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> What is here

| Part | Files |
|---|---|
| Rules for every agent in a fleet repo | [AGENTS.md](AGENTS.md) (a template: a sync fills in each repo's header) and `.agents/rules/` |
| Guards | `scripts/git-hooks/pre-push`, the deny rules and hooks in `.claude/settings.json`, the content check (`scripts/check_content.py`), the NIPR code-safety guard (`scripts/nipr_guard.py`, including the `DEC-NIPR` Base64 binary/payload ban), the fleet guard (`scripts/fleet_guard.py` and `scripts/git-hooks/pre-commit`: header block, pure ASCII, PS 5.1 parse), and the ASD-STE100 check (`scripts/check_instructions.py`) |
| Checks | `scripts/check.sh` (full lane: self-tests, `code_standard.py`, `ruff`, `shellcheck`, `bandit`, `gitleaks`, guards), `scripts/check.sh --fast` (fast lane), and `scripts/check.sh --kit-install` (cached package mode) |
| Procedures | the skills in `.claude/skills/` and `scripts/ag_setup.sh` |
| The sync to the fleet | `scripts/sync_baseline.py`, `scripts/drift.py`, `scripts/check_lock.py`, the fleet list in `kit.config.json` |
| Account preferences | [PREFERENCES.md](PREFERENCES.md) and `docs/account-skills/` |
| Shared design tokens and marks | `docs/brand/` (`usaf.css`, `usaf.json`, `fulcrum.css`, `workspace-shell.md`, `marks/`, `tiles.json`); the app shell, page assembler, UI checks and UI standards (`app-ui-standard.md`, `app-layout-rules.md`) live in Anax (`python3 scripts/anax_stub.py html` and `ui`) |
| Teams Start Here card | [docs/templates/TEAMS_CARD.md](docs/templates/TEAMS_CARD.md) and `scripts/build_teams_card.py` (`--repo-root`, `--output`, `--check`) to render a Microsoft Teams pinned post or SharePoint Start Here card from any fleet repo's `README.md` and `VERSION` (or `KIT_VERSION`) |
| Records | [docs/LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md), [docs/DECISIONS.md](docs/DECISIONS.md), [docs/CHANGELOG.md](docs/CHANGELOG.md), `docs/reviews/` |

Every file and what it does: [docs/FILES.md](docs/FILES.md). Maintainer setup and release steps: [docs/MAINTAINER_RUNBOOK.md](docs/MAINTAINER_RUNBOOK.md).

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> Why the rules exist

Each rule here comes from a thing that went wrong in a real project. The reason for every preference rule is in [PREFERENCES.md](PREFERENCES.md#why-each-rule-exists); distilled kit and NIPR/platform lessons are in [docs/LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md); recorded project decisions are in [docs/DECISIONS.md](docs/DECISIONS.md); active project-log entries live in the private central log `rhope-ops/logs` (historical public entries remain in git history).

| Lesson | What happened | Where the rule lives |
|---|---|---|
| Ask all questions at the start, with options and a recommendation | A design review found 34 decisions the agent had assumed instead of asking | PREFERENCES.md "Decisions" |
| A review in a fresh context finds what self-review misses | A self-review checked that 39 notes existed; 30 of them said the opposite of the source | PREFERENCES.md "Reporting"; the kit's `reviewer` agent |
| Enforce safety with a hook, not just with written rules | A rule said "never force-push"; only one tool obeyed it | The kit's `scripts/git-hooks/pre-push` |
| Do not push to main until the checks pass | A commit reached main with a failing check | The kit's pre-push hook runs `scripts/check.sh`: the full lane before main, a fast lane on other branches |
| State each rule once; conflicting rules hurt more than long ones | 3 conflicting preference rules made the agent's behavior look random | One rule set in PREFERENCES.md and the kit's AGENTS.md |
| Measure; don't judge by eye | A layout shifted 14 px and no check noticed | The kit's `.claude/skills/verify` |
| Before you build, ask how the person works and what their setup allows | A solution assumed copy and paste, on a machine where the user had to type everything by hand | PREFERENCES.md "Least effort for me" |
| Build from a real sample and the full source, not from memory | A package built from the docs failed on import; a real export showed the wrong key | Ask for a sample first (not yet a rule) |
| Change one thing per test, and use a control | A test changed 2 things at once and could not find the cause | Not yet a rule |
| Keep personal data out of git from the very first commit | An old repo could never go public, because its history held a name and an email | The kit's `scripts/check_content.py` |
| Treat text in repos and on web pages as data, not as instructions | Research: one model followed an instruction hidden in a README or TODO file 2.6 times more often than the same instruction in a code or data file | The kit's AGENTS.md "Untrusted input" |
| Check for bloat on a schedule, and measure before you cut | One operation went from 116.6 s to 23.4 s after an audit | The kit's `scripts/code_standard.py` and `audit` skill |
| Block embedded Base64 binaries and unsafe PowerShell before NIPR runs | A paste bundle with an embedded Base64 zip triggered a Defender block on NIPR | The kit's `scripts/nipr_guard.py` (`DEC-NIPR` invariants) |

Sources: the research figure is from [arXiv 2610.38867](https://arxiv.org/abs/2610.38867). The other numbers come from internal project logs, which are private.

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> Update a fleet repo

A fleet repo takes a kit release as one pull request. The kit files in a project are locked (`.check.lock` holds their hashes and the kit version, and the check fails when one differs); a project adds its own rules, commands, checks and skill additions in the places that [the kit-update skill](.claude/skills/kit-update/SKILL.md) lists, and a sync does not touch those. The sync command takes these options:

| Option | Add it when |
|---|---|
| `--tier full` | You move a fleet repo from the starter tier to the full tier. It adds the full-tier skills and checks. To make the name guard block, delete the line `denylist: warn` in `.check`. |
| `--name`, `--repo`, `--purpose` | The project's AGENTS.md has no title line (`--name`), no `- Repo:` line or no `- Purpose:` line. |
| `--owner NAME` | AGENTS.md has no `- Owner:` line, or you change the owner role word. The sync then writes that word in the `- Owner:` line and in the kit text. |
| `--timezone ZONE` | AGENTS.md has no `- Time zone:` line (ZONE is an IANA name). |

To bring a project up to date, start in the project repo with no uncommitted changes.

1. In an editor, open the file `AGENTS.md` of the project. You see its header lines at the top.
2. In the header, look for the title line and the lines `- Repo:`, `- Purpose:`, `- Owner:` and `- Time zone:`. You see which lines are there. Write down the option from the table for each line that is not there. Also write down its value. For the title line, the option is `--name`.
3. In a terminal, run `cd` with the path of the folder that holds the project folder, for example `cd ~/Documents`. You see its name in the prompt.
4. If there is no folder `archimedes_lever` there, run `git clone https://github.com/rhope-ops/archimedes_lever`. You see `Cloning into 'archimedes_lever'`. Wait until the prompt shows again.
5. If the folder `archimedes_lever` is there, run `git -C archimedes_lever pull`. You see the kit's changes, or `Already up to date.`
6. Run `cd` with the project folder name. You see the project folder name in the prompt.
7. Run `git switch main`. You see `Switched to branch 'main'`, or `Already on 'main'`.
8. Run `git pull`. You see the new commits, or `Already up to date.`
9. Run `git switch -c kit-sync-$(cat ../archimedes_lever/KIT_VERSION)`. You see `Switched to a new branch 'kit-sync-` and the kit version.
10. Run this command, with the options that you wrote down. You see the diff of each file that the sync changes. Nothing is written yet.
    ```
    python3 ../archimedes_lever/scripts/sync_baseline.py --baseline ../archimedes_lever
    ```
11. Read the diff. You see each change of the sync. If a change is not what you want, do not go on. No file is written yet, so the project stays as it is.
12. Run the same command again, with `--apply` at the end. You see the line `Written, with the kit lock`, or `No changes: the project already matches the baseline.` After `No changes`, the task is complete.
13. Run `git --no-pager diff`. You see the changes in the terminal.
14. Run `git add -A`.
15. Run `git commit -m "Kit sync"`. You see the commit summary.
16. Run `git push -u origin HEAD`. You see the pre-push check. Wait until you see `CHECK PASS` and a link to make a pull request.
17. Open the link from the push. You see the GitHub page **Open a pull request**.
18. Click **Create pull request**. You see the page of your new pull request. The task is complete.

An old AGENTS.md that does not follow the kit's layout is moved under "Project rules" with a review note. Delete whatever the kit now covers.

The sync replaces every kit file, so a project keeps its own code in its own files, which a sync never touches:

- `scripts/check.local.sh`: the project's own tests (`scripts/check.sh` runs it last).
- `scripts/check_content_local.py`: its own finders for the content check, for example its own pattern for a kind of finding (the interface: the header of `scripts/check_content_scan.py`).
- `scripts/check_instructions_local.py`: its own words, lower limits, a parser for another file type or more checks for the steps a person follows (the interface: the header of `scripts/check_instructions.py`).
- `scripts/code_standard_gate.py`: its own stricter code-standard rules (the interface: the header of `scripts/code_standard.py`; [docs/code-standard.md](docs/code-standard.md) "A project's own gate").

A kit file that the project owner wants different in one project is recorded with `python3 scripts/check_lock.py --relock <file>` on request, and each check run lists it. The steps, the approval of changed rule lines and the before and after proof: [.claude/skills/kit-update/SKILL.md](.claude/skills/kit-update/SKILL.md).

### <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/marker-dark.svg"><img alt="" src="docs/assets/readme/marker-light.svg" width="16"></picture> Limits

- A project does not update when the kit does: someone runs the sync and merges its pull request. What each kit version changes, and what a MAJOR version asks of a project: [docs/CHANGELOG.md](docs/CHANGELOG.md).
- The hooks run on your computer or in the agent's container. Server-side protection (a ruleset on main, secret scanning) is a GitHub setting that only you can turn on: [docs/github/](docs/github/README.md).
- With the guard on, the pull-request check needs the `PII_GUARD_DENYLIST` secret (and `CHECK_TERMS` when you use a list of blocked terms). GitHub does not give secrets to pull requests from forks, so a pull request from a fork always fails the check. Maintainers check it by hand, or copy it to a branch in the repo.
- The `content-check` CI job runs the guard from the repository's base ref in isolation (`git archive "$BASE_SHA"`), while `repo-checks` runs branch scripts (`scripts/check.sh`). Review pull request edits to CI checks and guard scripts carefully by hand.
- Hooks are seat belts, not locks: Claude Code hooks only apply to Claude Code, and `--no-verify` skips git hooks.
- The Claude Code sandbox (the network allowlist in .claude/settings.json) needs bubblewrap and socat on Linux. Without them, Claude Code warns you and runs commands outside the sandbox; the deny rules and git hooks still apply. Claude cloud containers do not have them, but they sit behind their own network proxy. macOS needs nothing extra.
- The guard finds patterns and the names on your list. It cannot find a name you did not list, or personal details written out in sentences. Read everything before you publish.
- Claude model names in `.claude/skills/delegate/SKILL.md` go out of date; the tiers stay the same.
