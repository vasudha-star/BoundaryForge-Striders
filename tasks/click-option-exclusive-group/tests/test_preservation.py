"""Generated BoundaryForge preservation tests for click-option-exclusive-group."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'exclusive_group'
PRESERVATION_CASES = json.loads('[{"kind": "preservation", "spec": {"options": [{"decls": ["--json"], "is_flag": true}, {"decls": ["--yaml"], "is_flag": true}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--json", "-v"], "expected": {"exit_code": 0, "params": {"json": true, "verbose": true, "yaml": false}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--json"], "is_flag": true}, {"decls": ["--yaml"], "is_flag": true}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": ["--help"], "expected": {"exit_code": 0, "params": null, "conflict": false, "env_hint": false, "has_help": true}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--json"], "is_flag": true}, {"decls": ["--yaml"], "is_flag": true}, {"decls": ["--verbose", "-v"], "is_flag": true}]}, "args": [], "expected": {"exit_code": 0, "params": {"json": false, "verbose": false, "yaml": false}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--tag"], "multiple": true}, {"decls": ["--file"]}]}, "args": ["--tag", "a", "--tag", "b"], "expected": {"exit_code": 0, "params": {"file": null, "tag": ["a", "b"]}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--fast"], "is_flag": true, "default": true}, {"decls": ["--slow"], "is_flag": true}]}, "args": ["--slow"], "expected": {"exit_code": 0, "params": {"fast": true, "slow": true}, "conflict": false, "env_hint": false, "has_help": false}}, {"kind": "preservation", "spec": {"options": [{"decls": ["--a1"], "is_flag": true}, {"decls": ["--a2"], "is_flag": true}, {"decls": ["--b1"], "is_flag": true}, {"decls": ["--b2"], "is_flag": true}]}, "args": ["--a1", "--b2"], "expected": {"exit_code": 0, "params": {"a1": true, "a2": false, "b1": false, "b2": true}, "conflict": false, "env_hint": false, "has_help": false}}]')


def test_exclusive_group_preservation_witnesses():
    for idx, case in enumerate(PRESERVATION_CASES):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        assert actual == case["expected"], f"Preservation mismatch at {idx}: expected {case['expected']} got {actual}"
