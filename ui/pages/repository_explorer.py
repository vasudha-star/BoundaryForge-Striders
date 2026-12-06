"""Page 2 — Repository Explorer: Real-world repository cards, capability table, and live AST discovery."""
import pandas as pd
import streamlit as st
from ..components import render_callout, render_page_intro, status_pill
from ..data_service import (
    format_provenance_summary,
    friendly_rule_name,
    friendly_task_title,
    get_overview_kpis,
    get_repository_details,
    short_commit,
)
from ..state import navigate_to
from ..theme import esc, get_tokens, render_html


def render(mode: str) -> None:
    t = get_tokens(mode)
    render_page_intro(
        "Repository Explorer",
        "Inspect verified open-source release snapshots, native regression scope, and AST-discovered capability extensions.",
        "BoundaryForge · Repository Grounding",
    )

    click_repo = get_repository_details("click")
    toolz = get_repository_details("toolz")
    nx = get_repository_details("networkx")
    kpis = get_overview_kpis()

    # Primary Official Competition Repository Card
    st.subheader("Official Competition Target Repository")
    click_bundle = kpis.get("click_run")
    is_click_sel = st.session_state.get("selected_repo_id", "click") == "click"
    c_prov = click_repo.get("provenance", {})
    render_html(
        f"""
        <div class="bf-card" style="border:{f'2px solid {t["primary"]}' if is_click_sel else f'1px solid {t["border"]}'};">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <h3 style="margin:0;">{esc(click_repo['title'])} <span style="font-weight:500;color:{t['text_muted']};font-size:0.95rem;">v{esc(click_repo['version'])}</span></h3>
        {status_pill('Official Target · Active' if is_click_sel else 'Compulsory Upstream Clone', 'violet' if is_click_sel else 'success')}
        </div>
        <p style="margin:8px 0 10px;color:{t['text_secondary']};font-size:0.92rem;">{esc(click_repo['domain'])}</p>
        <div style="font-size:0.85rem;color:{t['text_secondary']};line-height:1.6;">
        <div><strong>Capabilities:</strong> {esc(click_repo['capabilities_summary'])}</div>
        <div><strong>Baseline regression:</strong> {esc(click_repo['native_summary'])}</div>
        <div><strong>Upstream SHA:</strong> <code>{esc(c_prov.get('base_commit', ''))}</code> · <strong>License:</strong> {esc(c_prov.get('license', 'BSD-3-Clause'))}</div>
        </div>
        </div>
        """
    )
    if st.button("Inspect Pallets / Click 8.5.1", key="sel_repo_click", type="primary" if is_click_sel else "secondary"):
        st.session_state["selected_repo_id"] = "click"
        st.session_state["last_repo_analysis"] = None
        st.rerun()

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
    st.subheader("Preliminary Research Repositories (Non-Competition Evidence)")

    # Repository Cards
    col_a, col_b = st.columns(2, gap="large")
    for col, repo_data, run_bundle in [(col_a, toolz, kpis.get("toolz_run")), (col_b, nx, kpis.get("nx_run"))]:
        with col:
            rid = repo_data["id"]
            is_sel = st.session_state.get("selected_repo_id") == rid
            border_style = f"2px solid {t['primary']}" if is_sel else f"1px solid {t['border']}"
            prov = repo_data.get("provenance", {})
            snap_commit = short_commit((run_bundle or {}).get("summary", {}).get("base_commit"))
            render_html(
                f"""
                <div class="bf-card" style="border:{border_style};">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                <h3 style="margin:0;">{esc(repo_data['title'])} <span style="font-weight:500;color:{t['text_muted']};font-size:0.95rem;">v{esc(repo_data['version'])}</span></h3>
                {status_pill('Selected' if is_sel else 'Verified Snapshot', 'violet' if is_sel else 'success')}
                </div>
                <p style="margin:8px 0 12px;color:{t['text_secondary']};font-size:0.92rem;">{esc(repo_data['domain'])}</p>
                <div style="font-size:0.85rem;color:{t['text_secondary']};line-height:1.6;">
                <div><strong>Capabilities:</strong> {esc(repo_data['capabilities_summary'])}</div>
                <div><strong>Regression evidence:</strong> {esc(repo_data['native_summary'])}</div>
                <div><strong>License:</strong> {esc(prov.get('license', 'BSD-3-Clause'))} · <strong>Snapshot ID:</strong> <code>{esc(snap_commit)}</code></div>
                <div><strong>Provenance:</strong> {esc(format_provenance_summary(prov))}</div>
                </div>
                </div>
                """
            )
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            if st.button(f"Inspect {repo_data['title']}", key=f"sel_repo_{rid}", type="primary" if is_sel else "secondary", width="stretch"):
                st.session_state["selected_repo_id"] = rid
                st.session_state["last_repo_analysis"] = None
                st.rerun()

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # Selected Repository Detail Panel
    sel_id = st.session_state.get("selected_repo_id", "click")
    detail = click_repo if sel_id == "click" else (toolz if sel_id == "toolz" else nx)
    run_bundle = kpis.get("click_run") if sel_id == "click" else (kpis.get("toolz_run") if sel_id == "toolz" else kpis.get("nx_run"))
    prov = detail.get("provenance", {})

    st.subheader(f"{detail['title']} {detail['version']} — Repository Detail")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Language", detail.get("language", "Python"))
    m2.metric("Verified Files", len(prov.get("files", [])))
    m3.metric("Eligible Functions", len(detail.get("discovered_raw", [])))
    m4.metric("Generated Tasks", len((run_bundle or {}).get("summary", {}).get("tasks", [])))

    st.caption(detail.get("native_note", ""))

    # Provenance & Limitations
    c_prov, c_lim = st.columns([1.1, 1.0], gap="large")
    with c_prov:
        prov_msg = (
            f"Cloned directly from {prov.get('repository_url')} at verified upstream release commit {prov.get('base_commit')}."
            if sel_id == "click"
            else "The bundled software sources were recovered from verified installed releases and committed into local reproducible Git snapshots. Upstream Git commit identifiers are unavailable."
        )
        render_callout(
            mode,
            "Source Provenance Disclosure",
            prov_msg,
            "info",
        )
    with c_lim:
        lim_text = " ".join(detail.get("limitations", []))
        render_callout(mode, "Adapter Scope & Limitations", lim_text, "warning")

    # Capability Table
    st.subheader("Discovered Capabilities & Compatible Transformations")
    cap_df = pd.DataFrame([
        {
            "Function": row["Function"],
            "Parameters": row["Signature"],
            "Existing Behavior": row["Existing Behavior"],
            "Compatible Transformation": row["Compatible Transformation"],
            "Proposed Feature": row["Proposed Feature"],
            "Eligibility Status": row["Eligibility"],
        }
        for row in detail.get("capabilities", [])
    ])
    st.dataframe(cap_df, width="stretch", hide_index=True)

    # Generated Tasks in Latest Run
    if run_bundle:
        st.subheader("Validated Tasks for This Repository")
        tasks = run_bundle["summary"].get("tasks", [])
        cols = st.columns(min(3, max(1, len(tasks))))
        for idx, t_item in enumerate(tasks):
            with cols[idx % len(cols)]:
                tid = t_item["task"]
                render_html(
                    f"""
                    <div class="bf-card" style="margin-bottom:10px;padding:14px 16px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                    <strong style="font-size:0.92rem;">{esc(friendly_task_title(tid))}</strong>
                    {status_pill('Accepted' if t_item.get('accepted') else 'Rejected', 'success' if t_item.get('accepted') else 'failure')}
                    </div>
                    <div style="font-size:0.82rem;color:{t['text_muted']};margin-top:4px;">Transformation: {esc(friendly_rule_name(t_item.get('rule')))}</div>
                    </div>
                    """
                )

    # Real Repository Analysis Action
    st.subheader("Live AST Capability Analysis")
    act1, act2 = st.columns([1.4, 2.6])
    with act1:
        if st.button(f"Analyze {detail['title']} Capabilities", type="primary"):
            fresh_detail = get_repository_details(sel_id)
            st.session_state["last_repo_analysis"] = {
                "repo": detail["title"],
                "rows": fresh_detail.get("discovered_raw", []),
            }
    with act2:
        st.caption(
            "Runs BoundaryForge's AST signature and generator-compatibility checker directly on the pinned repository source. "
            "Additional repositories require a compatible adapter."
        )

    analysis = st.session_state.get("last_repo_analysis")
    if analysis and analysis.get("repo") == detail["title"]:
        st.success(f"Discovered {len(analysis['rows'])} compatible extension targets in {detail['title']} {detail['version']} with absent upstream features verified by AST.")
        if sel_id == "click":
            ana_df = pd.DataFrame([
                {
                    "Task ID": r["task_slug"],
                    "Target Symbol": f"{r['module']}.{r['symbol']}",
                    "Subsystem": r["subsystem"],
                    "Transformation Family": r["transformation_family"],
                    "Upstream Absent": "Verified" if r.get("feature_absent_verified") else "Present",
                }
                for r in analysis["rows"]
            ])
        else:
            ana_df = pd.DataFrame([
                {
                    "Function": r["function"],
                    "Signature": f"({', '.join(r['signature'])})",
                    "Transformation Rule": friendly_rule_name(r["rule"]),
                    "Profile": "Cyclic Pairwise" if r.get("profile") == "pairwise" else "Standard Iterator",
                    "Namespace Companion": "Includes curried wrapper update" if r.get("companion") else "Single module",
                }
                for r in analysis["rows"]
            ])
        st.dataframe(ana_df, width="stretch", hide_index=True)

    with st.expander("Advanced Provenance & Snapshot Identifiers"):
        full_commit = (run_bundle or {}).get("summary", {}).get("base_commit", "Unavailable")
        st.write(f"**Snapshot commit identifier:** `{full_commit}`")
        st.write(f"**Upstream repository:** {prov.get('upstream_repository', 'Not specified')}")
        st.write(f"**Verified source files:** {len(prov.get('files', []))}")
        if st.button("Send Repository to Task Factory", type="secondary"):
            navigate_to("Task Factory", selected_repo_id=sel_id)

