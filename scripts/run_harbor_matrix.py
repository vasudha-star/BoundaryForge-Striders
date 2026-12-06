"""Execute official Harbor v0.25.0 NOP and Oracle grading matrix on Windows/Docker."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARBOR_EXE = ROOT / ".venv_harbor" / "Scripts" / "harbor.exe"


def _ensure_docker() -> str:
    check = subprocess.run(
        ["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    )
    if check.returncode != 0:
        start = subprocess.run(
            ["docker", "desktop", "start"],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=120,
        )
        if start.returncode != 0:
            raise RuntimeError(f"Failed to start Docker Desktop: {start.stderr}")
        check = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            check=True,
        )
    return check.stdout.strip()


def _find_latest_trial_files(job_dir: Path) -> tuple[float | None, dict | None, dict | None]:
    rewards = sorted(job_dir.rglob("reward.txt"), key=lambda p: p.stat().st_mtime)
    if not rewards:
        return None, None, None
    reward_file = rewards[-1]
    raw_reward = reward_file.read_text(encoding="utf-8").strip()
    reward_val = float(raw_reward) if raw_reward else None
    sum_file = reward_file.parent / "summary.json"
    summary_val = json.loads(sum_file.read_text(encoding="utf-8")) if sum_file.is_file() else None
    result_files = sorted(job_dir.rglob("result.json"), key=lambda p: p.stat().st_mtime)
    trial_result = json.loads(result_files[-1].read_text(encoding="utf-8")) if result_files else None
    return reward_val, summary_val, trial_result


def run_trial(task_dir: Path, agent: str, out_dir: Path, *, delete_container: bool = False) -> dict:
    cmd = [
        str(HARBOR_EXE),
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(out_dir),
        "--delete" if delete_container else "--no-delete",
        "-y",
    ]
    t0 = time.monotonic()
    env = {**os.environ, "HARBOR_TELEMETRY": "0"}
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
        env=env,
        timeout=600,
    )
    elapsed = round(time.monotonic() - t0, 2)
    reward, summary, trial_res = _find_latest_trial_files(out_dir)
    return {
        "task": task_dir.name,
        "agent": agent,
        "command": " ".join(cmd),
        "exit_code": proc.returncode,
        "elapsed_seconds": elapsed,
        "reward": reward,
        "verifier_summary": summary,
        "exception_info": (trial_res or {}).get("exception_info"),
        "stdout_tail": "\n".join(proc.stdout.splitlines()[-15:]),
        "stderr_tail": "\n".join(proc.stderr.splitlines()[-15:]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Harbor NOP & Oracle grading matrix.")
    parser.add_argument("--tasks-dir", type=Path, default=ROOT / "tasks")
    parser.add_argument("--out", type=Path, default=ROOT / "runs" / "harbor_matrix")
    parser.add_argument("--only", nargs="+", help="Optional subset of task directory names.")
    parser.add_argument("--delete-containers", action="store_true")
    args = parser.parse_args()

    docker_ver = _ensure_docker()
    args.out.mkdir(parents=True, exist_ok=True)
    task_dirs = sorted(p for p in args.tasks_dir.iterdir() if p.is_dir())
    if args.only:
        wanted = set(args.only)
        task_dirs = [p for p in task_dirs if p.name in wanted]

    records = []
    for tdir in task_dirs:
        nop_res = run_trial(tdir, "nop", args.out / tdir.name / "nop", delete_container=args.delete_containers)
        print(f"[{tdir.name}] nop => exit={nop_res['exit_code']} reward={nop_res['reward']} summary={nop_res['verifier_summary']}", flush=True)
        ora_res = run_trial(tdir, "oracle", args.out / tdir.name / "oracle", delete_container=args.delete_containers)
        print(f"[{tdir.name}] oracle => exit={ora_res['exit_code']} reward={ora_res['reward']} summary={ora_res['verifier_summary']}", flush=True)

        nop_ok = (
            nop_res["exit_code"] == 0
            and nop_res["reward"] == 0.0
            and nop_res["verifier_summary"] is not None
            and nop_res["verifier_summary"].get("pass_to_pass_exit") == 0
            and nop_res["verifier_summary"].get("fail_to_pass_exit") != 0
        )
        ora_ok = (
            ora_res["exit_code"] == 0
            and ora_res["reward"] == 1.0
            and ora_res["verifier_summary"] is not None
            and ora_res["verifier_summary"].get("pass_to_pass_exit") == 0
            and ora_res["verifier_summary"].get("fail_to_pass_exit") == 0
        )
        records.append({
            "task": tdir.name,
            "nop": nop_res,
            "oracle": ora_res,
            "nop_passed": nop_ok,
            "oracle_passed": ora_ok,
        })

    trials_passed = sum((1 if r["nop_passed"] else 0) + (1 if r["oracle_passed"] else 0) for r in records)
    payload = {
        "docker_engine": docker_ver,
        "harbor_version": "0.25.0",
        "tasks_count": len(records),
        "trials_passed": trials_passed,
        "trials_total": len(records) * 2,
        "all_passed": trials_passed == len(records) * 2 and len(records) == 5,
        "tasks": records,
    }
    (args.out / "harbor_matrix_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"HARBOR_MATRIX_DONE={trials_passed}/{len(records) * 2}")
    return 0 if trials_passed == len(records) * 2 else 2


if __name__ == "__main__":
    raise SystemExit(main())

