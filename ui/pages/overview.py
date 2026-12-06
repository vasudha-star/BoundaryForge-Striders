"""Page 1 — Overview: Hero, Verified KPIs, Pipeline, Snapshot, Chart & Activity."""
import altair as alt
import pandas as pd
import streamlit as st
from ..components import render_callout, render_kpi_card, render_page_intro, render_pipeline_strip, status_pill
from ..data_service import friendly_rule_name, friendly_task_title, get_overview_kpis, get_run_bundle, short_commit
from ..state import navigate_to
from ..theme import CHART_PALETTE, esc, get_tokens, render_html


def render(mode: str, run_key: str) -> None:
    t = get_tokens(mode)
    kpis = get_overview_kpis()
    active_bundle = get_run_bundle(run_key)

    # Hero Section
    render_html(
        f"""
        <div class="bf-hero">
        <div class="bf-hero-eyebrow">Innodata AI Hackathon 2026 · Track: Coding Task Factory</div>
        <h1>Build better tasks. Trust every result.</h1>
        <p>
        BoundaryForge synthesizes realistic software feature-development challenges from existing repositories,
        jointly compiling requirements and independently executable behavioral oracles before any candidate code is written.
        </p>
        </div>
        """
    )

    cta1, cta2, _ = st.columns([1.2, 1.4, 3.4])
    with cta1:
        if st.button("Generate a Task", type="primary", width="stretch"):
            navigate_to("Task Factory")
    with cta2:
        if st.button("Explore Validated Tasks", type="secondary", width="stretch"):
            navigate_to("Task Library")

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Official Competition KPI Row (Click 8.5.1 + Harbor v0.25.0)
    render_html(
        f"""
        <div class="bf-card" style="padding:14px 18px;margin-bottom:14px;border-left:4px solid {t['primary']};">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <div>
        <div style="font-size:0.78rem;font-weight:700;color:{t['deep_violet']};text-transform:uppercase;">Official Competition Evaluation · Compulsory Track 1 Target</div>
        <div style="font-size:1.05rem;font-weight:700;color:{t['text_primary']};margin-top:2px;">Pallets / Click 8.5.1 (<code>cf19179e8e</code>) · Harbor v0.25.0 Docker Matrix</div>
        </div>
        {status_pill(f"Harbor Matrix: {kpis['harbor_passed']}/{kpis['harbor_total']} Passed", 'success' if kpis['harbor_passed'] == kpis['harbor_total'] and kpis['harbor_total'] else 'warning')}
        </div>
        </div>
        """
    )

    oc1, oc2, oc3, oc4, oc5, oc6 = st.columns(6)
    with oc1:
        render_kpi_card(
            mode, "C", "Click 8.5.1", "Compulsory Repository",
            "2,357 baseline pytest passed", t["soft_lavender"], t["deep_violet"]
        )
    with oc2:
        render_kpi_card(
            mode, "H", f"{kpis['click_tasks_count']}/5", "Official Click Tasks",
            "5 distinct CLI subsystems", t["success_bg"], t["success"]
        )
    with oc3:
        render_kpi_card(
            mode, "D", f"{kpis['harbor_passed']}/{kpis['harbor_total']}", "Harbor Docker Trials",
            "5 NOP (0.0) & 5 Oracle (1.0)", t["success_bg"], t["success"]
        )
    with oc4:
        render_kpi_card(
            mode, "M", f"{kpis['click_faults_det']}/{kpis['click_faults_tot']}", "Click Semantic Faults",
            "Missing, partial, default, interaction", t["soft_lavender"], t["primary"]
        )
    with oc5:
        render_kpi_card(
            mode, "P", f"{kpis['harbor_packages_count']}/5", "Harbor Packages Ready",
            "fail_to_pass + pass_to_pass", t["pastel_blue"], t["deep_violet"]
        )
    with oc6:
        render_kpi_card(
            mode, "U", str(kpis["unit_tests_count"]), "Total Automated Tests",
            "Core, Click, Harbor & UI QA", t["pastel_pink"], t["deep_violet"]
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    with st.expander("Preliminary Research Baseline (Toolz 1.1.0 & NetworkX 3.6.1)", expanded=False):
        p1, p2, p3, p4, p5 = st.columns(5)
        p1.metric("Preliminary Repos", str(kpis["repos_count"]))
        p2.metric("Preliminary Tasks", str(kpis["unique_tasks_count"]))
        p3.metric("Dev & Reserved Faults", f"{kpis['dev_inv_det']}/{kpis['dev_inv_tot']}")
        p4.metric("Held-Out Defects Caught", f"{kpis['heldout_inv_det']}/{kpis['heldout_inv_tot']}")
        p5.metric("Held-Out Valid Accepted", f"{kpis['heldout_val_acc']}/{kpis['heldout_val_tot']}")

    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

    # Oracle-First Pipeline Visualization
    render_page_intro(
        "Oracle-First Synthesis Architecture",
        "Expected behavior is derived from the Behavioral Transformation Grammar and untouched baseline before patch synthesis.",
    )
    render_pipeline_strip(mode)

    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

    # Validation Snapshot + Research Preview Chart
    left, right = st.columns([1.05, 1.15], gap="large")
    with left:
        st.subheader("Active Run Validation Snapshot")
        if active_bundle:
            s = active_bundle["summary"]
            attempted = s.get("attempted", 0)
            accepted = s.get("accepted", 0)
            rejected = attempted - accepted
            tasks = s.get("tasks", [])
            inv_det = sum(x.get("scores", {}).get("witness", {}).get("invalid_detected", 0) for x in tasks)
            inv_tot = sum(x.get("scores", {}).get("witness", {}).get("invalid_total", 0) for x in tasks)
            val_acc = sum(x.get("scores", {}).get("witness", {}).get("valid_accepted", 0) for x in tasks)
            val_tot = sum(x.get("scores", {}).get("witness", {}).get("valid_total", 0) for x in tasks)
            native_info = active_bundle.get("baseline_native") or {}
            native_ok = native_info.get("code") == 0 if native_info else all(
                r.get("native_pass", True) for x in tasks for r in x.get("matrix", []) if r.get("variant") == "reference"
            )
            run_kind = "Fresh Run" if run_key.startswith("runs/") else "Recorded Baseline"
            badge = status_pill(run_kind, "success" if run_kind == "Fresh Run" else "info")
            native_badge = status_pill("Native Baseline Passed" if native_ok else "Native Baseline Issue", "success" if native_ok else "failure")

            render_html(
                f"""
                <div class="bf-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                <strong style="font-size:1.05rem;">{esc(s.get('repository', 'Catalog Demonstration'))}</strong>
                <div>{badge} {native_badge}</div>
                </div>
                <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-top:8px;">
                <div><span style="color:{t['text_muted']};font-size:0.8rem;">Accepted Tasks</span><br><strong style="font-size:1.25rem;color:{t['success']};">{accepted} of {attempted}</strong></div>
                <div><span style="color:{t['text_muted']};font-size:0.8rem;">Rejected Tasks</span><br><strong style="font-size:1.25rem;color:{t['failure'] if rejected else t['text_primary']};">{rejected}</strong></div>
                <div><span style="color:{t['text_muted']};font-size:0.8rem;">Faulty Variants Rejected</span><br><strong style="font-size:1.15rem;">{inv_det} of {inv_tot}</strong></div>
                <div><span style="color:{t['text_muted']};font-size:0.8rem;">Valid Variants Accepted</span><br><strong style="font-size:1.15rem;">{val_acc} of {val_tot}</strong></div>
                </div>
                <div style="margin-top:12px;font-size:0.82rem;color:{t['text_muted']};">
                Snapshot identifier: <code>{esc(short_commit(s.get('base_commit')))}</code>
                </div>
                </div>
                """
            )
        else:
            render_callout(mode, "No Active Run Selected", "Select an executed run in the sidebar or generate a new task in Task Factory.", "warning")

    with right:
        st.subheader("Held-Out Defect Detection Preview")
        ho = kpis.get("heldout_data")
        if ho and ho.get("methods"):
            m = ho["methods"]
            rows = [
                ("BoundaryForge", m["witness"]["combined_invalid_rejected"], m["witness"]["invalid_total"]),
                ("Feature-focused", m["feature_only"]["combined_invalid_rejected"], m["feature_only"]["invalid_total"]),
                ("Unstructured", m["unstructured"]["combined_invalid_rejected"], m["unstructured"]["invalid_total"]),
                ("Mixed sampling", m["mixed"]["combined_invalid_rejected"], m["mixed"]["invalid_total"]),
                ("Native regression only", m["native_only"]["invalid_rejected"], m["native_only"]["invalid_total"]),
            ]
            df = pd.DataFrame([
                {
                    "Method": name,
                    "Detection Rate (%)": round(100.0 * det / tot, 1) if tot else 0.0,
                    "Label": f"{det}/{tot}",
                    "Color": CHART_PALETTE[name],
                }
                for name, det, tot in rows
            ])
            chart = (
                alt.Chart(df)
                .mark_bar(cornerRadiusEnd=6, height=24)
                .encode(
                    x=alt.X("Detection Rate (%):Q", scale=alt.Scale(domain=[0, 100]), title="Defects Rejected (%)"),
                    y=alt.Y("Method:N", sort=None, title=None),
                    color=alt.Color("Method:N", scale=alt.Scale(domain=list(CHART_PALETTE.keys()), range=list(CHART_PALETTE.values())), legend=None),
                    tooltip=["Method", "Label", "Detection Rate (%)"],
                )
                .properties(height=210, background=t["chart_bg"])
                .configure_axis(gridColor=t["chart_grid"], labelColor=t["text_secondary"], titleColor=t["text_secondary"])
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(chart, width="stretch")
            st.caption("Post-hoc held-out evaluation across 24 project-authored defects in 4 unseen defect families (combined with native regression).")
        else:
            st.info("Held-out evaluation artifact not found.")

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # Recent Artifact-Backed Activity
    st.subheader("Verified Run Activity")
    if active_bundle:
        events = []
        s = active_bundle["summary"]
        repo_label = s.get("repository", "Catalog Demo")
        if (active_bundle.get("baseline_native") or {}).get("code") == 0 or (active_bundle.get("provenance") or {}).get("baseline_native_exit") == 0:
            events.append(("Baseline regression suite verified", f"{repo_label} passed baseline regression checks prior to synthesis.", "success"))
        for task in s.get("tasks", []):
            title = friendly_task_title(task.get("task", ""))
            rule_lbl = friendly_rule_name(task.get("rule"))
            if task.get("accepted"):
                w = task.get("scores", {}).get("witness", {})
                events.append((
                    f"Feature task accepted — {title}",
                    f"Rule: {rule_lbl}. Reference and alternative implementations passed; {w.get('invalid_detected', 0)}/{w.get('invalid_total', 0)} faulty variants rejected.",
                    "success",
                ))
            else:
                events.append((
                    f"Feature task rejected — {title}",
                    task.get("error") or "One or more quality gates did not pass; diagnostic evidence preserved.",
                    "failure",
                ))
        for title, desc, kind in events[:8]:
            pill = status_pill("Verified" if kind == "success" else "Rejected", kind)
            render_html(
                f"""
                <div class="bf-card" style="padding:12px 16px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                <strong style="font-size:0.93rem;">{esc(title)}</strong>
                {pill}
                </div>
                <div style="font-size:0.84rem;color:{t['text_secondary']};margin-top:3px;">{esc(desc)}</div>
                </div>
                """
            )

