import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = (
    BACKEND_ROOT / "tests" / "baselines" / "ai_round7_preprocessing_contract.json"
)
CONFIG_PATH = (
    BACKEND_ROOT
    / "smartheart_hybrid_engine_v1"
    / "preprocessing"
    / "preprocessing_config.json"
)
EXPECTED_CONFIG_HASH = "7d4748a61da52bd7303033fa2b263c58f096e9962c0ac8e16bd0d2ce9c71504f"


def load_generator():
    path = BACKEND_ROOT / "scripts" / "run_ai_round7_preprocessing.py"
    spec = importlib.util.spec_from_file_location("round7_generator", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AiRound7RegressionReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    def test_preprocessing_artifact_hash_is_frozen(self):
        actual = hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()
        self.assertEqual(actual, EXPECTED_CONFIG_HASH)
        self.assertEqual(
            self.baseline["preprocessing"]["audit"]["artifact_sha256"], actual
        )

    def test_preprocessing_audit_satisfies_contract(self):
        preprocessing = self.baseline["preprocessing"]
        audit = preprocessing["audit"]
        self.assertEqual(audit["contract_version"], "smartheart-preprocessing-v1.0.0")
        self.assertEqual(audit["bandpass_application_count"], 1)
        self.assertEqual(audit["normalization_scope"], "per_window")
        self.assertEqual(audit["window_count"], 3)
        self.assertEqual(audit["output_samples"], 3000)
        self.assertEqual(audit["windows"][-1]["padded_samples"], 799)
        self.assertTrue(preprocessing["all_windows_shape_1000"])
        self.assertTrue(preprocessing["all_windows_float32"])
        self.assertTrue(preprocessing["all_windows_finite"])
        self.assertTrue(preprocessing["all_nonconstant_windows_zscore"])

    def test_round6_to_round7_changes_are_bounded_and_explained(self):
        comparison = self.baseline["round6_to_round7"]
        self.assertTrue(comparison["model_and_consumer_artifacts_unchanged"])
        self.assertTrue(comparison["invariants_unchanged"])
        self.assertTrue(comparison["app_api_contract_unchanged"])
        self.assertLessEqual(comparison["maximum_absolute_probability_delta"], 1e-6)
        self.assertTrue(
            self.baseline["e2e_reproducibility"][
                "identical_within_contract_precision"
            ]
        )

    def test_no_gcp_or_label_tuning_claim(self):
        self.assertFalse(self.baseline["gcp_touched"])
        self.assertFalse(self.baseline["test_labels_used_for_tuning"])
        self.assertIn("no model retraining", self.baseline["execution_scope"])

    def test_generator_reproduces_frozen_report(self):
        generator = load_generator()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "round7.json"
            original_argv = __import__("sys").argv
            try:
                __import__("sys").argv = ["run_ai_round7_preprocessing.py", "--output", str(output)]
                self.assertEqual(generator.main(), 0)
            finally:
                __import__("sys").argv = original_argv
            generated = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(generated, self.baseline)


if __name__ == "__main__":
    unittest.main()
