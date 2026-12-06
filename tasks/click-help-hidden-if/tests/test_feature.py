"""Generated BoundaryForge feature verification tests for click-help-hidden-if."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'hidden_if'
SUITES = json.loads('{"core_part_1": [{"kind": "change", "spec": {"obj": {"basic": true}, "options": [{"decls": ["--normal"], "help": "Normal flag"}, {"decls": ["--advanced"], "is_flag": true, "hidden_if_kind": "ctx_obj_basic", "help": "Adv flag"}, {"decls": ["--always-hidden"], "is_flag": true, "hidden": true, "help": "Secret"}]}, "args": ["--help"], "check_flags": ["--normal", "--advanced", "--always-hidden"], "expected": {"exit_code": 0, "visible_flags": {"--normal": true, "--advanced": false, "--always-hidden": false}}}], "core_part_2": [{"kind": "change", "spec": {"options": [{"decls": ["--bad"], "hidden_if_kind": "non_callable"}]}, "args": [], "expected": {"error": "TypeError"}}, {"kind": "change", "spec": {"obj": {"basic": false}, "options": [{"decls": ["--normal"], "help": "Normal flag"}, {"decls": ["--advanced"], "is_flag": true, "hidden_if_kind": "ctx_obj_basic", "help": "Adv flag"}, {"decls": ["--always-hidden"], "is_flag": true, "hidden": true, "help": "Secret"}]}, "args": ["--help"], "check_flags": ["--normal", "--advanced", "--always-hidden"], "expected": {"exit_code": 0, "visible_flags": {"--normal": true, "--advanced": true, "--always-hidden": false}}}], "interaction": [{"kind": "interaction", "spec": {"env": {"BF_HIDE_ADV": "0"}, "options": [{"decls": ["--base"], "help": "Base"}, {"decls": ["--expert"], "hidden_if_kind": "env_hide_adv", "help": "Expert"}]}, "args": ["--help"], "check_flags": ["--base", "--expert"], "expected": {"exit_code": 0, "visible_flags": {"--base": true, "--expert": true}}}, {"kind": "interaction", "spec": {"obj": {"basic": true}, "options": [{"decls": ["--normal"], "help": "Normal flag"}, {"decls": ["--advanced"], "is_flag": true, "hidden_if_kind": "ctx_obj_basic", "help": "Adv flag"}, {"decls": ["--always-hidden"], "is_flag": true, "hidden": true, "help": "Secret"}]}, "check_completion": true, "expected": {"completions": ["--help", "--normal"]}}, {"kind": "interaction", "spec": {"nested": true, "obj": {"restricted": true}, "options": [{"decls": ["--public"], "help": "Pub"}, {"decls": ["--admin"], "hidden_if_kind": "parent_obj_restricted", "help": "Admin"}]}, "args": ["--help"], "check_flags": ["--public", "--admin"], "expected": {"exit_code": 0, "visible_flags": {"--public": true, "--admin": false}}}, {"kind": "interaction", "spec": {"obj": {"basic": false}, "options": [{"decls": ["--normal"], "help": "Normal flag"}, {"decls": ["--advanced"], "is_flag": true, "hidden_if_kind": "ctx_obj_basic", "help": "Adv flag"}, {"decls": ["--always-hidden"], "is_flag": true, "hidden": true, "help": "Secret"}]}, "check_completion": true, "expected": {"completions": ["--advanced", "--help", "--normal"]}}, {"kind": "interaction", "spec": {"env": {"BF_HIDE_ADV": "1"}, "options": [{"decls": ["--base"], "help": "Base"}, {"decls": ["--expert"], "hidden_if_kind": "env_hide_adv", "help": "Expert"}]}, "args": ["--help"], "check_flags": ["--base", "--expert"], "expected": {"exit_code": 0, "visible_flags": {"--base": true, "--expert": false}}}], "compat_defaults_and_help": [{"kind": "preservation", "spec": {"obj": {"basic": true}, "options": [{"decls": ["--normal"], "help": "Normal flag"}, {"decls": ["--advanced"], "is_flag": true, "hidden_if_kind": "ctx_obj_basic", "help": "Adv flag"}, {"decls": ["--always-hidden"], "is_flag": true, "hidden": true, "help": "Secret"}]}, "args": ["--advanced", "--normal", "ok"], "expected": {"exit_code": 0, "params": {"advanced": true, "always_hidden": false, "normal": "ok"}}}]}')


def _assert_suite(suite_cases):
    failures = []
    for idx, case in enumerate(suite_cases):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        if actual != case["expected"]:
            failures.append((idx, case["kind"], case["expected"], actual))
    assert not failures, f"Feature contract mismatches: {failures[:3]}"


def test_hidden_if_core_behavior():
    _assert_suite(SUITES["core_part_1"])


def test_hidden_if_boundary_and_errors():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["core_part_2"])


def test_hidden_if_subsystem_interaction():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["interaction"])


def test_hidden_if_backward_compat_defaults_and_help():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["compat_defaults_and_help"])
