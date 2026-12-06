# BoundaryForge — 2–3 Minute Hackathon Demo Video Script (Team Striders)

**Pre-Recording Check:**
1. Verify `http://localhost:8501` is open in Edge/Chrome at 100% zoom cleanly (close other clutter tabs).
2. Confirm sidebar **Active Verification Run** shows `Click 8.5.1 · Official Competition`.
3. Keep `E:\BoundaryForge_v2` terminal ready if you wish to show `tasks/` folder structure.

---

### Beat 1 (0:00 – 0:20) · Intro & Problem Statement (`Overview`)
- **Action:** Show `http://localhost:8501` -> **Overview**.
- **Say:**
  > "Hi, I'm Madugula Vasudha, Team Leader of Team Striders with my teammate Phanisri Yemineni. This is **BoundaryForge**, our Oracle-First Coding Task Factory for Track 1 on `pallets/click 8.5.1` and Harbor `v0.25.0`. Conventional coding benchmarks write a patch first and write tests from that patch, leaking bias and missing edge cases. BoundaryForge compiles compositional C1, P1, and I1 behavioral oracles first, then verifies candidate solutions inside Harbor Docker containers."

### Beat 2 (0:20 – 0:45) · Compulsory Click KPIs & Harbor Badge (`Overview`)
- **Action:** Hover over the KPI row (`Click 8.5.1`, `5/5`, `10/10 Harbor Docker Trials`, `20/20 Faults`, `35 Automated Tests`).
- **Say:**
  > "On our Overview command center, you can see our verified official results: 5 distinct feature tasks on `pallets/click 8.5.1` at pinned commit `cf19179e8e`, 2,357 preserved native pytest checks, 20 out of 20 injected semantic faults rejected, and all 10 Harbor `v0.25.0` Docker trials passing."

### Beat 3 (0:45 – 1:10) · Grounded AST Discovery (`Repository Explorer`)
- **Action:** Click **Repository Explorer** in the left sidebar.
- **Say:**
  > "Inside Repository Explorer, BoundaryForge grounds into unmodified upstream repositories—showing our primary compulsory target `pallets/click 8.5.1` alongside our earlier preliminary Toolz and NetworkX adapters retained for backward compatibility."

### Beat 4 (1:10 – 1:35) · Live Task & Oracle Inspection (`Oracle Studio`)
- **Action:** Click **Oracle Studio**, select **Mutually Exclusive Option Groups (`click-option-exclusive-group`)**, expand the witness/oracle checks.
- **Say:**
  > "In Oracle Studio, we inspect how specifications compile into C1 core feature behavior, P1 backward preservation—like keeping `multiple=True` and `Option.to_info_dict()` intact—and I1 subsystem interactions across CLI flags and environment variables, all independent of candidate implementation details."

### Beat 5 (1:35 – 2:05) · Harbor 10/10 Matrix & Fault Replay (`Validation Lab`)
- **Action:** Click **Validation Lab**. Point to the **Official Harbor v0.25.0 Docker Grading Evidence (10/10 Trials)** table, then click **Execute Validation** on a defective mutant (e.g., `Partial Implementation`) to show live rejection, and optionally `Reference Implementation` to show acceptance.
- **Say:**
  > "In Validation Lab, every single one of our 5 Harbor tasks cleanly scores reward `0.0` on a baseline NOP container and `1.0` on the Oracle reference patch—these 10 container runs are pre-recorded from our verified Harbor `v0.25.0` matrix using Docker `29.6.2`. And right here in local isolated checkouts, we can replay defective implementations in real time and confirm BoundaryForge catches missing or partial edge-case logic while preserving all native regression tests."

### Beat 6 (2:05 – 2:30) · Official vs. Preliminary Evidence (`Research Analytics`)
- **Action:** Click **Research Analytics**. Scroll slowly from Official Click + Harbor down to Preliminary Research.
- **Say:**
  > "Research Analytics keeps strict scientific honesty: separating our official compulsory `pallets/click` and Harbor `10/10` Docker metrics from our earlier 24-mutant Toolz/NetworkX ablation, where BoundaryForge caught 24/24 faults compared to 0/24 with native regression tests alone."

### Beat 7 (2:30 – 2:55) · Harbor Package Inspection & Closing (`Task Library`)
- **Action:** Click **Task Library**, show `click-option-exclusive-group` or `click-choice-aliases` Harbor directory files (`task.toml`, `instruction.md`, `Dockerfile`, `solve.sh`, `tests/test.sh`).
- **Say:**
  > "Finally, Task Library exposes every Harbor `v0.25.0`-compliant file ready for evaluation. Generate with Precision. Evaluate with Evidence. Thank you from Team Striders!"

