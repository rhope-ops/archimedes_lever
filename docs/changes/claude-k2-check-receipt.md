PATCH
scripts/check.sh: a pass on a clean tree now also writes .git/check-receipt ("<tree sha of HEAD> <lane> PASS"); a failed run removes it. check_sh_test.sh covers both.
scripts/deliver.py merge: refuses a pull request whose head tree is not the receipt's tree (the check ran on other content). With no receipt, or a head not in the local clone, it prints a WARN line and goes on, because CI still checks the pull request. New self-test case.
scripts/check_lock.py: self-test cases for "mode": "cached" locks (tracked files and package-installed files are both verified, changed and missing ones fail). verify() already hashes every locked file on disk, so no code change was needed there.
