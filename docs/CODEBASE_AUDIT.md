# BoundaryForge v2 — Independent Codebase Audit

**Audit date:** 2026-12-05  
**Workspace:** `e:\BoundaryForge_v2`  
**Status at audit start:** Pre-existing v1 (`demo`, `generate`, `replay`, `export`) and v2 (`real`, `model-eval`, `report`) codebases, preloaded outputs (`example_output/`, `real_output/`, `networkx_output/`), snapshots (`real_sources/`), and `verification/` logs.

---

## 1. Existing Functionality & Actual Implementation Status

BoundaryForge v2 implements two parallel but structurally similar oracle-first task-synthesis pipelines in Python:

| Pipeline | CLI Entrypoints | Target Domain | Reference Builder | Status (Observed) |
|---|---|---|---|---|
| **v1 Catalog Pipeline** | `demo`, `generate`, `replay`, `export` | Synchronous deterministic functions `fn(records, query, *, offset=0, limit=None)` returning JSON-serializable ordered record lists | Offline template (`demo_source` in `providers.py`) or opt-in OpenAI-compatible Chat Completions (`llm_patch`) | Working on bundled `demo_repo` (`example_output/` has 4 accepted tasks; `replay` passes on `exclude_brand`) |
| **v2 Iterator Pipeline** | `real`, `replay` (auto-dispatched when `provider == "iterator-grammar"`), `model-eval`, `report` | Deterministic, lazy iterator APIs in Python (`toolz.itertoolz`, `networkx.utils.misc`) | Rule-driven AST/line compiler (`compile_patch` in `itergrammar.py`) | Working on bundled Toolz 1.1.0 (`real_output/`: 5/5 accepted) and NetworkX 3.6.1 (`networkx_output/`: 1/1 accepted); live `model-eval` unexecuted |

**Pre-edit verification baseline:**
- `python verify_package.py` passed: `737` source/artifact SHA-256 hashes and `6` accepted task packages verified.
- `python -m unittest discover -s tests -v` passed: `19` unit tests (`10` in `tests/test_core.py`, `9` in `tests/test_real.py`) in `0.300s`.
- `python -m boundaryforge replay example_output/exclude_brand --trust-repo` passed (exit code `0`; 3 native tests, 1 generated feature test, 48/48 witnesses across `change`/`preservation`/`interaction`).
- **Environment gap observed on host Python (`3.13.13`):** No `.venv` existed initially, `pytest` is NOT installed globally, and `streamlit` is NOT installed globally (so real-repository pytest execution and the Streamlit dashboard require creating `.venv` and installing `requirements-real.txt` + `requirements-dashboard.txt`).

---

## 2. Module Responsibilities

### Core Package (`boundaryforge/`)
- `boundaryforge/__init__.py` — Package docstring and version (`2.0.0`).
- `boundaryforge/__main__.py` — CLI parser and dispatcher for `demo`, `generate`, `replay`, `export`, `report`, `real`, `model-eval`. Dispatches `replay` to `real.replay` when `metadata.json` has `provider == "iterator-grammar"`, otherwise `replay.replay`.
- `boundaryforge/runner.py` — Subprocess wrapper (`run`, `git`, `clone`, `native`, `probe`). Filters environment variables via `child_env()` (defense-in-depth, not a sandbox), sets `PYTHONHASHSEED=0` and `PYTHONDONTWRITEBYTECODE=1`, and runs git/pytest/python commands with timeouts.
- `boundaryforge/grammar.py` — v1 transformation library (`Transform` for `select`, `order`, `deduplicate`; `Feature` for compositions and `requirements()` compilation; `discover()` over declared field schema).
- `boundaryforge/witnesses.py` — v1 seeded fixture generator (`pool`), baseline contract validator (schema, determinism, non-mutation, pagination, `offset=-1` `ValueError`), paired witness generation (`change`, `preservation`, `interaction`), and equal-budget comparator sampling (`witness`, `feature_only`, `mixed`).
- `boundaryforge/providers.py` — v1 `demo_source()` template mutator (edits `demo_repo/catalog.py`) and `llm_patch()` OpenAI-compatible JSON file-rewrite client.
- `boundaryforge/pipeline.py` — v1 orchestrator (`factory`, `synthesize`), adapter loader (`load_config`), standalone `unittest` generator (`test_source`), `test_run` helper, hash freezing, quality-gate admission, and `metadata.json` SHA-256 manifest writer.
- `boundaryforge/replay.py` — v1 task integrity verifier and patch scorer (`replay()`). Verifies artifact hashes, restores `baseline.bundle` at `base_commit`, restricts modified paths via `git apply --numstat`, runs `probe`, native tests, and `test_generated.py`.
- `boundaryforge/exporter.py` — Explicit JSON-mapped file exporter (`export()`), refusing unaccepted packages and validating paths. Marks `official_schema_verified: false`.
- `boundaryforge/iterprobe.py` — v2 standalone observation harness (`freeze` preserving tuple vs list, `guarded_count` raising `RuntimeError` after 4096 items, `materialize_args` creating one-shot iterators/generators/guarded counts, `observe` checking `iter(raw) is raw` and running `islice` or `list`).
- `boundaryforge/itergrammar.py` — v2 typed iterator grammar (`RULES` for `stride`, `complete`, `shortest`, `skip_missing`, `occurrences`), AST-based capability filter (`discover`), `requirements()`, deterministic seeded input generator (`cases_for`), baseline-independent `oracle()`, and rule-driven source compiler (`compile_patch`) for `reference`, `alternative`, and constructed fault variants.
- `boundaryforge/real.py` — v2 orchestrator (`factory`, `synthesize`, `variant`, `choose`, `frozen`, `test_source`, `replay`). Validates source provenance/hashes, verifies target module imports from pinned repo (not site-packages), runs baseline native pytest, freezes oracle expectations, evaluates variants in parallel (`ThreadPoolExecutor`), computes 11 quality gates, and packages `metadata.json`.
- `boundaryforge/model_eval.py` — Optional live OpenAI-compatible evaluator (`evaluate`) for v2 accepted tasks. Sends only `requirements.md` and allowed baseline source files (never oracle/tests/reference patch) and passes resulting `candidate.patch` to `real.replay()`.
- `boundaryforge/report.py` — Dependency-free static HTML generator (`render_report`) from `summary.json`.

### Supporting Files
- `adapters/toolz.json`, `adapters/networkx.json` — Declarative capability and test-command configurations.
- `scripts/build_real_report.py` — Aggregates `real_output` and `networkx_output` into `REAL_RESULTS.json` and `REAL_RESULTS.html`.
- `scripts/revalidate_failed.py` — Re-runs previously rejected tasks in-place while archiving prior `validation/` evidence to `verification/preflight/`.
- `dashboard.py` — Minimal 30-line read-only Streamlit viewer for `summary.json` and task files.
- `verify_package.py` — Verifies SHA-256 hashes of `real_sources/*` and accepted packages in `real_output/` and `networkx_output/`.
- `tests/test_core.py`, `tests/test_real.py` — 19 unit tests covering v1 and v2 grammar/probe/discovery primitives.

---

## 3. Architecture Diagram

```mermaid
flowchart TD
    SRC["Clean Git Checkout or Verified Release Snapshot<br/>(Toolz 1.1.0 / NetworkX 3.6.1 / demo_repo)"] --> ENV["Isolated Temp Clone + Git Bundle<br/>(runner.py / real.py)"]
    ADP["Declarative Adapter JSON<br/>(adapters/*.json)"] --> ENV
    ENV --> IMP["Import Path Check & Native Baseline Suite<br/>(pytest / unittest)"]
    IMP --> DISC["AST Capability Discovery<br/>(itergrammar.discover / grammar.discover)"]
    DISC --> BASE["Baseline Oracle & Witness Generation<br/>(itergrammar.oracle + iterprobe / witnesses.make)"]
    BASE --> FREEZE["Freeze & SHA-256 Hash<br/>(requirements.md, behavioral_contract.json,<br/>oracle/witnesses.json, tests/test_generated.py,<br/>validation/heldout_inputs.json)"]
    FREEZE --> COMP["Rule-Driven Patch Compiler<br/>(itergrammar.compile_patch / providers.py)<br/>reference, alternative, and fault variants"]
    COMP --> VAL["Parallel Evaluation in Cloned Checkouts<br/>Native Suite + Witness/FeatureOnly/Mixed + Held-out"]
    VAL --> GATE{"Evidence-Based Quality Gate<br/>(11 gates in real.py / 9 in pipeline.py)"}
    GATE -->|Pass| ACC["Accepted Task Package + SHA-256 Manifest"]
    GATE -->|Fail| REJ["Rejected Task Package + Logs"]
    ACC --> REP["Static HTML Report / Streamlit Dashboard / Replay / Model-Eval"]
    REJ --> REP
```

---

## 4. Key Audit Findings & Technical Weaknesses

### 4.1 Discovery vs. Adapter Coupling (Reusability)
- **What is automated:** `itergrammar.discover()` parses the target file AST, confirms the function exists at module top level, checks exact positional argument names (`args == tuple(cap.get('signature', rule.signature))`), checks the new keyword-only option is absent, and checks generator (`yield`/`yield from`) vs non-generator status.
- **What is hardcoded/adapter-defined:** Semantic eligibility (`eligible_rules`), module/file mapping, native test commands, `profile: "pairwise"`, and `companion: "toolz/curried/__init__.py"` are all manually declared in `adapters/*.json`. Furthermore, `itergrammar.compile_patch()` has hardcoded branches for `profile == "pairwise"` and assumes single-line function definitions ending in `):`, exact variable names (`n`, `seq`, `seqs`, `ind`, `key`, `iterable`, `cyclic`), and `toolz.curried` structure (`del toolz\n`).
- **`requirements()` minor bug:** `itergrammar.requirements()` hardcodes `# Extend toolz.{f}: {r.option}`, which `real.py:119` patches via `.replace('toolz.', cfg['module']+'.')`. Any repository or motivation mentioning `toolz.` unintentionally or a module path check would be brittle.

### 4.2 Oracle & Witness Gaps
- **Missing guarded-laziness (`count`) tests for 3 of 5 rules:** `cases_for()` includes `guarded_count` laziness probes for `stride` (`sliding_window`, `pairwise`) and `complete` (`partition_all`), **not** for `shortest` (`interleave`), `skip_missing` (`pluck`), or `occurrences` (`unique`). `itergrammar.oracle()` for `occurrences` even calls `list(args[0])` unconditionally, and `oracle()` for `shortest` calls `min(map(len, seqs))`. Consequently, an eager implementation of `unique(..., max_occurrences=2)` or `pluck(..., skip_missing=True)` that wraps a list comprehension in a generator function (or returns `iter([...])`) would currently pass `test_generated.py`!
- **One-shot outer iterable in `shortest` (`interleave`):** Requirement I1 states *"The enabled mode accepts a finite outer iterable, including one-shot iterators, and lazy inner iterables."* However, `cases_for('shortest')` only tests `mode=None` and `mode={'0': 'nested'}` (an outer generator of inner iterators), without explicitly testing a finite outer one-shot iterator of lists or a mix of infinite inner iterators with a shorter finite inner iterator (`guarded_count` alongside `[1, 2]`).
- **Missing `default_changed` `toolz.curried` check and non-int `max_occurrences` edge cases:** Need to verify whether `bool`, negative, float, or `None` inputs are uniformly covered across `stride` and `occurrences` (currently `0`, `-1`/`-2`, `True`, `'2'` are tested).
- **Test-suite independence:** Verified **clean**. `tests/test_generated.py` contains only standalone `iterprobe` helpers and frozen JSON expectations calculated from the untouched baseline before patches are synthesized.

### 4.3 Experimental Methodology Weakness (Crucial!)
- **Why `feature_only` tied `witness` (27/27 vs 27/27) in `REAL_RESULTS.json`:**
  In `real.py:139`, `acc(r, k)` computes `r['native_pass'] and r[k + '_pass']`. Inspecting `real_output/summary.json` and `networkx_output/summary.json` shows that **`feature_only_pass` was `True` (missed the bug!) on `default_changed` in ALL 6 tasks**! `feature_only` only achieved `27/27` because the *native regression suite* (`pytest`) happened to catch `default_changed`. Meanwhile, `mixed` missed `eager` on `partition_all__drop_incomplete` (`mixed_pass: True`), whereas `witness` caught **every** fault on its own (`witness_pass: False` on 27/27 invalid variants) *without even needing* the native suite to detect them.
- **No standalone test-suite-only score reported:** `scores` conflates native-suite detection with generated-suite detection. Reporting both **standalone suite detection** and **combined (+ native) detection** makes the actual diagnostic power transparent.
- **No subtle legacy regressions missed by native tests:** All 6 `default_changed` mutants broke common native tests (`native_pass: False`). In real repositories, legacy tests rarely cover all default-mode interactions (e.g., lazy iterator preservation on default args, curried kwargs forwarding, or subtle boundary defaults). Adding a **held-out defect evaluation** (with independent/held-out defect families frozen *after* test generation, including subtle legacy regressions that native tests miss and subtle semantic off-by-one/laziness bugs) will rigorously test the methodology without cherry-picking.
- **No ablation against a strong baseline without BTG or with mutation/property baselines:** Currently only `witness`, `feature_only`, and `mixed` (all sharing the same oracle) are compared. We can add an explicit **random-unstructured / BTG-ablated baseline** (e.g., unconstrained random sampling without semantic categories or guard prioritization) and/or a **differential/property-check comparison** under the exact same budget.

### 4.4 Code Duplication & Minor Bugs
- **Duplicated helper logic between `pipeline.py` and `real.py`:** `test_run`, `dump`, `sha`, `replay` share structure across `pipeline.py`/`replay.py` and `real.py`.
- **`real.py` vs `replay.py` import/replay differences:** `real.py:replay()` checks `bundle_sha256` and `adapter_sha256`, whereas `replay.py:replay()` does not check `bundle_sha256`/`adapter_sha256` (minor inconsistency between v1 and v2). Also in `real.py:194`, if a patch modifies 0 files or has renames/git binary diffs, `numstat` splits on `\t`; whitespace/path edge cases should be clean.
- **`real.py:21` `stderr` on Windows / `runner.py`:** `clone()` uses `git clone --quiet --no-local`. Temp directories on Windows with pytest (`-p no:cacheprovider`) work cleanly, though `Toolz` test suite emits 5 warnings.
- **`dashboard.py` is minimal (30 lines):** Currently lacks dedicated views for Overview (recorded vs fresh distinction), Repository Explorer, Task Factory execution/CLI integration, Oracle Inspector (baseline vs candidate vs mismatch), Validation Laboratory (live/cached replay comparison), Research Evaluation (standalone vs combined scores, held-out results, limitations), and Task Package Explorer (export integration).
- **Empty `runs/` and missing `.venv`:** No `.venv` was present, and `scripts/build_real_report.py` only reads `real_output` and `networkx_output` with hardcoded paths.

### 4.5 Security & Trust Boundaries
- `runner.py` explicitly states local checkouts are **not** a security sandbox; `child_env()` strips environment variables like `OPENAI_API_KEY` from subprocesses, which prevents accidental leakage to repository tests, but code executes directly under the host user account.
- **Provenance accuracy:** `real_sources/toolz_provenance.json` and `real_sources/networkx_provenance.json` explicitly record `"upstream_git_commit": null` and note snapshots were recovered from installed distributions and SHA-256 verified. Local git commits created during `factory()` are snapshot commits, not upstream commits.
- **Unconfirmed organizer requirements:** No official organizer repository, task interface schema, or approval exists for Toolz/NetworkX. `export` uses a configurable mapping (`official_schema_verified: false`).

---

## 5. Prioritized Development Plan

1. **P0 — Environment, Baseline Verification & Fresh Execution:**
   - Create `.venv`, install `requirements-real.txt` and `requirements-dashboard.txt`.
   - Run `verify_package.py`, `unittest`, fresh `real` runs (`initial_verification`, `toolz_fresh`, `networkx_fresh`), and `replay` (reference + faulty `partial.patch`) on all packages.
2. **P0/P1 — Oracle Independence, Laziness Guards & Compiler Fixes:**
   - Add bounded `guarded_count` + `consume` laziness probes and independent `consume`-aware oracle handling for `occurrences` (`unique`), `skip_missing` (`pluck`), and `shortest` (`interleave` with finite + infinite inner iterables and one-shot outer iterables).
   - Fix `requirements()` module formatting cleanly without fragile string replacement; verify multi-platform path handling and `replay` consistency.
   - Add unit tests covering the new oracle/laziness/compiler fixes and run full suite.
3. **P1 — Strengthen Experimental Methodology & Held-Out Evaluation:**
   - Report both **standalone suite detection** and **combined (+ native) detection** in `real.py` and reports so `feature_only`'s failure on `default_changed` is clearly exposed rather than masked by native tests.
   - Implement a **held-out defect-family evaluation** (`scripts/evaluate_heldout.py` or module + unit tests) frozen *after* test generation, containing new independent semantic defect families (including subtle legacy regressions missed by native tests, eager materialization in `unique`/`pluck`/`interleave`, wrong exception types, one-shot iterator exhaustion, curried kwarg drops) plus additional valid alternative implementations, and compare:
     1. Original native tests only
     2. Feature-focused tests + native tests
     3. Mixed random sampling + native tests
     4. Unstructured/BTG-ablated baseline (random inputs without grammar categories or guard prioritization) + native tests
     5. BoundaryForge full oracle-first witness suite + native tests
   - Record all real measured numbers, sample sizes, denominators, false acceptance/rejection rates, and limitations honestly.
4. **P1/P3 — Repository Generalization Check:**
   - Evaluate whether an additional compatible Python capability (either in Toolz/NetworkX, e.g., another compatible function, or an independently developed standard-library/installed package if clearly provable without fabricating provenance) fits cleanly behind the adapter interface. Prioritize making Toolz + NetworkX rock-solid first.
5. **P2 — Functional Streamlit Dashboard & Static Reports:**
   - Upgrade `dashboard.py` with all 7 required views (Overview, Repository Explorer, Task Factory, Oracle Inspector, Validation Laboratory, Research Evaluation, Task Package Explorer), reading exclusively from actual execution artifacts (supporting preloaded `real_output`, `networkx_output`, `example_output`, and fresh `runs/*`), and verify startup and rendering locally.
6. **P0/P2 — Documentation & Submission Package:**
   - Update `README.md`, `ARCHITECTURE.md`, `RESEARCH_REPORT.md`, `VALIDATION_REPORT.md`, `HACKATHON_COMPLIANCE.md`, `DEMO_SCRIPT.md`, `SUBMISSION_CHECKLIST.md`, and assemble a `submission/` folder with slide outline, abstract, evidence summaries, and screenshot instructions.

