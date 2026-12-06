"""BoundaryForge — AI Evaluation Studio (Aurora Streamlit Application)."""
import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ui.components import render_app_header
from ui.data_service import discover_runs, get_run_bundle
from ui.pages import (
    oracle_studio,
    overview,
    repository_explorer,
    research_analytics,
    task_factory,
    task_library,
    validation_lab,
)
from ui.state import NAV_PAGES, init_state
from ui.theme import LOGO_SVG, NAV_ICONS, esc, get_tokens, inject_css, render_html

st.set_page_config(
    page_title="BoundaryForge · AI Evaluation Studio",
    page_icon="BF",
    layout="wide",
    initial_sidebar_state="expanded",
)

runs = discover_runs()
preferred_default = next(
    (r["key"] for r in runs if r["key"] == "runs/click_official"),
    next((r["key"] for r in runs if r["key"] == "runs/toolz_improved"), runs[0]["key"] if runs else "real_output"),
)
init_state(preferred_default)
qp_page = st.query_params.get("page")
if qp_page in NAV_PAGES:
    st.session_state["active_page"] = qp_page

mode = st.session_state["theme_mode"]
inject_css(mode)
t = get_tokens(mode)

# Sidebar Application Shell
with st.sidebar:
    render_html(
        f"""
        <div style="display:flex;align-items:center;gap:12px;padding:4px 2px 10px;">
        {LOGO_SVG}
        <div>
        <div style="font-family:'Plus Jakarta Sans','Inter',sans-serif;font-weight:800;font-size:1.08rem;color:{t['text_primary']};line-height:1.15;">BoundaryForge</div>
        <div style="font-size:0.77rem;color:{t['text_muted']};margin-top:2px;">AI Evaluation Studio</div>
        </div>
        </div>
        """
    )
    st.divider()

    st.caption("NAVIGATION")
    active_page = st.session_state["active_page"]
    for page in NAV_PAGES:
        is_active = page == active_page
        icon_svg = NAV_ICONS.get(page, "")
        if is_active:
            render_html(
                f"""
                <div style="display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:10px;
                background:{t['soft_lavender']};color:{t['deep_violet']};border-left:4px solid {t['primary']};
                font-weight:700;font-size:0.9rem;margin-bottom:4px;">
                {icon_svg}<span>{esc(page)}</span>
                </div>
                """
            )
        else:
            if st.button(page, key=f"nav_{page}", width="stretch"):
                st.session_state["active_page"] = page
                st.rerun()

    st.divider()
    st.caption("WORKSPACE CONTEXT")
    if runs:
        run_keys = [r["key"] for r in runs]
        cur_rk = st.session_state.get("selected_run_key")
        idx = run_keys.index(cur_rk) if cur_rk in run_keys else 0
        chosen_rk = st.selectbox(
            "Active Verification Run",
            run_keys,
            index=idx,
            format_func=lambda k: next(r["label"] for r in runs if r["key"] == k),
        )
        st.session_state["selected_run_key"] = chosen_rk
    else:
        st.info("No completed runs found yet.")

    theme_choice = st.selectbox("Appearance", ["Aurora Light", "Midnight Aurora"], index=0 if mode == "Aurora Light" else 1)
    if theme_choice != mode:
        st.session_state["theme_mode"] = theme_choice
        st.rerun()

    with st.expander("About BoundaryForge"):
        st.caption(
            "BoundaryForge uses a Behavioral Transformation Grammar (BTG) to synthesize feature specifications "
            "and independent executable oracles before candidate patches are generated. "
            "Official Target: pallets/click 8.5.1 (Harbor v0.25.0). Preliminary evidence: Toolz 1.1.0 & NetworkX 3.6.1."
        )

active_rk = st.session_state.get("selected_run_key", preferred_default)
active_bundle = get_run_bundle(active_rk)
ctx_repo = active_bundle["summary"].get("repository", "Catalog Demo") if active_bundle else "No Run Selected"
ctx_run_tag = (
    f"{'Fresh' if active_rk.startswith('runs/') else 'Recorded'} · "
    f"{active_bundle['summary'].get('accepted', 0)}/{active_bundle['summary'].get('attempted', 0)} accepted"
    if active_bundle
    else "Awaiting Run"
)
env_tag = "Isolated Runner Ready"

render_app_header(mode, ctx_repo, ctx_run_tag, env_tag)

page_now = st.session_state["active_page"]
if page_now == "Overview":
    overview.render(mode, active_rk)
elif page_now == "Repository Explorer":
    repository_explorer.render(mode)
elif page_now == "Task Factory":
    task_factory.render(mode)
elif page_now == "Oracle Studio":
    oracle_studio.render(mode, active_rk)
elif page_now == "Validation Lab":
    validation_lab.render(mode, active_rk)
elif page_now == "Research Analytics":
    research_analytics.render(mode)
elif page_now == "Task Library":
    task_library.render(mode)
