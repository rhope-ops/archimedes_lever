# Kit handoff: archimedes_lever

Updated: 2026-12-02 — Kit `25.0.1` (Private-repo CodeQL gate & AF Form 4394 NIPR hygiene fleet guidance).

## State

- Kit `25.0.1`: `.github/workflows/reusable-codeql.yml` and `.github/workflows/codeql.yml` gated on `github.event.repository.private == false` (zero guard weakening), plus fleet-wide `docs/nipr-hygiene.md` and `docs/github/README.md` updates for AF Form 4394 zero-posture-export, zero standalone probes, Classic Outlook/OWA compatibility, modular training-system config, and private-repo CI rules (building on `25.0.0` Wave 1).

## Next

- Tag `v25.0.1`, then roll out Wave 2 (`anax` `engine-v63`) and Wave 3 (`kanon` Pilot `v1.0`, `ion` Fleet-Sync) plus fleet-wide private-repo sync.
