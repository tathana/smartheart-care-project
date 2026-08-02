import hashlib
import json
import math
import unittest
from pathlib import Path

import numpy as np
from scipy.special import expit


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINES = BACKEND_ROOT / "tests" / "baselines"
ROUND3 = json.loads(
    (BASELINES / "ai_round3_per_class_rhythm_calibration.json").read_text(encoding="utf-8")
)
ROUND4 = json.loads(
    (BASELINES / "ai_round4_post_fusion_calibration.json").read_text(encoding="utf-8")
)
CALIBRATION = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_calibration.json"
EXPECTED_CALIBRATION_HASH = "06ad8c5aba677b20dcf35617fa15a7c6d55b5b652ed3dce22177d9d665017513"
TEMPERATURES = np.array(
    [1.2175499200820923, 1.3190358877182007, 1.3979216814041138, 1.781643271446228],
    dtype=np.float64,
)
CLASS_ORDER = ("Normal", "AF", "PVC", "PAC")


class AiRound4PostFusionCalibrationTest(unittest.TestCase):
    def test_calibration_artifact_hash_is_recorded(self):
        self.assertEqual(hashlib.sha256(CALIBRATION.read_bytes()).hexdigest(), EXPECTED_CALIBRATION_HASH)
        self.assertEqual(ROUND4["checksums_sha256"]["fusion_calibration"], EXPECTED_CALIBRATION_HASH)

    def test_existing_artifacts_are_unchanged_from_round3(self):
        for name, value in ROUND3["checksums_sha256"].items():
            with self.subTest(artifact=name):
                self.assertEqual(ROUND4["checksums_sha256"][name], value)
        self.assertEqual(
            set(ROUND4["checksums_sha256"]) - set(ROUND3["checksums_sha256"]),
            {"fusion_calibration"},
        )

    def test_pipeline_through_raw_fusion_logits_is_identical_to_round3(self):
        unchanged_fields = (
            "raw",
            "preprocessed",
            "r_peaks",
            "beat_count",
            "morphology_summary",
            "morphology_vector_16d",
            "rhythm_logits",
            "rhythm_probabilities_by_current_backend_keys",
            "rhythm_calibrated_by_current_backend_keys",
            "fusion_input_20d",
            "fusion_logits",
        )
        self.assertEqual(set(ROUND4["fixtures"]), set(ROUND3["fixtures"]))
        for fixture_id, round3_fixture in ROUND3["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = round3_fixture["outputs"]
                after = ROUND4["fixtures"][fixture_id]["outputs"]
                for field in unchanged_fields:
                    self.assertEqual(after[field], before[field], field)

    def test_every_fixture_matches_notebook15_formula(self):
        for fixture_id, fixture in ROUND4["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                output = fixture["outputs"]
                logits = np.asarray(output["fusion_logits"], dtype=np.float64)
                expected_logits = logits / TEMPERATURES
                expected_probabilities = expit(expected_logits)
                np.testing.assert_allclose(
                    output["fusion_logits_post_calibration"], expected_logits, rtol=0.0, atol=1e-12
                )
                actual = np.asarray(
                    [output["fusion_probabilities_model_order"][label] for label in CLASS_ORDER]
                )
                np.testing.assert_allclose(actual, expected_probabilities, rtol=0.0, atol=1e-12)
                raw = np.asarray(
                    [
                        output["fusion_probabilities_uncalibrated_model_order"][label]
                        for label in CLASS_ORDER
                    ]
                )
                np.testing.assert_allclose(raw, expit(logits), rtol=0.0, atol=1e-7)
                self.assertTrue(all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in actual))

    def test_threshold_point_five_decisions_are_preserved(self):
        for fixture_id, fixture in ROUND4["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                output = fixture["outputs"]
                raw = output["fusion_probabilities_uncalibrated_model_order"]
                calibrated = output["fusion_probabilities_model_order"]
                self.assertEqual(
                    {label: raw[label] >= 0.5 for label in CLASS_ORDER},
                    {label: calibrated[label] >= 0.5 for label in CLASS_ORDER},
                )

    def test_fixture_primary_labels_and_safety_decisions_remain_stable(self):
        for fixture_id, fixture in ROUND4["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = ROUND3["fixtures"][fixture_id]["outputs"]
                after = fixture["outputs"]
                self.assertEqual(after["primary_label_model_order"], before["primary_label_model_order"])
                self.assertEqual(after["safety"]["decision"], before["safety"]["decision"])


if __name__ == "__main__":
    unittest.main()
