import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.special import expit

from database.models import AiAnalysis
from smartheart_hybrid_engine_v1.calibration_contract import (
    calibrate_fusion_logits,
    load_fusion_temperatures,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_calibration.json"
FUSION_CHECKPOINT = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_weights.pt"
MIGRATION = BACKEND_ROOT / "migrations" / "20260802_add_fusion_calibration_audit.sql"
REFERENCE_TEMPERATURES = np.array(
    [1.2175499200820923, 1.3190358877182007, 1.3979216814041138, 1.781643271446228],
    dtype=np.float64,
)
EXPECTED_DEPLOYMENT_ARTIFACT_HASH = "06ad8c5aba677b20dcf35617fa15a7c6d55b5b652ed3dce22177d9d665017513"
EXPECTED_SOURCE_ARTIFACT_HASH = "8e5dc6fe55c577735266c51349c71a0ce69011cfb14ff2822d1dfa65828aa811"


class FusionCalibrationContractTests(unittest.TestCase):
    def test_artifact_provenance_and_reference_temperatures(self):
        temperatures, artifact = load_fusion_temperatures(CALIBRATION, FUSION_CHECKPOINT)
        np.testing.assert_array_equal(temperatures, REFERENCE_TEMPERATURES)
        self.assertEqual(artifact["method"], "positive_per_class_temperature_scaling")
        self.assertEqual(artifact["fit_split"], "validation")
        self.assertEqual(artifact["class_order"], ["Normal", "AF", "PVC", "PAC"])
        self.assertFalse(artifact["test_labels_used_for_optimization"])
        self.assertEqual(artifact["source_artifact_sha256"], EXPECTED_SOURCE_ARTIFACT_HASH)
        self.assertEqual(artifact["_artifact_sha256"], EXPECTED_DEPLOYMENT_ARTIFACT_HASH)
        self.assertEqual(hashlib.sha256(CALIBRATION.read_bytes()).hexdigest(), EXPECTED_DEPLOYMENT_ARTIFACT_HASH)

    def test_reference_formula_matches_notebook_contract(self):
        logits = np.array([-2.0, -1.0, 1.0, 2.0], dtype=np.float64)
        calibrated_logits, probabilities = calibrate_fusion_logits(logits, REFERENCE_TEMPERATURES)
        expected_logits = logits / REFERENCE_TEMPERATURES
        expected_probabilities = expit(expected_logits)
        np.testing.assert_allclose(calibrated_logits, expected_logits, rtol=0.0, atol=1e-12)
        np.testing.assert_allclose(probabilities, expected_probabilities, rtol=0.0, atol=1e-12)

    def test_invalid_artifacts_fail_closed(self):
        valid = json.loads(CALIBRATION.read_text(encoding="utf-8"))
        cases = {
            "wrong_method": {"method": "temperature_scaling"},
            "wrong_split": {"fit_split": "test"},
            "test_optimized": {"test_labels_used_for_optimization": True},
            "swapped_order": {"class_order": ["Normal", "AF", "PAC", "PVC"]},
            "missing_class": {"temperatures": {"Normal": 1.2, "AF": 1.3, "PVC": 1.4}},
            "zero_temperature": {
                "temperatures": {"Normal": 1.2, "AF": 1.3, "PVC": 0.0, "PAC": 1.8}
            },
            "non_finite_temperature": {
                "temperatures": {"Normal": 1.2, "AF": 1.3, "PVC": float("inf"), "PAC": 1.8}
            },
            "wrong_checkpoint": {"source_fusion_checkpoint_sha256": "0" * 64},
        }
        with tempfile.TemporaryDirectory(prefix="smartheart-fusion-calibration-invalid-") as temp_dir:
            for name, replacement in cases.items():
                with self.subTest(case=name):
                    artifact = dict(valid)
                    artifact.update(replacement)
                    path = Path(temp_dir) / f"{name}.json"
                    path.write_text(json.dumps(artifact), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_fusion_temperatures(path, FUSION_CHECKPOINT)

    def test_formula_rejects_invalid_runtime_vectors(self):
        with self.assertRaisesRegex(ValueError, "Expected 4 Fusion logits"):
            calibrate_fusion_logits([1.0, 2.0, 3.0], REFERENCE_TEMPERATURES)
        with self.assertRaisesRegex(ValueError, "finite"):
            calibrate_fusion_logits([1.0, np.nan, 3.0, 4.0], REFERENCE_TEMPERATURES)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            calibrate_fusion_logits([1.0, 2.0, 3.0, 4.0], [1.2, 1.3, 0.0, 1.8])

    def test_database_audit_columns_and_idempotent_migration_exist(self):
        columns = AiAnalysis.__table__.columns
        for name in (
            "fusion_logits_json",
            "fusion_probs_raw_json",
            "fusion_calibration_method",
            "fusion_calibration_artifact_sha256",
        ):
            self.assertIn(name, columns)
        migration_sql = MIGRATION.read_text(encoding="utf-8")
        self.assertEqual(migration_sql.count("ADD COLUMN IF NOT EXISTS"), 4)


if __name__ == "__main__":
    unittest.main()
