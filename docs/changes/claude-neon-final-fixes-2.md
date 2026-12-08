PATCH
The air-gap check in shell_lists_test.js now sees an outside host (it stripped every "//" before, so it could never fail) and tests itself.
sync_baseline.py reads and writes kit files as UTF-8 with LF and ignores CRLF when it compares a file with the baseline, so a Windows checkout is not seen as changed.
A project must do nothing.
