"""Centralized session state and page navigation management."""
import streamlit as st

NAV_PAGES = [
    "Overview",
    "Repository Explorer",
    "Task Factory",
    "Oracle Studio",
    "Validation Lab",
    "Research Analytics",
    "Task Library",
]


def init_state(default_run_key: str = "runs/toolz_improved") -> None:
    defaults = {
        "active_page": "Overview",
        "theme_mode": "Aurora Light",
        "selected_run_key": default_run_key,
        "selected_repo_id": "toolz",
        "selected_task_id": "sliding_window__step",
        "selected_variant": "partial",
        "factory_running": False,
        "last_generation_result": None,
        "last_replay_result": None,
        "last_compare_results": None,
        "last_repo_analysis": None,
        "last_oracle_eval": None,
        "exp_standalone_mode": "Combined with native regression",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def navigate_to(page: str, **updates) -> None:
    if page in NAV_PAGES:
        st.session_state["active_page"] = page
    for k, v in updates.items():
        st.session_state[k] = v
    st.rerun()

