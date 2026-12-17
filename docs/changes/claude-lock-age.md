MINOR
Session check-in shows the Anax engine lock age (the Administrator, 2026-12-17: "add the lock-age check"). In a repo with `scripts/anax.lock.json`, `scripts/session_checkin.sh` reads its `tag` (engine-vNN), reads the newest engine-v* tag of rhope-ops/anax with one `git ls-remote --tags` (no token), and prints `lock age: engine-vNN, newest engine-vMM, behind K`, plus a WARN line when K is 1 or more. Offline, or a lock with no engine-vNN tag: `lock age: unknown (...)`; it never fails the check-in.
Projects: nothing to do. A WARN line means: take the new engine in a lock update PR.
