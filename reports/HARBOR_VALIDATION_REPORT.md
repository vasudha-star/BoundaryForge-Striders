# Official Harbor v0.25.0 Docker Validation Report (`HARBOR_VALIDATION_REPORT.md`)

**Target Repository:** `https://github.com/pallets/click`  
**Release Tag & Base Commit:** `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  
**Harbor CLI Version:** `0.25.0`  
**Docker Engine:** `Docker Desktop 4.85.0` / `Engine 29.6.2 (linux/amd64)`  
**Execution Evidence JSON:** `runs/harbor_matrix/harbor_matrix_results.json`

---

## 1. Mandatory 10-Trial Grading Matrix (`10/10` Passed)

All trials executed cleanly via:
- `harbor run -p tasks/<task_slug> -a nop -k 1 -o runs/harbor_matrix/<task_slug>/nop --no-delete -y`
- `harbor run -p tasks/<task_slug> -a oracle -k 1 -o runs/harbor_matrix/<task_slug>/oracle --no-delete -y`

| # | Harbor Task Package | NOP Exit | NOP `pass_to_pass` | NOP `fail_to_pass` | NOP Reward | Oracle Exit | Oracle `pass_to_pass` | Oracle `fail_to_pass` | Oracle Reward | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| **1** | `click-option-exclusive-group` | `0` | `0` (Preservation + Native Pass) | `0/4` Passed (`4` Failed) | **`0.0`** | `0` | `0` (Preservation + Native Pass) | `4/4` Passed | **`1.0`** | **PASS** |
| **2** | `click-group-aliases` | `0` | `0` (Preservation + Native Pass) | `0/4` Passed (`4` Failed) | **`0.0`** | `0` | `0` (Preservation + Native Pass) | `4/4` Passed | **`1.0`** | **PASS** |
| **3** | `click-help-hidden-if` | `0` | `0` (Preservation + Native Pass) | `0/4` Passed (`4` Failed) | **`0.0`** | `0` | `0` (Preservation + Native Pass) | `4/4` Passed | **`1.0`** | **PASS** |
| **4** | `click-prompt-max-retries` | `0` | `0` (Preservation + Native Pass) | `0/4` Passed (`4` Failed) | **`0.0`** | `0` | `0` (Preservation + Native Pass) | `4/4` Passed | **`1.0`** | **PASS** |
| **5** | `click-choice-aliases` | `0` | `0` (Preservation + Native Pass) | `0/4` Passed (`4` Failed) | **`0.0`** | `0` | `0` (Preservation + Native Pass) | `4/4` Passed | **`1.0`** | **PASS** |

**Summary:** **`10 / 10` mandatory Harbor Docker trials passed (`0` exceptions, `0` null rewards, `5/5` NOP = `0.0`, `5/5` Oracle = `1.0`).**

---

## 2. Offline Mutation & Behavioral Gate Evidence (`runs/click_official`)

Prior to and alongside Harbor Docker grading, BoundaryForge validated all 5 Click tasks across **6 implementation variants each** in isolated clones of `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`:
- **Valid Implementations Accepted (`10/10`):** `reference` (`5/5`) and `alternative` (`5/5`) passed 100% of Change, Preservation, and Interaction witnesses plus native Click `pytest` regressions.
- **Defective Variants Rejected (`20/20`):** `missing` (`5/5`), `partial` (`5/5`), `default_changed` (`5/5`), and `interaction` (`5/5`) were all caught cleanly.

---

## 3. Infrastructure Observations & Resolutions

1. **Docker Process Lifecycle & Telemetry on Windows:** Starting Docker Desktop inside the verification session (`docker desktop start`) and disabling Harbor background webhook subprocess telemetry (`HARBOR_TELEMETRY=0`) eliminated container daemon disconnects and pipe-wait hangs.
2. **LF Line Endings (`core.autocrlf=false`):** Generated `Dockerfile`, `solve.sh`, `implementation.patch`, and `test.sh` artifacts are emitted explicitly with Unix `\n` line endings so `git apply` and `/bin/bash` execute cleanly inside Linux containers.
3. **Pytest Module Isolation:** Native Click regression suites and standalone `test_preservation.py` / `test_feature.py` suites run in separate `pytest` invocations inside `test.sh` so pytest's `Click` fixture module identities remain unshared and pristine.
