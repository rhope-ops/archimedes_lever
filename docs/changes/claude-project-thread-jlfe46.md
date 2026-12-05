PATCH
Token log: a push to the private log repo now runs from the hook's own folder (home()/no-repo), so a red check lane in the session repo (a shallow cloud clone always runs it) no longer holds the log back. The hook applies the session repo's guards itself: noreply author and committer e-mails and, in a repo with `.check`, the content check with `--require-denylist` on every pushed file.
A project must do nothing: the installed hook updates itself from the next release tag.
