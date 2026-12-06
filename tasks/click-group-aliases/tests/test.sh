#!/bin/bash
set -u

cd /app
mkdir -p /logs/verifier

# Run native Click pytest regression files first in an isolated pytest process
set +e
pytest -q -p no:cacheprovider /app/tests/test_commands.py /app/tests/test_chain.py /app/tests/test_deprecations.py /app/tests/test_info_dict.py > /logs/verifier/native_regression.log 2>&1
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
    m = re.search(r"(\d+) passed", line)
    if m:
        passed = int(m.group(1))
    m2 = re.search(r"(\d+) failed", line)
    if m2:
        failed = int(m2.group(1))
    m3 = re.search(r"(\d+) error", line)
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
Path("/logs/verifier/reward.txt").write_text(reward_str + "\n", encoding="utf-8")
summary = {
    "native_regression_exit": native_exit,
    "preservation_exit": pres_exit,
    "pass_to_pass_exit": p2p_exit,
    "fail_to_pass_exit": f2p_exit,
    "feature_passed": passed,
    "feature_failed": failed,
    "reward": reward,
}
Path("/logs/verifier/summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
PY
