"""Offline regression checks: run isolation, failures and paired evidence."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from training.experiment_runner import run_translation, load_completed_run
from training.review_runs import changed_predictions


class ExperimentChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / "new-run"

    def execute_fixture(self, command, repo, log_path):
        out = Path(command[command.index("--out") + 1])
        model = command[command.index("--model") + 1]
        report = {"args": {"model": model, "out": str(out)},
                  "finetuned": {"stories/en_to_kam": 1, "stories/kam_to_en": 1}}
        predictions = {"tests": {"stories": [["kam", "eng"]]},
                       "outputs": {"stories/en_to_kam": ["kam"], "stories/kam_to_en": ["eng"]}}
        (out / "eval_report.json").write_text(json.dumps(report), encoding="utf-8")
        (out / "test_outputs.json").write_text(json.dumps(predictions), encoding="utf-8")
        return 0

    def test_success_requires_current_model_and_complete_predictions(self):
        with patch("training.experiment_runner._execute", side_effect=self.execute_fixture):
            report, _ = run_translation("model-A", "commit-A", self.out)
        self.assertEqual(report["args"]["model"], "model-A")
        self.assertEqual(json.loads((self.out / "run_status.json").read_text())["status"], "completed")
        load_completed_run(self.out)

    def test_second_run_cannot_overwrite_or_reuse_first_results(self):
        self.out.mkdir()
        old = self.out / "eval_report.json"
        old.write_text("old report")
        with self.assertRaises(FileExistsError):
            run_translation("model-B", "commit-B", self.out)
        self.assertEqual(old.read_text(), "old report")

    def test_failed_process_never_becomes_completed(self):
        with patch("training.experiment_runner._execute", return_value=1):
            with self.assertRaises(subprocess.CalledProcessError):
                run_translation("model-A", "commit-A", self.out)
        with self.assertRaisesRegex(ValueError, "did not complete"):
            load_completed_run(self.out)

    def test_success_exit_without_artifacts_is_failure(self):
        with patch("training.experiment_runner._execute", return_value=0):
            with self.assertRaises(FileNotFoundError):
                run_translation("model-A", "commit-A", self.out)
        self.assertEqual(json.loads((self.out / "run_status.json").read_text())["status"], "failed")

    def test_wrong_model_report_is_rejected(self):
        def wrong_model(command, repo, log):
            self.execute_fixture(command, repo, log)
            path = self.out / "eval_report.json"
            report = json.loads(path.read_text())
            report["args"]["model"] = "model-B"
            path.write_text(json.dumps(report))
            return 0
        with patch("training.experiment_runner._execute", side_effect=wrong_model):
            with self.assertRaisesRegex(ValueError, "different experiment"):
                run_translation("model-A", "commit-A", self.out)

    def test_unpaired_predictions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Test text/order"):
            changed_predictions({"tests": {"stories": [["a", "b"]]}},
                                {"tests": {"stories": [["c", "d"]]}})

    def test_output_changes_are_counted_independently_of_scores(self):
        left = {"tests": {"stories": [["a", "b"]]},
                "outputs": {"stories/en_to_kam": ["a"], "stories/kam_to_en": ["b"]}}
        right = {"tests": left["tests"],
                 "outputs": {"stories/en_to_kam": ["different"], "stories/kam_to_en": ["b"]}}
        result = changed_predictions(left, right)
        self.assertEqual(result["stories/en_to_kam"]["changed"], 1)
        self.assertEqual(result["stories/kam_to_en"]["changed"], 0)


if __name__ == "__main__":
    unittest.main()
