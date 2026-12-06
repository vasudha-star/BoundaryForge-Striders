# BoundaryForge — Validation Report

**Last Verified:** 2026-12-05  
**Environment:** Windows (PowerShell), Python `3.13.13`, Git `2.48.1.windows.1`, `.venv` (`pytest==9.0.2`, `numpy==2.3.5`, `scipy==1.17.0`, `streamlit==1.68.0`).

---

## 1. Recorded vs. Freshly Reproduced Verification

| Check | Previously Recorded | Freshly Reproduced / Measured | Status |
|---|---|---|---|
| `verify_package.py` | `737` hashes, `6` preloaded accepted tasks | `737` hashes, `6` preloaded accepted tasks (`real_output/` + `networkx_output/`) | **Reproduced** |
| Unit test suite (`tests/test_core.py`, `tests/test_real.py`) | `19` tests passed | **`23/23`** factory unit tests passed (`0.282s`, including 4 new laziness/oracle/ablation tests) | **Expanded & Passed** |
| Dashboard QA suite (`tests/test_dashboard.py`) | N/A | **`8/8`** dashboard service & `AppTest` tests passed (`42.581s`, covering all 7 pages, live oracle, ZIP isolation, and Toolz & NetworkX replay) | **Newly Added & Passed** |
| Preloaded `real_output` + `networkx_output` replay | `6/6` reference pass; `partial.patch` exit `2` | `6/6` reference pass (`exit 0`), `6/6` `partial.patch` fail (`exit 2`) | **Reproduced** |
| Preloaded `example_output/exclude_brand` replay | Pass | Pass (`exit 0`; 3 native, 48/48 witnesses) | **Reproduced** |
| Toolz native pytest baseline | `186 passed` | **`186 passed`** (`1.69s` – `1.84s`, `toolz/tests` + `toolz/sandbox/tests`) | **Reproduced** |
| NetworkX scoped native pytest baseline | `249 passed` | **`249 passed`** (`0.97s` – `1.96s`, scoped suite) | **Reproduced** |
| `runs/initial_verification` (pre-fix) | N/A | `0/1` accepted — exposed Windows AppContainer MSYS2 `sh.exe` error in `git clone --no-local` | **Recorded Failure** |
| `runs/initial_verification_v2` (post-fix) | N/A | `1/1` accepted (`sliding_window__step`, commit `68f5f378...`) | **Fresh Pass** |
| `runs/toolz_fresh` (baseline v2) | N/A | `5/5` accepted (`base_commit`: `043bf500...`) | **Fresh Pass** |
| `runs/networkx_fresh` (baseline v2) | N/A | `1/1` accepted (`base_commit`: `067dbc2f...`) | **Fresh Pass** |
| `runs/toolz_improved` (laziness + ablation) | N/A | **`5/5` accepted** (`base_commit`: `f35c880c...`), `35.4s`/`38.0s`/`33.1s`/`33.0s`/`36.2s` | **Fresh Pass** |
| `runs/networkx_improved` (laziness + ablation) | N/A | **`1/1` accepted** (`base_commit`: `bd3168b9...`), `110.4s` | **Fresh Pass** |
| `runs/ui_service_verified_20261205_222507` (Task Factory `--functions unique`) | N/A | **`1/1` accepted** (`unique__max_occurrences`, `48.88s`, ref replay `0`, partial replay `2`) | **Fresh Pass** |
| Post-hoc held-out evaluation (`runs/heldout_eval_results_v2.json`) | N/A | **`24/24` invalid rejected (`0.0%` FAR), `6/6` valid accepted (`0.0%` FRR)** in `254.78s` | **Newly Measured** |
| Streamlit `dashboard.py` startup (Aurora 7-page UI) | Untested in v2 | Started cleanly on `127.0.0.1:8501` (`HEALTH=200 ok`, `PAGE=200`) | **Verified** |

---

## 2. Fresh Generated Task Details (`runs/toolz_improved` & `runs/networkx_improved`)

| Repository | Task ID | Rule | Accepted | Dev Pool | Witness Budget | Held-out Cases | Witness Suite-Only (Inv/Val) | Feature-Only Suite-Only (Inv/Val) |
|---|---|---|---|---|---|---|---|---|
| Toolz 1.1.0 | `sliding_window__step` | `stride` | **True** | 570 | 96 | 403 | `5/5`, `2/2` | `4/5`, `2/2` |
| Toolz 1.1.0 | `partition_all__drop_incomplete` | `complete` | **True** | 338 | 96 | 241 | `5/5`, `2/2` | `4/5`, `2/2` |
| Toolz 1.1.0 | `interleave__stop_at_shortest` | `shortest` | **True** | 544 | 96 | 434 | `5/5`, `2/2` | `4/5`, `2/2` |
| Toolz 1.1.0 | `pluck__skip_missing` | `skip_missing` | **True** | 290 | 96 | 217 | `5/5`, `2/2` | `4/5`, `2/2` |
| Toolz 1.1.0 | `unique__max_occurrences` | `occurrences` | **True** | 306 | 96 | 240 | `5/5`, `2/2` | `4/5`, `2/2` |
| NetworkX 3.6.1 | `pairwise__step` | `stride` | **True** | 410 | 96 | 326 | `5/5`, `2/2` | `4/5`, `2/2` |
| **Total** | **6 Tasks** | **5 Rules** | **6/6** | **2,458** | **576** | **1,861** | **30/30, 12/12** | **24/30, 12/12** |

---

## 3. Known Failures & Diagnostic Investigations (Preserved Honestly)

1. **`runs/initial_verification` (`sliding_window__step: REJECTED`):**  
   On Windows inside the restricted sandbox, `runner.clone()` previously executed `git clone --quiet --no-local <local_dir>`, which spawns MSYS2 `sh.exe` and failed with `NtCreateDirectoryObject(\BaseNamedObjects\msys-2.0S5-...): 0xC0000022`. Preserved `runs/initial_verification/` and fixed `runner.py` to fall back to `git bundle create` + `git clone <bundle>`.
2. **`runs/heldout_eval_results.json` (v1 held-out run):**  
   Running 2 concurrent workers with NetworkX's 40s timeout caused a transient pytest timeout on `pairwise__step/heldout_valid`, and `pluck__skip_missing/subtle_legacy_regression` (`list(seqs)`) exhausted `itertools.groupby` sub-iterators in Toolz's `test_partitionby` and later hit a 90s timeout in an intermediate run. Fixed `heldout_eval.py` to raise explicitly on infrastructure exit codes (`not in (0, 1)`), use a 90s native timeout, and test a non-hanging preservation regression; clean results are in `runs/heldout_eval_results_v2.json`.
3. **Preloaded preflight history (`verification/preflight/`):**  
   Earlier development failures (`interleave__stop_at_shortest` curried failure, `partition_all__drop_incomplete` `eager` escape, `pairwise__step` `UnboundLocalError`) remain archived under `verification/preflight/`.

---

## 4. Reproduction Commands

```powershell
# 1. Verify preloaded hashes and run BoundaryForge unit tests
.\.venv\Scripts\python.exe verify_package.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 2. Generate fresh Toolz and NetworkX task packages
.\.venv\Scripts\python.exe -m boundaryforge real --preset toolz --out runs/toolz_repro --limit 5 --budget 96 --workers 2
.\.venv\Scripts\python.exe -m boundaryforge real --preset networkx --out runs/networkx_repro --limit 1 --budget 96 --workers 2

# 3. Replay reference and defective patches
.\.venv\Scripts\python.exe -m boundaryforge replay runs/toolz_improved/sliding_window__step --trust-repo
.\.venv\Scripts\python.exe -m boundaryforge replay runs/toolz_improved/sliding_window__step --patch runs/toolz_improved/sliding_window__step/validation/variants/partial.patch --trust-repo

# 4. Run post-hoc held-out evaluation
.\.venv\Scripts\python.exe scripts/run_heldout_eval.py runs/toolz_improved runs/networkx_improved --out runs/heldout_eval_repro.json --workers 2

# 5. Launch dashboard (outside restricted sandbox)
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

