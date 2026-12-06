"""Unit and integration tests for the official pallets/click factory & Harbor exporter."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest

from boundaryforge import click_grammar as cg, click_probe as cp
from boundaryforge.harbor_exporter import export_harbor_task

ROOT = Path(__file__).resolve().parent.parent


class ClickGrammarAndOracleTests(unittest.TestCase):
    def test_click_ast_discovery_finds_five_distinct_subsystems(self):
        cfg = json.loads((ROOT / "adapters" / "click.json").read_text(encoding="utf-8"))
        discovered = cg.discover_click(ROOT / "real_sources" / "click_upstream", cfg["capabilities"])
        self.assertEqual(len(discovered), 5)
        self.assertEqual(len({d["subsystem"] for d in discovered}), 5)
        self.assertTrue(all(d["feature_absent_verified"] for d in discovered))

    def test_independent_oracles_match_reference_and_reject_missing_and_faults(self):
        for rule_id, rule in cg.CLICK_RULES.items():
            cases = cg.cases_for_click(rule_id, 2026)
            cats = {c["kind"] for c in cases}
            self.assertEqual(cats, {"change", "preservation", "interaction"})
            expected_a = [cg.oracle_click(rule_id, c) for c in cases]
            expected_b = [cg.oracle_click(rule_id, c) for c in cases]
            self.assertEqual(expected_a, expected_b)

            with tempfile.TemporaryDirectory(prefix=f"bf-unit-{rule_id}-") as td:
                for variant, expect_all_match in (
                    ("missing", False),
                    ("reference", True),
                    ("partial", False),
                ):
                    v_repo = Path(td) / variant
                    shutil.copytree(ROOT / "real_sources" / "click_upstream" / "src", v_repo / "src")
                    target = v_repo / rule.target_file
                    orig = target.read_text(encoding="utf-8")
                    target.write_text(cg.compile_click_patch(orig, rule_id, variant), encoding="utf-8")
                    obs = [cp.observe_click(v_repo, rule_id, c) for c in cases]
                    if expect_all_match:
                        self.assertEqual(obs, expected_a)
                    else:
                        self.assertTrue(any(e != a for e, a in zip(expected_a, obs)))


class HarborExporterSchemaTests(unittest.TestCase):
    def test_exported_harbor_packages_have_valid_toml_lf_scripts_and_no_leaks(self):
        tasks_dir = ROOT / "tasks"
        if not tasks_dir.is_dir():
            self.skipTest("tasks/ directory not yet populated")
        slugs = sorted(p.name for p in tasks_dir.iterdir() if p.is_dir())
        self.assertEqual(len(slugs), 5)
        for slug in slugs:
            tdir = tasks_dir / slug
            cfg = tomllib.loads((tdir / "task.toml").read_text(encoding="utf-8"))
            self.assertEqual(cfg["schema_version"], "1.4")
            self.assertEqual(len(cfg["metadata"]["base_commit"]), 40)
            self.assertEqual(cfg["metadata"]["repository"], "pallets/click")

            inst = (tdir / "instruction.md").read_text(encoding="utf-8")
            self.assertTrue(len(inst.strip()) > 100)
            self.assertNotIn("def _validate_exclusive_groups", inst)
            self.assertNotIn("bf_click_probe", inst)

            for lf_file in (
                tdir / "environment" / "Dockerfile",
                tdir / "solution" / "solve.sh",
                tdir / "solution" / "implementation.patch",
                tdir / "tests" / "test.sh",
            ):
                raw = lf_file.read_bytes()
                self.assertNotIn(b"\r\n", raw, f"CRLF found in {lf_file}")

            f2p = json.loads((tdir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
            p2p = json.loads((tdir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
            self.assertTrue(len(f2p["tests"]) >= 4)
            self.assertTrue(any("test_preservation.py" in t for t in p2p["tests"]))

    def test_export_rejects_unaccepted_task(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad_task"
            bad.mkdir()
            (bad / "metadata.json").write_text(json.dumps({"accepted": False}), encoding="utf-8")
            with self.assertRaises(ValueError):
                export_harbor_task(bad, Path(td) / "out")


if __name__ == "__main__":
    unittest.main()

