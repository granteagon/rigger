# Local implementation
Base fd183b2ced1cb5857784fe7fb22f4982f671f098. The example's replay.patch SHA-256 is 0cd888143159b9a1f305db323fd5249b7d3c92a699c81658d1b6190e7c50490f. It covers every deliverable diff in CHANGES.rst, src/click/core.py and tests/test_options.py. Test-only hunk first; then the one-line guard and changelog. AC1, AC2 and AC3 exercised on CPython 3.13.18/macOS.
- red: `uv run --locked tox run -e py3.13 -- tests/test_options.py::test_invalid_option_envvar_hint` exited 1. 1 failed, 1 passed.
- green: `uv run --locked tox run -e py3.13 -- tests/test_options.py::test_invalid_option_envvar_hint` exited 0. 2 passed.
- suite: `uv run --locked tox run -e py3.13` exited 0. 740 passed, 22 skipped, 1 xfailed.
- typing: `uv run --locked tox run -e typing` exited 0. Success: no issues found in 25 source files.
