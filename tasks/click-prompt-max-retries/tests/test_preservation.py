"""Generated BoundaryForge preservation tests for click-prompt-max-retries."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'max_retries'
PRESERVATION_CASES = json.loads('[{"kind": "preservation", "spec": {"type": "choice_ab"}, "stdin": "alpha\\n", "expected": {"exit_code": 0, "result_line": "RESULT=\'alpha\'", "error_count": 0, "max_retries_exceeded": false, "masked_ok": true}}, {"kind": "preservation", "spec": {"type": "int"}, "stdin": "a\\nb\\nc\\nd\\n9\\n", "expected": {"exit_code": 0, "result_line": "RESULT=9", "error_count": 4, "max_retries_exceeded": false, "masked_ok": true}}, {"kind": "preservation", "spec": {"type": "int", "default": 10}, "stdin": "\\n", "expected": {"exit_code": 0, "result_line": "RESULT=10", "error_count": 0, "max_retries_exceeded": false, "masked_ok": true}}]')


def test_max_retries_preservation_witnesses():
    for idx, case in enumerate(PRESERVATION_CASES):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        assert actual == case["expected"], f"Preservation mismatch at {idx}: expected {case['expected']} got {actual}"
