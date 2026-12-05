MINOR
Token log: a push to the private log repo now runs from the hook's own folder (home()/no-repo), so a red check lane in the session repo (a shallow cloud clone always runs it) no longer holds the log back. The hook applies the session repo's guards itself: noreply author and committer e-mails and, in a repo with `.check`, the content check with `--require-denylist` on every pushed file.
New Antigravity rule `.agents/rules/token-log.md` (synced): at the end of each turn, Antigravity logs the turn with `token_log.py --push-turn` and the exact model id (estimates: characters ÷ 4). Untested in Antigravity.
A project must do nothing: the installed hook updates itself from the next release tag, and the next kit sync copies the rule.
