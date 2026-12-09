---
allowed_tools: [Read]
---
Please audit the UI of our Rhope-Ops Beacon app page (`app/beacon.html`). I cannot give you a browser, so here are the Playwright numbers I measured with invented data, Light theme. The page uses the shared app shell (top band, rail, `shell-option-c.css`); everything under `.main` is Beacon's own code.

At 390x844 (`document.documentElement` has `overflow-x: clip`):
- `.rail-status` (shell): text width 352 px, visible width 98 px, `white-space: nowrap; text-overflow: ellipsis`.
- `.main .table-wrap` (app): `scrollWidth` 590 px, `clientWidth` 390 px; no scrollbar shows because of the `clip`.
- Body text in `.main` cards (app): computed `font-size` 11 px. Status badges: 9.5 px.
- Filter token remove buttons (app): 14x10 px. Advanced-panel inputs (app): 200x16 px.
- `.cell-sub` second line (app): `opacity: .75` on the ink colour, contrast 3.53:1.

At 1440x900: 0 console errors, no overflow, top band 64 px, red X 40x40 and centred.

Give me the audit result.
