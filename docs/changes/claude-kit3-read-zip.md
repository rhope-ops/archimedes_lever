PATCH

- `scripts/check_fleet_reuse.py`: the new `.check` line `fleet-zip-read: <SHA-256> <path>` permits one exact file that reads a flow zip. The check gives the warning `FR-2-READ` for this file. If the file changes, the check fails. Add this line only when the Administrator asks for it.
- No action is necessary in a project.
