PATCH
New `scripts/workflow_pins.py` (kit only; `scripts/check.sh` step "workflow pins" and its self-test): each caller template in `docs/templates/workflows/` must pin `kit.config.json` `kit_tag` (PIN-TAG), and each `with:` input and `secrets:` name must be defined by the reusable workflow in the work tree and, when the pinned ref is in the clone, at that ref (PIN-INPUT). A pinned ref without the workflow also fails. With `kit_tag` `TODO-TAG` it prints a note and checks the work tree only.
A project must: nothing (kit only).
