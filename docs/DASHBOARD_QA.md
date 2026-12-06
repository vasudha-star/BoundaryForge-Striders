# BoundaryForge — Dashboard Functionality & QA Acceptance Matrix (`DASHBOARD_QA.md`)

**Application Entrypoint:** `dashboard.py` (`ui/` modular service & page architecture)  
**Verified Stack:** Streamlit `1.68.0`, Altair `6.3.0`, Pandas `3.1.2`, Python `3.13.13`

---

## 1. Automated & Integration Verification Matrix

| Page / Component | Feature Tested | Test Method | Expected Behavior | Actual Behavior | Status | Evidence / Notes |
|---|---|---|---|---|---|---|
| **Shell & Navigation** | Startup, Aurora CSS theme, 7-page navigation, HTML non-leakage check, Midnight Aurora toggle | Streamlit `AppTest` (`tests/test_dashboard.py`) + HTTP health probe (`http://localhost:8501`) | Zero runtime exceptions across all pages; zero raw `<div` Markdown code-block leaks; clean theme switching; HTTP 200 served | Zero exceptions and zero `<div` code-block leaks across all 7 pages & theme toggle; HTTP `200 ok` | **PASS** | `tests/test_dashboard.py`, daemon server log |
| **Overview** | Verified KPI extraction without double-counting; Hero CTAs (`Generate a Task`, `Explore Validated Tasks`); pipeline & chart | `DashboardServiceTests.test_overview_kpis_no_double_counting` + `AppTest` CTA clicks | `2` repos, `6` unique tasks, `23` factory tests, `30/30` dev/reserved, `24/24` held-out, `6/6` valid; CTAs navigate cleanly | Exact verified numbers loaded; CTAs routed to `Task Factory` and `Task Library` | **PASS** | `tests/test_dashboard.py`, `ui/pages/overview.py` |
| **Repository Explorer** | Toolz `1.1.0` & NetworkX `3.6.1` cards, provenance disclosure, scoped NetworkX note, live AST capability analysis button | `AppTest` clicking `Analyze Toolz Capabilities` | Discovers 5 Toolz capabilities via `itergrammar.discover` without raw JSON errors | `last_repo_analysis` populated cleanly with 5 capabilities | **PASS** | `tests/test_dashboard.py`, `ui/pages/repository_explorer.py` |
| **Task Factory** | Real task generation via `execution_service.run_generation` (`--functions unique`), path safety, mocked timeout handling | Real end-to-end execution + `DashboardServiceTests.test_execution_service_safety_and_mocked_timeout` | Creates unique `runs/` dir, runs `boundaryforge real`, admits valid task, handles timeouts safely | `unique__max_occurrences` generated & accepted in `48.88s` (`runs/ui_service_verified_20261205_222507`) | **PASS** | `ui/execution_service.py`, `runs/ui_service_verified_*` |
| **Oracle Studio** | Live baseline + independent `itergrammar.oracle` evaluation & `Custom Safe Inputs` mode | `DashboardServiceTests.test_live_oracle_sliding_window` + `AppTest` radio toggle | Baseline returns 4 windows; oracle returns `[(1,2,3), (3,4,5)]`; custom mode evaluates safely | Exact expected outputs returned without raw JSON dumps | **PASS** | `tests/test_dashboard.py`, `ui/pages/oracle_studio.py` |
| **Validation Lab** | Real isolated replay of Toolz `sliding_window__step` (`reference` + `partial`) and NetworkX `pairwise__step` (`reference` + `partial`) | `DashboardServiceTests.test_real_replay_toolz_and_networkx_via_service` | Reference passes (`exit_code=0`); `partial` rejected (`exit_code=2`) with behavioral mismatches | Toolz ref pass (`0`), partial fail (`2`); NetworkX ref pass (`0`), partial fail (`2`) | **PASS** | `tests/test_dashboard.py`, `ui/pages/validation_lab.py` |
| **Research Analytics** | Experiment A & B separation, Altair horizontal bar charts, denominators, downloads | `AppTest` render + data schema checks | Renders grouped & horizontal bar charts with `0–100%` scales and accurate denominators | Rendered cleanly with zero Altair/Streamlit errors | **PASS** | `ui/pages/research_analytics.py` |
| **Task Library** | Cross-run filtering, search, detail tabs, Public Evaluation ZIP (no private oracle/patch), Full Maintainer ZIP | `AppTest` search (`"stride"`) + `DashboardServiceTests.test_public_eval_zip_excludes_private_artifacts` | Search filters tasks; Public ZIP omits `reference/`, `oracle/`, `tests/`, `validation/`; Full ZIP includes all | Verified ZIP contents via `zipfile.ZipFile` inspection | **PASS** | `tests/test_dashboard.py`, `ui/exports.py` |
| **Error & Empty States** | Missing/non-existent run directory handling | `DashboardServiceTests.test_missing_run_handling` | Returns `None` gracefully without crash | Returned `None` cleanly | **PASS** | `ui/data_service.py` |

---

## 2. Browser Visual Verification Scope & Limitation

- **What was automated & verified:**
  - Live Streamlit Uvicorn server startup outside the sandbox at `http://127.0.0.1:8501` (`HEALTH=200 ok`, `PAGE_STATUS=200`).
  - Full `AppTest` execution across all 7 pages, interactive widgets, Altair chart rendering, and Aurora Light / Midnight Aurora theme switching.
- **What requires manual user browser inspection:**
  - Automated Chrome DevTools browser inspection (`browser` subagent) could not connect because Chrome remote debugging (`DevToolsActivePort`) was not active on the host machine.
  - Therefore, **pixel-level visual checks at `1366×768` and `1920×1080`** (confirming zero horizontal overflow, card grid symmetry, font rendering, and chart visual polish) should be visually confirmed directly by opening `http://127.0.0.1:8501` in Chrome/Edge. No fake screenshots were generated.

