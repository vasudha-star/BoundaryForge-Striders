# Task: Context-Aware Conditional Help Option Visibility (`click-help-hidden-if`)

**Repository:** `https://github.com/pallets/click` (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
**Target Module:** `click.core` (`src/click/core.py`)
**Subsystem:** Context-Aware Help Projection

## Problem Motivation

Click Option.hidden only supports a static boolean, preventing context-driven conditional visibility in generated help output.

## Required Public Interface

`Option(..., hidden_if: Callable[[Context], bool] | None = None)`

## Functional Requirements

- **C1 (Core Feature Behavior):** Add `hidden_if: Callable[[Context], bool] | None = None` to `click.Option`. Raise `TypeError` at construction time if `hidden_if` is neither `None` nor callable. Evaluate `hidden_if(ctx)` dynamically in help record rendering (`get_help_record`) and shell completion (`Command.shell_complete`), omitting the option when `hidden` is `True` or `hidden_if(ctx)` evaluates truthy.
- **P1 (Backward Compatibility & Preservation):** Static `hidden=True` continues hiding the option unconditionally, `hidden_if=None` preserves exact help formatting, `Option.get_help_spec(ctx)` and `Option.to_info_dict()` retain exact existing behavior, and an option hidden from help remains accepted when passed on CLI.
- **I1 (Subsystem Interactions):** `hidden_if(ctx)` receives the live invocation `Context`, enabling dynamic hiding based on `ctx.obj`, environment variables, or parent group context in subcommands, and is respected by both `--help` output and `ShellComplete` option completion.

## Scope & Constraints

- Work directly against the pinned repository codebase; add no external runtime dependencies.
- All existing native `pytest` tests in the repository must continue to pass without modification.
