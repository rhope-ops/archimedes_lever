---
name: personal-data
description: Use when content checks block a push/PR/tool call, before sending unhooked content, on a name-list (denylist) finding, or when you edit the settings of the check.
---

# The content check (personal data, secrets, blocked terms and files)

The project's check tool lists every pattern, tier and limit. If the project has its own content-check rules (a `PROJECT.md` beside this skill, or the project instructions), they override this file; where the project has a hook, settings file and word lists, those details are there.

## What is scanned

A content check can scan pushes, pull requests and the tool calls that send text out. A finding blocks the call, and so does any error in the scan (fail closed).

Not covered: chats with no hooks, a command that builds its payload at run time (a script file, a variable), and tools the hook does not name. For those, scan first with the project's check command: on the text from standard input, or on the file (a missing or unreadable path fails).

- Commit messages and pushed files are scanned by the pre-push hook where there is one; do not scan them again by hand.
- A sample address in code, comments and tests uses a reserved example domain (example.com, .org or .net, or a name under .example, .invalid or .test), which the check allows. Build one from parts ("jane" + "@" + ...) only in a test whose subject is the content check or a masking function and that needs a non-example address: decide that when you write the test, say why in a comment, and never do it after a block ("When it blocks").

## When it blocks

1. Read the masked findings. Do not copy the data into chat, a commit message or a log.
2. Remove the data. If it is in an unpushed commit, fix that commit.
3. Push or call again.
4. A finding that is wrong (a public reference text, an example value): tell the user. Only the user changes the allowed entries of the check.
- A block on invented test data: describe the pattern in words (for example "a 9-digit SSN with dashes"); never rebuild the string to pass the check.

## The word lists

- Never open the user's master file.
- A session that reports that it has no name list: tell the user which place is missing.

## Fleet rules

These fleet rules override the text above where they differ. In the text above, "the user" means the Administrator.

AGENTS.md "Secrets and personal data" points here. Every pattern, tier and limit: the header of `scripts/check_content.py`.

### State

- `scripts/check.sh --status` prints each word list's source, count and fingerprint (never the words) and the tier.
- The settings file `.check` at the repo root turns on the scan of pushes (pre-push hook) and of pull requests (the "checks" Action). Its lines: an allowed exact string, `skip: <path or glob>`, `block: <path or glob>` (a file that must not be committed or sent), `denylist: warn`, `preset: dod`, `content-max-bytes: <n>` (the size limit of one scanned file; the tool-call hook keeps its own total limit per call). The old name `.pii-guard` is read while `.check` is absent.
- Tiers: minimum (no DoD line) and DoD (`preset: dod`: it stands for `profile: dod` (the content-check tier), `dod-security: on` and `nipr-safe: on` (they turn on the DoD hard rules of AGENTS.md) and the allowed SharePoint host of the DoD tenant; every key: docs/check-config-schema.md).
- Word lists, both outside the repo: names (personal data; a push with no list fails, unless `.check` has `denylist: warn`) and terms (the Administrator's own blocked words; optional).
- Private repo: the Action also runs on pull requests (kit 25.0.2, the caller in docs/templates/workflows/check.yml), so an edit made in the GitHub web page is scanned at the next pull-request run. A binary file that enters only through a merge resolution, and content already on the base branch, are scanned only by the hook or a manual run of the Action.

### The hook

In Claude Code a PreToolUse hook (`.claude/settings.json`: `scripts/check.sh --hook`, about 50 ms) scans these calls before they run. A finding blocks the call, and so does any error in the scan (fail closed).

| Tool | What is scanned |
|---|---|
| Write, Edit, NotebookEdit | The new text (also in a file that a `skip:` line names), and the path against the `block:` lines. The old text of an edit is not scanned, so an edit can remove a finding. |
| Bash | The command, only when it can send something out: a network or publishing client, a URL, or a git verb that publishes text (the lists: `CLIENTS` and `GIT_OUT` in `scripts/check_content.py`), and every command with a backslash at a line end. |
| Agent, SendMessage, task and session messages, scheduled tasks, environment scripts | Every string of the call. |
| Artifact, SendUserFile | Every string, and the files the call names (a file over 2 MB, a PDF or a binary blocks; so do named files over 8 MB in total and a `file_path` that does not exist). |
| WebFetch, WebSearch; GitHub pull-request, issue, comment, review and file calls; Gmail sends and drafts; Claude Docs; Google Docs, Drive, Sheets; Calendar writes | Every string. In a Gmail call, an address in the top-level `to`, `cc`, `bcc` is no finding. |

Not covered: claude.ai chats (no hooks), a Bash command that builds its payload at run time (a script file, a variable), and tools the matcher in `.claude/settings.json` does not name. For those, scan first: `printf '%s' "$TEXT" | scripts/check.sh --content --stdin --label brief`, or name the file: `scripts/check.sh --content <file>` (a missing or unreadable path fails).

### When it blocks

- Step 4: a finding that is wrong: tell the Administrator. AGENTS.md "Guards stay intact" says who may add an entry to `.check`. A private repo may put its Administrator's real name in the `- Owner:` line of AGENTS.md.

### The word lists

- Where each list lives, and what the Administrator types where: docs/FIRST_USE.md, step 4. The terms list uses the same places under the names `CHECK_TERMS` (environment variable or Actions secret) and `~/.config/check/terms.txt`.
- Never open the Administrator's master file.
- A host with no environment variable for the list (Antigravity): the agent copies the separate copy that the Administrator made for agents to `~/.config/pii-guard/denylist.txt`, without printing it (`scripts/ag_setup.sh` says so when the copy is missing); never into a repo.
- A session that reports DENYLIST has no name list: tell the Administrator which place is missing.
