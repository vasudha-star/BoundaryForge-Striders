# Official Competition Requirements (`OFFICIAL_REQUIREMENTS.md`)

**Source of Truth:** Hack2Skill Innodata AI Hackathon 2026 Portal, Participant Guide & Technical Specifications, and Official 11-Slide Solution Deck Template (verified 2026-12-06).

---

## 1. Timeline & Track

- **Hackathon:** Innodata AI Hackathon 2026
- **Selected Challenge Track:** `Coding Task Factory` (Track 1)
- **Submission Closing Time:** `06/12/2026 11:55:00 PM (IST)`
- **Finalist Presentation:** `December 20, 2026`

---

## 2. Compulsory Starter Repositories & Commit Rules

Participants must choose **exactly one** of three public open-source GitHub repositories (arbitrary repositories or projects in Django, Flask, FastAPI, React, Java, or Kotlin are **not permitted**):

1. **`https://github.com/pallets/click`** — Python, `pytest`, `pip install -e .` and `pytest` **(Selected by BoundaryForge)**
2. `https://github.com/colinhacks/zod` — JS/TS, `Node.js`, `pnpm install && pnpm build`, `vitest`
3. `https://github.com/open-source-parsers/jsoncpp` — C++, `CMake` and `ctest`

**Commit Rules:**
- Must use a real, recent, stable upstream commit (release tag ideal) from an actual clone where existing tests pass.
- Record the full **40-character commit SHA** under `base_commit` in `task.toml`.
- Generated features must not already exist upstream, and every task starts from the unmodified base commit (bug-fix tasks are out of scope).
- *Note on preliminary work:* Prior **Toolz 1.1.0** and **NetworkX 3.6.1** runs are retained strictly as **Preliminary Research Evaluation** and are never presented as satisfying the compulsory repository rule.

---

## 3. Task Generation & Variation Requirements

- Must build an **automated task factory pipeline** (not hand-crafted individual tasks).
- Must produce **5 distinct, substantively different feature-development tasks** from the single chosen repository (`pallets/click`).
- Variation must reflect distinct behavior, rules, or interactions — simple rewording or renaming does not satisfy variation.
- Every generated task must execute using the repository's native language, dependencies, and test runner (`pytest`).

---

## 4. Harbor v0.25.x Task Package & Environment Specification

- **Required Framework:** Harbor `0.25.x` (`pip install "harbor==0.25.*"`, verified against installed Harbor schema in Phase 3/10).
- **Local Prerequisites:** Docker running Linux containers, Harbor CLI `0.25.x` on `PATH`, Git, and model API keys in env vars if using model agents.
- **Required Task Directory Structure (5 core components):**
  - `instruction.md` — Complete requirement specification; the **only** file visible to the evaluated AI coding agent (must not leak private tests or reference patch).
  - `solution/` — Reference implementation patch / script (`solve.sh` + patch, verified against installed Harbor `0.25.x`).
  - `tests/` — New feature tests, regression test list, test runner (`test.sh`), and SWE-bench-style `tests/fail_to_pass.json` and `tests/pass_to_pass.json` (exact schema verified against Harbor `0.25.x`).
  - `environment/` — `Dockerfile` building the Linux test container directly from the recorded `base_commit`.
  - `task.toml` — Harbor task configuration including repository metadata, `base_commit` (40-char SHA), licensing, timeouts, and environment configuration.

---

## 5. Mandatory Automated Grading & Validation Matrix

Each task package is evaluated by Harbor in isolated Docker containers across two mandatory runs:

1. **Baseline (`nop`) Check:**
   - Command: `harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y`
   - **Required Outcome:** `reward = 0.0` (new feature tests fail due to missing feature; existing regression tests pass; zero infrastructure crash / `null` reward).
2. **Oracle (`oracle`) Check:**
   - Command: `harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y`
   - **Required Outcome:** `reward = 1.0` (all feature tests and all existing regression tests pass).
3. **Reward Semantics:**
   - Any regression failure -> `0.0`
   - All feature + regression pass -> `1.0`
   - Partial feature pass (with regression green) -> fractional pass share
   - Infrastructure / Docker / verifier crash -> `null` (invalid)

---

## 6. Portal & Deliverable Constraints

- **Hack2Skill Submission Fields:**
  - Challenge selection: `Coding Task Factory`
  - `Prototype Brief`: `<= 1024` characters
  - `Technology Stack being used`: `<= 1024` characters
  - `GitHub Public Repository Link`: Clean public GitHub repository URL (`https://...`)
  - `Demo Video Link`: End-to-end pipeline + Harbor grading walkthrough video URL
  - `Solution Deck`: **PDF <= 5 MB**, matching the **11-slide** official Innodata AI Hackathon template structure:
    1. Cover: Team Name, Team Leader Name, Problem Statement
    2. Brief about the Idea
    3. Opportunity & USP (how it solves the problem vs manual benchmarks)
    4. List of features offered by the solution (+ visual illustration)
    5. Process flow diagram / Use-case diagram
    6. Wireframes / Mock diagrams (CLI + Aurora Dashboard)
    7. Architecture diagram of the proposed solution
    8. Technologies to be used in the solution
    9. Estimated implementation cost
    10. Summary of deliverables as per hackathon requirements
    11. Thank you cover
- **Administrative / Security Scope:** Solo or 1–4 members permitted (`Madugula Vasudha`, provisional team label `BoundaryForge`). External network access / real credentials in tests and vulnerability-exploitation tasks are out of scope. All tools/models used in the pipeline must be declared.

