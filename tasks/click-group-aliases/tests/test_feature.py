"""Generated BoundaryForge feature verification tests for click-group-aliases."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'group_aliases'
SUITES = json.loads('{"core_part_1": [{"kind": "change", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "args": ["dep", "web"], "expected": {"exit_code": 0, "ran": ["RAN:deploy:deploy:web"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}, {"kind": "change", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "args": ["del", "tmp"], "expect_alias_in_warning": "del", "expect_target_in_warning": "remove", "expected": {"exit_code": 0, "ran": ["RAN:remove:remove:tmp"], "warned": true, "warn_has_alias": true, "warn_has_target": true, "no_such_command": false}}], "core_part_2": [{"kind": "change", "spec": {"commands": ["status"], "aliases": {"ghost": "missing"}}, "args": ["ghost"], "expected": {"exit_code": 2, "ran": [], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": true}}, {"kind": "change", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "args": ["rm", "cache"], "expected": {"exit_code": 0, "ran": ["RAN:remove:remove:cache"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}], "interaction": [{"kind": "interaction", "spec": {"commands": ["deploy", "remove"], "aliases": {"dep": "deploy", "del": "remove"}, "deprecated_aliases": ["del"], "token_normalize": "lower"}, "args": ["DEP", "srv"], "expected": {"exit_code": 0, "ran": ["RAN:deploy:deploy:srv"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}, {"kind": "interaction", "spec": {"commands": ["deploy", "remove"], "aliases": {"dep": "deploy", "del": "remove"}, "deprecated_aliases": ["del"], "token_normalize": "lower"}, "args": ["DEL", "srv"], "expect_alias_in_warning": "DEL", "expect_target_in_warning": "remove", "expected": {"exit_code": 0, "ran": ["RAN:remove:remove:srv"], "warned": true, "warn_has_alias": true, "warn_has_target": true, "no_such_command": false}}, {"kind": "interaction", "spec": {"commands": ["build", "test", "clean"], "aliases": {"b": "build", "c": "clean"}, "deprecated_aliases": ["c"], "chain": true}, "args": ["b", "c", "test"], "expect_alias_in_warning": "c", "expect_target_in_warning": "clean", "expected": {"exit_code": 0, "ran": ["RAN:build:build:none", "RAN:clean:clean:none", "RAN:test:test:none"], "warned": true, "warn_has_alias": true, "warn_has_target": true, "no_such_command": false}}], "compat_defaults_and_help": [{"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "args": ["unknown"], "expected": {"exit_code": 2, "ran": [], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": true}}, {"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "args": ["deploy", "web"], "expected": {"exit_code": 0, "ran": ["RAN:deploy:deploy:web"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}, {"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "check_help": true, "expected": {"exit_code": 0, "listed_commands": ["deploy", "remove", "status"]}}, {"kind": "preservation", "spec": {"commands": ["rm", "remove"], "aliases": {"rm": "remove"}, "deprecated_aliases": ["rm"]}, "args": ["rm", "node"], "expected": {"exit_code": 0, "ran": ["RAN:rm:rm:node"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}, {"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"], "aliases": {"dep": "deploy", "rm": "remove", "del": "remove"}, "deprecated_aliases": ["del"]}, "args": ["remove", "tmp"], "expected": {"exit_code": 0, "ran": ["RAN:remove:remove:tmp"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}]}')


def _assert_suite(suite_cases):
    failures = []
    for idx, case in enumerate(suite_cases):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        if actual != case["expected"]:
            failures.append((idx, case["kind"], case["expected"], actual))
    assert not failures, f"Feature contract mismatches: {failures[:3]}"


def test_group_aliases_core_behavior():
    _assert_suite(SUITES["core_part_1"])


def test_group_aliases_boundary_and_errors():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["core_part_2"])


def test_group_aliases_subsystem_interaction():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["interaction"])


def test_group_aliases_backward_compat_defaults_and_help():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["compat_defaults_and_help"])
