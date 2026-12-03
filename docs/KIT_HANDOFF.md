# Kit handoff: archimedes_lever

Updated: 2026-12-03 — Kit `25.0.2` (Private-repo PR CI, optional `RHOPE_READ_TOKEN`, & app-only outbound round summaries).

## State

- Kit `25.0.2`: `.github/workflows/reusable-{check,security,review-record}.yml` run automatically on private-repo PRs (GHAS-only `reusable-codeql.yml` remains gated on `private == false`), `reusable-check.yml` + `docs/templates/workflows/check.yml` add optional `RHOPE_READ_TOKEN` scoped strictly to `Repo checks` (B2 secret isolation intact), and `.claude/skills/round/SKILL.md` + `docs/nipr-hygiene.md` + `docs/github/README.md` enforce app-only outbound round summaries (building on `25.0.1` and `25.0.0` Wave 1).

## Next

- Tag `v25.0.2`, then sync `anax` (`engine-v63`), `kanon`, `ion`, `schima`, and `archon` to Kit `v25.0.2` (`mode: "cached"`).
