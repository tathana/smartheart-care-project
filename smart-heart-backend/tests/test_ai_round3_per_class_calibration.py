import hashlib
import json
import math
import unittest
from pathlib import Path

import numpy as np
from scipy.special import expit


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINES = BACKEND_ROOT / "tests" / "baselines"
ROUND2 = json.loads((BASELINES / "ai_round2_corrected_fusion.json").read_text(encoding="utf-8"))
ROUND3 = json.loads(
    (BASELINES / "ai_round3_per_class_rhythm_calibration.json").read_text(encoding="utf-8")
)
CALIBRATION = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "cnn_lstm" / "calibration.json"
EXPECTED_CALIBRATION_HASH = "576189057e790dea12412913c63ab37908fdc642da88290ebb8f4a7e70a62aac"
TEMPERATURES = np.array(
    [0.6905071139335632, 0.7867396473884583, 0.8228640556335449, 0.8521382212638855],
    dtype=np.float64,
)
CALIBRATED_KEYS = ("normal_cal", "af_cal", "pvc_cal", "pac_cal")


class AiRound3PerClassCalibrationTest(unittest.TestCase):
    def test_calibration_artifact_hash(self):
        self.assertEqual(hashlib.sha256(CALIBRATION.read_bytes()).hexdigest(), EXPECTED_CALIBRATION_HASH)
        self.assertEqual(ROUND3["checksums_sha256"]["rhythm_calibration"], EXPECTED_CALIBRATION_HASH)

    def test_only_rhythm_calibration_artifact_changed_from_round2(self):
        changed = {
            name
            for name, round2_hash in ROUND2["checksums_sha256"].items()
            if ROUND3["checksums_sha256"][name] != round2_hash
        }
        self.assertEqual(changed, {"rhythm_calibration"})

    def test_upstream_unscaled_values_are_identical_to_round2(self):
        self.assertEqual(set(ROUND3["fixtures"]), set(ROUND2["fixtures"]))
        unchanged_fields = (
            "raw",
            "preprocessed",
            "r_peaks",
            "beat_count",
            "morphology_summary",
            "morphology_vector_16d",
            "rhythm_logits",
            "rhythm_probabilities_by_current_backend_keys",
        )
        for fixture_id, round2_fixture in ROUND2["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = round2_fixture["outputs"]
                after = ROUND3["fixtures"][fixture_id]["outputs"]
                for field in unchanged_fields:
                    self.assertEqual(after[field], before[field], field)
                self.assertEqual(after["morphology_vector_16d"], after["fusion_input_20d"][4:])

    def test_every_fixture_matches_reference_per_class_formula(self):
        for fixture_id, fixture in ROUND3["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                output = fixture["outputs"]
                logits = np.asarray(output["rhythm_logits"], dtype=np.float64)
                expected = expit(logits / TEMPERATURES)
                calibrated = output["rhythm_calibrated_by_current_backend_keys"]
                actual = np.asarray([calibrated[key] for key in CALIBRATED_KEYS])
                np.testing.assert_allclose(actual, expected, rtol=0.0, atol=1e-12)
                np.testing.assert_allclose(
                    np.asarray(output["fusion_input_20d"][:4]), expected, rtol=0.0, atol=1e-7
                )

    def test_downstream_outputs_are_finite_and_safety_expectations_remain(self):
        for fixture_id, fixture in ROUND3["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = ROUND2["fixtures"][fixture_id]["outputs"]
                after = fixture["outputs"]
                self.assertNotEqual(
                    after["rhythm_calibrated_by_current_backend_keys"],
                    before["rhythm_calibrated_by_current_backend_keys"],
                )
                self.assertNotEqual(after["fusion_logits"], before["fusion_logits"])
                self.assertTrue(all(math.isfinite(value) for value in after["fusion_logits"]))
                self.assertTrue(
                    all(
                        math.isfinite(value) and 0.0 <= value <= 1.0
                        for value in after["fusion_probabilities_model_order"].values()
                    )
                )
                self.assertEqual(after["safety"]["decision"], before["safety"]["decision"])


if __name__ == "__main__":
    unittest.main()
