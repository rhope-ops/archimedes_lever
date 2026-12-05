# First use: the name denylist

archimedes_lever is the Administrator's fleet repo, not a template: it does not set up new projects. A fleet repo gets this file from its first kit sync. Steps 1 to 3 (the setup of a new project) were removed on 2026-12-04; step 4 keeps its number, because the guards name it.

## 4. The denylist

With the guard on, every push and every pull-request check fails until a name denylist exists. In a repo whose `.check` has the line `denylist: warn`, a push with no list only warns, and every other check still runs. The list holds the Administrator's names, user name variants and employer. It never goes into a repo or a chat.

| Place | When | Where the user adds it |
|---|---|---|
| The Administrator's computer | when work runs there | The file `~/.config/pii-guard/denylist.txt`, one name per line. macOS or Linux: `mkdir -p ~/.config/pii-guard && nano ~/.config/pii-guard/denylist.txt`. Windows (PowerShell): `mkdir -Force $HOME\.config\pii-guard; notepad $HOME\.config\pii-guard\denylist.txt` |
| Each Claude cloud environment the repo uses | always | Environment menu in the session title bar > Edit > Environment variables: `PII_GUARD_DENYLIST=Name1,Name2,...`. Only a new session reads it |
| GitHub pull-request check | always (after the first push is fine) | `https://github.com/<owner/repo>/settings/secrets/actions` > New repository secret > Name `PII_GUARD_DENYLIST` |

Optional second list, the Administrator's own blocked terms (words that are not personal data: a client, a code name). Same format and the same three places, under other names: the file `~/.config/check/terms.txt`, the cloud environment variable `CHECK_TERMS`, and the repository secret `CHECK_TERMS`. With no terms list, nothing is missing: the check runs without it. `scripts/check.sh --status` prints the count and a fingerprint of each list, never the words.

One master copy: the user keeps the list in one file in their own Google Drive and edits only that file. A computer with Drive for desktop reads it directly (set `PII_GUARD_DENYLIST_FILE` to the synced path); the cloud variable and the GitHub secret are pasted copies of it. An agent never opens the master file. To find a copy that differs, compare the fingerprint: `python3 scripts/check_content.py --status` in each place and the last line of the pull-request check print the same 8 characters when the lists are the same.
