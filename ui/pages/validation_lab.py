"""Page 5 — Validation Lab: Live isolated replay & side-by-side reference vs. defect comparison."""
import json
import pandas as pd
import streamlit as st
from ..components import render_callout, render_page_intro, status_pill
from ..data_service import (
    format_case_input,
    format_value_readable,
    friendly_gate_name,
    friendly_rule_name,
    friendly_task_title,
    friendly_variant_name,
    get_overview_kpis,
    get_run_bundle,
    get_task_artifacts,
    short_commit,
)
from ..execution_service import run_replay
from ..theme import esc, get_tokens, render_html

SUSPECTED_CAUSES = {
    "missing": "Suspected cause: New option is accepted in the signature without implementing the requested transformation.",
    "partial": "Suspected cause: Implementation handles only part of the specification or omits boundary/validation cases.",
    "default_changed": "Suspected cause: Default behavior was altered, causing legacy regressions when the option is omitted or set to default.",
    "interaction": "Suspected cause: Feature breaks when combined with existing function parameters (e.g., key callables, cyclic mode, or multi-index extraction).",
    "eager": "Suspected cause: Input stream was materialized eagerly instead of preserving lazy iterator evaluation.",
}


def _render_replay_card(mode: str, res: dict, label_title: str) -> None:
    t = get_tokens(mode)
    if not res.get("ok"):
        render_callout(mode, f"{label_title} — Execution Error", res.get("error", "Replay could not complete."), "failure")
        return
    payload = res["payload"]
    passed = res["passed"]
    variant = res["variant"]
    is_ref = variant in ("reference", "alternative")
    native_ok = payload.get("native", {}).get("code") == 0
    feat_ok = payload.get("tests", {}).get("code") == 0
    groups = payload.get("groups", {})
    total_mismatches = sum(g.get("mismatches", 0) for g in groups.values())

    if passed:
        bg, fg = t["success_bg"], t["success"]
        headline = "All Behavioral & Regression Checks Passed"
        sub = f"Verified in {res['elapsed']}s across native regression and frozen behavioral witnesses."
    elif not is_ref:
        bg, fg = t["failure_bg"], t["failure"]
        headline = "Candidate Rejected — Behavioral Requirements Violated (Successful Defect Detection)"
        sub = f"Rejected in {res['elapsed']}s with {total_mismatches} behavioral mismatch(es)."
    else:
        bg, fg = t["failure_bg"], t["failure"]
        headline = "Validation Failed Unexpectedly"
        sub = f"Rejected in {res['elapsed']}s with {total_mismatches} behavioral mismatch(es)."

    render_html(
        f"""
        <div class="bf-pastel-panel" style="background:{bg};">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <strong style="color:{fg};font-size:0.98rem;">{esc(label_title)}</strong>
        {status_pill('Passed' if passed else 'Rejected (Detected)' if not is_ref else 'Failed', 'success' if passed else 'failure')}
        </div>
        <div style="font-weight:700;color:{t['text_primary']};margin-top:6px;">{esc(headline)}</div>
        <div style="font-size:0.86rem;color:{t['text_secondary']};margin-top:2px;">{esc(sub)}</div>
        </div>
        """
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Feature & Contract Tests", "Passed" if feat_ok else "Rejected")
    m2.metric("Native Regressions", "Passed" if native_ok else "Failed")
    m3.metric("Behavioral Mismatches", str(total_mismatches))
    m4.metric("Execution Time", f"{res['elapsed']}s")

    # Witness obligation breakdown
    grp_rows = []
    for k in ("change", "preservation", "interaction"):
        if k in groups:
            g = groups[k]
            grp_rows.append({
                "Obligation": f"{k.title()} Witnesses",
                "Cases Checked": g.get("cases", 0),
                "Mismatches": g.get("mismatches", 0),
                "Status": "Passed" if g.get("mismatches", 0) == 0 else "Violated",
            })
    if grp_rows:
        st.dataframe(pd.DataFrame(grp_rows), width="stretch", hide_index=True)

    # Expected vs Actual mismatches
    examples = [
        (k, ex)
        for k in ("change", "preservation", "interaction")
        for ex in groups.get(k, {}).get("examples", [])
    ]
    if examples:
        st.markdown("**Expected vs. Actual Behavioral Divergences**")
        if variant in SUSPECTED_CAUSES:
            st.caption(SUSPECTED_CAUSES[variant])
        mm_df = pd.DataFrame([
            {
                "Witness Category": k.title(),
                "Input Scenario": format_case_input(ex.get("input", {})),
                "Expected Behavior": format_value_readable(ex.get("expected")),
                "Actual Candidate Output": format_value_readable(ex.get("actual")),
            }
            for k, ex in examples[:8]
        ])
        st.dataframe(mm_df, width="stretch", hide_index=True)


def render(mode: str, run_key: str) -> None:
    t = get_tokens(mode)
    render_page_intro(
        "Validation Lab",
        "Replay reference and deliberately defective implementations against frozen witness obligations and native regression tests.",
        "BoundaryForge · Adversarial & Regression Verification",
    )

    bundle = get_run_bundle(run_key)
    if not bundle:
        render_callout(mode, "No Executed Run Selected", "Select a completed run in the sidebar or generate a task first.", "warning")
        return

    kpis = get_overview_kpis()
    hm = kpis.get("harbor_matrix")
    if hm and hm.get("tasks") and "click" in (bundle["summary"].get("repository", "")).lower():
        st.subheader("Official Harbor v0.25.0 Docker Grading Evidence (10/10 Trials)")
        hm_rows = [
            {
                "Task Package": r["task"],
                "NOP Reward": r["nop"]["reward"],
                "NOP Duration (s)": r["nop"]["elapsed_seconds"],
                "Oracle Reward": r["oracle"]["reward"],
                "Oracle Duration (s)": r["oracle"]["elapsed_seconds"],
                "Verdict": "PASS (NOP=0.0, Oracle=1.0)" if (r["nop_passed"] and r["oracle_passed"]) else "FAIL",
            }
            for r in hm["tasks"]
        ]
        st.dataframe(pd.DataFrame(hm_rows), width="stretch", hide_index=True)
        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    tasks = bundle["summary"].get("tasks", [])
    if not tasks:
        render_callout(mode, "No Tasks Found", "The selected run contains no candidate tasks.", "warning")
        return

    task_ids = [x["task"] for x in tasks]
    cur_tid = st.session_state.get("selected_task_id")
    default_tidx = task_ids.index(cur_tid) if cur_tid in task_ids else 0
    task_id = st.selectbox("Select Task Package", task_ids, index=default_tidx, format_func=friendly_task_title)
    st.session_state["selected_task_id"] = task_id

    art = get_task_artifacts(run_key, task_id)
    if not art:
        render_callout(mode, "Task Artifacts Incomplete", "Required validation artifacts are missing for this task.", "warning")
        return

    available_variants = ["reference"] + [v for v in art.get("variants", []) if v != "reference"]
    cur_var = st.session_state.get("selected_variant", "partial")
    default_vidx = available_variants.index(cur_var) if cur_var in available_variants else (1 if len(available_variants) > 1 else 0)

    col_sel1, col_sel2 = st.columns([1.4, 1.0])
    with col_sel1:
        selected_variant = st.selectbox(
            "Select Candidate Implementation",
            available_variants,
            index=default_vidx,
            format_func=friendly_variant_name,
        )
        st.session_state["selected_variant"] = selected_variant
    with col_sel2:
        compare_mode = st.checkbox("Side-by-Side Comparison (Reference vs. Selected Candidate)", value=False)

    render_callout(
        mode,
        "Execution Trust Boundary",
        "Replay restores the pinned baseline bundle into an isolated temporary checkout and verifies patch paths before execution. Local subprocess isolation is not an OS security sandbox for untrusted arbitrary patches.",
        "info",
    )

    if st.button("Execute Validation", type="primary"):
        if compare_mode and selected_variant != "reference":
            with st.spinner("Running isolated validation replay for both Reference and selected candidate..."):
                res_ref = run_replay(run_key, task_id, "reference")
                res_cand = run_replay(run_key, task_id, selected_variant)
            st.session_state["last_compare_results"] = (task_id, selected_variant, res_ref, res_cand)
            st.session_state["last_replay_result"] = None
        else:
            with st.spinner(f"Executing isolated replay for {friendly_variant_name(selected_variant)}..."):
                res = run_replay(run_key, task_id, selected_variant)
            st.session_state["last_replay_result"] = (task_id, selected_variant, res)
            st.session_state["last_compare_results"] = None

    # Render live replay results
    cmp_res = st.session_state.get("last_compare_results")
    single_res = st.session_state.get("last_replay_result")

    if cmp_res and cmp_res[0] == task_id:
        _, var_name, res_ref, res_cand = cmp_res
        st.subheader("Side-by-Side Live Validation Result")
        c_left, c_right = st.columns(2, gap="large")
        with c_left:
            _render_replay_card(mode, res_ref, "Reference Implementation")
        with c_right:
            _render_replay_card(mode, res_cand, friendly_variant_name(var_name))
    elif single_res and single_res[0] == task_id:
        _, var_name, res = single_res
        st.subheader("Live Validation Result")
        _render_replay_card(mode, res, friendly_variant_name(var_name))

    # Pre-recorded Quality Gate & Matrix Evidence
    qr = art.get("quality_report") or {}
    if qr:
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        st.subheader("Recorded Admission Gates & Variant Matrix")
        g_col, m_col = st.columns([0.95, 1.35], gap="large")
        with g_col:
            gate_rows = [
                {"Quality Gate": friendly_gate_name(k), "Outcome": "Passed" if v else "Failed"}
                for k, v in qr.get("gates", {}).items()
            ]
            st.dataframe(pd.DataFrame(gate_rows), width="stretch", hide_index=True)
        with m_col:
            mat_rows = []
            for r in qr.get("matrix", []):
                if "witness_mismatches" in r:
                    nat_ok = r.get("native_exit") == 0
                    wit_ok = r.get("witness_mismatches", 1) == 0
                    extra_col = f"{r.get('witness_mismatches', 0)}/{r.get('cases', 0)} mismatches"
                else:
                    nat_ok = bool(r.get("native_pass"))
                    wit_ok = bool(r.get("witness_pass"))
                    extra_col = str(r.get("heldout_mismatches", 0))
                mat_rows.append({
                    "Candidate Variant": friendly_variant_name(r.get("variant", "")),
                    "Native Regression": "Passed" if nat_ok else "Failed",
                    "Witness Suite": "Passed" if wit_ok else "Rejected",
                    "Divergences / Held-Out": extra_col,
                })
            st.dataframe(pd.DataFrame(mat_rows), width="stretch", hide_index=True)

    # Developer Evidence Expander
    with st.expander("Developer Evidence (Patches, Generated Tests & Reproducibility Logs)"):
        meta = art.get("metadata") or {}
        st.write(f"**Feature:** {friendly_task_title(task_id)} ({friendly_rule_name(qr.get('rule'))})")
        st.write(f"**Pinned Snapshot Commit:** `{short_commit(meta.get('base_commit'))}`")
        tab_p, tab_t, tab_l = st.tabs(["Reference Patch", "Generated Test Suite", "Execution Logs Download"])
        with tab_p:
            st.code(art.get("reference_patch") or "Not available", language="diff")
        with tab_t:
            st.code(art.get("test_source") or "Not available", language="python")
        with tab_l:
            if single_res and single_res[2].get("ok"):
                st.download_button(
                    "Download Latest Replay Log",
                    data=json.dumps(single_res[2]["payload"], indent=2),
                    file_name=f"{task_id}_{single_res[1]}_replay_report.json",
                    mime="application/json",
                )
            if art.get("execution_logs"):
                st.download_button(
                    "Download Full Recorded Validation Logs",
                    data=json.dumps(art["execution_logs"], indent=2),
                    file_name=f"{task_id}_validation_logs.json",
                    mime="application/json",
                )

