MINOR
`docs/rules/python.md` item 3 names the short `-c` loader that reads the code from standard input and runs it (Ion's approved form, `src/PythonScan.psm1`); it may drop a UTF-8 BOM first and holds no other code (rule text: MINOR, deliver release.md). Correction to the 2.3.0 CHANGELOG row, "A project must" step 4: Ion trims its "Python speed-up" rule to the winget offer and its own find order (ion #408, the Administrator: "Trim the duplicate"); it does not delete it.
Apps: nothing to do; the sync copies the new python.md.
