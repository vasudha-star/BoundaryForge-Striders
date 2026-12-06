# BoundaryForge — Clean-Install & Release Verification (`RELEASE_VERIFICATION.md`)

**Verification Timestamp:** 2026-12-06  
**Release Directory:** `E:\BoundaryForge_Final_Submission`  
**Release Archive:** `E:\BoundaryForge_Final_Submission.zip` (`7.74 MB`, `1,117` release files + `RELEASE_MANIFEST.json`)

---

## 1. Clean-Install Verification Protocol

Executed inside an isolated temporary directory (`%TEMP%\bf_clean_verify\BoundaryForge_Final_Submission`) extracted directly from `E:\BoundaryForge_Final_Submission.zip` with a brand-new virtual environment (`.venv`) and dependencies installed from `requirements-real.txt` and `requirements-dashboard.txt`.

## 2. Observed Verification Results (11-Point Acceptance Suite)

| # | Check | Command / Verification Method | Observed Outcome | Status |
|---|---|---|---|---|
| **1** | **Clean ZIP Extraction** | `Expand-Archive -Path E:\BoundaryForge_Final_Submission.zip -DestinationPath %TEMP%\bf_clean_verify -Force` | Extracted cleanly to `%TEMP%\bf_clean_verify\BoundaryForge_Final_Submission` (`1_EXTRACT=OK`) | **PASS** |
| **2** | **Dependency Installation** | `python -m venv .venv` + `pip install -r requirements-real.txt -r requirements-dashboard.txt` | Fresh `.venv` created and all dependencies installed cleanly (`2_DEPS=OK`) | **PASS** |
| **3** | **Package & Provenance Integrity** | `.\.venv\Scripts\python.exe verify_package.py` | `PASS: 737 source/artifact hashes and 6 accepted task packages verified.` | **PASS** |
| **4** | **Factory Unit Tests (23 Tests)** | `.\.venv\Scripts\python.exe -m unittest tests.test_core tests.test_real -v` | `Ran 23 tests in 0.433s — OK` | **PASS** |
| **5** | **Dashboard QA Tests (8 Tests)** | `.\.venv\Scripts\python.exe -m unittest tests.test_dashboard -v` | `Ran 8 tests in 70.833s — OK` (covers all 7 Aurora pages, `<div` Markdown code-block non-leakage check, live oracle, ZIP isolation, and Toolz & NetworkX replay) | **PASS** |
| **6** | **Reference Implementation Replay** | `.\.venv\Scripts\python.exe -m boundaryforge replay runs/toolz_improved/sliding_window__step --trust-repo` | Reference patch applied cleanly and passed all behavioral witnesses + regression checks (`exit=0`) | **PASS** |
| **7** | **Incorrect Implementation Rejection** | `.\.venv\Scripts\python.exe -m boundaryforge replay runs/toolz_improved/sliding_window__step --patch runs/toolz_improved/sliding_window__step/validation/variants/partial.patch --trust-repo` | Partial implementation rejected by oracle witnesses (`exit=2`) | **PASS** |
| **8** | **Task-Package Export** | `.\.venv\Scripts\python.exe -m boundaryforge export runs/toolz_improved/sliding_window__step --mapping docs/export_mapping.example.json --out runs/clean_export_test` | Exported `tests`, `validation`, `export_manifest.json`, `metadata.json`, `problem.md`, `solution.patch` | **PASS** |
| **9** | **Streamlit Dashboard Startup** | `.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.headless true --server.port 8519` | `health=200 ok`, HTTP page response `200` (`len=7863`) | **PASS** |
| **10** | **Latest Experimental Artifact Loading** | `ui.data_service.get_overview_kpis()`, `get_all_task_catalog()`, `runs/heldout_eval_results_v2.json`, `runs/toolz_improved`, `runs/networkx_improved` | Loaded cleanly: `repos=2`, `unique_tasks=6`, `tests=31` (`23` factory + `8` dashboard discovered), `dev=30/30`, `heldout_rej=24/24`, `heldout_val=6/6`, `catalog=17`, `toolz=5/5`, `nx=1/1`, `held_tasks=6` | **PASS** |
| **11** | **Release Manifest Integrity** | PowerShell SHA-256 check of every entry in `RELEASE_MANIFEST.json` against extracted clean directory | `1,117` files verified with `0` missing/extra files and `0` hash mismatches | **PASS** |

## 3. Infrastructure vs. Application Issues Observed

- **Application Failures:** **0**. Every BoundaryForge module, test suite (`23` factory + `8` dashboard), oracle replay, export workflow, artifact loader, and Streamlit page passed without modification to core source code or test expectations.
- **Verification Harness / Environment Notes (Resolved):**
  1. Windows AppContainer sandbox restricts loopback port binding and `git clone` subprocess creation; clean-install verification and live Streamlit hosting run in standard host execution mode (`BypassSandbox`), while `boundaryforge/runner.py` includes a safe `git bundle` fallback for local clone operations.
  2. PowerShell 5.1 with `$ErrorActionPreference = "Stop"` raised `NativeCommandError` on `unittest` stderr output, and invoking an external temp `.py` script outside the working directory lacked CWD on `sys.path`; wrapping `unittest` exit codes via `cmd /c` and adding `Path.cwd()` to `sys.path` in the test helper resolved both verification harness issues cleanly.

## 4. Verified Scope & Remaining Limitations

- **Verified:** Portability (zero hardcoded local workspace paths), clean virtual environment installation, full `1,117`-file SHA-256 release manifest, `737` historical provenance/source hashes, all `23` factory unit tests, all `8` dashboard QA tests, reference pass and partial-defect rejection replay, task export, latest experimental KPI artifact loading (`Toolz 5/5`, `NetworkX 1/1`, `30/30` dev/reserved, `24/24` held-out rejection, `6/6` held-out valid acceptance), and Streamlit dashboard startup.
- **Remaining Limitations (Documented Explicitly):**
  - Open-source repository snapshots (**Toolz 1.1.0** and **NetworkX 3.6.1**) are self-selected development/evaluation snapshots; official hackathon organizer repository and grading harness confirmation remain pending external confirmation.
  - NetworkX regression execution runs a documented `249`-test scoped utility/traversal/simple-path subset rather than the entire NetworkX repository suite.
  - Automated headless Chrome DevTools inspection was unavailable (`DevToolsActivePort` not active on host), so visual pixel-level layout verification at `1366×768` and `1920×1080` should be confirmed manually in Chrome/Edge at `http://localhost:8501`.
