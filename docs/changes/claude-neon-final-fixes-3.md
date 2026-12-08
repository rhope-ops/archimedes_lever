PATCH
sync_baseline.py no longer records the full-tier scripts in the lock of a starter repo in cached mode. The fleet sync accepts a repo URL that ends in .git, skips the kit repo itself, and stops with an error when no repos are listed.
A project must do nothing.
