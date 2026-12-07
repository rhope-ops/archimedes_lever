PATCH
Added docs/standards/fleet-api.json: one entry per public function in the Anax engine/lib scripts, with the app-local names each one replaces and a shipped or planned status.
fleet-modules.md: removed the stale 12-sp-auth.ps1 row; added rows for PnP prerequisite check, app uninstall and WebBridge smoke test; added the function index and FR-6.
check_fleet_reuse.py: new rule FR-6 reports an app script under scripts/gov or src that defines a function a shipped Anax function replaces. The kit now also requires fleet-api.json (FR-5). New self-test cases.
Projects: sync to the next kit release. An app that defines a function such as Start-<App>WebBridge or Install-<App>FlowZip must switch to the Anax function.
