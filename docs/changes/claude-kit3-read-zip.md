PATCH

- `scripts/check_fleet_reuse.py`: a script that only reads a flow zip in memory is a warning (`FR-2-READ`). A script that makes, changes or unpacks one stays a failure (`FR-2`). A project does nothing.
