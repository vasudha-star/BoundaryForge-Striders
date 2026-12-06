"""Safe backend execution service for Task Factory and Validation Lab."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent


def sanitize_run_label(label: str, preset: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", (label or "").strip()).strip("_").lower()
    if not cleaned:
        cleaned = f"{preset}_run"
    stamp = time.strftime("%Y%m%d_%H%M%S")
    candidate = ROOT / "runs" / f"{cleaned}_{stamp}"
    suffix = 1
    while candidate.exists():
        candidate = ROOT / "runs" / f"{cleaned}_{stamp}_{suffix}"
        suffix += 1
    return f"runs/{candidate.name}"


def run_generation(
    preset: str,
    functions: list[str] | None,
    limit: int,
    budget: int,
    workers: int,
    seed: int,
    run_label: str,
) -> dict:
    out_rel = sanitize_run_label(run_label, preset)
    out_abs = (ROOT / out_rel).resolve()
    if not out_abs.is_relative_to((ROOT / "runs").resolve()):
        return {"ok": False, "error": "Invalid output location.", "run_key": None}

    if preset == "click":
        args = [
            sys.executable,
            "-m",
            "boundaryforge",
            "click",
            "--out",
            out_rel,
            "--seed",
            str(int(seed)),
        ]
        if functions:
            args += ["--rules", *functions[:limit]]
    else:
        args = [
            sys.executable,
            "-m",
            "boundaryforge",
            "real",
            "--preset",
            preset,
            "--out",
            out_rel,
            "--seed",
            str(int(seed)),
            "--budget",
            str(int(budget)),
            "--limit",
            str(int(limit)),
            "--workers",
            str(int(workers)),
        ]
        if functions:
            args += ["--functions", *functions]

    started = time.monotonic()
    try:
        proc = subprocess.run(
            args,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=360,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        st.cache_data.clear()
        return {
            "ok": False,
            "kind": "timeout",
            "run_key": out_rel if out_abs.exists() else None,
            "elapsed": round(time.monotonic() - started, 2),
            "error": "Task generation exceeded the 6-minute execution limit. Try reducing the task count or test budget.",
            "details": "",
        }

    elapsed = round(time.monotonic() - started, 2)
    st.cache_data.clear()
    summary_file = out_abs / "summary.json"
    summary = json.loads(summary_file.read_text(encoding="utf-8")) if summary_file.is_file() else None

    if proc.returncode in (0, 2) and summary:
        return {
            "ok": proc.returncode == 0,
            "kind": "accepted" if proc.returncode == 0 else "rejected",
            "run_key": out_rel,
            "elapsed": elapsed,
            "summary": summary,
            "details": (proc.stdout + "\n" + proc.stderr).strip(),
        }
    return {
        "ok": False,
        "kind": "infrastructure_error",
        "run_key": out_rel if out_abs.exists() else None,
        "elapsed": elapsed,
        "summary": summary,
        "error": "Generation encountered an execution error before completing all tasks.",
        "details": (proc.stderr or proc.stdout).strip(),
    }


def run_replay(run_key: str, task_id: str, variant: str = "reference") -> dict:
    task_path = (ROOT / run_key / task_id).resolve()
    if not task_path.is_relative_to(ROOT.resolve()) or not (task_path / "metadata.json").is_file():
        return {"ok": False, "error": "Selected task package is incomplete or unavailable."}

    meta = json.loads((task_path / "metadata.json").read_text(encoding="utf-8"))
    if meta.get("repository_url", "").endswith("pallets/click"):
        started = time.monotonic()
        try:
            from boundaryforge import click_factory as cf

            contract = json.loads((task_path / "behavioral_contract.json").read_text(encoding="utf-8"))
            witnesses = json.loads((task_path / "oracle" / "witnesses.json").read_text(encoding="utf-8"))
            adapter_cfg = json.loads((ROOT / "adapters" / "click.json").read_text(encoding="utf-8"))
            cap = {
                "rule": contract["rule"],
                "task_slug": task_id,
                "file": contract["target_file"],
                "symbol": contract["symbol"],
            }
            reg_files = next(
                (c.get("regression_files", []) for c in adapter_cfg.get("capabilities", []) if c.get("task_slug") == task_id),
                adapter_cfg.get("regression_test_files", []),
            )
            res = cf._evaluate_variant(
                ROOT / "real_sources" / "click_upstream",
                adapter_cfg,
                cap,
                variant or "reference",
                witnesses,
                reg_files,
                sys.executable,
            )
            elapsed = round(time.monotonic() - started, 2)
            passed = res["infra_error"] is None and res["witness_mismatches"] == 0 and res["native_exit"] == 0
            groups = {}
            for cat, stats in res.get("category_results", {}).items():
                groups[cat] = {
                    "cases": stats["total"],
                    "mismatches": stats["failed"],
                    "examples": [ex for ex in res.get("examples", []) if ex.get("kind") == cat],
                }
            payload = {
                "pass": passed,
                "native": {"code": res["native_exit"]},
                "tests": {"code": 0 if res["witness_mismatches"] == 0 else 2},
                "groups": groups,
            }
            return {
                "ok": res["infra_error"] is None,
                "passed": passed,
                "exit_code": 0 if passed else 2,
                "status": "passed" if passed else "failed",
                "elapsed": elapsed,
                "variant": variant,
                "payload": payload,
                "error": res["infra_error"] or "",
            }
        except Exception as exc:
            return {
                "ok": False,
                "status": "error",
                "elapsed": round(time.monotonic() - started, 2),
                "variant": variant,
                "error": f"Click replay error: {exc}",
            }

    args = [sys.executable, "-m", "boundaryforge", "replay", str(task_path), "--trust-repo"]
    if variant not in ("reference", ""):
        patch_path = (task_path / "validation" / "variants" / f"{variant}.patch").resolve()
        if not patch_path.is_file() or not patch_path.is_relative_to(task_path):
            return {"ok": False, "error": f"Patch variant '{variant}' is not available for this task."}
        args += ["--patch", str(patch_path)]

    started = time.monotonic()
    try:
        proc = subprocess.run(
            args,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=120,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "status": "timeout",
            "variant": variant,
            "elapsed": round(time.monotonic() - started, 2),
            "error": "Validation replay timed out after 120 seconds.",
        }

    elapsed = round(time.monotonic() - started, 2)
    try:
        payload = json.loads(proc.stdout)
    except ValueError:
        return {
            "ok": False,
            "status": "infrastructure_error",
            "variant": variant,
            "elapsed": elapsed,
            "error": "Validation could not parse structured replay output.",
            "details": (proc.stderr or proc.stdout).strip(),
        }

    passed = bool(payload.get("pass"))
    return {
        "ok": True,
        "variant": variant,
        "passed": passed,
        "exit_code": proc.returncode,
        "elapsed": elapsed,
        "payload": payload,
    }

