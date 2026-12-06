# BoundaryForge — Dashboard UI/UX & Functional Audit (`UI_AUDIT.md`)

**Audited file:** `dashboard.py` (525 lines) and supporting schemas (`real_output/`, `networkx_output/`, `runs/toolz_improved/`, `runs/networkx_improved/`, `runs/heldout_eval_results_v2.json`, `real_sources/*_provenance.json`, `adapters/*.json`).

---

## 1. Visual Design & Brand Issues
- **Generic developer aesthetic:** Current `dashboard.py` uses a dark navy gradient banner (`#0f172a` to `#2563eb`) with unstyled default Streamlit widgets, lacking a cohesive design system, centralized color tokens, typography hierarchy, or `.streamlit/config.toml` theme.
- **No brand identity:** Missing geometric BoundaryForge logo SVG, `AI Evaluation Studio` subtitle, and consistent application shell header showing active context, version, and environment status.

## 2. Exposed Internal Paths, Raw JSON & Developer Jargon
- **Raw filesystem paths & run keys:** Sidebar exposes `[runs/toolz_improved]` and raw directory inputs; Repository Explorer exposes `toolz/itertoolz.py` relative file paths directly in primary text; Task Package Explorer defaults to `runs/export_{task_name}` and cites `docs/export_mapping.example.json`.
- **Raw JSON dumps in primary views:**
  - *Oracle Inspector* calls `st.json(contract)`, `st.json(c_obj)`, and `st.json(b_cmp["examples"])` / `st.json(v_cmp["examples"])`.
  - *Validation Laboratory* calls `st.json(rep_json.get("groups"))` and shows raw `Native Suite Code` / `Feature Test Code` integer exit codes (`0`, `2`).
  - *Task Package Explorer* dumps raw `metadata.json` and `quality_report.json` in default tabs.
- **Technical jargon instead of judge-friendly labels:** Displays `Upstream Git Commit: None`, `Exit code: 2`, `suite_only_invalid_detected`, and raw dictionary keys from `ig.discover(...)` (`profile`, `companion`, `signature`).

## 3. Page-by-Page Functional & UX Gaps
1. **Overview:**
   - Missing hero gradient section with working `Generate a Task` and `Explore Validated Tasks` navigation actions.
   - Missing 6 aggregate KPI cards (repositories, unique validated tasks, factory unit tests, dev/reserved defect detection, held-out defect detection, held-out valid acceptance) deduplicated across repeated runs.
   - Missing connected 7-stage oracle-first pipeline visualization highlighting the Behavioral Transformation Grammar (BTG).
   - Missing compact held-out comparison preview chart and artifact-backed recent activity feed.
2. **Repository Explorer:**
   - Missing visual repository cards for Toolz `1.1.0` and NetworkX `3.6.1` with domain, license, provenance summary, and scoped test disclosures.
   - Missing plain-language capability table (existing behavior, transformation, proposed feature, eligibility) and interactive repository analysis action.
3. **Task Factory:**
   - Displays a raw `python -m boundaryforge real ...` CLI string prominently above the action button.
   - Cannot select individual capabilities or transformations (current `real.py:factory` only slices `candidates[:limit]`).
   - Lacks grouped `st.form` controls, real execution-stage reporting, automatic run selection refresh after completion, and polished accepted/rejected result cards.
4. **Oracle Studio (was Oracle Inspector):**
   - Lacks connected visual stages (`Original Input → Original Output → Transformation → Expected Output`) and formatted collection chips.
   - Lacks interactive oracle evaluation calling the actual `itergrammar.oracle` backend on user-selected/edited inputs.
5. **Validation Lab (was Validation Laboratory):**
   - Lacks side-by-side comparison mode (e.g., Reference vs. Defective implementation), semantic outcome cards ("Successful defect detection" for intentionally faulty variants), and human-readable expected-vs-actual mismatch tables.
6. **Research Analytics (was Research Evaluation):**
   - Contains **zero charts** (only unstyled dataframes).
   - Lacks clear separation and explanation between Experiment A (development & reserved-operator) and Experiment B (post-hoc held-out evaluation), plus accurate scientific framing of what `unstructured` ablates (witness selection and semantic stratification, while sharing BTG oracle semantics).
   - Lacks downloadable CSV/JSON/Markdown research reports with friendly filenames.
7. **Task Library (was Task Package Explorer):**
   - Scoped to one run directory at a time with no cross-run filtering/search, no friendly human feature titles, and **no ZIP downloads** (neither full maintainer package ZIP nor leak-free public evaluation ZIP).

## 4. Architecture, State & QA Gaps
- **Monolithic file (`525` lines):** UI rendering, artifact loading, and subprocess execution are tangled in `dashboard.py`. Needs clean `ui/` separation (`theme.py`, `data_service.py`, `execution_service.py`, `exports.py`, `state.py`, `components.py`, `pages/*.py`).
- **Missing state & caching:** Changing pages or clicking hero/inspect buttons cannot route between pages or preserve selected task/run/variant across reruns; lacks `@st.cache_data` with cache invalidation after generation.
- **No automated dashboard test suite:** Needs `tests/test_dashboard.py` using Streamlit `AppTest` plus live browser visual inspection across all 7 pages.

