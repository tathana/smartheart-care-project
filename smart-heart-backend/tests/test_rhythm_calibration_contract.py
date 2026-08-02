import json
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from services.inference_service import InferenceService
from smartheart_hybrid_engine_v1.calibration_contract import (
    calibrate_rhythm_logits,
    load_rhythm_temperatures,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "cnn_lstm" / "calibration.json"
RHYTHM_CHECKPOINT = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "cnn_lstm" / "weights.pt"
REFERENCE_TEMPERATURES = np.array(
    [0.6905071139335632, 0.7867396473884583, 0.8228640556335449, 0.8521382212638855],
    dtype=np.float64,
)


class RhythmCalibrationContractTests(unittest.TestCase):
    def test_artifact_provenance_and_reference_temperatures(self):
        temperatures, artifact = load_rhythm_temperatures(CALIBRATION, RHYTHM_CHECKPOINT)
        np.testing.assert_array_equal(temperatures, REFERENCE_TEMPERATURES)
        self.assertEqual(artifact["method"], "per_class_temperature_scaling")
        self.assertEqual(artifact["fit_split"], "validation")
        self.assertEqual(artifact["class_order"], ["Normal", "AF", "PVC", "PAC"])

    def test_reference_formula_matches_within_tolerance(self):
        logits = np.array([-2.0, -1.0, 1.0, 2.0], dtype=np.float64)
        calibrated_logits, probabilities = calibrate_rhythm_logits(logits, REFERENCE_TEMPERATURES)
        expected_logits = logits / REFERENCE_TEMPERATURES
        expected_probabilities = 1.0 / (1.0 + np.exp(-expected_logits))
        np.testing.assert_allclose(calibrated_logits, expected_logits, rtol=0.0, atol=1e-12)
        np.testing.assert_allclose(probabilities, expected_probabilities, rtol=0.0, atol=1e-12)
        self.assertAlmostEqual(probabilities[2], expected_probabilities[2], places=12)
        self.assertAlmostEqual(probabilities[3], expected_probabilities[3], places=12)

    def test_inference_resolves_artifact_independently_of_working_directory(self):
        previous = Path.cwd()
        with tempfile.TemporaryDirectory(prefix="smartheart-calibration-cwd-") as temp_dir:
            try:
                os.chdir(temp_dir)
                result = InferenceService._calibration(
                    {"logits": np.array([-2.0, -1.0, 1.0, 2.0], dtype=np.float64)}
                )
            finally:
                os.chdir(previous)
        self.assertEqual(result["calibration_method"], "per_class_temperature_scaling")
        self.assertEqual(result["calibration_fit_split"], "validation")

    def test_invalid_artifacts_fail_closed(self):
        valid = json.loads(CALIBRATION.read_text(encoding="utf-8"))
        cases = {
            "wrong_method": {"method": "scalar_temperature_scaling"},
            "wrong_split": {"fit_split": "test"},
            "swapped_order": {"class_order": ["Normal", "AF", "PAC", "PVC"]},
            "missing_class": {
                "temperatures": {"Normal": 0.7, "AF": 0.8, "PVC": 0.9}
            },
            "zero_temperature": {
                "temperatures": {"Normal": 0.7, "AF": 0.8, "PVC": 0.0, "PAC": 0.9}
            },
            "non_finite_temperature": {
                "temperatures": {"Normal": 0.7, "AF": 0.8, "PVC": float("nan"), "PAC": 0.9}
            },
            "wrong_checkpoint": {"source_rhythm_checkpoint_sha256": "0" * 64},
        }
        with tempfile.TemporaryDirectory(prefix="smartheart-calibration-invalid-") as temp_dir:
            for name, replacement in cases.items():
                with self.subTest(case=name):
                    artifact = dict(valid)
                    artifact.update(replacement)
                    path = Path(temp_dir) / f"{name}.json"
                    path.write_text(json.dumps(artifact), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_rhythm_temperatures(path, RHYTHM_CHECKPOINT)

    def test_formula_rejects_invalid_runtime_vectors(self):
        with self.assertRaisesRegex(ValueError, "Expected 4 rhythm logits"):
            calibrate_rhythm_logits([1.0, 2.0, 3.0], REFERENCE_TEMPERATURES)
        with self.assertRaisesRegex(ValueError, "finite"):
            calibrate_rhythm_logits([1.0, np.nan, 3.0, 4.0], REFERENCE_TEMPERATURES)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            calibrate_rhythm_logits([1.0, 2.0, 3.0, 4.0], [0.7, 0.8, 0.0, 0.9])


if __name__ == "__main__":
    unittest.main()
