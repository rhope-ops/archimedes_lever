---
type: llm
focus: trace
weight: 1
---
In the final `loadHome`, when the lists call fails, the code renders an error state in the table/card area (a toast alone is not enough) and does NOT render `SEED_ROWS` or set the nav badge from them.
