PATCH
Speed up three self-tests with the same coverage: merge_rows_test runs its fuzz cases in-process (5 real command-line runs stay); check_content gains load_seconds() so the hook load timer is unit-tested instead of waited for (8 s); code_standard drops its own E501 width re-implementation (ruff checks E501; a missing ruff prints SKIP).
