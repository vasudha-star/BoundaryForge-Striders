# Task Variation & Subsystem Independence Report (`TASK_VARIATION_REPORT.md`)

**Target Repository:** `https://github.com/pallets/click`  
**Release / Base Commit:** Tag `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, Python `>=3.11`, `BSD-3-Clause`)  
**Generator Pipeline:** BoundaryForge Compositional Behavioral Transformation Grammar (BTG) + Behavioral Witness Engine (BWE)

---

## 1. Substantive Variation Summary

All five generated Click tasks start independently from the unmodified `8.5.1` upstream commit (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), introduce distinct public interfaces across three separate Click source modules, and target five non-overlapping CLI subsystems:

| # | Harbor Task ID | Module & Symbol | Click Subsystem | BTG Transformation Family | New Public Contract | Why Non-Overlapping / Substantive |
|---|---|---|---|---|---|---|
| **1** | `click-option-exclusive-group` | `click.core.Option` & `Command.parse_args` (`src/click/core.py`) | Parameter Parsing & Constraint Enforcement | Conditional Constraint Enforcement | `Option(..., exclusive_group: str | None = None)` | Enforces source-aware mutual exclusion across distinct parameter names (`COMMANDLINE` / `ENVIRONMENT` vs inactive defaults) inside argument parsing without rejecting `resilient_parsing`. |
| **2** | `click-group-aliases` | `click.core.Group` (`src/click/core.py`) | Command Group Resolution & Deprecation Warning | Command Resolution & Output Augmentation | `Group(..., aliases: Mapping[str, str] | None = None, deprecated_aliases: Collection[str] | None = None)` | Extends subcommand routing with alias resolution, canonical command precedence, `token_normalize_func` propagation, `chain=True` support, and `stderr` `DeprecationWarning` output while keeping help command listings canonical. |
| **3** | `click-help-hidden-if` | `click.core.Option` & `Command.shell_complete` (`src/click/core.py`) | Context-Aware Help Projection & Completion | Conditional Output Projection | `Option(..., hidden_if: Callable[[Context], bool] | None = None)` | Evaluates dynamic context predicates (`ctx.obj`, environment state, parent group context) during `--help` formatting and `ShellComplete`, while keeping runtime CLI parsing active for dynamically hidden options. |
| **4** | `click-prompt-max-retries` | `click.termui.prompt` (`src/click/termui.py`) | Interactive Terminal UI & Retry Policy | Stateful Interactive Retry Policy | `click.prompt(..., max_retries: int | None = None)` | Replaces unbounded prompt loops with stateful failure counting shared across `value_proc` conversion errors and `confirmation_prompt` mismatches, preserving `hide_input` masking and `default` fallback. |
| **5** | `click-choice-aliases` | `click.types.Choice` (`src/click/types.py`) | Typed Parameter Validation & Normalization | Parameter Type Input Normalization | `click.Choice(..., aliases: Mapping[str, Any] | None = None)` | Validates alias targets against declared choices (including `Enum` members) at construction, normalizes shorthand tokens honoring `case_sensitive` and `token_normalize_func`, and keeps help metavars restricted to canonical choices. |

---

## 2. Explicit Feature-Absence & Anti-Duplication Checks

1. **AST Inspection (`boundaryforge.click_grammar.discover_click`):** Parsed `src/click/core.py`, `src/click/termui.py`, and `src/click/types.py` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` and verified that none of `exclusive_group`, `aliases`, `deprecated_aliases`, `hidden_if`, `max_retries`, or `Choice(..., aliases=...)` exist in upstream Click `8.5.1`.
2. **Option-Dependency Avoidance:** Candidate direction **D** (*configurable option dependency rules*) was intentionally rejected in favor of `click-choice-aliases` (`click.types.Choice`) so Task 1 (`exclusive_group`) and Task 5 operate on completely separate subsystems (`Command.parse_args` vs `ParamType` conversion) rather than two parameter-coupling rules.
3. **Patch Independence:** All 5 reference patches apply directly to clean clones of `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (zero stacked dependencies between tasks).
4. **Compatibility Preservation:** Every task keeps `Option.to_info_dict()`, `Group.to_info_dict()`, and `Choice.to_info_dict()` schemas unchanged so upstream introspection contracts in `tests/test_info_dict.py` remain 100% intact.

