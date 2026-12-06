# Task: Mutually Exclusive CLI Option Groups (`click-option-exclusive-group`)

**Repository:** `https://github.com/pallets/click` (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
**Target Module:** `click.core` (`src/click/core.py`)
**Subsystem:** Parameter Parsing & Constraint Enforcement

## Problem Motivation

Click options can arbitrate shared variable names, but options with distinct names cannot declare mutual exclusion across CLI flags and environment variables.

## Required Public Interface

`Option(..., exclusive_group: str | None = None)`

## Functional Requirements

- **C1 (Core Feature Behavior):** Add `exclusive_group: str | None = None` to `click.Option` (forwarded via `@click.option`). Reject non-`None`/non-`str` values with `TypeError`. During `Command.parse_args`, if two or more distinct options sharing a non-empty `exclusive_group` are explicitly supplied via command-line arguments or environment variables (`ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`), raise `click.UsageError` citing the conflicting options and group name.
- **P1 (Backward Compatibility & Preservation):** Options with `exclusive_group=None`, options belonging to distinct groups, repeated occurrences of a single `multiple=True` option, and inactive defaults (`DEFAULT` / `DEFAULT_MAP`) remain unaffected. `Option.to_info_dict()` keys must remain backward compatible.
- **I1 (Subsystem Interactions):** Conflicts triggered across a combination of CLI flags and `envvar` inputs must be rejected, `--no-...` secondary flags count as explicit CLI usage, `show_envvar=True` hints appear in error messages, and `resilient_parsing=True` (completion / help probing) must not fail.

## Scope & Constraints

- Work directly against the pinned repository codebase; add no external runtime dependencies.
- All existing native `pytest` tests in the repository must continue to pass without modification.
