"""Read-only artifact discovery, normalization, and human-friendly translation."""
import json
import sys
import unittest
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from boundaryforge import click_grammar as cg
from boundaryforge import click_probe as cp
from boundaryforge import itergrammar as ig
from boundaryforge import iterprobe

TASK_TITLES = {
    "click-option-exclusive-group": "Mutually Exclusive Option Groups (Click)",
    "click-group-aliases": "Command Aliases & Deprecation Warnings (Click)",
    "click-help-hidden-if": "Conditional Context Help Visibility (Click)",
    "click-prompt-max-retries": "Bounded Prompt Retry Policy (Click)",
    "click-choice-aliases": "Canonical Choice Alias Normalization (Click)",
    "sliding_window__step": "Configurable Sliding Window Stride",
    "partition_all__drop_incomplete": "Incomplete Batch Removal",
    "interleave__stop_at_shortest": "Stop at Shortest Iterable",
    "pluck__skip_missing": "Skip Missing Records",
    "unique__max_occurrences": "Configurable Occurrence Limits",
    "pairwise__step": "Configurable Pairwise Stride",
    "exclude_brand": "Catalog Brand Exclusion",
    "order_price": "Catalog Price Ordering",
    "unique_brand": "Catalog Brand Deduplication",
    "order_price__unique_brand": "Ordered Price & Unique Brand Composition",
}

RULE_LABELS = {
    "exclusive_group": "Conditional Constraint Enforcement",
    "group_aliases": "Command Resolution & Output Augmentation",
    "hidden_if": "Conditional Output Projection",
    "max_retries": "Stateful Interactive Retry Policy",
    "choice_aliases": "Parameter Type Input Normalization",
    "stride": "Stride Sampling",
    "complete": "Complete-Batch Filter",
    "shortest": "Synchronized Shortest-Stop",
    "skip_missing": "Missing-Record Omission",
    "occurrences": "Bounded Key Occurrence Cap",
    "catalog": "Ordered Record Transformation",
}

VARIANT_LABELS = {
    "original": "Original Untouched Implementation",
    "reference": "Reference Implementation",
    "alternative": "Alternative Valid Implementation",
    "missing": "Missing Feature Stub",
    "partial": "Partial Implementation",
    "default_changed": "Default-Behavior Regression",
    "interaction": "Interaction Defect",
    "eager": "Eager Iterator Defect",
}

GATE_LABELS = {
    "baseline_legacy_pass": "Baseline preserves legacy behavior",
    "baseline_feature_rejected": "Baseline lacks the requested feature",
    "nontrivial_feature_delta": "Feature produces meaningful behavioral change",
    "reference_pass": "Reference implementation satisfies all obligations",
    "alternative_pass": "Alternative valid implementation accepted",
    "missing_rejected": "Missing-feature stub is rejected",
    "no_infrastructure_failures": "Zero execution infrastructure failures",
    "verified_faults_rejected": "All verified faulty variants rejected",
    "repeatable": "Deterministic repeatability across runs",
    "patch_replay": "Clean baseline bundle patch replay passes",
    "frozen_oracle_unchanged": "Frozen oracle specification hashes match",
}

REPO_META = {
    "click": {
        "id": "click",
        "title": "Pallets / Click",
        "version": "8.5.1",
        "language": "Python",
        "domain": "Composable command-line interface toolkit (Compulsory Competition Repository)",
        "native_summary": "2,357 passing baseline tests (101 skipped, 1 xfailed) via upstream pytest",
        "native_note": "Full official upstream clone checked out cleanly at tag 8.5.1 (cf19179e8e2fd54c601378cec9e0d21bb12b6fb1).",
        "capabilities_summary": "5 validated Harbor v0.25.0 tasks across 5 distinct CLI subsystems",
        "limitations": [
            "Stress tests (31,000) are deselected by Click's upstream pyproject.toml configuration (-m 'not stress').",
            "Live Docker Harbor verification requires Docker Desktop Linux containers on the host.",
        ],
    },
    "toolz": {
        "id": "toolz",
        "title": "Toolz",
        "version": "1.1.0",
        "language": "Python",
        "domain": "Functional programming and lazy iterator utilities",
        "native_summary": "186 passing tests in recorded Toolz test suite",
        "native_note": "Covers core iterator, dictionary, function, curried, and sandbox tests.",
        "capabilities_summary": "5 validated feature tasks across 5 transformation families",
        "limitations": [
            "Capabilities are declared in the repository adapter rather than inferred from arbitrary code.",
            "Recovered from a verified installed release snapshot; upstream Git commit is unavailable.",
        ],
    },
    "networkx": {
        "id": "networkx",
        "title": "NetworkX",
        "version": "3.6.1",
        "language": "Python",
        "domain": "Graph analysis and network algorithms",
        "native_summary": "249 passing tests in scoped NetworkX regression suite",
        "native_note": "Scoped to utility misc, traversal, and simple-path tests (not the complete NetworkX suite).",
        "capabilities_summary": "1 validated feature task sharing the Stride Sampling grammar",
        "limitations": [
            "Native verification runs a documented 249-test scoped subset rather than the full NetworkX suite.",
            "Recovered from a verified installed release snapshot; upstream Git commit is unavailable.",
        ],
    },
}

FUNCTION_SUMMARIES = {
    "sliding_window": ("Emits overlapping tuples of length n", "Stride Sampling (step=1)", "Add keyword-only step to downsample windows lazily"),
    "partition_all": ("Splits sequence into chunks, keeping short tail", "Complete-Batch Filter (drop_incomplete=False)", "Allow callers to drop incomplete final batches"),
    "interleave": ("Interleaves sequences round-robin until all end", "Synchronized Shortest-Stop (stop_at_shortest=False)", "Stop after complete rounds when shortest ends"),
    "pluck": ("Extracts key or index per record, raising or defaulting", "Missing-Record Omission (skip_missing=False)", "Skip incomplete records while preserving present None values"),
    "unique": ("Emits first occurrence of each element or key", "Bounded Key Occurrence Cap (max_occurrences=1)", "Permit up to k occurrences per key lazily"),
    "pairwise": ("Emits overlapping pairs with optional cyclic closing pair", "Stride Sampling (step=1)", "Downsample pairs while retaining cyclic closing behavior"),
}

FRIENDLY_FUNC_TITLES = {
    "sliding_window": "Sliding Window",
    "partition_all": "Partition All",
    "interleave": "Interleave",
    "pluck": "Pluck",
    "unique": "Unique",
    "pairwise": "Pairwise",
}

FRIENDLY_RUN_NAMES = {
    "click_official": "Official Competition Run (Harbor 0.25.0)",
    "toolz_improved": "Latest Verified Run",
    "networkx_improved": "Latest Verified Run",
    "toolz_fresh": "Fresh Reproduction Run",
    "networkx_fresh": "Fresh Reproduction Run",
    "initial_verification_v2": "Smoke Verification Run",
    "initial_verification": "Pre-Fix Diagnostic Archive",
    "demo_check": "Backward-Compatibility Check",
}


def friendly_function_name(fn: str) -> str:
    return FRIENDLY_FUNC_TITLES.get(fn, fn.replace("_", " ").title())


def friendly_run_display_name(dir_name: str, repo_name: str, accepted: int, attempted: int) -> str:
    if dir_name in FRIENDLY_RUN_NAMES:
        tag = FRIENDLY_RUN_NAMES[dir_name]
    elif "_20" in dir_name:
        base = dir_name.split("_20", 1)[0].replace("_", " ").strip().title()
        tag = f"Studio Run · {base}" if base else "Studio Run"
    else:
        tag = dir_name.replace("_", " ").title()
    return f"{repo_name} · {tag} ({accepted}/{attempted} Accepted)"


def load_json_safe(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def friendly_task_title(task_id: str) -> str:
    return TASK_TITLES.get(task_id, task_id.replace("__", " ").replace("_", " ").title())


def friendly_rule_name(rule: str | None) -> str:
    if not rule:
        return "Ordered Record Transformation"
    return RULE_LABELS.get(rule, rule.replace("_", " ").title())


def friendly_variant_name(variant: str) -> str:
    return VARIANT_LABELS.get(variant, variant.replace("_", " ").title())


def friendly_gate_name(gate: str) -> str:
    return GATE_LABELS.get(gate, gate.replace("_", " ").title())


def short_commit(sha_str: str | None) -> str:
    if not sha_str:
        return "Unavailable"
    return sha_str[:10]


def format_provenance_summary(prov: dict | None) -> str:
    if not prov:
        return "Verified local snapshot — upstream commit unavailable"
    upstream = prov.get("upstream_git_commit")
    if upstream:
        return f"Upstream Git commit {upstream[:10]}"
    base_sha = prov.get("base_commit")
    if base_sha and prov.get("repository_url"):
        return f"Upstream Git commit {base_sha[:10]} ({prov.get('tag', 'release')})"
    return "Verified release snapshot (upstream commit unavailable)"


def format_value_readable(val) -> str:
    """Convert iterprobe frozen values or Python objects into clean readable strings."""
    if isinstance(val, dict):
        if set(val.keys()) == {"tuple"}:
            inner = ", ".join(format_value_readable(x) for x in val["tuple"])
            if len(val["tuple"]) == 1:
                return f"({inner},)"
            return f"({inner})"
        if "error" in val:
            return f"Raises {val['error']}"
        if "value" in val:
            seq_str = format_value_readable(val["value"])
            if val.get("iterator") is True:
                return f"{seq_str} (lazy iterator)"
            if val.get("iterator") is False:
                return f"{seq_str} (non-iterator collection)"
            return seq_str
        items = [f"{k}: {format_value_readable(v)}" for k, v in val.items()]
        return "{" + ", ".join(items) + "}"
    if isinstance(val, list):
        if len(val) > 12:
            head = ", ".join(format_value_readable(x) for x in val[:10])
            return f"[{head}, … ({len(val)} items)]"
        return "[" + ", ".join(format_value_readable(x) for x in val) + "]"
    return repr(val)


def format_case_input(case: dict) -> str:
    if "spec" in case:
        parts = []
        if case.get("args"):
            parts.append(f"CLI args: {' '.join(repr(a) for a in case['args'])}")
        if case.get("env"):
            parts.append(f"Env: {case['env']}")
        if case.get("stdin") is not None:
            parts.append(f"Stdin: {repr(case['stdin'])}")
        if case.get("check_help"):
            parts.append("Inspect --help commands")
        if case.get("check_completion"):
            parts.append("ShellComplete options")
        if case.get("resilient_parsing"):
            parts.append("resilient_parsing=True")
        return " · ".join(parts) if parts else "Constructor / Spec probe"
    args = case.get("args", [])
    kwargs = case.get("kwargs", {})
    iter_modes = case.get("iterators", {})
    parts = []
    for idx, arg in enumerate(args):
        mode = iter_modes.get(str(idx))
        if mode == "count":
            parts.append(f"infinite_stream(start={arg[0]}, step={arg[1]})")
        elif mode == "count_dicts":
            parts.append(f"sparse_dict_stream(start={arg[0]}, step={arg[1]})")
        elif mode == "mixed_count":
            parts.append("mixed_finite_and_infinite_streams")
        elif mode == "nested_mixed_count":
            parts.append("oneshot_generator_of_infinite_streams")
        elif mode == "iterator":
            parts.append(f"iter({format_value_readable(arg)})")
        elif mode == "nested":
            parts.append(f"generator_of_iterators({format_value_readable(arg)})")
        else:
            parts.append(format_value_readable(arg))
    for k, v in kwargs.items():
        parts.append(f"{k}={format_value_readable(v)}")
    if "consume" in case:
        parts.append(f"[take first {case['consume']}]")
    return ", ".join(parts) if parts else "(no arguments)"


@st.cache_data(ttl=60)
def discover_runs() -> list[dict]:
    runs = []
    # Prioritize Official Competition Click run first, then newest improved runs, then recorded baselines.
    runs_dir = ROOT / "runs"
    if runs_dir.is_dir():
        def _sort_key(p: Path):
            if p.name == "click_official":
                return (2, p.stat().st_mtime)
            if p.name.startswith("click_"):
                return (1, p.stat().st_mtime)
            return (0, p.stat().st_mtime)

        children = sorted(
            [c for c in runs_dir.iterdir() if c.is_dir() and (c / "summary.json").is_file()],
            key=_sort_key,
            reverse=True,
        )
        for child in children:
            s = load_json_safe(child / "summary.json") or {}
            repo_name = s.get("repository", "Catalog Demo")
            acc = s.get("accepted", 0)
            att = s.get("attempted", 0)
            kind = "Fresh"
            label = friendly_run_display_name(child.name, repo_name, acc, att)
            runs.append({
                "key": f"runs/{child.name}",
                "label": label,
                "kind": kind,
                "repository": repo_name,
                "provider": s.get("provider", "iterator-grammar"),
                "attempted": att,
                "accepted": acc,
                "base_commit": s.get("base_commit", ""),
                "mtime": child.stat().st_mtime,
            })

    preloaded = [
        ("real_output", "Toolz 1.1.0 · Preloaded Baseline (5/5 Accepted)", "Recorded"),
        ("networkx_output", "NetworkX 3.6.1 · Preloaded Baseline (1/1 Accepted)", "Recorded"),
        ("example_output", "Catalog Demo · v1 Reference Example (4/4 Accepted)", "Recorded"),
    ]
    for rel, label, kind in preloaded:
        p = ROOT / rel
        s = load_json_safe(p / "summary.json")
        if s:
            runs.append({
                "key": rel,
                "label": label,
                "kind": kind,
                "repository": s.get("repository", "Catalog Demo"),
                "provider": s.get("provider", "demo"),
                "attempted": s.get("attempted", 0),
                "accepted": s.get("accepted", 0),
                "base_commit": s.get("base_commit", ""),
                "mtime": p.stat().st_mtime,
            })
    return runs


@st.cache_data(ttl=60)
def get_run_bundle(run_key: str) -> dict | None:
    run_path = (ROOT / run_key).resolve()
    if not run_path.is_relative_to(ROOT.resolve()):
        return None
    summary = load_json_safe(run_path / "summary.json")
    if not summary:
        return None
    return {
        "key": run_key,
        "summary": summary,
        "provenance": load_json_safe(run_path / "provenance.json"),
        "adapter": load_json_safe(run_path / "adapter.json"),
        "registry": load_json_safe(run_path / "capability_registry.json"),
        "import_check": load_json_safe(run_path / "import_check.json"),
        "baseline_native": load_json_safe(run_path / "baseline_native.json"),
    }


@st.cache_data(ttl=60)
def get_task_artifacts(run_key: str, task_id: str) -> dict | None:
    task_dir = (ROOT / run_key / task_id).resolve()
    if not task_dir.is_relative_to(ROOT.resolve()) or not task_dir.is_dir():
        return None
    req_p = task_dir / "requirements.md"
    patch_p = task_dir / "reference" / "implementation.patch"
    test_p = task_dir / "tests" / "test_generated.py"
    if not test_p.is_file():
        test_p = task_dir / "tests" / "test_feature.py"
    return {
        "run_key": run_key,
        "task_id": task_id,
        "title": friendly_task_title(task_id),
        "requirements": req_p.read_text(encoding="utf-8") if req_p.is_file() else "",
        "reference_patch": patch_p.read_text(encoding="utf-8") if patch_p.is_file() else "",
        "test_source": test_p.read_text(encoding="utf-8") if test_p.is_file() else "",
        "contract": load_json_safe(task_dir / "behavioral_contract.json"),
        "witnesses": load_json_safe(task_dir / "oracle" / "witnesses.json"),
        "frozen_hashes": load_json_safe(task_dir / "oracle" / "frozen_hashes.json"),
        "quality_report": load_json_safe(task_dir / "validation" / "quality_report.json"),
        "execution_logs": load_json_safe(task_dir / "validation" / "execution_logs.json"),
        "metadata": load_json_safe(task_dir / "metadata.json"),
        "variants": sorted(
            [p.stem for p in (task_dir / "validation" / "variants").glob("*.patch")]
        ) if (task_dir / "validation" / "variants").is_dir() else [],
    }


@st.cache_data(ttl=120)
def count_factory_unit_tests() -> int:
    try:
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
        return suite.countTestCases()
    except Exception:
        return 0


@st.cache_data(ttl=60)
def get_overview_kpis() -> dict:
    """Load actual latest verified metrics without double-counting unique tasks."""
    toolz_run = get_run_bundle("runs/toolz_improved") or get_run_bundle("real_output")
    nx_run = get_run_bundle("runs/networkx_improved") or get_run_bundle("networkx_output")
    heldout = load_json_safe(ROOT / "runs" / "heldout_eval_results_v2.json")

    unique_tasks = {}
    dev_inv_det = 0
    dev_inv_tot = 0
    dev_val_acc = 0
    dev_val_tot = 0
    for bundle in (toolz_run, nx_run):
        if not bundle:
            continue
        for t in bundle["summary"].get("tasks", []):
            tid = t.get("task")
            if tid and tid not in unique_tasks and t.get("accepted"):
                unique_tasks[tid] = t
                w = t.get("scores", {}).get("witness", {})
                dev_inv_det += w.get("invalid_detected", 0)
                dev_inv_tot += w.get("invalid_total", 0)
                dev_val_acc += w.get("valid_accepted", 0)
                dev_val_tot += w.get("valid_total", 0)

    click_run = get_run_bundle("runs/click_official")
    harbor_matrix = load_json_safe(ROOT / "runs" / "harbor_matrix" / "harbor_matrix_results.json")
    tasks_dir = ROOT / "tasks"
    harbor_pkgs = len([p for p in tasks_dir.iterdir() if p.is_dir()]) if tasks_dir.is_dir() else 0
    click_tasks = (click_run or {}).get("summary", {}).get("tasks", []) if click_run else []
    click_acc = sum(1 for x in click_tasks if x.get("accepted"))
    click_faults_det = sum(x.get("scores", {}).get("witness", {}).get("invalid_detected", 0) for x in click_tasks)
    click_faults_tot = sum(x.get("scores", {}).get("witness", {}).get("invalid_total", 0) for x in click_tasks)
    click_valid_acc = sum(x.get("scores", {}).get("witness", {}).get("valid_accepted", 0) for x in click_tasks)
    click_valid_tot = sum(x.get("scores", {}).get("witness", {}).get("valid_total", 0) for x in click_tasks)

    ho_witness = (heldout or {}).get("methods", {}).get("witness", {})
    return {
        "repos_count": sum(1 for b in (toolz_run, nx_run) if b is not None),
        "unique_tasks_count": len(unique_tasks),
        "unit_tests_count": count_factory_unit_tests(),
        "dev_inv_det": dev_inv_det,
        "dev_inv_tot": dev_inv_tot,
        "dev_val_acc": dev_val_acc,
        "dev_val_tot": dev_val_tot,
        "heldout_inv_det": ho_witness.get("combined_invalid_rejected", 0),
        "heldout_inv_tot": ho_witness.get("invalid_total", 0),
        "heldout_val_acc": ho_witness.get("combined_valid_accepted", 0),
        "heldout_val_tot": ho_witness.get("valid_total", 0),
        "heldout_data": heldout,
        "toolz_run": toolz_run,
        "nx_run": nx_run,
        "click_run": click_run,
        "click_tasks_count": click_acc,
        "click_faults_det": click_faults_det,
        "click_faults_tot": click_faults_tot,
        "click_valid_acc": click_valid_acc,
        "click_valid_tot": click_valid_tot,
        "harbor_matrix": harbor_matrix,
        "harbor_passed": (harbor_matrix or {}).get("trials_passed", 0),
        "harbor_total": (harbor_matrix or {}).get("trials_total", 10),
        "harbor_packages_count": harbor_pkgs,
    }


@st.cache_data(ttl=60)
def get_all_task_catalog() -> list[dict]:
    """Collect tasks across runs, separating real-repository tasks from demo tasks."""
    entries = []
    for run in discover_runs():
        bundle = get_run_bundle(run["key"])
        if not bundle:
            continue
        summary = bundle["summary"]
        for t in summary.get("tasks", []):
            tid = t.get("task", "")
            is_demo = (summary.get("provider") == "demo")
            entries.append({
                "run_key": run["key"],
                "run_label": run["label"],
                "run_kind": run["kind"],
                "is_demo": is_demo,
                "task_id": tid,
                "title": friendly_task_title(tid),
                "repository": summary.get("repository", "Catalog Demo"),
                "rule": t.get("rule", "catalog"),
                "rule_label": friendly_rule_name(t.get("rule", "catalog")),
                "accepted": bool(t.get("accepted")),
                "test_budget": t.get("test_budget", len(t.get("matrix", []))),
                "heldout_inputs": t.get("distinct_heldout_inputs", 0),
                "elapsed_seconds": t.get("elapsed_seconds"),
                "scores": t.get("scores", {}),
                "gates": t.get("gates", {}),
                "matrix": t.get("matrix", []),
                "error": t.get("error"),
            })
    return entries


@st.cache_data(ttl=120)
def get_repository_details(repo_id: str) -> dict:
    if repo_id == "click":
        adp = load_json_safe(ROOT / "adapters" / "click.json") or {}
        meta = dict(REPO_META["click"])
        click_repo = ROOT / "real_sources" / "click_upstream"
        discovered = cg.discover_click(click_repo, adp.get("capabilities", [])) if click_repo.is_dir() else []
        prov = {
            "repository_url": adp.get("repository_url", "https://github.com/pallets/click"),
            "upstream_repository": adp.get("repository_url", "https://github.com/pallets/click"),
            "tag": adp.get("tag", "8.5.1"),
            "base_commit": adp.get("base_commit"),
            "upstream_git_commit": adp.get("base_commit"),
            "license": adp.get("license", "BSD-3-Clause"),
            "files": [cap.get("file", "") for cap in adp.get("capabilities", [])],
        }
        cap_rows = []
        for cap in adp.get("capabilities", []):
            rid = cap["eligible_rules"][0]
            rule_obj = cg.CLICK_RULES[rid]
            cap_rows.append({
                "Function": cap["symbol"],
                "Existing Behavior": cap["subsystem"],
                "Compatible Transformation": rule_obj.transformation_family,
                "Proposed Feature": rule_obj.new_interface,
                "Eligibility": "Eligible (AST Verified)" if any(d["rule"] == rid for d in discovered) else "Incompatible / Present",
                "Motivation": cap.get("evidence", ""),
                "Signature": rule_obj.new_interface,
                "rule": rid,
                "task_slug": cap.get("task_slug", rule_obj.task_slug),
            })
        return {
            **meta,
            "provenance": prov,
            "adapter": adp,
            "capabilities": cap_rows,
            "discovered_raw": discovered,
        }

    prov = load_json_safe(ROOT / "real_sources" / f"{repo_id}_provenance.json") or {}
    adp = load_json_safe(ROOT / "adapters" / f"{repo_id}.json") or {}
    meta = dict(REPO_META.get(repo_id, {}))
    src_path = ROOT / "real_sources" / f"{repo_id}_snapshot" / adp.get("file", "")
    discovered = ig.discover(src_path.read_text(encoding="utf-8"), adp.get("capabilities", [])) if src_path.is_file() else []
    disc_by_fn = {d["function"]: d for d in discovered}
    cap_rows = []
    for cap in adp.get("capabilities", []):
        fn = cap["function"]
        existing_desc, rule_desc, feat_desc = FUNCTION_SUMMARIES.get(fn, ("Public iterator API", ", ".join(cap.get("eligible_rules", [])), cap.get("evidence", "")))
        d = disc_by_fn.get(fn)
        cap_rows.append({
            "Function": fn,
            "Existing Behavior": existing_desc,
            "Compatible Transformation": rule_desc,
            "Proposed Feature": feat_desc,
            "Eligibility": "Eligible (AST Verified)" if d else "Incompatible / Missing",
            "Motivation": cap.get("evidence", ""),
            "Signature": ", ".join(d["signature"]) if d else ", ".join(cap.get("signature", [])),
        })
    return {
        **meta,
        "provenance": prov,
        "adapter": adp,
        "capabilities": cap_rows,
        "discovered_raw": discovered,
    }


def evaluate_live_oracle(repo_id: str, module: str, function: str, rule_kind: str, case: dict) -> dict:
    """Execute both baseline observe() and independent oracle() on pinned repository."""
    if repo_id == "click":
        click_repo = ROOT / "real_sources" / "click_upstream"
        if not click_repo.is_dir():
            return {"error": "Click upstream checkout unavailable"}
        try:
            baseline_out = cp.observe_click(click_repo, rule_kind, case)
            oracle_out = cg.oracle_click(rule_kind, case)
            return {"baseline": baseline_out, "expected": oracle_out}
        except Exception as exc:
            return {"error": f"{type(exc).__name__}: {exc}"}

    snap_dir = ROOT / "real_sources" / f"{repo_id}_snapshot"
    if not snap_dir.is_dir():
        return {"error": "Snapshot unavailable"}
    inserted = False
    if str(snap_dir) not in sys.path:
        sys.path.insert(0, str(snap_dir))
        inserted = True
    try:
        base_case = json.loads(json.dumps(case))
        opt = ig.RULES[rule_kind].option
        base_case.get("kwargs", {}).pop(opt, None)
        baseline_out = iterprobe.observe(module, function, base_case)
        oracle_out = ig.oracle(module, function, rule_kind, case)
        return {"baseline": baseline_out, "expected": oracle_out}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}
    finally:
        if inserted and str(snap_dir) in sys.path:
            sys.path.remove(str(snap_dir))

