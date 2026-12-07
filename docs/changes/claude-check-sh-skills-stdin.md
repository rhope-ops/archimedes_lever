PATCH
`scripts/check.sh` step "skills well-formed" passes its script with `python3 -c`, not on stdin. Each step runs as a background job, and a background job reads /dev/null, so `python3 -` got an empty script: the step passed without checking any skill on Linux, and hung in the Windows Python 3.13 REPL. A misnamed SKILL.md now fails the step.
A project must: sync the kit.
