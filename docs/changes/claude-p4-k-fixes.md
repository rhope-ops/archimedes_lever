PATCH
Instruction audit fixes K1, K2, K6, K11, K24 (plan 2026-12-12 P4 step 1; freeze exception DEC 4). No rule changed.
- round: the stale section name "Instructions people follow" is now "Text people read" (K1).
- app-ui: `measure.mjs` measures 375 and 1440 px only; 720 px needs a host Playwright script (K2).
- verify, data-change, handoff, personal-data: the "Fleet rules" overlay is merged into the steps, so one text holds each rule (K6).
- personal-data: the stale "kit 25.0.2" note is gone (K11).
- sync: `docs/standards/app-layout-rules.md` now syncs to apps (AGENTS.md Default 10 names it; apps did not have it) (K24).
Projects: run the sync; nothing else to do.
