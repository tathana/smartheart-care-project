import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from e2e_contract_harness import run_e2e_contract


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINE = (
    BACKEND_ROOT / "tests" / "baselines" / "ai_round8_decision_contract.json"
)
EXPECTED_DECISION_HASH = "d60deb3fa849f1e0da96758abdc6218413fa2d57e7df58f3ec62088946942cb2"


class AiRound8RegressionReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(BASELINE.read_text(encoding="utf-8"))
        cls.current_e2e = run_e2e_contract()

    def test_decision_artifact_and_mode_are_frozen(self):
        decision_path = (
            BACKEND_ROOT
            / "smartheart_hybrid_engine_v1"
            / "decision"
            / "decision_contract.json"
        )
        self.assertEqual(
            hashlib.sha256(decision_path.read_bytes()).hexdigest(), EXPECTED_DECISION_HASH
        )
        contract = self.report["decision_contract"]
        self.assertEqual(contract["artifact_sha256"], EXPECTED_DECISION_HASH)
        self.assertEqual(
            contract["decision_mode"],
            "single_primary_argmax_with_probability_indicators",
        )
        self.assertIsNone(contract["secondary_probability_thresholds"])
        self.assertFalse(contract["multi_label_decision_enabled"])

    def test_passed_refused_and_viewer_examples(self):
        examples = self.report["examples"]
        self.assertEqual(examples["passed"]["display_primary_label"], "Normal")
        self.assertTrue(examples["passed"]["result_valid"])
        self.assertIsNone(examples["refused"]["display_primary_label"])
        self.assertEqual(examples["refused"]["stored_primary_label"], "Unknown")
        self.assertFalse(examples["refused"]["result_valid"])
        self.assertEqual(examples["tie_break_all_equal"]["display_primary_label"], "Normal")
        self.assertEqual(
            self.report["viewer_contract"]["REFUSED"]["doctor"],
            "raw_ecg_safety_and_invalid_ai_audit",
        )

    def test_ai_artifacts_remain_unchanged(self):
        expected = {
            "fusion_calibration": "06ad8c5aba677b20dcf35617fa15a7c6d55b5b652ed3dce22177d9d665017513",
            "fusion_checkpoint": "1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811",
            "morphology_checkpoint": "5f0256ef0877cbeea5fa8238347aa0a00be40447499caa6dcf10b21544ff8b81",
            "preprocessing": "7d4748a61da52bd7303033fa2b263c58f096e9962c0ac8e16bd0d2ce9c71504f",
            "rhythm_calibration": "576189057e790dea12412913c63ab37908fdc642da88290ebb8f4a7e70a62aac",
            "rhythm_checkpoint": "9b8205335481e79e5ae3e2a15244276f9a75b261dc5f14a3d9d00da6e26d131e",
            "safety_gate": "bed0bf0423d5f98fd129609de051814efcf2f6bc9c68efe088110212f602566c",
        }
        self.assertEqual(self.report["unchanged_ai_artifact_sha256"], expected)

    def test_generator_is_deterministic(self):
        script = BACKEND_ROOT / "scripts" / "run_ai_round8_decision.py"
        spec = importlib.util.spec_from_file_location("round8_generator", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "round8.json"
            original_argv = sys.argv
            try:
                sys.argv = [str(script), "--output", str(output)]
                self.assertEqual(module.main(), 0)
            finally:
                sys.argv = original_argv
            generated = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(generated, self.report)

    def test_actual_upload_to_api_flow_persists_and_exposes_decision_contract(self):
        result = self.current_e2e["result"]
        self.assertTrue(result["database"]["decision_audit_complete"])
        decision = result["analysis_api"]["decision"]
        self.assertEqual(decision["contract_version"], "smartheart-decision-v1.0.0")
        self.assertEqual(
            decision["decision_mode"],
            "single_primary_argmax_with_probability_indicators",
        )
        self.assertTrue(decision["result_valid"])
        self.assertEqual(decision["display_primary_label"], "Normal")
        self.assertEqual(decision["secondary_alerts"], [])
        self.assertFalse(decision["secondary_probability_thresholds_enabled"])


if __name__ == "__main__":
    unittest.main()
