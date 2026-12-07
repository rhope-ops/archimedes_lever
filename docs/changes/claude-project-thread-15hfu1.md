MINOR
`reusable-ps51.yml` has a new input `runs_on` (JSON runner labels, default `"windows-latest"`). A private repo can run its Windows PowerShell 5.1 checks on a self-hosted runner, for example `runs_on: '["self-hosted","ps51"]'`, and use no paid Actions minutes.
A project must do nothing. A private repo with a self-hosted runner may pass `runs_on` in its `ps51.yml`.
