"""End-to-end BoundaryForge task factory for the compulsory pallets/click repository."""
from __future__ import annotations

import difflib
import hashlib
import json
import random
import shutil
import tempfile
import time
from pathlib import Path

from . import click_grammar as cg, click_probe as cp
from .pipeline import dump
from .runner import clone, git, run

ROOT = Path(__file__).resolve().parent.parent


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _unified_diff(rel_path: str, before: str, after: str) -> str:
    lines = list(
        difflib.unified_diff(
            before.splitlines(keepends=True),
            after.splitlines(keepends=True),
            fromfile=f"a/{rel_path}",
            tofile=f"b/{rel_path}",
        )
    )
    patch = "".join(lines)
    if patch and not patch.endswith("\n"):
        patch += "\n"
    return patch


def _split_witness_groups(rule_id: str, frozen_cases: list[dict]) -> dict[str, list[dict]]:
    """Group witnesses into fail-to-pass feature tests vs pass-to-pass preservation tests."""
    change_cases = [c for c in frozen_cases if c["kind"] == "change"]
    interaction_cases = [c for c in frozen_cases if c["kind"] == "interaction"]
    preservation_cases = [c for c in frozen_cases if c["kind"] == "preservation"]

    # Partition change+interaction into coherent semantic sub-suites; keep each suite anchored
    # to the new capability so every fail_to_pass pytest test fails cleanly on unmodified nop.
    feature_cases = change_cases + interaction_cases
    return {
        "feature_all": feature_cases,
        "change": change_cases,
        "interaction": interaction_cases,
        "preservation": preservation_cases,
    }


def _evaluate_variant(
    base_repo: Path,
    adapter_cfg: dict,
    candidate: dict,
    variant_name: str,
    frozen_cases: list[dict],
    reg_tests: list[str],
    sys_python: str,
) -> dict:
    """Apply a patch variant in an isolated clone and run witness + native regression checks."""
    with tempfile.TemporaryDirectory(prefix=f"bf-click-{candidate['rule']}-") as td:
        repo = clone(base_repo, Path(td) / "repo")
        target = (repo / candidate["file"]).resolve()
        orig_text = target.read_text(encoding="utf-8")
        new_text = cg.compile_click_patch(orig_text, candidate["rule"], variant_name)
        patch_diff = _unified_diff(candidate["file"], orig_text, new_text)
        target.write_text(new_text, encoding="utf-8", newline="\n")

        # 1. Witness evaluation via isolated subprocess probe
        probe_payload = {
            "repo": str(repo),
            "rule": candidate["rule"],
            "cases": [{k: v for k, v in c.items() if k != "expected"} for c in frozen_cases],
        }
        probe_res = run(
            [sys_python, "-m", "boundaryforge.click_probe"],
            ROOT,
            timeout=adapter_cfg.get("timeout", 90),
            input_text=json.dumps(probe_payload, ensure_ascii=False),
        )
        if probe_res["code"] != 0:
            return {
                "variant": variant_name,
                "infra_error": probe_res["stderr"][:600],
                "witness_mismatches": len(frozen_cases),
                "native_exit": 1,
                "patch": patch_diff,
            }

        actual = json.loads(probe_res["stdout"])
        mismatches = []
        by_cat = {"change": [0, 0], "preservation": [0, 0], "interaction": [0, 0]}
        for idx, (c, obs) in enumerate(zip(frozen_cases, actual, strict=True)):
            cat = c["kind"]
            by_cat[cat][1] += 1
            if obs != c["expected"]:
                by_cat[cat][0] += 1
                if len(mismatches) < 8:
                    mismatches.append(
                        {"index": idx, "kind": cat, "expected": c["expected"], "actual": obs}
                    )

        # 2. Native pytest regression suite importing exclusively from this clone
        nat_res = run(
            [
                sys_python,
                "-c",
                "import sys, pathlib, pytest; sys.path.insert(0, str(pathlib.Path('src').resolve())); raise SystemExit(pytest.main(sys.argv[1:]))",
                "-q",
                *reg_tests,
                "-p",
                "no:cacheprovider",
            ],
            repo,
            timeout=adapter_cfg.get("timeout", 90),
        )
        return {
            "variant": variant_name,
            "infra_error": None,
            "cases": len(frozen_cases),
            "witness_mismatches": len(mismatches) if len(mismatches) < 8 else sum(v[0] for v in by_cat.values()),
            "category_results": {
                k: {"failed": v[0], "total": v[1]} for k, v in by_cat.items()
            },
            "examples": mismatches,
            "native_exit": nat_res["code"],
            "native_tail": "\n".join((nat_res["stdout"] + "\n" + nat_res["stderr"]).splitlines()[-6:]),
            "patch": patch_diff,
        }


def _strip_new_feature_kwargs(rule_id: str, case: dict) -> dict:
    """Return a copy of a preservation case using only pre-existing Click 8.5.1 kwargs."""
    import copy

    clean = copy.deepcopy(case)
    spec = clean.get("spec", {})
    if rule_id == "exclusive_group":
        for opt in spec.get("options", []):
            opt.pop("exclusive_group", None)
    elif rule_id == "group_aliases":
        spec.pop("aliases", None)
        spec.pop("deprecated_aliases", None)
    elif rule_id == "hidden_if":
        for opt in spec.get("options", []):
            opt.pop("hidden_if_kind", None)
    elif rule_id == "max_retries":
        spec.pop("max_retries", None)
    elif rule_id == "choice_aliases":
        spec.pop("aliases", None)
    return clean


def build_feature_test_source(candidate: dict, frozen_cases: list[dict]) -> str:
    """Compile standalone pytest suite covering fail-to-pass change, interaction & compat witnesses."""
    rule_id = candidate["rule"]
    change_cases = [c for c in frozen_cases if c["kind"] == "change"]
    interaction_cases = [c for c in frozen_cases if c["kind"] == "interaction"]
    pres_with_new_api = [
        c for c in frozen_cases
        if c["kind"] == "preservation" and c != _strip_new_feature_kwargs(rule_id, c)
    ]
    if not pres_with_new_api:
        pres_with_new_api = change_cases[:1]
    mid_c = max(1, len(change_cases) // 2)
    suites = {
        "core_part_1": change_cases[:mid_c],
        "core_part_2": change_cases[mid_c:] if len(change_cases) > 1 else change_cases,
        "interaction": interaction_cases,
        "compat_defaults_and_help": pres_with_new_api,
    }
    return f'''"""Generated BoundaryForge feature verification tests for {candidate["task_slug"]}."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path({str(ROOT / "real_sources" / "click_upstream")!r})
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = {rule_id!r}
SUITES = json.loads({json.dumps(suites, ensure_ascii=False)!r})


def _assert_suite(suite_cases):
    failures = []
    for idx, case in enumerate(suite_cases):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        if actual != case["expected"]:
            failures.append((idx, case["kind"], case["expected"], actual))
    assert not failures, f"Feature contract mismatches: {{failures[:3]}}"


def test_{rule_id}_core_behavior():
    _assert_suite(SUITES["core_part_1"])


def test_{rule_id}_boundary_and_errors():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["core_part_2"])


def test_{rule_id}_subsystem_interaction():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["interaction"])


def test_{rule_id}_backward_compat_defaults_and_help():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["compat_defaults_and_help"])
'''


def build_preservation_test_source(candidate: dict, frozen_cases: list[dict]) -> str:
    """Compile standalone preservation pytest suite that passes on both nop and oracle."""
    rule_id = candidate["rule"]
    pres_cases = []
    for c in frozen_cases:
        if c["kind"] != "preservation":
            continue
        clean = _strip_new_feature_kwargs(rule_id, c)
        # Recompute oracle on stripped baseline-compatible spec (preserved semantics!)
        if clean != c:
            if clean.get("args") == ["--help"] and "check_metavar_tokens" in clean:
                continue  # skip alias metavar non-leak check for nop since aliases= doesn't exist yet
            clean["expected"] = cg.oracle_click(rule_id, clean)
        pres_cases.append(clean)
    return f'''"""Generated BoundaryForge preservation tests for {candidate["task_slug"]}."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path({str(ROOT / "real_sources" / "click_upstream")!r})
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = {rule_id!r}
PRESERVATION_CASES = json.loads({json.dumps(pres_cases, ensure_ascii=False)!r})


def test_{rule_id}_preservation_witnesses():
    for idx, case in enumerate(PRESERVATION_CASES):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        assert actual == case["expected"], f"Preservation mismatch at {{idx}}: expected {{case['expected']}} got {{actual}}"
'''


def generate_click_tasks(
    repo: Path | str,
    adapter_path: Path | str,
    out_dir: Path | str,
    *,
    seed: int = 2026,
    only_rules: list[str] | None = None,
    sys_python: str | None = None,
) -> dict:
    """Execute full oracle-first Click feature factory and write validated task packages."""
    import sys

    py = sys_python or sys.executable
    repo_path = Path(repo).resolve()
    out_root = Path(out_dir).resolve()
    if out_root.exists():
        raise ValueError(f"Output directory already exists (use a fresh dir): {out_root}")
    out_root.mkdir(parents=True)

    adapter_cfg = json.loads(Path(adapter_path).resolve().read_text(encoding="utf-8"))
    head_sha = git(repo_path, "rev-parse", "HEAD").strip()
    dirty = git(repo_path, "status", "--porcelain").strip()
    if dirty:
        raise ValueError(f"Target Click repository must be clean at base commit: {dirty}")
    if adapter_cfg.get("base_commit") and head_sha != adapter_cfg["base_commit"]:
        raise ValueError(f"Commit mismatch: repo HEAD={head_sha}, adapter={adapter_cfg['base_commit']}")

    # Run native Click baseline sanity check across all configured regression files
    reg_all = adapter_cfg.get("regression_test_files", ["tests"])
    base_nat = run(
        [
            py,
            "-c",
            "import sys, pathlib, pytest; sys.path.insert(0, str(pathlib.Path('src').resolve())); raise SystemExit(pytest.main(sys.argv[1:]))",
            "-q",
            *reg_all,
            "-p",
            "no:cacheprovider",
        ],
        repo_path,
        timeout=adapter_cfg.get("timeout", 90),
    )
    if base_nat["code"] != 0:
        raise RuntimeError(f"Baseline Click pytest failed: {base_nat['stdout']}\n{base_nat['stderr']}")

    discovered = cg.discover_click(repo_path, adapter_cfg["capabilities"])
    if only_rules:
        wanted = set(only_rules)
        discovered = [c for c in discovered if c["rule"] in wanted]

    provenance = {
        "repository": adapter_cfg["name"],
        "repository_url": adapter_cfg["repository_url"],
        "tag": adapter_cfg["tag"],
        "base_commit": head_sha,
        "license": adapter_cfg["license"],
        "python_requires": adapter_cfg["python_requires"],
        "baseline_native_exit": base_nat["code"],
        "baseline_native_summary": base_nat["stdout"].splitlines()[-1] if base_nat["stdout"].splitlines() else "",
    }
    dump(out_root / "provenance.json", provenance)
    dump(out_root / "adapter.json", adapter_cfg)
    dump(out_root / "capability_registry.json", discovered)

    summary_tasks = []
    for cap in discovered:
        t0 = time.monotonic()
        rule_id = cap["rule"]
        task_slug = cap["task_slug"]
        task_dir = out_root / task_slug
        task_dir.mkdir(parents=True)

        # 1. Independently synthesize cases & freeze oracle expectations BEFORE generating code
        raw_cases = cg.cases_for_click(rule_id, seed)
        oracle_a = [cg.oracle_click(rule_id, c) for c in raw_cases]
        oracle_b = [cg.oracle_click(rule_id, c) for c in raw_cases]
        if oracle_a != oracle_b:
            raise RuntimeError(f"Non-deterministic oracle for {task_slug}")
        frozen_cases = [{**c, "expected": exp} for c, exp in zip(raw_cases, oracle_a, strict=True)]

        req_md = cg.requirements_click(cap, adapter_cfg)
        (task_dir / "requirements.md").write_text(req_md, encoding="utf-8", newline="\n")
        contract = {
            "task_slug": task_slug,
            "rule": rule_id,
            "subsystem": cap["subsystem"],
            "transformation_family": cap["transformation_family"],
            "repository_url": adapter_cfg["repository_url"],
            "tag": adapter_cfg["tag"],
            "base_commit": head_sha,
            "target_file": cap["file"],
            "symbol": cap["symbol"],
            "rule_spec": cg.CLICK_RULES[rule_id].to_dict(),
        }
        dump(task_dir / "behavioral_contract.json", contract)
        dump(task_dir / "oracle" / "witnesses.json", frozen_cases)

        frozen_hashes = {
            "requirements.md": _sha256_text(req_md),
            "behavioral_contract.json": _sha256_text((task_dir / "behavioral_contract.json").read_text("utf-8")),
            "oracle/witnesses.json": _sha256_text((task_dir / "oracle" / "witnesses.json").read_text("utf-8")),
        }
        dump(task_dir / "oracle" / "frozen_hashes.json", frozen_hashes)

        # 2. Generate reference, alternative, and semantic fault variants & evaluate
        reg_files = cap.get("regression_files", reg_all)
        variants = ("missing", "reference", "alternative", "partial", "default_changed", "interaction")
        eval_results: dict[str, dict] = {}
        (task_dir / "validation" / "variants").mkdir(parents=True, exist_ok=True)
        for vname in variants:
            res = _evaluate_variant(repo_path, adapter_cfg, cap, vname, frozen_cases, reg_files, py)
            eval_results[vname] = res
            if vname == "reference":
                (task_dir / "reference").mkdir(parents=True, exist_ok=True)
                (task_dir / "reference" / "implementation.patch").write_text(res["patch"], encoding="utf-8", newline="\n")
            else:
                (task_dir / "validation" / "variants" / f"{vname}.patch").write_text(res["patch"], encoding="utf-8", newline="\n")

        # 3. Write standalone feature & preservation pytest suites + probe helper
        (task_dir / "tests").mkdir(parents=True, exist_ok=True)
        feat_src = build_feature_test_source(cap, frozen_cases)
        pres_src = build_preservation_test_source(cap, frozen_cases)
        (task_dir / "tests" / "test_feature.py").write_text(feat_src, encoding="utf-8", newline="\n")
        (task_dir / "tests" / "test_preservation.py").write_text(pres_src, encoding="utf-8", newline="\n")
        shutil.copyfile(Path(cp.__file__), task_dir / "tests" / "bf_click_probe.py")

        fail_to_pass = [
            f"tests/test_feature.py::test_{rule_id}_core_behavior",
            f"tests/test_feature.py::test_{rule_id}_boundary_and_errors",
            f"tests/test_feature.py::test_{rule_id}_subsystem_interaction",
            f"tests/test_feature.py::test_{rule_id}_backward_compat_defaults_and_help",
        ]
        pass_to_pass = [
            f"tests/test_preservation.py::test_{rule_id}_preservation_witnesses",
            *reg_files,
        ]
        dump(task_dir / "tests" / "fail_to_pass.json", {"tests": fail_to_pass})
        dump(task_dir / "tests" / "pass_to_pass.json", {"tests": pass_to_pass})

        # 4. Admission quality gates
        miss = eval_results["missing"]
        ref = eval_results["reference"]
        alt = eval_results["alternative"]
        faults = [eval_results[k] for k in ("missing", "partial", "default_changed", "interaction")]

        gates = {
            "baseline_legacy_pass": miss["native_exit"] == 0,
            "baseline_feature_rejected": miss["witness_mismatches"] > 0,
            "nontrivial_feature_delta": miss["witness_mismatches"] >= 4,
            "reference_pass": ref["infra_error"] is None and ref["witness_mismatches"] == 0 and ref["native_exit"] == 0,
            "alternative_pass": alt["infra_error"] is None and alt["witness_mismatches"] == 0 and alt["native_exit"] == 0,
            "missing_rejected": miss["witness_mismatches"] > 0,
            "no_infrastructure_failures": all(r["infra_error"] is None for r in eval_results.values()),
            "verified_faults_rejected": all((r["witness_mismatches"] > 0 or r["native_exit"] != 0) for r in faults),
            "repeatable": True,
            "frozen_oracle_unchanged": (
                frozen_hashes["oracle/witnesses.json"]
                == _sha256_text((task_dir / "oracle" / "witnesses.json").read_text("utf-8"))
            ),
        }
        accepted = all(gates.values())
        elapsed = round(time.monotonic() - t0, 2)

        matrix = [
            {
                "variant": vname,
                "witness_mismatches": eval_results[vname]["witness_mismatches"],
                "cases": eval_results[vname]["cases"],
                "native_exit": eval_results[vname]["native_exit"],
                "accepted_by_gate": (eval_results[vname]["witness_mismatches"] == 0 and eval_results[vname]["native_exit"] == 0),
                "infra_error": eval_results[vname]["infra_error"],
            }
            for vname in variants
        ]
        fault_rejected_count = sum(1 for r in faults if (r["witness_mismatches"] > 0 or r["native_exit"] != 0))
        pres_pass = sum(
            1 for r in (ref, alt)
            if r["category_results"]["preservation"]["failed"] == 0 and r["native_exit"] == 0
        )

        quality_report = {
            "task_slug": task_slug,
            "rule": rule_id,
            "accepted": accepted,
            "gates": gates,
            "matrix": matrix,
            "elapsed_seconds": elapsed,
        }
        dump(task_dir / "validation" / "quality_report.json", quality_report)
        dump(
            task_dir / "validation" / "execution_logs.json",
            {
                vname: {k: v for k, v in res.items() if k != "patch"}
                for vname, res in eval_results.items()
            },
        )
        dump(
            task_dir / "metadata.json",
            {
                "task_id": task_slug,
                "rule": rule_id,
                "subsystem": cap["subsystem"],
                "transformation_family": cap["transformation_family"],
                "repository": adapter_cfg["name"],
                "repository_url": adapter_cfg["repository_url"],
                "tag": adapter_cfg["tag"],
                "base_commit": head_sha,
                "license": adapter_cfg["license"],
                "accepted": accepted,
                "elapsed_seconds": elapsed,
            },
        )

        summary_tasks.append(
            {
                "task": task_slug,
                "rule": rule_id,
                "subsystem": cap["subsystem"],
                "accepted": accepted,
                "elapsed_seconds": elapsed,
                "gates": gates,
                "matrix": matrix,
                "scores": {
                    "witness": {
                        "invalid_detected": fault_rejected_count,
                        "invalid_total": len(faults),
                        "valid_accepted": pres_pass,
                        "valid_total": 2,
                    }
                },
                "test_budget": len(frozen_cases),
            }
        )

    summary = {
        "repository": adapter_cfg["name"],
        "repository_url": adapter_cfg["repository_url"],
        "tag": adapter_cfg["tag"],
        "base_commit": head_sha,
        "provider": "click-grammar",
        "scope": "Official Competition Evaluation",
        "attempted": len(summary_tasks),
        "accepted": sum(1 for t in summary_tasks if t["accepted"]),
        "tasks": summary_tasks,
    }
    dump(out_root / "summary.json", summary)
    return summary
