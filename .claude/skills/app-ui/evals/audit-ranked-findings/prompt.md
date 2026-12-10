---
allowed_tools: [Read]
---
Please audit the UI of our Rhope-Ops Beacon app page (`app/beacon.html`). I cannot give you a browser, so here are the Playwright numbers I measured with invented data, Light theme. The page uses the shared app shell (top band, rail, `shell-option-c.css`); everything under `.main` is Beacon's own code.

At 390x844 (`document.documentElement` has `overflow-x: clip`; the page shows no horizontal scrollbar):
- `.rail-status`: text width 352 px, visible width 98 px.
- `.main .table-wrap`: `scrollWidth` 590 px, `clientWidth` 390 px.
- Body text in `.main` cards: computed `font-size` 11 px. Status badges: 9.5 px.
- Filter token remove buttons: 14x10 px. Advanced-panel inputs: 200x16 px.
- `.cell-sub` second line: `opacity: .75` on the ink colour, contrast 3.53:1.

At 1440x900: 0 console errors, no overflow, top band 64 px, red X 40x40 and centred.

Give me the audit result.
