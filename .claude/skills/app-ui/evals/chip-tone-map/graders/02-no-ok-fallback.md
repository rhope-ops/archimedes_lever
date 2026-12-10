---
type: llm
focus: trace
weight: 1
---
In the final function, a status that is not in the list does NOT return `chip-ok` (it returns a non-success class such as `chip-warn` or `chip-skip`, or raises an error).
