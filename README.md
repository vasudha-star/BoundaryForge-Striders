<div align="center">

# BoundaryForge

### Repository-Grounded Feature Task Synthesis through Compositional Executable Oracles

*Generate with Precision. Evaluate with Evidence.*

[![Competition](https://img.shields.io/badge/Innodata%20AI%20Hackathon%202026-Track%201%3A%20Coding%20Task%20Factory-1E40AF?style=for-the-badge)](https://hack2skill.com/)
[![Target](https://img.shields.io/badge/Target-pallets%2Fclick%208.5.1-0F766E?style=for-the-badge)](https://github.com/pallets/click)
[![Harness](https://img.shields.io/badge/Harbor-v0.25.0%20Docker-5145CD?style=for-the-badge)](#harbor-v0250-validation-matrix)
[![Trials](https://img.shields.io/badge/Docker%20Trials-10%2F10%20Passed-168B76?style=for-the-badge)](#harbor-v0250-validation-matrix)

**Team Name:** Striders &nbsp;|&nbsp; **Team Leader:** Madugula Vasudha &nbsp;|&nbsp; **Team Member:** Phanisri Yemineni

[Solution Deck (PDF)](presentation/BoundaryForge_Team_Striders_Solution_Deck.pdf) · [System Architecture](docs/ARCHITECTURE.md) · [Harbor Validation Report](reports/HARBOR_VALIDATION_REPORT.md) · [Demo Script](presentation/DEMO_SCRIPT.md)

</div>

---

## Executive Summary

**BoundaryForge** is an **Oracle-First Coding Task Factory** that transforms pinned open-source software repositories into verifiable, container-ready feature benchmarks for evaluating AI coding agents.

Traditional benchmark factories use a **Code-First** workflow: an author drafts a reference patch first and derives test assertions from that diff afterward. That leaks implementation quirks, causes false failures on valid alternative agent solutions, and misses subtle edge-case regressions (`0/24` held-out mutants detected by native tests alone in our ablation).

BoundaryForge inverts the pipeline with **Compositional Behavioral Synthesis**:

1. **Specification & Oracle Before Candidate Code:** Probes the repository AST and jointly compiles requirements across **Core Feature (`C1`)**, **Backward Preservation (`P1`)**, and **Subsystem Interactions (`I1`)**, anchored directly to the unmodified baseline repository.
2. **Mandatory Semantic Fault Gate:** Every task is accepted only if both canonical `reference` and `alternative` patches pass (`10/10`) while **all four injected defect classes** (`missing`, `partial`, `default_changed`, `interaction`) are caught (`20/20`) and all `2,357` native `pytest` tests stay intact.
3. **Standardized Harbor v0.25.0 Containers:** Exports complete, self-contained Docker Linux benchmark packages (`tasks/<slug>/`) verified at **`10/10`** (`5/5` NOP baseline `0.0` reward; `5/5` Oracle `1.0` reward).

---

## Live Evaluation Studio (Aurora UI)

BoundaryForge ships with a 7-page interactive Streamlit console (**Overview**, **Repository Explorer**, **Task Factory**, **Oracle Studio**, **Validation Lab**, **Research Analytics**, and **Task Library**) for auditing behavioral witnesses, replaying defective mutants, and inspecting Harbor container packages.

<p align="center">
  <img src="assets/screenshots/overview.png" alt="BoundaryForge Overview Command Center" width="49%" />
  <img src="assets/screenshots/validation_lab.png" alt="BoundaryForge Harbor Validation Lab" width="49%" />
</p>
<p align="center">
  <em>Left: Overview Command Center displaying Click 8.5.1 and Harbor 10/10 metrics. Right: Validation Lab showing NOP (0.0) vs. Oracle (1.0) container verification and mutant replay.</em>
</p>

---

## System Architecture

```mermaid
flowchart LR
    A["1. Repository Grounding<br/>pallets/click 8.5.1 @ cf19179e8e"] --> B["2. AST Discovery Probe<br/>Option / Group / prompt / Choice"]
    B --> C["3. Compositional Grammar<br/>Compile C1 · P1 · I1 Spec"]
    C --> D["4. Independent Oracle<br/>Baseline-Anchored Witnesses"]
    D --> E["5. Patch & Fault Probes<br/>Ref + Alt + 4 Semantic Mutants"]
    E --> F{"6. Admission Gate<br/>10/10 Valid & 20/20 Faults?"}
    F -- "YES" --> G["7. Harbor v0.25.0 Export<br/>Docker Linux Packages"]
    G --> H["8. Container Verification<br/>5 NOP (0.0) + 5 Oracle (1.0)"]
    F -- "NO" --> Q["Quarantine & Log Defect"]
    I["Aurora Interactive Dashboard (Streamlit + Altair)"] -.-> D
    I -.-> H
```

---

## Compulsory Track 1 Benchmark (`pallets/click 8.5.1`)

- **Target Repository:** [`pallets/click`](https://github.com/pallets/click) (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- **Native Pytest Baseline:** `2,357 passed, 101 skipped, 31,000 deselected, 1 xfailed` (`58.34s`, untouched)
- **Container Harness:** Harbor `0.25.0` inside Linux Docker (`Docker 29.6.2`)
- **Zero External Dependencies:** No extra runtime packages injected into generated Click tasks

### Harbor v0.25.0 Validation Matrix

| Harbor Task Package | Target Module | Interface Extension | NOP Reward (`Baseline`) | Oracle Reward (`Solution`) | Feature Checks | Faults Rejected |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| [`click-option-exclusive-group`](tasks/click-option-exclusive-group) | `src/click/core.py` | `Option(..., exclusive_group)` | `0.0` (`23.63s`) | **`1.0`** (`24.11s`) | `4 / 4` | `4 / 4` |
| [`click-group-aliases`](tasks/click-group-aliases) | `src/click/core.py` | `Group(..., aliases, deprecated_aliases)` | `0.0` (`21.87s`) | **`1.0`** (`22.86s`) | `4 / 4` | `4 / 4` |
| [`click-help-hidden-if`](tasks/click-help-hidden-if) | `src/click/core.py` | `Option(..., hidden_if)` | `0.0` (`24.29s`) | **`1.0`** (`27.76s`) | `4 / 4` | `4 / 4` |
| [`click-prompt-max-retries`](tasks/click-prompt-max-retries) | `src/click/termui.py` | `click.prompt(..., max_retries)` | `0.0` (`23.55s`) | **`1.0`** (`26.72s`) | `4 / 4` | `4 / 4` |
| [`click-choice-aliases`](tasks/click-choice-aliases) | `src/click/types.py` | `click.Choice(..., aliases)` | `0.0` (`71.45s`) | **`1.0`** (`43.78s`) | `4 / 4` | `4 / 4` |

**Official Totals:** `5/5` tasks admitted (`4m 02s`) · `10/10` valid reference/alternative candidates pass · `20/20` semantic fault probes rejected · **`10/10` Harbor v0.25.0 Docker container trials passed** (`5m 42s`).

---

## Quick Start

### 1. Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-real.txt -r requirements-dashboard.txt
```

### 2. Run Automated Factory & UI Verification Suite

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

### 3. Launch Aurora Evaluation Studio

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard.py
```

Open **`http://localhost:8501`** to explore live oracles, replay fault probes, and inspect Harbor task artifacts.

### 4. Re-Run Click Factory or Harbor Docker Matrix *(Optional)*

```powershell
# Re-generate all 5 Click tasks & verify 20 semantic fault rejections
.\.venv\Scripts\python.exe -m boundaryforge.click_factory

# Execute all 10 Harbor v0.25.0 Linux Docker trials (requires Docker Desktop)
.\.venv\Scripts\python.exe scripts/run_harbor_matrix.py
```

---

## Repository Structure

```text
BoundaryForge-Striders/
├── README.md                          # Project overview, verified metrics, screenshots & quickstart
├── dashboard.py                       # Streamlit Aurora Evaluation Studio entrypoint
├── pyproject.toml                     # Package configuration & metadata
├── requirements-real.txt              # Factory & Click verification dependencies
├── requirements-dashboard.txt         # Dashboard visualization dependencies
├── THIRD_PARTY_LICENSES.md            # Attribution (Pallets/Click BSD-3-Clause, Toolz, NetworkX)
├── boundaryforge/                     # Core synthesis engine, AST probes, oracle grammar & Harbor exporter
├── tasks/                             # 5 verified Harbor v0.25.0 Click 8.5.1 container benchmarks
├── adapters/                          # Grounded repository descriptors (click, toolz, networkx)
├── ui/                                # Modular 7-page Aurora UI components & execution services
├── tests/                             # Factory unit, Click, real-adapter & Dashboard QA test suites
├── scripts/                           # Reproduction, Harbor matrix runner & solution deck builder
├── reports/                           # Verified Harbor 10/10 matrix report & Click official summaries
├── docs/                              # Architecture, compliance, research & validation documentation
├── presentation/                      # Official 11-slide Innodata Solution Deck (PDF + HTML) & demo script
└── assets/                            # Aurora Studio screenshots & visual media
```

---

## Preliminary Research Evidence (Toolz & NetworkX)

Prior to adapting to the compulsory Track 1 target (`pallets/click` + Harbor `v0.25.0`), BoundaryForge's compositional oracle framework was benchmarked across **Toolz `1.1.0`** (`5/5` tasks accepted, `186` baseline pytest checks) and **NetworkX `3.6.1`** (`249` scoped regression checks). Across a **24-mutant held-out evaluation suite**, BoundaryForge rejected **`24/24`** semantic faults compared to `22/24` (Feature-focused), `20/24` (Unstructured), `16/24` (Mixed assertions), and `0/24` (Native-only regression). Legacy adapters and tests are preserved under `adapters/` and `tests/test_real.py`.

---

## Honest Scope & Known Boundaries

- **Language Scope:** AST structural probes currently target Python repositories (`pallets/click`, `toolz`, `networkx`). Supporting TypeScript (`zod`) or C++ (`jsoncpp`) requires adding language-specific AST probes and grammar instantiations.
- **Deterministic Synthesis:** Task rules compile from verifiable `C1/P1/I1` behavioral templates rather than open-ended arbitrary code generation, guaranteeing zero paid LLM token cost (`$0`) and high reproducibility within bounded template families.
- **Container Prerequisites:** Re-running the full Harbor matrix requires Docker Desktop (Linux containers) and `harbor==0.25.0`; all pre-executed JSON logs and container summaries are preserved in `reports/`.
