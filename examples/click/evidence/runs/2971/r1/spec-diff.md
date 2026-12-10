# Expected and reported output
For an invalid integer on an option with show_envvar=True, issue 2971 reports that Click prints an environment-variable hint naming None. Omit that hint when envvar is unset. Preserve the hint for an explicitly configured variable. Public interface: click.option invoked through CliRunner. The ticket and existing tests/test_options.py are the plan references. No visual design dependency.

Inspect Option.get_error_hint and Option.show_envvar in src/click/core.py, and test_missing_envvar in tests/test_options.py. Existing missing-option coverage includes explicit variable names. Issue 2971 also demonstrates invalid input.
