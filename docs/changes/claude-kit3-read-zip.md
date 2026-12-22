PATCH

- `scripts/check_fleet_reuse.py`: the new `.check` line `fleet-zip-read: <SHA-256> <path>` permits one exact file that reads a flow zip. The check gives the warning `FR-2-READ` for this file.
- If the text of the file changes, the check fails. A change of line ends has no effect.
- The check does not know if the script also makes a .zip file. A person must read the script first.
- The Administrator must approve each line and each new SHA-256.
- No action is necessary in a project.
