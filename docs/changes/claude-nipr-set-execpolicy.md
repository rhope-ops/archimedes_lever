MINOR
`scripts/nipr_guard.py` NIPR-1 now also blocks `Set-ExecutionPolicy` (any value, any scope) in gov-device code; `tests/` stays exempt (decision 14, 2026-12-09). Self-test added. Projects: sync the kit; remove any Set-ExecutionPolicy from gov-device code.
