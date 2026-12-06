"""Generated BoundaryForge feature verification tests for click-option-exclusive-group."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'exclusive_group'
SUITES = json.loads('{"core_part_1": [{"kind": "change", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--json", "--yaml"], "expected": {"exit_code": 2, "params": null, "conflict": true, "env_hint": false, "has_help": false}}, {"kind": "change", "spec": {"options": [{"decls": ["--http"], "exclusive_group": "transport"}, {"decls": ["--grpc"], "exclusive_group": "transport"}]}, "args": ["--http", "a", "--grpc", "b"], "expected": {"exit_code": 2, "params": null, "conflict": true, "env_hint": false, "has_help": false}}], "core_part_2": [{"kind": "change", "spec": {"options": [{"decls": ["--bad"], "exclusive_group": 123}]}, "args": [], "expected": {"error": "TypeError"}}, {"kind": "change", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--yaml", "--json"], "expected": {"exit_code": 2, "params": null, "conflict": true, "env_hint": false, "has_help": false}}, {"kind": "change", "spec": {"options": [{"decls": ["--token"], "exclusive_group": "auth"}, {"decls": ["--keyfile"], "exclusive_group": "auth"}]}, "args": ["--token", "a", "--keyfile", "b"], "expected": {"exit_code": 2, "params": null, "conflict": true, "env_hint": false, "has_help": false}}], "interaction": [{"kind": "interaction", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "envvar": "BF_JSON", "show_envvar": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}]}, "args": ["--yaml"], "env": {"BF_JSON": "1"}, "expected": {"exit_code": 2, "params": null, "conflict": true, "env_hint": true, "has_help": false}}, {"kind": "interaction", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "envvar": "BF_JSON", "show_envvar": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}]}, "args": [], "env": {"BF_JSON": "1"}, "expected": {"exit_code": 0, "params": {"json": true, "yaml": false}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "interaction", "spec": {"options": [{"decls": ["--color/--no-color"], "default": true, "exclusive_group": "paint"}, {"decls": ["--plain"], "is_flag": true, "exclusive_group": "paint"}]}, "args": ["--no-color", "--plain"], "expected": {"exit_code": 2, "params": null, "conflict": true, "env_hint": false, "has_help": false}}, {"kind": "interaction", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--json", "--yaml"], "resilient_parsing": true, "expected": {"exit_code": 0, "resilient_ok": true, "params": {"json": true, "verbose": false, "yaml": true}}}, {"kind": "interaction", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}], "context_settings": {"default_map": {"json": true}}}, "args": ["--yaml"], "expected": {"exit_code": 0, "params": {"json": true, "yaml": true}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "interaction", "spec": {"options": [{"decls": ["--color/--no-color"], "default": true, "exclusive_group": "paint"}, {"decls": ["--plain"], "is_flag": true, "exclusive_group": "paint"}]}, "args": ["--plain"], "expected": {"exit_code": 0, "params": {"color": true, "plain": true}, "conflict": false, "env_hint": false, "has_help": false}}], "compat_defaults_and_help": [{"kind": "preservation", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--json", "-v"], "expected": {"exit_code": 0, "params": {"json": true, "verbose": true, "yaml": false}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--help"], "expected": {"exit_code": 0, "params": null, "conflict": false, "env_hint": false, "has_help": true}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--json"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--yaml"], "is_flag": true, "exclusive_group": "fmt"}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": [], "expected": {"exit_code": 0, "params": {"json": false, "verbose": false, "yaml": false}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--tag"], "multiple": true, "exclusive_group": "src"}, {"decls": ["--file"], "exclusive_group": "src"}]}, "args": ["--tag", "a", "--tag", "b"], "expected": {"exit_code": 0, "params": {"file": null, "tag": ["a", "b"]}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--fast"], "is_flag": true, "default": true, "exclusive_group": "mode"}, {"decls": ["--slow"], "is_flag": true, "exclusive_group": "mode"}]}, "args": ["--slow"], "expected": {"exit_code": 0, "params": {"fast": true, "slow": true}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--a1"], "is_flag": true, "exclusive_group": "g1"}, {"decls": ["--a2"], "is_flag": true, "exclusive_group": "g1"}, {"decls": ["--b1"], "is_flag": true, "exclusive_group": "g2"}, {"decls": ["--b2"], "is_flag": true, "exclusive_group": "g2"}]}, "args": ["--a1", "--b2"], "expected": {"exit_code": 0, "params": {"a1": true, "a2": false, "b1": false, "b2": true}, "conflict": false, "env_hint": false, "has_help": false}}]}')


def _assert_suite(suite_cases):
    failures = []
    for idx, case in enumerate(suite_cases):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        if actual != case["expected"]:
            failures.append((idx, case["kind"], case["expected"], actual))
    assert not failures, f"Feature contract mismatches: {failures[:3]}"


def test_exclusive_group_core_behavior():
    _assert_suite(SUITES["core_part_1"])


def test_exclusive_group_boundary_and_errors():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["core_part_2"])


def test_exclusive_group_subsystem_interaction():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["interaction"])


def test_exclusive_group_backward_compat_defaults_and_help():
    assert probe.observe_click(APP_ROOT, RULE, SUITES["core_part_1"][0]) == SUITES["core_part_1"][0]["expected"]
    _assert_suite(SUITES["compat_defaults_and_help"])
