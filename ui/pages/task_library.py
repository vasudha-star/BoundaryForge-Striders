"""Page 7 — Task Library: Filterable task catalog, detail tabs, and public/full ZIP exports."""
import json
import pandas as pd
import streamlit as st
from ..components import render_callout, render_page_intro, status_pill
from ..data_service import (
    format_provenance_summary,
    friendly_gate_name,
    friendly_rule_name,
    friendly_task_title,
    friendly_variant_name,
    get_all_task_catalog,
    get_run_bundle,
    get_task_artifacts,
    short_commit,
)
from ..exports import build_full_task_zip, build_harbor_package_zip, build_public_eval_zip
from ..state import navigate_to
from ..theme import esc, get_tokens, render_html


def render(mode: str) -> None:
    t = get_tokens(mode)
    render_page_intro(
        "Task Library",
        "Filter, inspect, and export validated feature-development task packages with full behavioral and provenance evidence.",
        "BoundaryForge · Curated Evaluation Catalog",
    )

    catalog = get_all_task_catalog()
    if not catalog:
        render_callout(mode, "No Tasks Discovered", "Run Task Factory to generate and publish your first task package.", "warning")
        return

    # Filters
    f1, f2, f3, f4, f5 = st.columns([1.1, 1.1, 0.9, 1.1, 1.3])
    repos = ["All"] + sorted({c["repository"] for c in catalog})
    rules = ["All"] + sorted({c["rule_label"] for c in catalog})
    statuses = ["All", "Accepted", "Rejected"]
    sources = ["Latest Real Tasks (Deduplicated)", "All Fresh Runs", "Preloaded Baselines", "Catalog Demo Only"]

    sel_repo = f1.selectbox("Repository", repos)
    sel_rule = f2.selectbox("Transformation", rules)
    sel_status = f3.selectbox("Status", statuses)
    sel_source = f4.selectbox("Run Scope", sources)
    query = f5.text_input("Search Task", placeholder="e.g. stride, interleave, unique")

    # Apply scope filter cleanly (separating catalog demo from real-repo tasks)
    filtered = []
    seen_latest = set()
    for item in catalog:
        if sel_source == "Latest Real Tasks (Deduplicated)":
            if item["is_demo"] or not item["accepted"]:
                continue
            if item["task_id"] in seen_latest:
                continue
            seen_latest.add(item["task_id"])
        elif sel_source == "All Fresh Runs":
            if item["run_kind"] != "Fresh" or item["is_demo"]:
                continue
        elif sel_source == "Preloaded Baselines":
            if item["run_kind"] != "Recorded" or item["is_demo"]:
                continue
        elif sel_source == "Catalog Demo Only":
            if not item["is_demo"]:
                continue

        if sel_repo != "All" and item["repository"] != sel_repo:
            continue
        if sel_rule != "All" and item["rule_label"] != sel_rule:
            continue
        if sel_status == "Accepted" and not item["accepted"]:
            continue
        if sel_status == "Rejected" and item["accepted"]:
            continue
        if query.strip():
            q = query.strip().lower()
            if q not in item["title"].lower() and q not in item["task_id"].lower() and q not in item["rule_label"].lower():
                continue
        filtered.append(item)

    st.caption(f"Showing {len(filtered)} task package(s) matching current filters.")

    if not filtered:
        render_callout(mode, "No Matching Tasks", "Adjust your filters or switch Run Scope to inspect other tasks.", "info")
        return

    # Card Grid
    cols = st.columns(3, gap="medium")
    for idx, item in enumerate(filtered):
        with cols[idx % 3]:
            tid = item["task_id"]
            rk = item["run_key"]
            w = item.get("scores", {}).get("witness", {})
            acc = item["accepted"]
            pill = status_pill("Accepted" if acc else "Rejected", "success" if acc else "failure")
            reg_ok = all(r.get("native_pass", True) for r in item.get("matrix", []) if r.get("variant") == "reference")
            reg_pill = status_pill("Regression Passed" if reg_ok else "Regression Issue", "info" if reg_ok else "warning")
            render_html(
                f"""
                <div class="bf-card" style="margin-bottom:10px;padding:16px;">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:6px;">
                <strong style="font-size:0.98rem;">{esc(item['title'])}</strong>
                {pill}
                </div>
                <div style="font-size:0.82rem;color:{t['text_muted']};margin-top:4px;">
                {esc(item['repository'])} · {esc(item['rule_label'])}
                </div>
                <div style="font-size:0.82rem;color:{t['text_secondary']};margin:8px 0 10px;">
                Witnesses: {item.get('test_budget', '—')} · Faults rejected: {w.get('invalid_detected', 0)}/{w.get('invalid_total', 0)}
                </div>
                <div>{reg_pill}</div>
                </div>
                """
            )
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Inspect", key=f"lib_insp_{idx}_{rk}_{tid}", width="stretch"):
                    st.session_state["selected_run_key"] = rk
                    st.session_state["selected_task_id"] = tid
                    st.rerun()
            with b2:
                zbytes = build_full_task_zip(rk, tid)
                if zbytes:
                    st.download_button(
                        "Download ZIP",
                        data=zbytes,
                        file_name=f"{tid}_package.zip",
                        mime="application/zip",
                        key=f"lib_dl_{idx}_{rk}_{tid}",
                        width="stretch",
                    )

    st.divider()

    # Selected Task Detail View
    option_keys = [(c["run_key"], c["task_id"]) for c in filtered]
    cur_pair = (st.session_state.get("selected_run_key"), st.session_state.get("selected_task_id"))
    sel_idx = option_keys.index(cur_pair) if cur_pair in option_keys else 0
    sel_run_key, sel_task_id = st.selectbox(
        "Active Task Detail",
        option_keys,
        index=sel_idx,
        format_func=lambda pair: f"{friendly_task_title(pair[1])} ({'Fresh' if pair[0].startswith('runs/') else 'Recorded'})",
    )
    st.session_state["selected_run_key"] = sel_run_key
    st.session_state["selected_task_id"] = sel_task_id

    art = get_task_artifacts(sel_run_key, sel_task_id)
    bundle = get_run_bundle(sel_run_key)
    if not art or not bundle:
        render_callout(mode, "Task Package Incomplete", "Could not load full artifacts for this task.", "warning")
        return

    meta = art.get("metadata") or {}
    qr = art.get("quality_report") or {}
    prov = bundle.get("provenance")
    contract = art.get("contract") or {}

    tabs = st.tabs([
        "Overview",
        "Requirements",
        "Behavioral Contract",
        "Reference Solution",
        "Tests",
        "Validation",
        "Provenance",
        "Export",
    ])

    with tabs[0]:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Feature", art["title"])
        c2.metric("Repository", bundle["summary"].get("repository", "Catalog Demo"))
        c3.metric("Admission", "Accepted" if meta.get("accepted") else "Rejected")
        c4.metric("Snapshot ID", short_commit(meta.get("base_commit")))
        a1, a2 = st.columns(2)
        with a1:
            if st.button("Open in Oracle Studio", type="secondary", width="stretch"):
                navigate_to("Oracle Studio", selected_run_key=sel_run_key, selected_task_id=sel_task_id)
        with a2:
            if st.button("Open in Validation Lab", type="secondary", width="stretch"):
                navigate_to("Validation Lab", selected_run_key=sel_run_key, selected_task_id=sel_task_id)

    with tabs[1]:
        st.markdown(art.get("requirements") or "Requirements unavailable.")

    with tabs[2]:
        if "rule_spec" in contract:
            rs = contract["rule_spec"]
            c_df = pd.DataFrame([
                {"Field": "Target Symbol", "Value": f"{contract.get('target_file')} :: {contract.get('symbol')}"},
                {"Field": "Subsystem", "Value": str(contract.get("subsystem", "—"))},
                {"Field": "Transformation Family", "Value": str(contract.get("transformation_family", "—"))},
                {"Field": "Interface Extension", "Value": str(rs.get("new_interface", "—"))},
                {"Field": "Expected Behavior", "Value": str(rs.get("summary", "—"))},
                {"Field": "Preservation Contract", "Value": str(rs.get("preservation", "—"))},
                {"Field": "Interaction Contract", "Value": str(rs.get("interaction", "—"))},
            ])
            st.dataframe(c_df, width="stretch", hide_index=True)
        elif contract.get("rule"):
            rule = contract.get("rule", {})
            c_df = pd.DataFrame([
                {"Field": "Target Function", "Value": str(contract.get("candidate", {}).get("function", "—"))},
                {"Field": "Transformation Rule", "Value": friendly_rule_name(rule.get("kind"))},
                {"Field": "Option & Default", "Value": f"{rule.get('option')} = {rule.get('default')}"},
                {"Field": "Expected Behavior Summary", "Value": str(rule.get("description", "—"))},
                {"Field": "Interaction & Laziness", "Value": str(rule.get("interaction", "—"))},
                {"Field": "Oracle Source", "Value": str(contract.get("oracle_source", "—"))},
                {"Field": "Scope", "Value": str(contract.get("scope", "—"))},
            ])
            st.dataframe(c_df, width="stretch", hide_index=True)
        else:
            st.info("Catalog v1 feature contract loaded; inspect Requirements and Validation tabs.")

    with tabs[3]:
        st.caption("Reference solution patch (maintainer-only; excluded from public evaluation bundles).")
        st.code(art.get("reference_patch") or "Not available", language="diff")

    with tabs[4]:
        st.caption("Standalone executable test suite with frozen expected outcomes.")
        if st.checkbox("Display generated test source code", value=False, key="show_test_src"):
            st.code(art.get("test_source") or "Not available", language="python")
        else:
            st.info("Toggle above to inspect the Python test file, or download it in the Export tab.")

    with tabs[5]:
        if qr:
            g_df = pd.DataFrame([{"Gate": friendly_gate_name(k), "Status": "Passed" if v else "Failed"} for k, v in qr.get("gates", {}).items()])
            m_df = pd.DataFrame([
                {
                    "Variant": friendly_variant_name(r.get("variant", "")),
                    "Native Regression": "Passed" if (r.get("native_exit") == 0 if "native_exit" in r else r.get("native_pass")) else "Failed",
                    "Witness Suite": "Passed" if (r.get("witness_mismatches", 1) == 0 if "witness_mismatches" in r else r.get("witness_pass")) else "Rejected",
                    "Divergences / Held-Out": f"{r.get('witness_mismatches', 0)}/{r.get('cases', 0)}" if "witness_mismatches" in r else str(r.get("heldout_mismatches", 0)),
                }
                for r in qr.get("matrix", [])
            ])
            v1, v2 = st.columns(2)
            with v1:
                st.dataframe(g_df, width="stretch", hide_index=True)
            with v2:
                st.dataframe(m_df, width="stretch", hide_index=True)

    with tabs[6]:
        p_df = pd.DataFrame([
            {"Property": "Repository", "Value": bundle["summary"].get("repository", "Catalog Demo")},
            {"Property": "Source Provenance", "Value": format_provenance_summary(prov)},
            {"Property": "License", "Value": (prov or {}).get("license", "MIT / BSD-3-Clause")},
            {"Property": "Snapshot Commit", "Value": short_commit(meta.get("base_commit"))},
            {"Property": "Package Schema", "Value": meta.get("format", "boundaryforge-internal")},
            {"Property": "Verified Artifact Hashes", "Value": str(len(meta.get("sha256", {})))},
        ])
        st.dataframe(p_df, width="stretch", hide_index=True)

    with tabs[7]:
        harbor_full = build_harbor_package_zip(sel_task_id, public_only=False)
        harbor_pub = build_harbor_package_zip(sel_task_id, public_only=True)
        if harbor_full:
            render_callout(
                mode,
                "Official Harbor v0.25.0 Competition Bundle",
                "This task includes an official Harbor v0.25.0 Docker package (instruction.md, task.toml, environment/Dockerfile, solution/solve.sh, tests/fail_to_pass.json, tests/pass_to_pass.json, tests/test.sh).",
                "success",
            )
            h1, h2 = st.columns(2)
            with h1:
                st.download_button(
                    "Download Agent-Visible Harbor Bundle (ZIP)",
                    data=harbor_pub or harbor_full,
                    file_name=f"{sel_task_id}_harbor_agent.zip",
                    mime="application/zip",
                    type="primary",
                    width="stretch",
                )
            with h2:
                st.download_button(
                    "Download Complete Harbor Task Package (ZIP)",
                    data=harbor_full,
                    file_name=f"{sel_task_id}_harbor_full.zip",
                    mime="application/zip",
                    type="secondary",
                    width="stretch",
                )
        else:
            render_callout(
                mode,
                "Public vs. Maintainer Export Separation",
                "Public evaluation bundles omit reference patches, oracle answers, hidden tests, and counterexamples. This preliminary bundle uses BoundaryForge internal export mapping.",
                "info",
            )
        e1, e2 = st.columns(2)
        with e1:
            pub_zip = build_public_eval_zip(sel_run_key, sel_task_id)
            if pub_zip:
                st.download_button(
                    "Download Public Evaluation Bundle (ZIP)",
                    data=pub_zip,
                    file_name=f"{sel_task_id}_public_eval.zip",
                    mime="application/zip",
                    type="primary",
                    width="stretch",
                )
        with e2:
            full_zip = build_full_task_zip(sel_run_key, sel_task_id)
            if full_zip:
                st.download_button(
                    "Download Complete Maintainer Package (ZIP)",
                    data=full_zip,
                    file_name=f"{sel_task_id}_maintainer_full.zip",
                    mime="application/zip",
                    type="secondary",
                    width="stretch",
                )

        d1, d2, d3, d4 = st.columns(4)
        with d1:
            st.download_button("Requirements (.md)", art.get("requirements", ""), file_name=f"{sel_task_id}_requirements.md", width="stretch")
        with d2:
            st.download_button("Reference Patch (.patch)", art.get("reference_patch", ""), file_name=f"{sel_task_id}_reference.patch", width="stretch")
        with d3:
            st.download_button("Test Suite (.py)", art.get("test_source", ""), file_name=f"{sel_task_id}_tests.py", width="stretch")
        with d4:
            st.download_button("Validation Report (.json)", json.dumps(qr, indent=2), file_name=f"{sel_task_id}_validation.json", width="stretch")
