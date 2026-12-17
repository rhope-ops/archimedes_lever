MINOR
.github/workflows/reusable-ps51.yml: the cache step also fills .schima-cache when scripts/schima_stub.py and scripts/schima.lock.json exist. It uses the same RHOPE_READ_TOKEN and host (api.github.com). The step now also runs for a repo that has a Schima lock and no Anax stub. If the Schima fetch fails, the job fails at the end, as for the Anax cache.
scripts/schima_stub.py: new `--fetch` mode. It fills and verifies the cache, then stops. It runs no Schima code. The self-test covers it.
A repo with a Schima lock now needs RHOPE_READ_TOKEN passed to the ps51 workflow, as an Anax repo does. A Flow ZIP test on the ps51 runner can then fail on a missing ZIP instead of skipping it.
A project does nothing; the kit sync brings both files.
