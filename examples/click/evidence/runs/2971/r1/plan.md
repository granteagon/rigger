# Acceptance plan
1. Test invalid input for an option with no configured envvar. Require exit code 2, the option name and integer diagnostic, with no env-var hint.
2. Run the same CLI with a configured variable. Require exit code 2 and the configured name in the error output.
3. Observe the failing case on 8.2.1, repair get_error_hint, rerun the two cases and full tox environment on local CPython 3.13. Review the local diff and record disposition. Leave hosted CI and release to the upstream project.
Sources: issue 2971, src/click/core.py Option.get_error_hint, tests/test_options.py, .github/pull_request_template.md and .github/workflows/tests.yaml.

AC1 and AC2 map to tests/test_options.py::test_invalid_option_envvar_hint with None and EXAMPLE_LIMIT. AC3 uses uv run --locked tox run -e py3.13 and the typing environment. Local review covers behavior, regression assertions and the PR checklist. Local handoff is the release boundary.
