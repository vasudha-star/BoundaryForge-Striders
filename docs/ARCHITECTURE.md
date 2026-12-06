# BoundaryForge v2 — System Architecture

**Project:** BoundaryForge: Repository-Grounded Feature Task Synthesis through Compositional Executable Oracles  
**Version:** `2.0.0`

---

## 1. End-to-End Architecture

```mermaid
flowchart TD
    R["Working Software Repository<br/>(Clean Git Checkout or SHA-256 Verified Snapshot)"] --> AD["Repository Adapter & Environment Manager<br/>(adapters/*.json, runner.py, real.py)"]
    AD --> IM["Import Pinning & Native Regression Baseline<br/>(import_check.json, baseline_native.json, baseline.bundle)"]
    IM --> DC["Repository Analysis & AST Capability Discovery<br/>(itergrammar.discover / grammar.discover)"]
    DC --> BD["Baseline Behavior Discovery & Precondition Checks<br/>(iterprobe.py / witnesses.py)"]
    BD --> BTG["Behavioral Transformation Grammar (BTG)<br/>(itergrammar.RULES / grammar.Transform)"]
    BTG --> RC["Feature Requirement Compiler<br/>(requirements.md)"]
    BTG --> OC["Executable Oracle Compiler<br/>(itergrammar.oracle / Feature.apply)"]
    OC --> BWE["Behavioral Witness Engine (BWE)<br/>Change / Preservation / Interaction + Guarded Laziness"]
    RC --> FZ["Freeze & SHA-256 Hash Specifications<br/>(oracle/frozen_hashes.json)"]
    BWE --> FZ
    FZ --> PC["Reference, Alternative & Faulty Patch Synthesis<br/>(itergrammar.compile_patch / providers.py)"]
    FZ --> TC["Standalone Test Compilation<br/>(tests/test_generated.py + baseline comparators)"]
    PC --> EV["Isolated Checkout Evaluation<br/>Native Suite + Witness + Comparators + Held-Out Inputs"]
    TC --> EV
    EV --> QG{"Evidence-Based Quality Gate<br/>(11 Gates in real.py / 9 Gates in pipeline.py)"}
    QG -->|All Pass| ACC["Accepted Task Package + SHA-256 Manifest"]
    QG -->|Any Fail| REJ["Rejected Task Package + Diagnostic Logs"]
    ACC --> OUT["Reports, Replay, Dashboard & Held-Out Evaluator<br/>(report.py, real.replay, dashboard.py, heldout_eval.py)"]
    REJ --> OUT
```

---

## 2. Module Responsibilities, Inputs, and Outputs

| Module | Inputs | Outputs | Responsibility |
|---|---|---|---|
| `boundaryforge/__main__.py` | CLI flags (`demo`, `generate`, `real`, `replay`, `export`, `report`, `model-eval`) | Exit code (`0` pass/accepted, `2` fail/rejected, `1` infra error) & JSON summary | CLI routing, trust acknowledgments (`--trust-repo`, `--allow-source-disclosure`), dispatching `replay` between v1 (`replay.py`) and v2 (`real.py`). |
| `boundaryforge/runner.py` | Command args, repo path, timeout, stdin JSON | `{code, stdout, stderr}`, cloned repo dir | Subprocess execution with filtered environment (`child_env()`), deterministic `PYTHONHASHSEED=0`, Git CLI helpers, and `clone()` with bundle fallback for restricted sandboxes. |
| `boundaryforge/itergrammar.py` | Source AST, `adapters/*.json` capability list, rule kind, seed | Discovered candidates, `requirements.md`, input pools, independent `oracle()` expectations, compiled `.patch` variants | Core v2 BTG: defines typed rules (`stride`, `complete`, `shortest`, `skip_missing`, `occurrences`), AST signature/generator checks, independent baseline-derived oracles, and AST/line patch compiler. |
| `boundaryforge/iterprobe.py` | Module/function name, JSON test cases via stdin | JSON observations `{value, iterator}` or `{error}` | Standalone observation harness embedded into `tests/test_generated.py`. Preserves `tuple` vs `list` distinction (`freeze`), checks `iter(raw) is raw`, and enforces `4096`-item guarded streams (`guarded_count`, `guarded_count_dicts`, `mixed_count`). |
| `boundaryforge/real.py` | Output dir, snapshot/Git repo, adapter JSON, seed, budget, workers | `summary.json`, `baseline.bundle`, `provenance.json`, `import_check.json`, per-task packages | v2 orchestrator: verifies snapshot hashes or clean Git checkout, checks pinned import path, runs baseline pytest, freezes oracle & tests, evaluates variants in parallel, enforces 11 admission gates, and provides `replay()`. |
| `boundaryforge/heldout_eval.py` | Accepted frozen task directories | `heldout_eval_results*.json` | Post-hoc held-out evaluator: verifies frozen SHA-256 hashes, compiles independent valid implementations and 4 unseen defect families, and measures FAR/FRR across 5 methods (`native_only`, `feature_only`, `mixed`, `unstructured`, `witness`). |
| `boundaryforge/grammar.py` | Declared record schema, existing kwargs | `Transform`, `Feature`, `requirements()` | v1 BTG for synchronous ordered-record APIs (`select`, `order`, `deduplicate`, and `order__deduplicate`). |
| `boundaryforge/witnesses.py` | Repo, v1 config, `Feature`, seed, budget | Paired witnesses (`change`, `preservation`, `interaction`) & comparators | v1 BWE: validates baseline determinism, non-mutation, schema, pagination, and negative-offset `ValueError`. |
| `boundaryforge/providers.py` | Source text, `Feature`, variant or LLM env | Modified source text | v1 `demo_source()` template mutator and opt-in OpenAI-compatible `llm_patch()`. |
| `boundaryforge/pipeline.py` & `replay.py` | Repo, v1 adapter, output dir / task dir & patch | v1 task packages, `metadata.json`, replay JSON | v1 factory, quality gate, and patch replay. |
| `boundaryforge/exporter.py` | Accepted task dir, explicit mapping JSON, dest dir | Mapped files + `export_manifest.json` | Refuses unaccepted tasks, prevents path traversal, copies mapped artifacts, and marks `official_schema_verified: false`. |
| `boundaryforge/model_eval.py` | Accepted v2 task dir, `OPENAI_API_KEY`, `BOUNDARYFORGE_MODEL` | `candidate.patch`, `result.json` | Opt-in live LLM evaluator; discloses only `requirements.md` and permitted baseline source files (never oracle, hidden tests, or reference patch). |
| `boundaryforge/report.py` | `summary.json` directory | Self-contained static HTML report | Dependency-free HTML evidence renderer. |
| `dashboard.py` | Executed run directories, provenance, held-out JSON | Interactive Streamlit web console | 7-view interactive UI (`Overview`, `Repository Explorer`, `Task Factory`, `Oracle Inspector`, `Validation Laboratory`, `Research Evaluation`, `Task Package Explorer`). |

---

## 3. Behavioral Transformation Grammar (BTG)

### 3.1 v2 Iterator Rules (`itergrammar.RULES`)

| Rule | Option & Default | Target Signature & Generator Flag | Independent Oracle Semantics |
|---|---|---|---|
| `stride` | `step=1` (int > 0; non-int/bool/<=0 -> `ValueError`) | `('n', 'seq')` (non-gen) or `['iterable', 'cyclic']` (`pairwise` profile) | Subsamples untouched baseline iterator output (`b['value'][::step]`), scaling `consume` to `(consume - 1) * step + 1` on `guarded_count`. |
| `complete` | `drop_incomplete=False` (bool) | `('n', 'seq')` (generator) | Filters untouched baseline chunks where `len(chunk['tuple']) == n`. |
| `shortest` | `stop_at_shortest=False` (bool) | `('seqs',)` (generator) | Computes minimum sequence length `n` (from finite sequences or `consume` bound), truncates inputs to `n`, and executes untouched baseline `interleave`. |
| `skip_missing` | `skip_missing=False` (bool; `ValueError` if combined with explicit `default`) | `('ind', 'seqs', 'default')` (non-gen) | Calls untouched baseline `pluck(*args, default=sentinel)` with a fresh `object()` sentinel and drops records containing the sentinel while keeping genuine `None` values. |
| `occurrences` | `max_occurrences=1` (int > 0; non-int/bool/<=0 -> `ValueError`) | `('seq', 'key')` (generator) | Independent lazy prefix-list counter (`seen_keys.count(k) < val`) bounded by `consume` without using candidate's streaming hash table (`dict`/`Counter`). |

### 3.2 AST Discovery & Adapter Contract
- **Adapter-defined (`adapters/*.json`):** `module`, `file`, `native_tests`, `timeout`, `capabilities` (`function`, `eligible_rules`, optional `signature`, `profile`, `companion`, `evidence`).
- **Automated (`itergrammar.discover`):** Parses `cfg['file']` via `ast.parse`, checks top-level `FunctionDef` exists, checks positional argument names match `cap.get('signature', rule.signature)`, verifies `rule.option` is absent from both positional and keyword-only args, and verifies generator (`Yield`/`YieldFrom`) matches `rule.generator`.

---

## 4. Behavioral Witness Engine (BWE) & Oracle Freezing

For each discovered candidate, `real.py` generates a deterministic development pool (`seed`) and a disjoint held-out input pool (`seed + 100003`, filtered to exclude any development input keys):
1. **Change witnesses:** Inputs where enabling the new option alters behavior or triggers explicit validation errors (`0`, `-1`/`-2`, `True`, `'2'` -> `ValueError`).
2. **Preservation witnesses:** Inputs with the new option omitted or explicitly set to its default value, plus `toolz.curried` namespace checks when `companion` is configured.
3. **Interaction witnesses:** Combinations of the new option with non-trivial existing parameters (`cyclic=True`, `key='abs'`, `ind=['a', 'b']`), one-shot iterators (`iterator`, `nested`), and bounded infinite streams (`count`, `count_dicts`, `mixed_count`, `nested_mixed_count` with `4096`-item safety ceiling).

Before any implementation patch is synthesized, `requirements.md`, `behavioral_contract.json`, `oracle/witnesses.json`, `tests/test_generated.py`, and `validation/heldout_inputs.json` are written and SHA-256 hashed into `oracle/frozen_hashes.json`.

---

## 5. Evidence-Based Quality Gate

A v2 task package is marked `accepted: true` if and only if **all 11 gates** pass:
1. `baseline_legacy_pass` — Untouched baseline passes all preservation witnesses with option omitted.
2. `baseline_feature_rejected` — Untouched baseline fails the compiled feature test suite (`code == 1`) and shows mismatches against the oracle.
3. `nontrivial_feature_delta` — Enabled non-error cases differ measurably from baseline output (`delta['mismatches'] > 0`).
4. `reference_pass` — Reference patch passes native tests, `witness` suite, and held-out inputs (`0` mismatches).
5. `alternative_pass` — Independent alternative valid patch passes native tests, `witness` suite, and held-out inputs (`0` mismatches).
6. `missing_rejected` — Parameter-only stub patch is rejected (`invalid_sampled` and fails `witness` + native).
7. `no_infrastructure_failures` — Zero variants have `label == 'unknown'`.
8. `verified_faults_rejected` — At least one verified faulty variant exists and `100%` of verified invalid variants fail (`witness` + native).
9. `repeatable` — Two consecutive runs of `tests/test_generated.py` pass deterministically (`code == 0`).
10. `patch_replay` — Applying `reference/implementation.patch` to a fresh clone of `baseline.bundle` succeeds and passes both native and generated tests.
11. `frozen_oracle_unchanged` — Post-synthesis SHA-256 hashes match `oracle/frozen_hashes.json`.

---

## 6. Execution Boundaries & Security Model

- **Not a security sandbox:** Temporary Git clones (`tempfile.TemporaryDirectory`) and `runner.child_env()` (which strips non-allowlisted environment variables such as `OPENAI_API_KEY` from subprocesses) provide isolation against accidental repository mutation and key leakage, **not** OS/kernel sandboxing. Untrusted code or LLM patches must be run inside a disposable VM/container without secrets.
- **Explicit trust flags:** `generate`, `replay`, and external `--repo` runs require `--trust-repo`; `model-eval` additionally requires `--allow-source-disclosure`.
- **Import path verification:** `real.py` verifies `importlib.import_module(cfg['module']).__file__` resolves inside the cloned temporary checkout, preventing silent fallback to globally installed packages (critical for `networkx`, which may exist in site-packages).
- **Patch path enforcement:** `replay` parses `git apply --numstat` and rejects any patch touching files outside the adapter's declared `file` and `companion` paths, preventing candidate patches from editing native tests or generated test suites.

