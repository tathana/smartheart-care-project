import json
import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
TESTS_ROOT = BACKEND_ROOT / "tests"
if str(TESTS_ROOT) not in sys.path:
    sys.path.insert(0, str(TESTS_ROOT))

from e2e_contract_harness import run_e2e_contract


BASELINE = json.loads(
    (TESTS_ROOT / "baselines" / "ai_round6_e2e_contract.json").read_text(encoding="utf-8")
)
EXPECTED_ARTIFACT_HASHES = {
    "consumer_contract": "036cd2a72d63a98c75ddbe4722f2e11eba3eef8826ce6f1f608296bb44d4d1e1",
    "fusion_calibration": "06ad8c5aba677b20dcf35617fa15a7c6d55b5b652ed3dce22177d9d665017513",
    "fusion_checkpoint": "1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811",
    "fusion_checkpoint_manifest": "c95e637db19d2a8f2d83de15be2d242479d9153e2ef0ea21a1977d5e722ca040",
    "fusion_feature_schema": "40afe1d362d9d007a1dfedc4ac305fbf0e2073bfb4c82a310e7e740d405908a0",
    "morphology_checkpoint": "5f0256ef0877cbeea5fa8238347aa0a00be40447499caa6dcf10b21544ff8b81",
    "morphology_thresholds": "39a382b1c3937ea730d858264f9ff3d0c669f5629d9b96abe1f395995fa8f913",
    "rhythm_calibration": "576189057e790dea12412913c63ab37908fdc642da88290ebb8f4a7e70a62aac",
    "rhythm_checkpoint": "9b8205335481e79e5ae3e2a15244276f9a75b261dc5f14a3d9d00da6e26d131e",
    "safety_gate": "bed0bf0423d5f98fd129609de051814efcf2f6bc9c68efe088110212f602566c",
}


class AiRound6EndToEndContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = run_e2e_contract()

    def test_current_flow_remains_compatible_with_frozen_round6_baseline(self):
        def compare(before, after, path="root"):
            if isinstance(before, dict):
                self.assertTrue(set(before).issubset(set(after)), path)
                for key in before:
                    compare(before[key], after[key], f"{path}.{key}")
            elif isinstance(before, list):
                self.assertEqual(len(before), len(after), path)
                for index, value in enumerate(before):
                    compare(value, after[index], f"{path}[{index}]")
            elif isinstance(before, float):
                self.assertAlmostEqual(before, after, delta=1e-6, msg=path)
            else:
                self.assertEqual(before, after, path)

        compare(BASELINE, self.actual)

    def test_artifact_chain_is_unchanged(self):
        self.assertEqual(self.actual["artifact_sha256"], EXPECTED_ARTIFACT_HASHES)

    def test_two_identical_uploads_are_reproducible(self):
        reproducibility = self.actual["reproducibility"]
        self.assertEqual(reproducibility["runs"], 2)
        self.assertEqual(reproducibility["float_decimal_places"], 8)
        self.assertTrue(reproducibility["identical_within_contract_precision"])

    def test_http_and_consumer_contracts_pass(self):
        result = self.actual["result"]
        self.assertEqual(result["upload"]["http_status"], 201)
        self.assertEqual(result["analysis_api"]["http_status"], 200)
        self.assertEqual(result["signal_api"]["http_status"], 200)
        self.assertEqual(result["beats_api"]["http_status"], 200)
        self.assertEqual(
            result["consumer_contract"]["app_dashboard_required_paths"], "PASS"
        )

    def test_database_and_ai_dimensions_are_complete(self):
        result = self.actual["result"]
        database = result["database"]
        self.assertEqual(database["session_status"], "completed")
        self.assertEqual(database["raw_reference_count"], 1)
        self.assertEqual(database["window_count"], 1)
        self.assertEqual(database["ai_analysis_count"], 1)
        self.assertEqual(database["morphology_feature_count"], 1)
        self.assertEqual(database["beat_count"], 12)
        self.assertEqual(database["beat_analysis_count"], 12)
        self.assertEqual(database["session_result_count"], 1)
        self.assertTrue(database["fusion_audit_complete"])
        self.assertTrue(database["safety_audit_complete"])
        self.assertEqual(
            result["analysis_api"]["late_fusion_dimensions"],
            {"rhythm": 4, "morphology": 16},
        )

    def test_signal_beats_and_safety_contracts_pass(self):
        result = self.actual["result"]
        signal = result["signal_api"]
        self.assertEqual(signal["source_fs"], 125)
        self.assertEqual(signal["sample_count"], 1250)
        self.assertEqual(signal["r_peak_count"], 12)
        self.assertTrue(signal["signal_finite"])
        self.assertTrue(result["beats_api"]["all_have_morphology"])
        self.assertEqual(result["safety"]["decision"], "PASSED")
        self.assertEqual(result["safety"]["failed_gates"], [])
        self.assertFalse(result["safety"]["uncertainty_is_refusal_gate"])
        self.assertFalse(self.actual["gcp_touched"])


if __name__ == "__main__":
    unittest.main()
