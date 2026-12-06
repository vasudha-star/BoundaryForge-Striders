"""Official Harbor v0.25.0 task-package exporter for BoundaryForge."""
from __future__ import annotations

import json
import shutil
from pathlib import Path


def export_harbor_task(task_dir: Path | str, out_task_dir: Path | str, *, force: bool = False) -> Path:
    """Export an accepted BoundaryForge task bundle to Harbor v0.25.0 format.

    Produces:
      - instruction.md (agent-visible specification only)
      - task.toml (schema_version = "1.4" with base_commit metadata)
      - environment/Dockerfile (clean upstream checkout at recorded commit)
      - solution/solve.sh + solution/implementation.patch
      - tests/test.sh + fail_to_pass.json + pass_to_pass.json + test_feature.py + test_preservation.py + bf_click_probe.py
    """
    src = Path(task_dir).resolve()
    dst = Path(out_task_dir).resolve()
    meta = json.loads((src / "metadata.json").read_text(encoding="utf-8"))
    if not meta.get("accepted"):
        raise ValueError(f"Only accepted BoundaryForge tasks can be exported to Harbor: {src}")

    if dst.exists():
        if not force:
            raise ValueError(f"Destination exists: {dst}")
        shutil.rmtree(dst)
    dst.mkdir(parents=True)

    repo_url = meta["repository_url"]
    base_commit = meta["base_commit"]
    tag = meta["tag"]
    license_id = meta.get("license", "BSD-3-Clause")
    rule = meta["rule"]
    task_id = meta["task_id"]

    # 1. instruction.md (strictly agent-facing; never leaks solution or hidden tests)
    inst_text = (src / "requirements.md").read_text(encoding="utf-8")
    (dst / "instruction.md").write_text(inst_text, encoding="utf-8", newline="\n")

    # 2. task.toml conforming cleanly to Harbor 0.25.0 (schema_version = "1.4")
    task_toml = f'''schema_version = "1.4"

[metadata]
task_id = "{task_id}"
repository = "pallets/click"
repository_url = "{repo_url}"
release = "{tag}"
base_commit = "{base_commit}"
license = "{license_id}"
subsystem = "{meta.get('subsystem', '')}"
transformation_family = "{meta.get('transformation_family', '')}"
rule = "{rule}"
generator = "BoundaryForge v2.0 (BTG + BWE)"

[verifier]
timeout_sec = 900.0

[agent]
timeout_sec = 900.0

[environment]
build_timeout_sec = 600.0
'''
    (dst / "task.toml").write_text(task_toml, encoding="utf-8", newline="\n")

    # 3. environment/Dockerfile (unmodified upstream repo at recorded 40-char commit)
    env_dir = dst / "environment"
    env_dir.mkdir(parents=True)
    dockerfile = f'''FROM python:3.13-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN git clone https://github.com/pallets/click.git /app \\
    && git checkout {base_commit} \\
    && pip install --no-cache-dir -e . pytest==9.0.2
'''
    (env_dir / "Dockerfile").write_text(dockerfile, encoding="utf-8", newline="\n")

    # 4. solution/solve.sh + solution/implementation.patch
    sol_dir = dst / "solution"
    sol_dir.mkdir(parents=True)
    patch_text = (src / "reference" / "implementation.patch").read_text(encoding="utf-8")
    (sol_dir / "implementation.patch").write_text(patch_text, encoding="utf-8", newline="\n")
    solve_sh = '''#!/bin/bash
set -euo pipefail

cd /app
git apply --check /solution/implementation.patch
git apply /solution/implementation.patch
'''
    (sol_dir / "solve.sh").write_text(solve_sh, encoding="utf-8", newline="\n")

    # 5. tests/ (feature tests, preservation witnesses, manifests, and Harbor reward verifier)
    tests_dir = dst / "tests"
    tests_dir.mkdir(parents=True)
    for fname in ("test_feature.py", "test_preservation.py", "bf_click_probe.py", "fail_to_pass.json", "pass_to_pass.json"):
        text = (src / "tests" / fname).read_text(encoding="utf-8")
        (tests_dir / fname).write_text(text, encoding="utf-8", newline="\n")

    # Compute exact container test script referencing /tests and /app native regression tests
    pass_cfg = json.loads((src / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
    native_reg = [p for p in pass_cfg["tests"] if not p.startswith("tests/test_preservation.py")]
    native_args = " ".join(f"/app/{p}" for p in native_reg)

    test_sh = f'''#!/bin/bash
set -u

cd /app
mkdir -p /logs/verifier

# Run native Click pytest regression files first in an isolated pytest process
set +e
pytest -q -p no:cacheprovider {native_args} > /logs/verifier/native_regression.log 2>&1
NATIVE_EXIT=$?

# Run BoundaryForge pass_to_pass preservation witnesses cleanly in its own process
pytest -q -p no:cacheprovider /tests/test_preservation.py > /logs/verifier/preservation.log 2>&1
PRESERVATION_EXIT=$?

# Run fail_to_pass feature checks and parse per-test reward share
pytest -q -p no:cacheprovider -rA /tests/test_feature.py > /logs/verifier/fail_to_pass.log 2>&1
FAIL_TO_PASS_EXIT=$?
set -e

python3 - <<'PY' "$NATIVE_EXIT" "$PRESERVATION_EXIT" "$FAIL_TO_PASS_EXIT"
import json
import re
import sys
from pathlib import Path

native_exit = int(sys.argv[1])
pres_exit = int(sys.argv[2])
p2p_exit = 0 if (native_exit == 0 and pres_exit == 0) else 1
f2p_exit = int(sys.argv[3])
f2p_log = Path("/logs/verifier/fail_to_pass.log").read_text(encoding="utf-8", errors="replace")

passed = 0
failed = 0
for line in f2p_log.splitlines():
    m = re.search(r"(\\d+) passed", line)
    if m:
        passed = int(m.group(1))
    m2 = re.search(r"(\\d+) failed", line)
    if m2:
        failed = int(m2.group(1))
    m3 = re.search(r"(\\d+) error", line)
    if m3:
        failed += int(m3.group(1))

total = passed + failed
if p2p_exit != 0:
    reward = 0.0
elif total == 0:
    reward = 0.0
elif f2p_exit == 0 and failed == 0:
    reward = 1.0
else:
    reward = round(passed / total, 4)

# Write clean scalar reward (1 or 0 when exact integer for Harbor compatibility)
reward_str = "1" if reward == 1.0 else ("0" if reward == 0.0 else str(reward))
Path("/logs/verifier/reward.txt").write_text(reward_str + "\\n", encoding="utf-8")
summary = {{
    "native_regression_exit": native_exit,
    "preservation_exit": pres_exit,
    "pass_to_pass_exit": p2p_exit,
    "fail_to_pass_exit": f2p_exit,
    "feature_passed": passed,
    "feature_failed": failed,
    "reward": reward,
}}
Path("/logs/verifier/summary.json").write_text(json.dumps(summary, indent=2) + "\\n", encoding="utf-8")
PY
'''
    (tests_dir / "test.sh").write_text(test_sh, encoding="utf-8", newline="\n")
    return dst


def export_harbor_run(run_dir: Path | str, tasks_root: Path | str, *, force: bool = True) -> list[Path]:
    """Export all accepted Click tasks from a BoundaryForge run directory into ``tasks/``."""
    run_path = Path(run_dir).resolve()
    out_root = Path(tasks_root).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    summary = json.loads((run_path / "summary.json").read_text(encoding="utf-8"))
    exported = []
    for entry in summary.get("tasks", []):
        if entry.get("accepted"):
            tdir = run_path / entry["task"]
            dest = out_root / entry["task"]
            exported.append(export_harbor_task(tdir, dest, force=force))
    return exported

