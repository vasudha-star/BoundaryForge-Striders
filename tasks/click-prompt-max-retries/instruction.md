# Task: Bounded Retry Policy for Interactive Prompts (`click-prompt-max-retries`)

**Repository:** `https://github.com/pallets/click` (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
**Target Module:** `click.termui` (`src/click/termui.py`)
**Subsystem:** Interactive Prompt Retry Policy

## Problem Motivation

click.prompt loops unboundedly on conversion errors and confirmation mismatches instead of allowing callers to enforce a finite retry budget.

## Required Public Interface

`click.prompt(..., max_retries: int | None = None)`

## Functional Requirements

- **C1 (Core Feature Behavior):** Add `max_retries: int | None = None` to `click.prompt`. Reject booleans, non-integers, or negative integers with `ValueError`. When `max_retries` is non-negative, allow at most `max_retries` retry attempts after an initial failed type conversion (`UsageError`) or confirmation mismatch (`max_retries + 1` total attempts). When exhausted, emit the error for the failed attempt and raise `UsageError('Maximum prompt retries (<n>) exceeded.')`.
- **P1 (Backward Compatibility & Preservation):** `max_retries=None` retains existing unbounded retry behavior until valid input or abort. Valid input within the allowed budget returns the converted value, and `default` fallback on empty input works identically.
- **I1 (Subsystem Interactions):** Counts both `value_proc` conversion failures and `confirmation_prompt` mismatches against the same bounded retry counter while preserving `hide_input=True` masking of invalid values in error output.

## Scope & Constraints

- Work directly against the pinned repository codebase; add no external runtime dependencies.
- All existing native `pytest` tests in the repository must continue to pass without modification.
