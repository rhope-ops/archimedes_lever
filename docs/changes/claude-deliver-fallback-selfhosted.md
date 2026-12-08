PATCH
`scripts/deliver.py check-fallback` now ignores Actions runs whose jobs all ran on self-hosted runners (for example the ps51 workflow). Only the run that holds the required `checks` status decides. It still refuses when that run is active, succeeded, or failed after running steps.
A project must do nothing.
