# Private-repo relative `.txt` links in `readme_script_check.py`

- **Level:** PATCH (`25.1.1`)
- **Change:** `scripts/readme_script_check.py` now accepts relative repo-root `.txt` links (e.g. `paste/Ion-script.txt`, `scripts/gov/paste/90161Z-R51-round-r1.txt`) alongside `https://raw.githubusercontent.com/...txt` in the standard `Open the script` block so private repos do not return HTTP 404 when clicked on GitHub. Exact link count, file existence, standard block wording, and `go.md` consistency remain enforced.
- **A project must:** Sync `.check.lock` to `v25.1.1` on private repos and change README `Open the script` links from `raw.githubusercontent.com` to relative repo-root `.txt` paths.
