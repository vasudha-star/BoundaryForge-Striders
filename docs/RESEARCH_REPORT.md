# BoundaryForge — Research Report

**Title:** BoundaryForge: Repository-Grounded Feature Task Synthesis through Compositional Executable Oracles  
**Track:** Coding Task Factory (Innodata AI Hackathon 2026)

---

## 1. Problem Motivation

Evaluating AI coding agents on realistic feature additions requires benchmark tasks that provide:
1. A pinned, working software repository baseline.
2. Clear, non-trivial feature requirements compatible with existing public APIs.
3. Automated tests that both **verify the new behavior** and **protect existing behavior and interactions**.

In practice, benchmark construction faces two chronic failure modes:
- **Oracle circularity:** Generating tests by running a candidate or LLM-authored reference patch (or asking an LLM to write both code and assertions simultaneously) couples the test suite to implementation quirks rather than the specification.
- **Regression blind spots:** Feature-only tests omit legacy preservation and cross-feature interactions, while original repository test suites never exercise new options, new error contracts, or laziness guarantees on new parameters.

---

## 2. Related Work (Verified References)

- **SWE-bench:** Jimenez et al. (2024), *"SWE-bench: Can Language Models Resolve Real-World GitHub Issues?"*, ICLR 2024 (arXiv:2310.06770) — establishes repository-grounded execution benchmarks from historical GitHub issues and PR tests, highlighting the need for isolated container/checkout verification.
- **FeatureBench / Feature-level synthesis motivation:** While issue-fixing benchmarks focus on repairing historical bugs using pre-existing PR tests, feature-development task factories must synthesize *new* specifications and *new* independent tests from a working baseline without a pre-existing PR test suite.
- **Differential & Property-Based Testing:** Claessen & Hughes (2000), *"QuickCheck: A Lightweight Tool for Random Testing of Haskell Programs"*, ICFP 2000; McKeeman (1998), *"Differential Testing for Software"*, Digital Technical Journal — motivate generating structured inputs and comparing implementations against an independent reference semantics/model rather than manual assertions alone.
- **Metamorphic Testing:** Chen et al. (1998), *"Metamorphic Testing: A New Approach for Generating Next Test Cases"* — relates to expressing expected behavior of a transformed operation in terms of the original operation's baseline outputs.

---

## 3. Research Gap & Proposed Contribution

Rather than generating tests from a candidate patch or trusting unconstrained LLM assertions, BoundaryForge investigates **joint specification and executable-oracle synthesis** via:
1. **Behavioral Transformation Grammar (BTG):** Typed transformations over public repository interfaces (`stride`, `complete`, `shortest`, `skip_missing`, `occurrences` for deterministic Python iterators; `select`, `order`, `deduplicate` for v1 ordered-record APIs). Requirements (`requirements.md`) and executable oracles (`itergrammar.oracle`) are compiled from the *same* transformation semantics.
2. **Behavioral Witness Engine (BWE):** Generates three explicit witness obligations:
   - **Change witnesses** (`C1`): changed outputs and invalid-option `ValueError` checks.
   - **Preservation witnesses** (`P1`/`P2`/`P3`): omitted/default options, legacy behavior, and companion namespace consistency (`toolz.curried`).
   - **Interaction witnesses** (`I1`): combinations with pre-existing parameters (`cyclic=True`, `key=...`, `ind=[...]`), one-shot iterators, and `4096`-item guarded infinite streams (`guarded_count`, `guarded_count_dicts`, `mixed_count`).
3. **Evidence-Based 11-Gate Admission:** Freezes requirements, oracle expectations, and standalone `unittest` tests (`oracle/frozen_hashes.json`) *before* any patch is synthesized, and admits a task only after passing baseline rejection, reference + alternative pass, fault rejection, repeatability, and fresh `baseline.bundle` patch replay.

---

## 4. Experimental Methodology

### 4.1 Repositories & Tasks
- **Toolz `1.1.0`** (BSD-3-Clause, 35 verified snapshot files, 186 native pytest tests): 5 tasks (`sliding_window__step`, `partition_all__drop_incomplete`, `interleave__stop_at_shortest`, `pluck__skip_missing`, `unique__max_occurrences`).
- **NetworkX `3.6.1`** (BSD-3-Clause, 249 scoped native pytest tests across `test_misc.py`, `traversal/tests`, `test_simple_paths.py`): 1 task (`pairwise__step`, sharing the `stride` rule with `sliding_window__step`).
- **Budget & Splits:** `96` exported test cases per task (`576` total across 6 tasks), drawn from a deterministic development pool (`2,398` cases in `runs/toolz_improved` + `runs/networkx_improved`), alongside `1,858` disjoint held-out input cases (`seed + 100003`) used for oracle verification.

### 4.2 Baselines Compared (Equal Test Budget = 96 per Task)
1. **`native_only`:** Original repository `pytest` suite alone.
2. **`feature_only` + native:** Equal-budget subset containing only non-preservation cases (`change` + `interaction`) + native tests.
3. **`mixed` + native:** Equal-quota sampling across `change`, `preservation`, and `interaction` without error/guard/shape prioritization + native tests.
4. **`unstructured` (BTG-ablated) + native:** Uniform random sampling from the pool without BTG semantic stratification or guard prioritization + native tests.
5. **`witness` (BoundaryForge BTG + BWE) + native:** Full strategy prioritizing error contracts, guarded-laziness probes, companion public modules, semantic categories, and input/output shapes.

To expose masking by native tests, we report **both combined (`+ native`)** and **standalone (`suite_only`)** detection rates.

### 4.3 Post-Hoc Held-Out Evaluation
After freezing `runs/toolz_improved` and `runs/networkx_improved` (verifying `metadata.json` SHA-256 hashes), `boundaryforge/heldout_eval.py` evaluated **30 newly authored candidates** (6 held-out valid implementations + 24 defects across 4 unseen families):
- `heldout_valid` (6): Independent valid implementations (e.g., `partition(n, seq)` for `partition_all`, explicit `while True`/`next` for `interleave`, `collections.defaultdict` for `unique`, `enumerate` generator for `sliding_window` and `pairwise`).
- `subtle_legacy_regression` (6): Eager materialization in default/legacy mode or `None`-replacement with `default` (designed not to trigger finite native tests).
- `type_or_exception_contract` (6): `bool`-coercing `isinstance(..., int)`, returning `list` instead of iterator, or raising `TypeError` instead of `ValueError`.
- `boundary_off_by_one` (6): Off-by-one slice start (`step - 1`), `n - 1` chunk threshold, dropping final round, falsy-value filtering, or `max_occurrences + 1`.
- `oneshot_or_eager_leak` (6): Materializing input or double-iterating one-shot outer iterables in enabled mode.

---

## 5. Actual Measured Results

### 5.1 Development & Reserved-Operator Matrix (`runs/toolz_improved` + `runs/networkx_improved`)
Across 6 accepted tasks (`30` constructed invalid variants including `12` reserved `interaction`/`eager` variants; `12` valid variants):

| Method | Combined Invalid Rejected | Standalone Invalid Rejected | Valid Accepted | Reserved Rejected (Standalone) |
|---|---|---|---|---|
| `native_only` | **6 / 30** (20.0%) | 6 / 30 | 12 / 12 | 0 / 12 |
| `feature_only` | **30 / 30** (100.0%) | **24 / 30** (80.0%) | 12 / 12 | 12 / 12 |
| `mixed` | **26 / 30** (86.7%) | **26 / 30** (86.7%) | 12 / 12 | 8 / 12 |
| `unstructured` (BTG-ablated) | **28 / 30** (93.3%) | **28 / 30** (93.3%) | 12 / 12 | 10 / 12 |
| **`witness` (BoundaryForge)** | **30 / 30** (100.0%) | **30 / 30** (100.0%) | **12 / 12** | **12 / 12** |

**Key finding:** In the earlier preloaded run (`REAL_RESULTS.json`), `feature_only` appeared to tie `witness` (`27/27`) solely because `native_only` caught `default_changed`. Reporting standalone detection reveals that `feature_only` missed **`6/6` `default_changed` regressions**, `mixed` missed **`4/6` `eager` laziness bugs**, and `unstructured` missed **`2/6` `eager` bugs** (`partition_all`, `unique`).

### 5.2 Post-Hoc Held-Out Evaluation (`runs/heldout_eval_results_v2.json`, 254.78s)
Across `6` frozen tasks, `6` held-out valid implementations, and `24` unseen held-out defects:

| Method | Combined Invalid Rejected | Standalone Invalid Rejected | Combined FAR | Combined FRR |
|---|---|---|---|---|
| `native_only` | **0 / 24** (0.0%) | 0 / 24 | **1.0000** | 0.0000 |
| `mixed` (+ native) | **16 / 24** (66.7%) | 16 / 24 | **0.3333** | 0.0000 |
| `unstructured` (+ native) | **20 / 24** (83.3%) | 20 / 24 | **0.1667** | 0.0000 |
| `feature_only` (+ native) | **22 / 24** (91.7%) | 22 / 24 | **0.0833** | 0.0000 |
| **`witness` (BoundaryForge + native)** | **24 / 24** (100.0%) | **24 / 24** (100.0%) | **0.0000** | **0.0000** |

Per-family escapes (candidates that wrongly passed):
- `native_only`: passed `6/6` in every defect family (`24/24` missed).
- `feature_only`: missed `2/6` `type_or_exception_contract` (`step=True` bool coercion on `sliding_window` and `pairwise`).
- `mixed`: missed `2/6` `subtle_legacy_regression`, `2/6` `type_or_exception_contract`, and `4/6` `oneshot_or_eager_leak`.
- `unstructured` (BTG-ablated): missed `2/6` `type_or_exception_contract` and `2/6` `oneshot_or_eager_leak`.
- `witness`: **`0/24` escaped**, and **`6/6` `heldout_valid` implementations passed**.

### 5.3 Runtime Summary
- `runs/toolz_improved` (5 tasks): ~`33.0s` – `38.0s` per task (`175.7s` total generation across 5 tasks).
- `runs/networkx_improved` (1 task): `110.4s` (including scoped pytest invocations over 7 variants + repeatability + replay).
- Held-out evaluation (30 variants across 6 tasks): `254.78s` total (`~8.5s` per candidate).

---

## 6. Threats to Validity & Limitations

1. **Author-constructed evaluation sets:** Both development variants and held-out defect families were written by the project team, not independent human annotators or frontier coding models.
2. **Scoped native regression for NetworkX:** Full NetworkX test suite takes many minutes and optional backends; we run a documented 249-test subset (`test_misc.py`, `traversal/tests`, `test_simple_paths.py`).
3. **Adapter-declared eligibility:** Semantic compatibility and companion file paths (`toolz/curried/__init__.py`) are declared in `adapters/*.json` rather than automatically inferred for arbitrary codebases.
4. **Snapshot provenance:** Toolz `1.1.0` and NetworkX `3.6.1` were recovered from installed distributions (`upstream_git_commit: null`) and SHA-256 verified, not cloned from GitHub; local Git commits differ per run timestamp.
5. **No live model scores:** `model-eval` was not run because API credentials were not supplied.
6. **No organizer confirmation:** Neither the target repository nor the official submission schema has been confirmed by hackathon organizers.

---

## 7. Future Work

1. Run live frontier coding-model evaluations (`boundaryforge model-eval`) inside a restricted VM/container and compare against an unconstrained test-first LLM baseline.
2. Obtain independent human-authored feature patches and defect annotations to eliminate shared-author bias.
3. Expand BTG rules and adapter support to stateful APIs, multi-line/typed AST signatures, and additional organizer-specified repositories.

