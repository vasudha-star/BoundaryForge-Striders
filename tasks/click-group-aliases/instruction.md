# Task: Command Group Aliases with Deprecation Warnings (`click-group-aliases`)

**Repository:** `https://github.com/pallets/click` (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
**Target Module:** `click.core` (`src/click/core.py`)
**Subsystem:** Command Group Resolution & Deprecation Warning

## Problem Motivation

Click Group maps subcommand names 1-to-1 in commands dict with no declarative alias routing or deprecated-alias warning emission.

## Required Public Interface

`Group(..., aliases: Mapping[str, str] | None = None, deprecated_aliases: Collection[str] | None = None)`

## Functional Requirements

- **C1 (Core Feature Behavior):** Extend `click.Group.__init__` with optional `aliases` (mapping alias names to canonical subcommand names) and `deprecated_aliases` (collection of deprecated alias names). In `Group.resolve_command`, resolve registered canonical commands first; if absent, resolve matching alias names (respecting `ctx.token_normalize_func`) to the target command using the canonical command name as `cmd_name`, emitting a red `DeprecationWarning` on `stderr` when invoked through a deprecated alias.
- **P1 (Backward Compatibility & Preservation):** Canonical commands take precedence over same-named aliases, `list_commands` / `--help` continue listing only canonical registered commands without duplicating aliases, `Group.to_info_dict()` preserves existing keys, and unknown aliases raise `NoSuchCommand`.
- **I1 (Subsystem Interactions):** Alias resolution and deprecation warnings must work identically inside `chain=True` multi-command invocations and when `ctx.token_normalize_func` normalizes incoming tokens.

## Scope & Constraints

- Work directly against the pinned repository codebase; add no external runtime dependencies.
- All existing native `pytest` tests in the repository must continue to pass without modification.
