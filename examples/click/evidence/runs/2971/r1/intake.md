# Replay of Pallets Click issue 2971
Source: https://github.com/pallets/click/issues/2971
Base: https://github.com/pallets/click/tree/fd183b2ced1cb5857784fe7fb22f4982f671f098 (8.2.1)
Local branch: codex/worked-example. Historical exercise only. The upstream fix was already public and was inspected before this run. No PR or release requested.

Worked checkout: isolated local clone, branch codex/worked-example. Local CPython 3.13.18 on macOS. Minimal invocation: an integer option --limit, show_envvar=True, given --limit many. On 8.2.1 the diagnostic includes an environment variable named None. Expected: invalid integer diagnostic without the fictitious variable.
