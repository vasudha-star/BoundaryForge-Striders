"""Generated BoundaryForge preservation tests for click-help-hidden-if."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'hidden_if'
PRESERVATION_CASES = json.loads('[{"kind": "preservation", "spec": {"options": [{"decls": ["--visible"], "help": "Visible"}, {"decls": ["--secret"], "hidden": true, "help": "Hidden"}]}, "args": ["--help"], "check_flags": ["--visible", "--secret"], "expected": {"exit_code": 0, "visible_flags": {"--visible": true, "--secret": false}}}, {"kind": "preservation", "spec": {"obj": {"basic": true}, "options": [{"decls": ["--normal"], "help": "Normal flag"}, {"decls": ["--advanced"], "is_flag": true, "help": "Adv flag"}, {"decls": ["--always-hidden"], "is_flag": true, "hidden": true, "help": "Secret"}]}, "args": ["--advanced", "--normal", "ok"], "expected": {"exit_code": 0, "params": {"advanced": true, "always_hidden": false, "normal": "ok"}}}]')


def test_hidden_if_preservation_witnesses():
    for idx, case in enumerate(PRESERVATION_CASES):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        assert actual == case["expected"], f"Preservation mismatch at {idx}: expected {case['expected']} got {actual}"
