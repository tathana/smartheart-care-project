import json
import unittest
from pathlib import Path
import numpy as np

from services.inference_service import InferenceService
from smartheart_hybrid_engine_v1.class_contract import (
    CLASS_KEYS,
    CLASS_LABELS,
    RHYTHM_FEATURE_NAMES,
    ordered_probability_vector,
    probability_dict,
    validate_fusion_feature_schema,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]
FEATURE_SCHEMA = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "feature_schema.json"


class ClassOrderContractTests(unittest.TestCase):
    def test_canonical_contract_is_normal_af_pvc_pac(self):
        self.assertEqual(CLASS_KEYS, ("normal", "af", "pvc", "pac"))
        self.assertEqual(CLASS_LABELS, ("Normal", "AF", "PVC", "PAC"))
        self.assertEqual(
            RHYTHM_FEATURE_NAMES,
            ("prob_normal", "prob_af", "prob_pvc", "prob_pac"),
        )

    def test_model_vector_maps_index_two_to_pvc_and_three_to_pac(self):
        mapped = probability_dict([0.1, 0.2, 0.3, 0.4])
        self.assertEqual(
            mapped,
            {"normal": 0.1, "af": 0.2, "pvc": 0.3, "pac": 0.4},
        )
        np.testing.assert_allclose(
            ordered_probability_vector(mapped),
            np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float32),
        )

    def test_calibration_keeps_class_positions(self):
        logits = np.array([-2.0, -1.0, 1.0, 2.0], dtype=np.float64)
        result = InferenceService._calibration({"logits": logits})
        temperatures = np.array(
            [0.6905071139335632, 0.7867396473884583, 0.8228640556335449, 0.8521382212638855]
        )
        expected = 1.0 / (1.0 + np.exp(-(logits / temperatures)))
        calibrated = result["probs_cal"]
        self.assertAlmostEqual(calibrated["pvc_cal"], float(expected[2]))
        self.assertAlmostEqual(calibrated["pac_cal"], float(expected[3]))
        np.testing.assert_allclose(
            ordered_probability_vector(calibrated, suffix="_cal"), expected, rtol=1e-6
        )

    def test_deployed_fusion_schema_matches_contract(self):
        validate_fusion_feature_schema(FEATURE_SCHEMA)

    def test_schema_validator_rejects_swapped_pac_pvc(self):
        schema = json.loads(FEATURE_SCHEMA.read_text(encoding="utf-8"))
        schema["feature_order"][2:4] = ["prob_pac", "prob_pvc"]
        temp_schema = BACKEND_ROOT / "tests" / "fixtures" / "ai" / "invalid_class_order.tmp.json"
        try:
            temp_schema.write_text(json.dumps(schema), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "feature order mismatch"):
                validate_fusion_feature_schema(temp_schema)
        finally:
            temp_schema.unlink(missing_ok=True)

    def test_mapping_rejects_invalid_vectors_and_missing_keys(self):
        with self.assertRaisesRegex(ValueError, "Expected 4"):
            probability_dict([0.1, 0.2, 0.3])
        with self.assertRaisesRegex(ValueError, "finite"):
            probability_dict([0.1, 0.2, np.nan, 0.4])
        with self.assertRaisesRegex(KeyError, "pac"):
            ordered_probability_vector({"normal": 0.1, "af": 0.2, "pvc": 0.3})


if __name__ == "__main__":
    unittest.main()
