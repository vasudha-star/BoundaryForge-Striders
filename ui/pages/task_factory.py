"""Page 3 — Task Factory: Real end-to-end task synthesis workspace."""
import pandas as pd
import streamlit as st
from ..components import render_callout, render_page_intro, status_pill
from ..data_service import (
    friendly_function_name,
    friendly_rule_name,
    friendly_task_title,
    get_repository_details,
    short_commit,
)
from ..execution_service import run_generation
from ..exports import build_full_task_zip
from ..state import navigate_to
from ..theme import esc, get_tokens, render_html

GENERATION_STAGES = [
    "1. Preparing repository",
    "2. Verifying baseline",
    "3. Discovering capabilities",
    "4. Selecting transformations",
    "5. Building independent oracle",
    "6. Generating behavioral witnesses",
    "7. Compiling reference implementation",
    "8. Executing validation",
    "9. Evaluating admission criteria",
    "10. Publishing task package",
]


def render(mode: str) -> None:
    t = get_tokens(mode)
    render_page_intro(
        "Task Factory",
        "Configure and execute real repository-grounded task synthesis into a fresh, isolated output run.",
        "BoundaryForge · Synthesis Workspace",
    )

    repo_options = {
        "click": "Pallets / Click 8.5.1 (Official Harbor Competition)",
        "toolz": "Toolz 1.1.0 (Preliminary · Iterator Utilities)",
        "networkx": "NetworkX 3.6.1 (Preliminary · Graph Pairwise)",
    }
    default_repo = st.session_state.get("selected_repo_id", "click")
    keys = list(repo_options.keys())
    preset = st.selectbox(
        "Target Repository",
        keys,
        index=keys.index(default_repo) if default_repo in keys else 0,
        format_func=lambda k: repo_options[k],
    )
    st.session_state["selected_repo_id"] = preset
    repo_detail = get_repository_details(preset)
    caps = repo_detail.get("capabilities", [])
    if preset == "click":
        cap_labels = {
            c["rule"]: f"{c['Existing Behavior']} — {c['Compatible Transformation']}"
            for c in caps
        }
    else:
        cap_labels = {
            c["Function"]: f"{friendly_function_name(c['Function'])} — {c['Compatible Transformation']}"
            for c in caps
        }

    with st.form("task_factory_form"):
        st.markdown("#### Synthesis Configuration")
        col_left, col_right = st.columns([1.3, 1.0], gap="large")
        with col_left:
            selected_funcs = st.multiselect(
                "Capabilities & Compatible Transformations",
                options=list(cap_labels.keys()),
                default=list(cap_labels.keys())[:1],
                format_func=lambda fn: cap_labels[fn],
                help="Select one or more compatible capabilities to synthesize from the pinned repository.",
            )
            run_label = st.text_input(
                "Run Label",
                value=f"{preset}_studio",
                help="A unique timestamp is appended automatically so historical experimental evidence is never overwritten.",
            )
        with col_right:
            max_cap = max(1, len(selected_funcs) if selected_funcs else len(caps))
            c1, c2 = st.columns(2)
            limit = c1.number_input("Requested Tasks", min_value=1, max_value=max(1, len(caps)), value=1)
            budget = c2.number_input("Behavioral Test Budget", min_value=32, max_value=192, value=96, step=16)
            c3, c4 = st.columns(2)
            workers = c3.number_input("Execution Workers", min_value=1, max_value=4, value=2)
            seed = c4.number_input("Random Seed", min_value=1, max_value=999999, value=7)

        st.caption(
            "Each candidate executes in an isolated temporary clone with native regression tests, "
            "independent oracle verification, and admission quality gates. Expect ~35–45 seconds per task."
        )
        submitted = st.form_submit_button("Generate Tasks", type="primary", width="stretch")

    if submitted:
        if st.session_state.get("factory_running"):
            st.warning("A generation run is already in progress. Please wait for it to finish.")
        elif not selected_funcs:
            st.error("Select at least one repository capability before starting generation.")
        else:
            st.session_state["factory_running"] = True
            try:
                with st.status("Executing BoundaryForge synthesis pipeline...", expanded=True) as status:
                    st.write("Preparing isolated repository snapshot and verifying baseline native regression suite...")
                    res = run_generation(
                        preset=preset,
                        functions=selected_funcs,
                        limit=int(limit),
                        budget=int(budget),
                        workers=int(workers),
                        seed=int(seed),
                        run_label=run_label,
                    )
                    st.session_state["last_generation_result"] = res
                    if res.get("run_key"):
                        st.session_state["selected_run_key"] = res["run_key"]
                        tasks = (res.get("summary") or {}).get("tasks", [])
                        if tasks:
                            st.session_state["selected_task_id"] = tasks[0]["task"]
                    if res.get("ok"):
                        for stage in GENERATION_STAGES:
                            st.write(f"Completed: {stage}")
                        status.update(label="Task generation completed and admitted!", state="complete")
                    else:
                        status.update(label="Generation finished with rejections or errors", state="error")
            finally:
                st.session_state["factory_running"] = False

    # Display Latest Generation Result
    gen = st.session_state.get("last_generation_result")
    if gen:
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        st.subheader("Latest Generation Result")
        summary = gen.get("summary")
        if summary:
            attempted = summary.get("attempted", 0)
            accepted = summary.get("accepted", 0)
            rejected = attempted - accepted
            banner_kind = "success" if gen.get("ok") else ("warning" if rejected == attempted else "failure")
            banner_title = (
                "Generation Run Completed — Tasks Admitted"
                if gen.get("ok")
                else "Generation Run Completed — Candidates Rejected"
            )
            render_callout(
                mode,
                banner_title,
                f"Repository: {summary.get('repository', preset)} · Attempted: {attempted} · Accepted: {accepted} · Rejected: {rejected} · Duration: {gen.get('elapsed')}s · Snapshot: {short_commit(summary.get('base_commit'))}",
                banner_kind,
            )

            for task in summary.get("tasks", []):
                tid = task["task"]
                is_acc = bool(task.get("accepted"))
                w = task.get("scores", {}).get("witness", {})
                render_html(
                    f"""
                    <div class="bf-card" style="margin-bottom:12px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                    <div>
                    <strong style="font-size:1.05rem;">{esc(friendly_task_title(tid))}</strong>
                    <span style="color:{t['text_muted']};font-size:0.86rem;margin-left:8px;">{esc(friendly_rule_name(task.get('rule')))}</span>
                    </div>
                    {status_pill('Accepted Task Package' if is_acc else 'Rejected Candidate', 'success' if is_acc else 'failure')}
                    </div>
                    <div style="font-size:0.86rem;color:{t['text_secondary']};margin-top:8px;">
                    Witnesses: {task.get('test_budget', '—')} · Held-out checks: {task.get('distinct_heldout_inputs', '—')} ·
                    Faults rejected: {w.get('invalid_detected', 0)}/{w.get('invalid_total', 0)} ·
                    Valid accepted: {w.get('valid_accepted', 0)}/{w.get('valid_total', 0)} ·
                    Time: {task.get('elapsed_seconds', '—')}s
                    </div>
                    </div>
                    """
                )
                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button("Inspect in Oracle Studio", key=f"go_ora_{tid}", width="stretch"):
                        navigate_to("Oracle Studio", selected_run_key=gen["run_key"], selected_task_id=tid)
                with b2:
                    if st.button("Open in Validation Lab", key=f"go_val_{tid}", width="stretch"):
                        navigate_to("Validation Lab", selected_run_key=gen["run_key"], selected_task_id=tid)
                with b3:
                    zip_bytes = build_full_task_zip(gen["run_key"], tid)
                    if zip_bytes:
                        st.download_button(
                            "Download Task ZIP",
                            data=zip_bytes,
                            file_name=f"{tid}_package.zip",
                            mime="application/zip",
                            key=f"dl_gen_{tid}",
                            width="stretch",
                        )
        else:
            render_callout(
                mode,
                "Generation Failed Before Producing Task Packages",
                gen.get("error", "An unexpected infrastructure error occurred. Inspect technical details below and retry with a smaller task count."),
                "failure",
            )

        with st.expander("Advanced Execution Stages & Technical Output"):
            if summary:
                stage_df = pd.DataFrame([{"Pipeline Stage": s, "Status": "Completed" if gen.get("ok") else "Halted / Rejected"} for s in GENERATION_STAGES])
                st.dataframe(stage_df, width="stretch", hide_index=True)
            if gen.get("details"):
                st.code(gen["details"], language=None)

