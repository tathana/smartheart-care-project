import hashlib
import json
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINES = BACKEND_ROOT / "tests" / "baselines"
ROUND4 = json.loads(
    (BASELINES / "ai_round4_post_fusion_calibration.json").read_text(encoding="utf-8")
)
ROUND5 = json.loads(
    (BASELINES / "ai_round5_notebook17_safety_gate.json").read_text(encoding="utf-8")
)
SAFETY_CONFIG = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "safety" / "safety_gate.json"
EXPECTED_SAFETY_HASH = "bed0bf0423d5f98fd129609de051814efcf2f6bc9c68efe088110212f602566c"


class AiRound5Notebook17SafetyTest(unittest.TestCase):
    def test_safety_artifact_hash_is_recorded(self):
        self.assertEqual(hashlib.sha256(SAFETY_CONFIG.read_bytes()).hexdigest(), EXPECTED_SAFETY_HASH)
        self.assertEqual(ROUND5["checksums_sha256"]["safety_gate"], EXPECTED_SAFETY_HASH)

    def test_all_round4_model_and_calibration_artifacts_are_unchanged(self):
        for name, value in ROUND4["checksums_sha256"].items():
            with self.subTest(artifact=name):
                self.assertEqual(ROUND5["checksums_sha256"][name], value)
        self.assertEqual(
            set(ROUND5["checksums_sha256"]) - set(ROUND4["checksums_sha256"]),
            {"safety_gate"},
        )

    def test_every_non_safety_output_is_identical_to_round4(self):
        self.assertEqual(set(ROUND5["fixtures"]), set(ROUND4["fixtures"]))
        for fixture_id, round4_fixture in ROUND4["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = dict(round4_fixture["outputs"])
                after = dict(ROUND5["fixtures"][fixture_id]["outputs"])
                before.pop("safety")
                after.pop("safety")
                self.assertEqual(after, before)

    def test_expected_fixture_decisions_and_failed_gates(self):
        expected = {
            "af2017_af_A07498_00000000": ("PASSED", []),
            "mitdb_pac_232_00244800": ("PASSED", []),
            "mitdb_pvc_223_00208800": ("PASSED", []),
            "svdb_normal_842_00217600": ("PASSED", []),
            "synthetic_clean": ("PASSED", []),
            "synthetic_flatline": ("REFUSED", ["flatline"]),
            "synthetic_insufficient_beats": ("REFUSED", ["beats_count"]),
            "synthetic_low_sqi": ("REFUSED", ["mobile_sqi"]),
            "synthetic_severe_noise": ("REFUSED", ["mobile_sqi"]),
        }
        for fixture_id, (decision, failed_gates) in expected.items():
            with self.subTest(fixture=fixture_id):
                safety = ROUND5["fixtures"][fixture_id]["outputs"]["safety"]
                self.assertEqual(safety["decision"], decision)
                self.assertEqual(safety["failed_gates"], failed_gates)
                self.assertEqual(safety["gate_version"], "phase2g-notebook17-v1.0.0")
                self.assertFalse(safety["indicators"]["uncertainty"]["used_as_refusal_gate"])
                self.assertTrue(safety["not_clinical_validation"])


if __name__ == "__main__":
    unittest.main()
