# PATCH: guard tightening from the independent audit (the Administrator, 2026-12-08 18:42 CT: "ok. I approve")

- check.sh `soft_fail` fix is in the other pull request (A1); here: the check-in hook runs only the project script or a real fleet clone and falls back to session_checkin.sh (A2); the PUSH CHECK needs a real kit pre-push file and the name check applies to the DoD tier only (A3, LEV-6, LEV-8).
- `outgoing` sees `g''it commit` and a variable that holds git (A4); the name scan finds other spacing, order, punctuation and a middle initial (A5).
- Release guard: `docs/rules/`, `docs/templates/app-shell/` and `docs/standards/` count as synced files; test record values are `pass`, or `frozen` for Nomos, Poros and Chrysos (A6).
- Hard Rule 8 lists `docs/rules/` (A7). `token_log.py` self-update ignores the pre-reset v2x tags (B1).
