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
