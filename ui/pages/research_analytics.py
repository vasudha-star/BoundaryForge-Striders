"""Page 6 — Research Analytics: Separate Experiment A & B with Aurora Altair charts."""
import json
import altair as alt
import pandas as pd
import streamlit as st
from ..components import render_callout, render_page_intro
from ..data_service import (
    ROOT,
    friendly_rule_name,
    friendly_task_title,
    get_overview_kpis,
    load_json_safe,
)
from ..theme import CHART_PALETTE, get_tokens

METHOD_ORDER = [
    "BoundaryForge",
    "Feature-focused",
    "Unstructured",
    "Mixed sampling",
    "Native regression only",
]


def _hbar_chart(df: pd.DataFrame, x_col: str, x_title: str, t: dict, height: int = 230):
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=6, height=24)
        .encode(
            x=alt.X(f"{x_col}:Q", scale=alt.Scale(domain=[0, 100]), title=x_title),
            y=alt.Y("Method:N", sort=METHOD_ORDER, title=None),
            color=alt.Color(
                "Method:N",
                scale=alt.Scale(domain=list(CHART_PALETTE.keys()), range=list(CHART_PALETTE.values())),
                legend=None,
            ),
            tooltip=["Method", "Count", alt.Tooltip(f"{x_col}:Q", format=".1f")],
        )
        .properties(height=height, background=t["chart_bg"])
        .configure_axis(gridColor=t["chart_grid"], labelColor=t["text_secondary"], titleColor=t["text_secondary"])
        .configure_view(strokeWidth=0)
    )


def render(mode: str) -> None:
    t = get_tokens(mode)
    render_page_intro(
        "Research Analytics",
        "Official Pallets/Click + Harbor competition validation separated strictly from preliminary iterator research.",
        "BoundaryForge · Official & Preliminary Empirical Evaluation",
    )

    kpis = get_overview_kpis()
    click_run = kpis.get("click_run")
    harbor_matrix = kpis.get("harbor_matrix")
    toolz_run = kpis.get("toolz_run")
    nx_run = kpis.get("nx_run")
    heldout = kpis.get("heldout_data")

    # =========================================================================
    # Official Competition Evaluation: Pallets / Click 8.5.1 + Harbor v0.25.0
    # =========================================================================
    st.subheader("Official Competition Evaluation · Pallets/Click 8.5.1 & Harbor v0.25.0")
    st.caption(
        "Evaluated on unmodified upstream pallets/click (tag 8.5.1, cf19179e8e) across 5 distinct CLI subsystems, "
        "10 Docker Harbor trials (5 NOP + 5 Oracle), and 30 isolated clone variants (10 valid ref/alt, 20 semantic faults)."
    )
    if harbor_matrix or click_run:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Harbor Trials Passed", f"{kpis['harbor_passed']}/{kpis['harbor_total']}")
        m2.metric("Official Click Tasks", f"{kpis['click_tasks_count']}/5")
        m3.metric("Semantic Faults Rejected", f"{kpis['click_faults_det']}/{kpis['click_faults_tot']}")
        m4.metric("Valid Variants Accepted", f"{kpis['click_valid_acc']}/{kpis['click_valid_tot']}")

        if harbor_matrix and harbor_matrix.get("tasks"):
            h_rows = []
            for row in harbor_matrix["tasks"]:
                nop_s = row.get("nop", {}).get("verifier_summary") or {}
                ora_s = row.get("oracle", {}).get("verifier_summary") or {}
                h_rows.append({
                    "Harbor Task ID": row["task"],
                    "NOP Reward": row.get("nop", {}).get("reward"),
                    "NOP Feature Pass": f"{nop_s.get('feature_passed', 0)}/4",
                    "NOP Regression Exit": nop_s.get("pass_to_pass_exit", "—"),
                    "Oracle Reward": row.get("oracle", {}).get("reward"),
                    "Oracle Feature Pass": f"{ora_s.get('feature_passed', 0)}/4",
                    "Oracle Regression Exit": ora_s.get("pass_to_pass_exit", "—"),
                    "Trial Status": "PASS" if (row.get("nop_passed") and row.get("oracle_passed")) else "FAIL",
                })
            st.dataframe(pd.DataFrame(h_rows), width="stretch", hide_index=True)

    st.divider()

    dev_tasks = []
    for b in (toolz_run, nx_run):
        if b:
            for t_item in b["summary"].get("tasks", []):
                dev_tasks.append((b["summary"].get("repository", "Repo"), t_item))

    # =========================================================================
    # Experiment A: Development and Reserved-Operator Evaluation
    # =========================================================================
    st.subheader("Preliminary Research · Experiment A (Toolz 1.1.0 & NetworkX 3.6.1)")
    st.caption(
        "Evaluated across 6 real-repository tasks (5 Toolz, 1 NetworkX), 30 constructed invalid variants "
        "(including 12 reserved-operator interaction/eager defects), and 12 valid implementations under an equal 96-case budget per task."
    )

    if dev_tasks:
        exp_a_map = [
            ("witness", "BoundaryForge"),
            ("feature_only", "Feature-focused"),
            ("unstructured", "Unstructured"),
            ("mixed", "Mixed sampling"),
        ]
        exp_a_rows = []
        for mkey, mlabel in exp_a_map:
            comb_det = sum(t_item.get("scores", {}).get(mkey, {}).get("invalid_detected", 0) for _, t_item in dev_tasks)
            tot_inv = sum(t_item.get("scores", {}).get(mkey, {}).get("invalid_total", 0) for _, t_item in dev_tasks)
            suite_det = sum(t_item.get("scores", {}).get(mkey, {}).get("suite_only_invalid_detected", t_item.get("scores", {}).get(mkey, {}).get("invalid_detected", 0)) for _, t_item in dev_tasks)
            val_acc = sum(t_item.get("scores", {}).get(mkey, {}).get("valid_accepted", 0) for _, t_item in dev_tasks)
            val_tot = sum(t_item.get("scores", {}).get(mkey, {}).get("valid_total", 0) for _, t_item in dev_tasks)
            exp_a_rows.append({
                "Method": mlabel,
                "Combined Rejected": f"{comb_det}/{tot_inv}",
                "Combined (%)": round(100.0 * comb_det / tot_inv, 1) if tot_inv else 0.0,
                "Standalone Suite Rejected": f"{suite_det}/{tot_inv}",
                "Standalone (%)": round(100.0 * suite_det / tot_inv, 1) if tot_inv else 0.0,
                "Valid Accepted": f"{val_acc}/{val_tot}",
            })
        native_inv = sum(
            1 for _, t_item in dev_tasks for r in t_item.get("matrix", [])
            if r.get("label") == "invalid_sampled" and r.get("variant") not in ("reference", "alternative") and not r.get("native_pass", True)
        )
        native_tot = sum(
            1 for _, t_item in dev_tasks for r in t_item.get("matrix", [])
            if r.get("label") == "invalid_sampled" and r.get("variant") not in ("reference", "alternative")
        )
        native_val = sum(
            1 for _, t_item in dev_tasks for r in t_item.get("matrix", [])
            if r.get("variant") in ("reference", "alternative") and r.get("native_pass", False)
        )
        native_val_tot = sum(
            1 for _, t_item in dev_tasks for r in t_item.get("matrix", [])
            if r.get("variant") in ("reference", "alternative")
        )
        exp_a_rows.append({
            "Method": "Native regression only",
            "Combined Rejected": f"{native_inv}/{native_tot}",
            "Combined (%)": round(100.0 * native_inv / native_tot, 1) if native_tot else 0.0,
            "Standalone Suite Rejected": f"{native_inv}/{native_tot}",
            "Standalone (%)": round(100.0 * native_inv / native_tot, 1) if native_tot else 0.0,
            "Valid Accepted": f"{native_val}/{native_val_tot}",
        })

        exp_a_df = pd.DataFrame(exp_a_rows)
        c_left, c_right = st.columns([1.15, 1.0], gap="large")
        with c_left:
            # Grouped bar comparing Standalone vs Combined detection
            long_rows = []
            for row in exp_a_rows:
                long_rows.append({"Method": row["Method"], "Evaluation Mode": "Combined (+ Native)", "Detection Rate (%)": row["Combined (%)"], "Count": row["Combined Rejected"]})
                long_rows.append({"Method": row["Method"], "Evaluation Mode": "Standalone Suite", "Detection Rate (%)": row["Standalone (%)"], "Count": row["Standalone Suite Rejected"]})
            long_df = pd.DataFrame(long_rows)
            chart_a = (
                alt.Chart(long_df)
                .mark_bar(cornerRadiusEnd=5, height=12)
                .encode(
                    x=alt.X("Detection Rate (%):Q", scale=alt.Scale(domain=[0, 100]), title="Defects Rejected (%)"),
                    y=alt.Y("Evaluation Mode:N", title=None),
                    color=alt.Color("Method:N", scale=alt.Scale(domain=list(CHART_PALETTE.keys()), range=list(CHART_PALETTE.values())), legend=None),
                    row=alt.Row("Method:N", sort=METHOD_ORDER, header=alt.Header(labelAngle=0, labelAlign="left", title=None)),
                    tooltip=["Method", "Evaluation Mode", "Count", "Detection Rate (%)"],
                )
                .properties(height=36, background=t["chart_bg"])
                .configure_axis(gridColor=t["chart_grid"], labelColor=t["text_secondary"], titleColor=t["text_secondary"])
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(chart_a, width="stretch")
            st.caption("Standalone vs. combined invalid detection (Experiment A). Feature-focused testing misses all 6 default-behavior regressions unless paired with native tests.")
        with c_right:
            st.dataframe(
                exp_a_df[["Method", "Combined Rejected", "Standalone Suite Rejected", "Valid Accepted"]],
                width="stretch",
                hide_index=True,
            )

    st.divider()

    # =========================================================================
    # Experiment B: Post-Hoc Held-Out Evaluation
    # =========================================================================
    st.subheader("Experiment B · Post-Hoc Held-Out Evaluation (Unseen Defect Families)")
    if heldout:
        st.caption(
            f"Frozen task test suites evaluated post-hoc against {heldout.get('total_candidates', 0)} independently authored held-out candidates "
            f"({heldout.get('invalid_candidates', 0)} unseen defects across 4 families, {heldout.get('valid_candidates', 0)} held-out valid implementations)."
        )
        m = heldout.get("methods", {})
        b_defs = [
            ("BoundaryForge", "witness", False),
            ("Feature-focused", "feature_only", False),
            ("Unstructured", "unstructured", False),
            ("Mixed sampling", "mixed", False),
            ("Native regression only", "native_only", True),
        ]
        b_rows = []
        for label, key, is_native in b_defs:
            obj = m.get(key, {})
            inv_tot = obj.get("invalid_total", 24)
            val_tot = obj.get("valid_total", 6)
            det = obj.get("invalid_rejected", 0) if is_native else obj.get("combined_invalid_rejected", 0)
            val_acc = obj.get("valid_accepted", 0) if is_native else obj.get("combined_valid_accepted", 0)
            far = obj.get("false_acceptance_rate", 0.0) if is_native else obj.get("combined_far", 0.0)
            b_rows.append({
                "Method": label,
                "Detection Rate (%)": round(100.0 * det / inv_tot, 1) if inv_tot else 0.0,
                "False Acceptance (%)": round(100.0 * far, 1),
                "Valid Acceptance (%)": round(100.0 * val_acc / val_tot, 1) if val_tot else 0.0,
                "Count": f"{det}/{inv_tot}",
                "Valid Count": f"{val_acc}/{val_tot}",
            })
        b_df = pd.DataFrame(b_rows)

        ch1, ch2 = st.columns(2, gap="large")
        with ch1:
            st.markdown("**Held-Out Defect Detection Rate (24 Unseen Defects)**")
            st.altair_chart(_hbar_chart(b_df, "Detection Rate (%)", "Defects Rejected (%)", t), width="stretch")
        with ch2:
            st.markdown("**False Acceptance Rate on Held-Out Defects (Lower is Better)**")
            st.altair_chart(_hbar_chart(b_df, "False Acceptance (%)", "Defects Falsely Accepted (%)", t), width="stretch")

        ch3, ch4 = st.columns(2, gap="large")
        with ch3:
            st.markdown("**Held-Out Valid Implementation Acceptance (6 Implementations)**")
            val_df = b_df.copy()
            val_df["Count"] = val_df["Valid Count"]
            st.altair_chart(_hbar_chart(val_df, "Valid Acceptance (%)", "Valid Implementations Accepted (%)", t), width="stretch")
        with ch4:
            st.markdown("**Defect-Family Detection Breakdown**")
            fam_labels = {
                "subtle_legacy_regression": "Subtle Legacy Regression",
                "type_or_exception_contract": "Type / Exception Contract",
                "boundary_off_by_one": "Boundary Off-by-One",
                "oneshot_or_eager_leak": "One-Shot / Eager Leak",
            }
            fam_rows = []
            for fkey, flabel in fam_labels.items():
                fobj = heldout.get("by_family", {}).get(fkey, {})
                tot = fobj.get("total", 6)
                for mkey, mlabel in [("witness_combined_pass", "BoundaryForge"), ("feature_only_combined_pass", "Feature-focused"), ("unstructured_combined_pass", "Unstructured"), ("mixed_combined_pass", "Mixed sampling"), ("native_only_pass", "Native regression only")]:
                    passed = fobj.get(mkey, 0)
                    rejected = tot - passed
                    fam_rows.append({
                        "Defect Family": flabel,
                        "Method": mlabel,
                        "Rejected (%)": round(100.0 * rejected / tot, 1) if tot else 0.0,
                        "Count": f"{rejected}/{tot}",
                    })
            fam_df = pd.DataFrame(fam_rows)
            fam_chart = (
                alt.Chart(fam_df)
                .mark_bar(cornerRadiusEnd=4)
                .encode(
                    x=alt.X("Rejected (%):Q", scale=alt.Scale(domain=[0, 100]), title="Defects Rejected (%)"),
                    y=alt.Y("Defect Family:N", title=None),
                    color=alt.Color("Method:N", scale=alt.Scale(domain=list(CHART_PALETTE.keys()), range=list(CHART_PALETTE.values()))),
                    yOffset="Method:N",
                    tooltip=["Defect Family", "Method", "Count", "Rejected (%)"],
                )
                .properties(height=230, background=t["chart_bg"])
                .configure_axis(gridColor=t["chart_grid"], labelColor=t["text_secondary"], titleColor=t["text_secondary"])
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(fam_chart, width="stretch")
    else:
        st.info("Held-out evaluation artifact not available.")

    st.divider()

    # =========================================================================
    # Task Portfolio, Witness Distribution & Measured Runtime
    # =========================================================================
    if dev_tasks:
        st.subheader("Task Portfolio, Witness Distribution & Measured Runtime")
        p1, p2 = st.columns(2, gap="large")
        with p1:
            rt_df = pd.DataFrame([
                {
                    "Task": friendly_task_title(t_item["task"]),
                    "Rule": friendly_rule_name(t_item.get("rule")),
                    "Elapsed (s)": t_item.get("elapsed_seconds", 0.0),
                    "Held-out Cases": t_item.get("distinct_heldout_inputs", 0),
                }
                for _, t_item in dev_tasks
            ])
            rt_chart = (
                alt.Chart(rt_df)
                .mark_bar(cornerRadiusEnd=5, color="#7950D9", height=22)
                .encode(
                    x=alt.X("Elapsed (s):Q", title="Measured Generation & Validation Time (seconds)"),
                    y=alt.Y("Task:N", sort="-x", title=None),
                    tooltip=["Task", "Rule", "Elapsed (s)", "Held-out Cases"],
                )
                .properties(height=220, background=t["chart_bg"])
                .configure_axis(gridColor=t["chart_grid"], labelColor=t["text_secondary"], titleColor=t["text_secondary"])
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(rt_chart, width="stretch")
        with p2:
            # Actual witness category counts across the 6 latest tasks
            cat_counts = {"Change": 0, "Preservation": 0, "Interaction": 0}
            for b in (toolz_run, nx_run):
                if not b:
                    continue
                for t_item in b["summary"].get("tasks", []):
                    wjson = load_json_safe(ROOT / b["key"] / t_item["task"] / "oracle" / "witnesses.json") or {}
                    for c in wjson.get("witness", []):
                        k = c.get("kind", "").title()
                        if k in cat_counts:
                            cat_counts[k] += 1
            cat_df = pd.DataFrame([{"Witness Category": k, "Cases": v} for k, v in cat_counts.items()])
            cat_chart = (
                alt.Chart(cat_df)
                .mark_bar(cornerRadiusEnd=5, height=28)
                .encode(
                    x=alt.X("Cases:Q", title="Exported Witness Cases (across 6 tasks)"),
                    y=alt.Y("Witness Category:N", title=None),
                    color=alt.Color("Witness Category:N", scale=alt.Scale(domain=["Change", "Preservation", "Interaction"], range=["#7950D9", "#168B76", "#8EA5DF"]), legend=None),
                    tooltip=["Witness Category", "Cases"],
                )
                .properties(height=220, background=t["chart_bg"])
                .configure_axis(gridColor=t["chart_grid"], labelColor=t["text_secondary"], titleColor=t["text_secondary"])
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(cat_chart, width="stretch")

    # Interpretation & Scientific Ablation Framing
    st.subheader("Interpretation, Ablation Scope & Research Limitations")
    i1, i2 = st.columns(2, gap="large")
    with i1:
        render_callout(
            mode,
            "Experimental Interpretation",
            "BoundaryForge matched feature-focused testing in Experiment A when both were combined with native tests (30/30), while standalone testing exposed 6/6 legacy default regressions missed by feature-focused tests. In the project-authored post-hoc held-out experiment (Experiment B), BoundaryForge rejected 24 of 24 unseen defects compared with 22 of 24 for the feature-focused comparator.",
            "violet",
        )
    with i2:
        render_callout(
            mode,
            "Ablation Clarification (Unstructured Comparator)",
            "The Unstructured comparator removes BTG semantic witness stratification and guard/error prioritization (sampling uniformly from the case pool), while still using BTG-derived oracle expected outputs. It isolates the value of structured witness selection rather than replacing the oracle compiler itself.",
            "info",
        )

    st.markdown(
        """
        **Explicit Limitations:**
        - Small experimental sample (2 repositories, 6 real iterator feature tasks).
        - Project-authored development and held-out variants rather than external human-certified labels.
        - Limited repository scope (deterministic Python iterator APIs; catalog v1 demo separate).
        - Adapter-defined capabilities and companion rules rather than arbitrary automatic semantic inference.
        - Scoped NetworkX native regression suite (249 tests, not the entire NetworkX repository).
        - No completed live frontier-model evaluation (credentials not configured).
        - No claim of universal superiority or established world-first novelty.
        """
    )

    # Downloads
    st.subheader("Download Research Evidence")
    d1, d2, d3, d4 = st.columns(4)
    with d1:
        rr_path = ROOT / "REAL_RESULTS.json"
        if rr_path.is_file():
            st.download_button("Recorded Matrix JSON", rr_path.read_bytes(), file_name="boundaryforge_recorded_results.json", mime="application/json", width="stretch")
    with d2:
        if heldout:
            st.download_button("Held-Out Evaluation JSON", json.dumps(heldout, indent=2), file_name="boundaryforge_heldout_evaluation.json", mime="application/json", width="stretch")
    with d3:
        if dev_tasks:
            csv_bytes = pd.DataFrame(exp_a_rows).to_csv(index=False).encode("utf-8")
            st.download_button("Comparison Table CSV", csv_bytes, file_name="boundaryforge_comparison_data.csv", mime="text/csv", width="stretch")
    with d4:
        rep_md = ROOT / "RESEARCH_REPORT.md"
        if rep_md.is_file():
            st.download_button("Research Report (MD)", rep_md.read_bytes(), file_name="boundaryforge_research_report.md", mime="text/markdown", width="stretch")

