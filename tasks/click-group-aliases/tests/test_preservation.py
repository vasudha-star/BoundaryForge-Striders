"""Generated BoundaryForge preservation tests for click-group-aliases."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'group_aliases'
PRESERVATION_CASES = json.loads('[{"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"]}, "args": ["unknown"], "expected": {"exit_code": 2, "ran": [], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": true}}, {"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"]}, "args": ["deploy", "web"], "expected": {"exit_code": 0, "ran": ["RAN:deploy:deploy:web"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}, {"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"]}, "check_help": true, "expected": {"exit_code": 0, "listed_commands": ["deploy", "remove", "status"]}}, {"kind": "preservation", "spec": {"commands": ["rm", "remove"]}, "args": ["rm", "node"], "expected": {"exit_code": 0, "ran": ["RAN:rm:rm:node"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}, {"kind": "preservation", "spec": {"commands": ["deploy", "remove", "status"]}, "args": ["remove", "tmp"], "expected": {"exit_code": 0, "ran": ["RAN:remove:remove:tmp"], "warned": false, "warn_has_alias": false, "warn_has_target": false, "no_such_command": false}}]')


def test_group_aliases_preservation_witnesses():
    for idx, case in enumerate(PRESERVATION_CASES):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        assert actual == case["expected"], f"Preservation mismatch at {idx}: expected {case['expected']} got {actual}"
