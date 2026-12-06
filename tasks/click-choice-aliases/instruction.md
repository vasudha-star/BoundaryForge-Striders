# Task: Canonical Alias Normalization for Choice Parameters (`click-choice-aliases`)

**Repository:** `https://github.com/pallets/click` (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
**Target Module:** `click.types` (`src/click/types.py`)
**Subsystem:** Typed Input Normalization

## Problem Motivation

click.Choice accepts exact or case-folded choice values but lacks canonical alias normalization while keeping help metavars restricted to canonical values.

## Required Public Interface

`click.Choice(..., aliases: Mapping[str, Any] | None = None)`

## Functional Requirements

- **C1 (Core Feature Behavior):** Add optional `aliases: Mapping[str, Any] | None = None` to `click.Choice.__init__`. Validate on construction that every alias target belongs to `self.choices`, raising `ValueError` otherwise. During `Choice.convert`, match canonical choices first; if unmatched, match normalized alias keys and return the mapped canonical choice object from `self.choices`.
- **P1 (Backward Compatibility & Preservation):** `aliases=None` behaves identically to upstream `Choice`. Canonical metavars (`get_metavar`) and missing/invalid choice messages list only canonical `self.choices` without polluting help text, and `Choice.to_info_dict()` keeps exact existing keys.
- **I1 (Subsystem Interactions):** Alias lookup honors `case_sensitive=False`, `ctx.token_normalize_func`, and `Enum`-backed `Choice` definitions, always returning the canonical choice/Enum member.

## Scope & Constraints

- Work directly against the pinned repository codebase; add no external runtime dependencies.
- All existing native `pytest` tests in the repository must continue to pass without modification.
