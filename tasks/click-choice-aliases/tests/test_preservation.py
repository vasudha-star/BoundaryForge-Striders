"""Generated BoundaryForge preservation tests for click-choice-aliases."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
APP_ROOT = Path("/app") if Path("/app/src/click").is_dir() else Path('E:\\BoundaryForge_v2\\real_sources\\click_upstream')
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bf_click_probe as probe

RULE = 'choice_aliases'
PRESERVATION_CASES = json.loads('[{"kind": "preservation", "spec": {"choices": ["json", "yaml"]}, "args": ["--mode", "json"], "expected": {"exit_code": 0, "mode": "json", "invalid_choice": false}}, {"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"]}, "args": ["--mode", "toml"], "expected": {"exit_code": 0, "mode": "toml", "invalid_choice": false}}, {"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"]}, "args": ["--mode", "json"], "expected": {"exit_code": 0, "mode": "json", "invalid_choice": false}}, {"kind": "preservation", "spec": {"choices": ["json", "yaml", "toml"]}, "args": ["--mode", "yaml"], "expected": {"exit_code": 0, "mode": "yaml", "invalid_choice": false}}]')


def test_choice_aliases_preservation_witnesses():
    for idx, case in enumerate(PRESERVATION_CASES):
        actual = probe.observe_click(APP_ROOT, RULE, case)
        assert actual == case["expected"], f"Preservation mismatch at {idx}: expected {case['expected']} got {actual}"
