"""Page 4 — Oracle Studio: Interactive demonstration of independent oracle derivation."""
import json
import pandas as pd
import streamlit as st
from ..components import render_callout, render_page_intro, render_value_chips, status_pill
from ..data_service import (
    evaluate_live_oracle,
    format_case_input,
    format_value_readable,
    friendly_rule_name,
    friendly_task_title,
    friendly_variant_name,
    get_run_bundle,
    get_task_artifacts,
)
from ..theme import esc, get_tokens, render_html

RULE_TRANSFORMATION_EXPLANATION = {
    "exclusive_group": "Enforce source-aware mutual exclusion across distinct CLI options sharing a non-empty exclusive_group.",
    "group_aliases": "Resolve command aliases canonically with deprecation warning emission on deprecated aliases while keeping help listings canonical.",
    "hidden_if": "Evaluate dynamic Context predicates in help formatting and shell completion while accepting the flag on CLI.",
    "max_retries": "Bound interactive click.prompt retry loops across type errors and confirmation mismatches with explicit max_retries.",
    "choice_aliases": "Normalize alias tokens cleanly to canonical Choice objects without leaking aliases into help metavars.",
    "stride": "Subsample every step-th window/pair from the untouched baseline iterator output (starting at index 0).",
    "complete": "Retain only chunks whose tuple length equals the requested window size n.",
    "shortest": "Determine the shortest finite sequence length n, truncate inputs to n, and run untouched baseline interleave.",
    "skip_missing": "Invoke untouched baseline pluck with a unique internal sentinel and omit records containing the sentinel (retaining genuine None values).",
    "occurrences": "Track prefix key frequencies independently (without candidate hash tables) and emit up to k occurrences per key.",
}


def render(mode: str, run_key: str) -> None:
    t = get_tokens(mode)
    render_page_intro(
        "Oracle Studio",
        "Inspect how BoundaryForge computes expected behavior independently of any generated implementation.",
        "BoundaryForge · Primary Research Contribution",
    )

    bundle = get_run_bundle(run_key)
    if not bundle:
        render_callout(mode, "No Executed Run Selected", "Choose a completed run in the sidebar or generate a task in Task Factory.", "warning")
        return

    tasks = [x for x in bundle["summary"].get("tasks", []) if x.get("accepted")]
    if not tasks:
        tasks = bundle["summary"].get("tasks", [])
    if not tasks:
        render_callout(mode, "No Tasks Available", "This run contains no tasks to inspect.", "warning")
        return

    task_ids = [x["task"] for x in tasks]
    cur_tid = st.session_state.get("selected_task_id")
    default_idx = task_ids.index(cur_tid) if cur_tid in task_ids else 0
    task_id = st.selectbox("Select Validated Feature Task", task_ids, index=default_idx, format_func=friendly_task_title)
    st.session_state["selected_task_id"] = task_id

    art = get_task_artifacts(run_key, task_id)
    if not art or not art.get("contract"):
        render_callout(mode, "Oracle Contract Unavailable", "This task package does not contain an iterator oracle contract (for catalog demo tasks, inspect Task Library).", "info")
        return

    contract = art["contract"]
    is_click = "rule_spec" in contract
    if is_click:
        rule = contract["rule_spec"]
        rule_kind = contract.get("rule", "")
        cand = {"function": contract.get("symbol", "—"), "rule": rule_kind}
        repo_name = bundle["summary"].get("repository", "Click 8.5.1")
        repo_id = "click"
        module_name = f"click.{contract.get('target_file', 'core.py')}"
        opt_display = rule.get("new_interface", rule_kind)
    else:
        cand = contract.get("candidate", {})
        rule = contract.get("rule", {})
        rule_kind = rule.get("kind", "")
        repo_name = bundle["summary"].get("repository", "")
        repo_id = "networkx" if "networkx" in repo_name.lower() else "toolz"
        module_name = (bundle.get("adapter") or {}).get("module", "toolz.itertoolz")
        opt_display = f"{rule.get('option', '—')} = {rule.get('default', '—')}"

    # Task Summary Card
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Repository", repo_name or "Click 8.5.1")
    c2.metric("Target Symbol", cand.get("function", "—"))
    c3.metric("Transformation Family", friendly_rule_name(rule_kind))
    c4.metric("Interface Extension", opt_display)

    with st.expander("Feature Requirement & Compatibility Assumptions", expanded=True):
        st.markdown(art["requirements"] or "Requirements text not available.")
        st.caption(
            f"Oracle scope: {contract.get('subsystem', contract.get('scope', 'Public API'))} · "
            f"Source: {contract.get('oracle_source', 'Independent semantic rule + pinned baseline')}"
        )

    # Interactive Oracle Evaluation
    st.subheader("Interactive Oracle Derivation")
    raw_wit = art.get("witnesses")
    witness_cases = raw_wit if isinstance(raw_wit, list) else (raw_wit or {}).get("witness", [])
    non_error_cases = [c for c in witness_cases if "error" not in c.get("expected", {})]

    eval_mode = st.radio(
        "Evaluation Mode",
        ["Verified Witness Scenario", "Custom Safe Inputs"],
        horizontal=True,
    )

    active_case = None
    if eval_mode == "Verified Witness Scenario" and witness_cases:
        sel_idx = st.selectbox(
            "Choose a Witness Scenario",
            range(len(witness_cases)),
            format_func=lambda i: f"[{witness_cases[i].get('kind', '').title()}] {format_case_input(witness_cases[i])}",
        )
        active_case = witness_cases[sel_idx]
    else:
        with st.form("custom_oracle_form"):
            st.caption("Evaluate the untouched baseline and independent oracle on safe inputs.")
            if is_click:
                if rule_kind == "exclusive_group":
                    flag_choice = st.selectbox("CLI Flag Combination", ["--json --yaml", "--json -v", "--no-color --plain", "--plain"])
                    go = st.form_submit_button("Evaluate Oracle", type="primary")
                    args_list = flag_choice.split()
                    if "--json" in flag_choice or "--yaml" in flag_choice:
                        opts_spec = [
                            {"decls": ["--json"], "is_flag": True, "exclusive_group": "fmt"},
                            {"decls": ["--yaml"], "is_flag": True, "exclusive_group": "fmt"},
                            {"decls": ["-v"], "is_flag": True},
                        ]
                    else:
                        opts_spec = [
                            {"decls": ["--color/--no-color"], "default": True, "exclusive_group": "paint"},
                            {"decls": ["--plain"], "is_flag": True, "exclusive_group": "paint"},
                        ]
                    candidate_case = {"kind": "change", "spec": {"options": opts_spec}, "args": args_list}
                elif rule_kind == "choice_aliases":
                    raw_tok = st.text_input("Input token for Choice(['json','yaml','toml'], aliases={'js':'json','yml':'yaml'})", "js")
                    go = st.form_submit_button("Evaluate Oracle", type="primary")
                    candidate_case = {"kind": "change", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", raw_tok.strip() or "js"]}
                else:
                    go = st.form_submit_button("Evaluate Selected Witness", type="primary")
                    candidate_case = witness_cases[0] if witness_cases else {"kind": "change"}
                if go or st.session_state.get("last_oracle_eval") is None or "spec" not in st.session_state.get("last_oracle_eval", {}):
                    st.session_state["last_oracle_eval"] = candidate_case
                active_case = st.session_state.get("last_oracle_eval", candidate_case)
            elif rule_kind == "stride" and cand.get("profile") == "pairwise":
                seq_txt = st.text_input("Sequence items (comma-separated integers)", "1, 2, 3, 4, 5, 6")
                col_p1, col_p2 = st.columns(2)
                cyclic_val = col_p1.checkbox("Cyclic closing pair", value=False)
                step_val = col_p2.number_input("Step size", min_value=0, max_value=10, value=2)
                go = st.form_submit_button("Evaluate Oracle", type="primary")
                nums = [int(x.strip()) for x in seq_txt.split(",") if x.strip()]
                candidate_case = {"args": [nums, cyclic_val], "kwargs": {"step": int(step_val)}, "kind": "change" if step_val != 1 else "preservation"}
                if go or st.session_state.get("last_oracle_eval") is None:
                    st.session_state["last_oracle_eval"] = candidate_case
                active_case = st.session_state.get("last_oracle_eval", candidate_case)
            elif rule_kind == "stride":
                seq_txt = st.text_input("Sequence items (comma-separated integers)", "1, 2, 3, 4, 5, 6")
                col_p1, col_p2 = st.columns(2)
                n_val = col_p1.number_input("Window size (n)", min_value=1, max_value=6, value=3)
                step_val = col_p2.number_input("Step size", min_value=0, max_value=10, value=2)
                go = st.form_submit_button("Evaluate Oracle", type="primary")
                nums = [int(x.strip()) for x in seq_txt.split(",") if x.strip()]
                candidate_case = {"args": [int(n_val), nums], "kwargs": {"step": int(step_val)}, "kind": "change" if step_val != 1 else "preservation"}
                if go or st.session_state.get("last_oracle_eval") is None:
                    st.session_state["last_oracle_eval"] = candidate_case
                active_case = st.session_state.get("last_oracle_eval", candidate_case)
            elif rule_kind == "complete":
                seq_txt = st.text_input("Sequence items (comma-separated integers)", "1, 2, 3, 4, 5")
                col_p1, col_p2 = st.columns(2)
                n_val = col_p1.number_input("Batch size (n)", min_value=1, max_value=6, value=2)
                drop_val = col_p2.checkbox("Drop incomplete final batch", value=True)
                go = st.form_submit_button("Evaluate Oracle", type="primary")
                nums = [int(x.strip()) for x in seq_txt.split(",") if x.strip()]
                candidate_case = {"args": [int(n_val), nums], "kwargs": {"drop_incomplete": bool(drop_val)}, "kind": "change" if drop_val else "preservation"}
                if go or st.session_state.get("last_oracle_eval") is None:
                    st.session_state["last_oracle_eval"] = candidate_case
                active_case = st.session_state.get("last_oracle_eval", candidate_case)
            elif rule_kind == "shortest":
                s1 = st.text_input("First sequence (comma-separated integers)", "1, 2, 3, 4")
                s2 = st.text_input("Second sequence (comma-separated integers)", "10, 20")
                stop_val = st.checkbox("Stop at shortest sequence", value=True)
                go = st.form_submit_button("Evaluate Oracle", type="primary")
                a1 = [int(x.strip()) for x in s1.split(",") if x.strip()]
                a2 = [int(x.strip()) for x in s2.split(",") if x.strip()]
                candidate_case = {"args": [[a1, a2]], "kwargs": {"stop_at_shortest": bool(stop_val)}, "kind": "change" if stop_val else "preservation"}
                if go or st.session_state.get("last_oracle_eval") is None:
                    st.session_state["last_oracle_eval"] = candidate_case
                active_case = st.session_state.get("last_oracle_eval", candidate_case)
            elif rule_kind == "occurrences":
                seq_txt = st.text_input("Sequence items (comma-separated integers)", "1, 1, 1, 2, 2, 3")
                max_occ = st.number_input("Maximum occurrences per key", min_value=0, max_value=6, value=2)
                go = st.form_submit_button("Evaluate Oracle", type="primary")
                nums = [int(x.strip()) for x in seq_txt.split(",") if x.strip()]
                candidate_case = {"args": [nums], "kwargs": {"max_occurrences": int(max_occ)}, "kind": "change" if max_occ != 1 else "preservation"}
                if go or st.session_state.get("last_oracle_eval") is None:
                    st.session_state["last_oracle_eval"] = candidate_case
                active_case = st.session_state.get("last_oracle_eval", candidate_case)
            else:
                st.form_submit_button("Evaluate Selected Witness", type="primary")
                if non_error_cases:
                    active_case = non_error_cases[0]

    if active_case is None and witness_cases:
        active_case = witness_cases[0]

    if active_case:
        live = evaluate_live_oracle(repo_id, module_name, cand.get("function", ""), rule_kind, active_case)
        if "error" in live:
            render_callout(mode, "Oracle Evaluation Error", live["error"], "failure")
        else:
            base_res = live["baseline"]
            exp_res = live["expected"]
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            s1, s2, s3 = st.columns(3, gap="medium")
            with s1:
                render_html(
                    f"""
                    <div class="bf-pastel-panel" style="background:{t['pastel_blue']};min-height:175px;">
                    <div style="font-size:0.78rem;font-weight:700;color:{t['deep_violet']};text-transform:uppercase;">Stage 1 · Original Behavior</div>
                    <div style="font-size:0.86rem;color:{t['text_secondary']};margin-top:6px;"><strong>Input:</strong> {esc(format_case_input(active_case))}</div>
                    <div style="font-size:0.9rem;color:{t['text_primary']};margin-top:8px;"><strong>Baseline Output:</strong><br>{esc(format_value_readable(base_res))}</div>
                    </div>
                    """
                )
            with s2:
                render_html(
                    f"""
                    <div class="bf-pastel-panel" style="background:{t['soft_lavender']};min-height:175px;">
                    <div style="font-size:0.78rem;font-weight:700;color:{t['deep_violet']};text-transform:uppercase;">Stage 2 · Behavioral Transformation</div>
                    <div style="font-size:0.92rem;font-weight:700;color:{t['text_primary']};margin-top:6px;">{esc(friendly_rule_name(rule_kind))}</div>
                    <div style="font-size:0.86rem;color:{t['text_secondary']};margin-top:6px;">{esc(RULE_TRANSFORMATION_EXPLANATION.get(rule_kind, rule.get('description', '')))}</div>
                    </div>
                    """
                )
            with s3:
                render_html(
                    f"""
                    <div class="bf-pastel-panel" style="background:{t['success_bg']};min-height:175px;">
                    <div style="font-size:0.78rem;font-weight:700;color:{t['success']};text-transform:uppercase;">Stage 3 · Expected Behavior</div>
                    <div style="font-size:0.86rem;color:{t['text_secondary']};margin-top:6px;"><strong>Witness Category:</strong> {esc(active_case.get('kind', 'change').title())}</div>
                    <div style="font-size:0.9rem;color:{t['text_primary']};margin-top:8px;"><strong>Oracle Output:</strong><br>{esc(format_value_readable(exp_res))}</div>
                    </div>
                    """
                )

            if isinstance(exp_res.get("value"), list) and exp_res["value"]:
                st.caption("Formatted Expected Output Sequence")
                render_value_chips([format_value_readable(x) for x in exp_res["value"]])

    # Behavioral Obligations
    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    st.subheader("Three-Way Behavioral Obligations")
    o1, o2, o3 = st.columns(3)
    with o1:
        render_callout(mode, "Change Obligation", rule.get("description") or rule.get("summary", "Verifies requested feature behavior and error checks."), "violet")
    with o2:
        render_callout(mode, "Preservation Obligation", rule.get("preservation", "Retains existing documented outputs, defaults, and public contracts when disabled."), "success")
    with o3:
        render_callout(mode, "Interaction Obligation", rule.get("interaction", "Verifies composition with existing parameters and subsystem behaviors."), "info")

    # Recorded Candidate Comparison
    logs = art.get("execution_logs") or {}
    variant_keys = [k for k in logs.keys() if k != "baseline" and not logs[k].get("infrastructure_error") and "infrastructure_error" not in logs[k]]
    if variant_keys:
        st.subheader("Recorded Candidate Comparison Against Oracle")
        sel_var = st.selectbox("Compare Candidate Variant", variant_keys, format_func=friendly_variant_name)
        v_log = logs.get(sel_var, {})
        if is_click:
            mismatches = v_log.get("witness_mismatches", 0)
            total_cases = v_log.get("cases", len(witness_cases))
            examples = v_log.get("examples", [])
        else:
            w_cmp = v_log.get("comparisons", {}).get("witness", {})
            mismatches = w_cmp.get("mismatches", 0)
            total_cases = w_cmp.get("cases", len(witness_cases))
            examples = w_cmp.get("examples", [])
        if mismatches == 0:
            render_callout(mode, f"{friendly_variant_name(sel_var)} — Matches Oracle", f"0 mismatches across {total_cases} witness scenarios.", "success")
        else:
            render_callout(mode, f"{friendly_variant_name(sel_var)} — Behavioral Divergence Detected", f"{mismatches} of {total_cases} witness scenarios diverged from the independent oracle.", "failure")
            if examples:
                ex_df = pd.DataFrame([
                    {
                        "Category": ex.get("kind", "").title(),
                        "Input Scenario": format_case_input(ex.get("input", {})) if ex.get("input") else f"Witness #{ex.get('index', '')}",
                        "Expected Output": format_value_readable(ex.get("expected")),
                        "Candidate Output": format_value_readable(ex.get("actual")),
                        "Status": "Mismatch",
                    }
                    for ex in examples
                ])
                st.dataframe(ex_df, width="stretch", hide_index=True)

    # Witness Explorer Table
    if witness_cases:
        st.subheader("Behavioral Witness Explorer")
        cat_filter = st.multiselect(
            "Filter by Witness Category",
            ["change", "preservation", "interaction"],
            default=["change", "preservation", "interaction"],
            format_func=lambda x: x.title(),
        )
        filtered = [c for c in witness_cases if c.get("kind") in cat_filter]
        w_df = pd.DataFrame([
            {
                "#": i + 1,
                "Category": c.get("kind", "").title(),
                "Input Scenario": format_case_input(c),
                "Expected Behavior": format_value_readable(c.get("expected")),
                "Stream Guard": "Bounded lazy stream" if "consume" in c or "count" in str(c.get("iterators", {})) else "Standard input",
            }
            for i, c in enumerate(filtered[:40])
        ])
        st.dataframe(w_df, width="stretch", hide_index=True)

    with st.expander("Advanced Evidence & Artifact Downloads"):
        st.markdown("**Transformation Rule Specification**")
        if is_click:
            st.write(f"- **Interface:** `{rule.get('new_interface')}`")
            st.write(f"- **Subsystem:** `{rule.get('subsystem')}`")
        else:
            st.write(f"- **Option:** `{rule.get('option')}` (default `{rule.get('default')}`)")
            st.write(f"- **Generator function:** `{rule.get('generator')}`")
            st.write(f"- **Scope:** {contract.get('scope')}")
        d1, d2 = st.columns(2)
        with d1:
            st.download_button(
                "Download Behavioral Contract",
                data=json.dumps(contract, indent=2),
                file_name=f"{task_id}_behavioral_contract.json",
                mime="application/json",
                width="stretch",
            )
        with d2:
            if art.get("witnesses"):
                st.download_button(
                    "Download Witness Suite",
                    data=json.dumps(art["witnesses"], indent=2),
                    file_name=f"{task_id}_witnesses.json",
                    mime="application/json",
                    width="stretch",
                )
