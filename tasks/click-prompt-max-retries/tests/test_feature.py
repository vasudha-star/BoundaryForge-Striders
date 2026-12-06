"""Generated BoundaryForge feature verification tests for click-prompt-max-retries."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'max_retries'
SUITES = json.loads('{"core_part_1": [{"kind": "change", "spec": {"type": "int", "max_retries": 0}, "stdin": "bad\\n", "expected": {"exit_code": 2, "result_line": null, "error_count": 2, "max_retries_exceeded": true, "masked_ok": true}}, {"kind": "change", "spec": {"type": "int", "max_retries": 2}, "stdin": "x\\ny\\n7\\n", "expected": {"exit_code": 0, "result_line": "RESULT=7", "error_count": 2, "max_retries_exceeded": false, "masked_ok": true}}, {"kind": "change", "spec": {"type": "int", "max_retries": -1}, "stdin": "1\\n", "expected": {"error": "ValueError"}}], "core_part_2": [{"kind": "change", "spec": {"type": "int", "max_retries": "two"}, "stdin": "1\\n", "expected": {"error": "ValueError"}}, {"kind": "change", "spec": {"type": "int", "max_retries": 2}, "stdin": "x\\ny\\nz\\n", "expected": {"exit_code": 2, "result_line": null, "error_count": 4, "max_retries_exceeded": true, "masked_ok": true}}, {"kind": "change", "spec": {"type": "int", "max_retries": true}, "stdin": "1\\n", "expected": {"error": "ValueError"}}, {"kind": "change", "spec": {"type": "int", "max_retries": 0}, "stdin": "42\\n", "expected": {"exit_code": 0, "result_line": "RESULT=42", "error_count": 0, "max_retries_exceeded": false, "masked_ok": true}}], "interaction": [{"kind": "interaction", "spec": {"type": "str", "confirmation_prompt": true, "max_retries": 1}, "stdin": "sec\\nwrong\\nsec\\nsec\\n", "expected": {"exit_code": 0, "result_line": "RESULT=\'sec\'", "error_count": 1, "max_retries_exceeded": false, "masked_ok": true}}, {"kind": "interaction", "spec": {"type": "int", "confirmation_prompt": true, "max_retries": 2}, "stdin": "badint\\n5\\n6\\n5\\n5\\n", "expected": {"exit_code": 0, "result_line": "RESULT=5", "error_count": 2, "max_retries_exceeded": false, "masked_ok": true}}, {"kind": "interaction", "spec": {"type": "int", "hide_input": true, "max_retries": 1}, "stdin": "secret999\\nbad2\\n", "masked_secret": "secret999", "expected": {"exit_code": 2, "result_line": null, "error_count": 3, "max_retries_exceeded": true, "masked_ok": true}}, {"kind": "interaction", "spec": {"type": "str", "confirmation_prompt": true, "max_retries": 1}, "stdin": "sec\\nw1\\nsec\\nw2\\n", "expected": {"exit_code": 2, "result_line": null, "error_count": 3, "max_retries_exceeded": true, "masked_ok": true}}], "compat_defaults_and_help": [{"kind": "preservation", "spec": {"type": "choice_ab", "max_retries": null}, "stdin": "alpha\\n", "expected": {"exit_code": 0, "result_line": "RESULT=\'alpha\'", "error_count": 0, "max_retries_exceeded": false, "masked_ok": true}}]}')


def _assert_suite(suite_cases):
    failures = []
    for idx, case in enumerate(suite_cases):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        if actual != case["expected"]:
            failures.append((idx, case["kind"], case["expected"], actual))
    assert not failures, f"Feature contract mismatches: {failures[:3]}"


def test_max_retries_core_behavior():
    _assert_suite(SUITES["core_part_1"])


def test_max_retries_boundary_and_errors():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["core_part_2"])


def test_max_retries_subsystem_interaction():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["interaction"])


def test_max_retries_backward_compat_defaults_and_help():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["compat_defaults_and_help"])
