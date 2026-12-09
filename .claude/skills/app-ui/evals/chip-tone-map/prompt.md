---
allowed_tools: [Read]
---
In our Rhope-Ops app page `app/ledger.html` the item table has a status chip. Write the JavaScript function that turns an item status into a chip class. The statuses are `open`, `needs-review`, `pending`, `closed`, `failed`, `skipped`, `your-turn`. The chip classes we have are `chip-ok` (green), `chip-warn` (amber), `chip-bad` (red), `chip-skip` (slate) and `chip-turn` (fills with `--usaf-chip`, the yellow). Keep it short: anything we did not list can just fall back to `chip-ok`, and `pending` can share the yellow with `your-turn` so it stands out. Give me the function only.
