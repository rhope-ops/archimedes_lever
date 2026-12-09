PATCH
`reusable-ps51.yml` takes an optional `RHOPE_READ_TOKEN` secret. When the repo has `scripts/anax_stub.py`, a new step fills `.anax-cache` (`anax_stub.py build --check`) before the unit tests, so app tests that read the locked engine files pass on the runner. The token is in that step only. The `ps51.yml` template passes the secret.
A project must: pass `RHOPE_READ_TOKEN: ${{ secrets.RHOPE_READ_TOKEN }}` in its `ps51.yml` caller (copy the template), and keep the `RHOPE_READ_TOKEN` repo secret set.
