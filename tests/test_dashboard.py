"""Automated QA tests for BoundaryForge Aurora UI services and Streamlit pages."""
import io
import json
import subprocess
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class DashboardServiceTests(unittest.TestCase):
    def test_overview_kpis_no_double_counting(self):
        from ui.data_service import get_overview_kpis
        kpis = get_overview_kpis()
        self.assertEqual(kpis["repos_count"], 2)
        self.assertEqual(kpis["unique_tasks_count"], 6)
        self.assertEqual(kpis["dev_inv_det"], 30)
        self.assertEqual(kpis["dev_inv_tot"], 30)
        self.assertEqual(kpis["dev_val_acc"], 12)
        self.assertEqual(kpis["dev_val_tot"], 12)
        self.assertEqual(kpis["heldout_inv_det"], 24)
        self.assertEqual(kpis["heldout_inv_tot"], 24)
        self.assertEqual(kpis["heldout_val_acc"], 6)
        self.assertEqual(kpis["heldout_val_tot"], 6)
        self.assertEqual(kpis["click_tasks_count"], 5)
        self.assertEqual(kpis["harbor_passed"], 10)
        self.assertEqual(kpis["harbor_total"], 10)
        self.assertEqual(kpis["harbor_packages_count"], 5)

    def test_human_readable_translations(self):
        from ui.data_service import (
            format_provenance_summary,
            format_value_readable,
            friendly_task_title,
            friendly_variant_name,
            short_commit,
        )
        self.assertEqual(friendly_task_title("sliding_window__step"), "Configurable Sliding Window Stride")
        self.assertEqual(friendly_variant_name("partial"), "Partial Implementation")
        self.assertIn("upstream commit unavailable", format_provenance_summary({"upstream_git_commit": None}).lower())
        self.assertEqual(short_commit("abcdef1234567890"), "abcdef1234")
        formatted = format_value_readable({"value": [{"tuple": [1, 2, 3]}, {"tuple": [3, 4, 5]}], "iterator": True})
        self.assertIn("(1, 2, 3)", formatted)
        self.assertIn("lazy iterator", formatted)

    def test_live_oracle_sliding_window(self):
        from ui.data_service import evaluate_live_oracle
        res = evaluate_live_oracle(
            "toolz",
            "toolz.itertoolz",
            "sliding_window",
            "stride",
            {"args": [3, [1, 2, 3, 4, 5, 6]], "kwargs": {"step": 2}},
        )
        self.assertNotIn("error", res)
        self.assertEqual(len(res["baseline"]["value"]), 4)
        self.assertEqual(res["expected"]["value"], [{"tuple": [1, 2, 3]}, {"tuple": [3, 4, 5]}])

    def test_public_eval_zip_excludes_private_artifacts(self):
        from ui.exports import build_full_task_zip, build_public_eval_zip
        pub_bytes = build_public_eval_zip("runs/toolz_improved", "sliding_window__step")
        self.assertIsNotNone(pub_bytes)
        with zipfile.ZipFile(io.BytesIO(pub_bytes), "r") as zf:
            names = zf.namelist()
        self.assertTrue(any(n.endswith("requirements.md") for n in names))
        self.assertTrue(any(n.endswith("baseline.bundle") for n in names))
        self.assertFalse(any("reference/" in n or "oracle/" in n or "tests/" in n or "validation/" in n for n in names))

        full_bytes = build_full_task_zip("runs/toolz_improved", "sliding_window__step")
        self.assertIsNotNone(full_bytes)
        with zipfile.ZipFile(io.BytesIO(full_bytes), "r") as zf:
            fnames = zf.namelist()
        self.assertTrue(any("reference/implementation.patch" in n for n in fnames))
        self.assertTrue(any("tests/test_generated.py" in n for n in fnames))

        from ui.exports import build_harbor_package_zip
        h_pub = build_harbor_package_zip("click-option-exclusive-group", public_only=True)
        self.assertIsNotNone(h_pub)
        with zipfile.ZipFile(io.BytesIO(h_pub), "r") as zf:
            hp_names = zf.namelist()
        self.assertTrue(any(n.endswith("instruction.md") for n in hp_names))
        self.assertTrue(any(n.endswith("task.toml") for n in hp_names))
        self.assertFalse(any("solution/" in n or "tests/" in n for n in hp_names))

        h_full = build_harbor_package_zip("click-option-exclusive-group", public_only=False)
        with zipfile.ZipFile(io.BytesIO(h_full), "r") as zf:
            hf_names = zf.namelist()
        self.assertTrue(any("solution/solve.sh" in n for n in hf_names))
        self.assertTrue(any("tests/fail_to_pass.json" in n for n in hf_names))

    def test_execution_service_safety_and_mocked_timeout(self):
        from ui.execution_service import run_generation, run_replay, sanitize_run_label
        rel = sanitize_run_label("../evil path!!", "toolz")
        self.assertTrue(rel.startswith("runs/"))
        self.assertNotIn("..", rel)
        bad_replay = run_replay("runs/toolz_improved", "nonexistent_task", "reference")
        self.assertFalse(bad_replay["ok"])

        with patch("ui.execution_service.subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 120)):
            res = run_replay("runs/toolz_improved", "sliding_window__step", "reference")
        self.assertFalse(res["ok"])
        self.assertEqual(res["status"], "timeout")

        with patch("ui.execution_service.subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 360)):
            gres = run_generation("toolz", ["sliding_window"], 1, 96, 2, 7, "mock_timeout")
        self.assertFalse(gres["ok"])
        self.assertEqual(gres["kind"], "timeout")

    def test_missing_run_handling(self):
        from ui.data_service import get_run_bundle, get_task_artifacts
        self.assertIsNone(get_run_bundle("runs/does_not_exist_xyz"))
        self.assertIsNone(get_task_artifacts("runs/does_not_exist_xyz", "sliding_window__step"))

    def test_real_replay_toolz_and_networkx_via_service(self):
        from ui.execution_service import run_replay
        sw_ref = run_replay("runs/toolz_improved", "sliding_window__step", "reference")
        sw_part = run_replay("runs/toolz_improved", "sliding_window__step", "partial")
        self.assertTrue(sw_ref["ok"] and sw_ref["passed"] and sw_ref["exit_code"] == 0)
        self.assertTrue(sw_part["ok"] and (not sw_part["passed"]) and sw_part["exit_code"] == 2)
        self.assertGreater(sum(g["mismatches"] for g in sw_part["payload"]["groups"].values()), 0)

        pw_ref = run_replay("runs/networkx_improved", "pairwise__step", "reference")
        pw_part = run_replay("runs/networkx_improved", "pairwise__step", "partial")
        self.assertTrue(pw_ref["ok"] and pw_ref["passed"] and pw_ref["exit_code"] == 0)
        self.assertTrue(pw_part["ok"] and (not pw_part["passed"]) and pw_part["exit_code"] == 2)
        self.assertGreater(sum(g["mismatches"] for g in pw_part["payload"]["groups"].values()), 0)


class DashboardAppTests(unittest.TestCase):
    def test_all_seven_pages_render_and_navigate(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(ROOT / "dashboard.py"), default_timeout=60)
        at.run()
        self.assertEqual(len(at.exception), 0, f"Overview exception: {at.exception}")

        # Navigate across all pages using sidebar buttons
        for target in [
            "Repository Explorer",
            "Task Factory",
            "Oracle Studio",
            "Validation Lab",
            "Research Analytics",
            "Task Library",
            "Overview",
        ]:
            btn = next((b for b in at.button if b.label == target), None)
            if btn is not None:
                btn.click()
                at.run()
                self.assertEqual(len(at.exception), 0, f"{target} exception: {at.exception}")
                for cb in at.code:
                    self.assertNotIn("<div", cb.value, f"Raw HTML leaked into code block on {target}")

        # Test Hero CTA navigation
        gen_btn = next(b for b in at.button if b.label == "Generate a Task")
        gen_btn.click()
        at.run()
        self.assertEqual(at.session_state["active_page"], "Task Factory")
        self.assertEqual(len(at.exception), 0)

        # Return to Overview and test Explore Validated Tasks CTA
        ov_btn = next(b for b in at.button if b.label == "Overview")
        ov_btn.click()
        at.run()
        exp_btn = next(b for b in at.button if b.label == "Explore Validated Tasks")
        exp_btn.click()
        at.run()
        self.assertEqual(at.session_state["active_page"], "Task Library")
        self.assertEqual(len(at.exception), 0)

        # Test Task Library search filter
        search_box = next(ti for ti in at.text_input if ti.label == "Search Task")
        search_box.input("stride").run()
        self.assertEqual(len(at.exception), 0)

        # Test Repository Explorer live AST analysis button
        repo_btn = next(b for b in at.button if b.label == "Repository Explorer")
        repo_btn.click()
        at.run()
        ana_btn = next(b for b in at.button if b.label.startswith("Analyze "))
        ana_btn.click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertIsNotNone(at.session_state["last_repo_analysis"])

        # Test Oracle Studio custom safe inputs mode
        ora_btn = next(b for b in at.button if b.label == "Oracle Studio")
        ora_btn.click()
        at.run()
        mode_radio = next(r for r in at.radio if r.label == "Evaluation Mode")
        mode_radio.set_value("Custom Safe Inputs").run()
        self.assertEqual(len(at.exception), 0)
        self.assertIsNotNone(at.session_state["last_oracle_eval"])

        # Test Theme Switcher to Midnight Aurora and back
        app_sel = next(s for s in at.selectbox if s.label == "Appearance")
        app_sel.select("Midnight Aurora").run()
        self.assertEqual(len(at.exception), 0)
        app_sel = next(s for s in at.selectbox if s.label == "Appearance")
        app_sel.select("Aurora Light").run()
        self.assertEqual(len(at.exception), 0)


if __name__ == "__main__":
    unittest.main()

