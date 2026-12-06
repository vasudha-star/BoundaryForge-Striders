"""Generated BoundaryForge feature verification tests for click-choice-aliases."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'choice_aliases'
SUITES = json.loads('{"core_part_1": [{"kind": "change", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", "js"], "expected": {"exit_code": 0, "mode": "json", "invalid_choice": false}}, {"kind": "change", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", "xml"], "expected": {"exit_code": 2, "mode": null, "invalid_choice": true}}], "core_part_2": [{"kind": "change", "spec": {"choices": ["a", "b"], "aliases": {"x": "nonexistent"}}, "args": [], "expected": {"error": "ValueError"}}, {"kind": "change", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", "yml"], "expected": {"exit_code": 0, "mode": "yaml", "invalid_choice": false}}], "interaction": [{"kind": "interaction", "spec": {"choices": ["JSON", "YAML"], "case_sensitive": false, "aliases": {"JS": "JSON", "Yml": "YAML"}}, "args": ["--mode", "js"], "expected": {"exit_code": 0, "mode": "JSON", "invalid_choice": false}}, {"kind": "interaction", "spec": {"choices": ["prod", "dev"], "aliases": {"p": "prod"}, "token_normalize": "lower"}, "args": ["--mode", "P"], "expected": {"exit_code": 0, "mode": "prod", "invalid_choice": false}}, {"kind": "interaction", "spec": {"choices": ["FAST", "SAFE"], "enum_mode": true, "aliases": {"quick": "FAST", "s": "SAFE"}}, "args": ["--mode", "quick"], "expected": {"exit_code": 0, "mode": "FAST", "invalid_choice": false}}, {"kind": "interaction", "spec": {"choices": ["JSON", "YAML"], "case_sensitive": false, "aliases": {"JS": "JSON", "Yml": "YAML"}}, "args": ["--mode", "YML"], "expected": {"exit_code": 0, "mode": "YAML", "invalid_choice": false}}], "compat_defaults_and_help": [{"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", "toml"], "expected": {"exit_code": 0, "mode": "toml", "invalid_choice": false}}, {"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", "json"], "expected": {"exit_code": 0, "mode": "json", "invalid_choice": false}}, {"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--help"], "check_metavar_tokens": ["json", "yaml", "toml", "js", "yml"], "expected": {"exit_code": 0, "metavar_checks": {"json": true, "yaml": true, "toml": true, "js": false, "yml": false}}}, {"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"], "aliases": {"js": "json", "yml": "yaml"}}, "args": ["--mode", "yaml"], "expected": {"exit_code": 0, "mode": "yaml", "invalid_choice": false}}]}')


def _assert_suite(suite_cases):
    failures = []
    for idx, case in enumerate(suite_cases):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        if actual != case["expected"]:
            failures.append((idx, case["kind"], case["expected"], actual))
    assert not failures, f"Feature contract mismatches: {failures[:3]}"


def test_choice_aliases_core_behavior():
    _assert_suite(SUITES["core_part_1"])


def test_choice_aliases_boundary_and_errors():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["core_part_2"])


def test_choice_aliases_subsystem_interaction():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["interaction"])


def test_choice_aliases_backward_compat_defaults_and_help():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["compat_defaults_and_help"])
