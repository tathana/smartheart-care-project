import copy
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from services.decision_service import CLASS_ORDER, DecisionService
from database.models import SessionResult
from schemas.analysis_schema import AIAnalysisResponse, DecisionSchema, SummarySchema


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = (
    BACKEND_ROOT
    / "smartheart_hybrid_engine_v1"
    / "decision"
    / "decision_contract.json"
)
MIGRATION_PATH = BACKEND_ROOT / "migrations" / "20260802_add_decision_contract_audit.sql"


class AiRound8DecisionContractTest(unittest.TestCase):
    def test_contract_is_single_primary_without_secondary_thresholds(self):
        contract, artifact_hash = DecisionService.load_contract()
        self.assertEqual(contract["class_order"], list(CLASS_ORDER))
        self.assertEqual(
            contract["decision_mode"],
            "single_primary_argmax_with_probability_indicators",
        )
        self.assertFalse(contract["multi_label_decision_enabled"])
        self.assertFalse(contract["secondary_alerts_enabled"])
        self.assertIsNone(contract["secondary_probability_thresholds"])
        self.assertEqual(
            artifact_hash, hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest()
        )

    def test_passed_uses_argmax_of_calibrated_session_probabilities(self):
        decision = DecisionService.decide(
            {"normal": 0.82, "af": 0.71, "pvc": 0.08, "pac": 0.15},
            "PASSED",
        )
        self.assertTrue(decision["result_valid"])
        self.assertEqual(decision["display_primary_label"], "Normal")
        self.assertEqual(decision["stored_primary_label"], "Normal")
        self.assertEqual(decision["secondary_alerts"], [])
        self.assertFalse(decision["secondary_probability_thresholds_enabled"])

    def test_argmax_tie_break_is_frozen_class_order(self):
        cases = [
            ({"normal": 0.7, "af": 0.7, "pvc": 0.1, "pac": 0.1}, "Normal"),
            ({"normal": 0.1, "af": 0.7, "pvc": 0.7, "pac": 0.1}, "AF"),
            ({"normal": 0.1, "af": 0.1, "pvc": 0.7, "pac": 0.7}, "PVC"),
        ]
        for probabilities, expected in cases:
            with self.subTest(expected=expected):
                result = DecisionService.decide(probabilities, "PASSED")
                self.assertEqual(result["display_primary_label"], expected)

    def test_refused_suppresses_display_result_but_retains_doctor_audit_contract(self):
        decision = DecisionService.decide(
            {"normal": 0.82, "af": 0.71, "pvc": 0.08, "pac": 0.15},
            "REFUSED",
        )
        self.assertFalse(decision["result_valid"])
        self.assertEqual(decision["calculated_primary_label"], "Normal")
        self.assertIsNone(decision["display_primary_label"])
        self.assertEqual(decision["stored_primary_label"], "Unknown")
        self.assertEqual(decision["probabilities_visibility"], "doctor_audit_only")
        self.assertTrue(decision["raw_ecg_available_to_authorized_viewers"])

    def test_invalid_probability_or_safety_inputs_fail_closed(self):
        valid = {"normal": 0.8, "af": 0.1, "pvc": 0.05, "pac": 0.05}
        invalid_cases = [
            {**valid, "normal": math.nan},
            {**valid, "af": math.inf},
            {**valid, "pvc": -0.01},
            {**valid, "pac": 1.01},
            {"normal": 0.8, "af": 0.2},
            {**valid, "extra": 0.1},
        ]
        for probabilities in invalid_cases:
            with self.subTest(probabilities=probabilities), self.assertRaises(ValueError):
                DecisionService.decide(probabilities, "PASSED")
        with self.assertRaisesRegex(ValueError, "PASSED or REFUSED"):
            DecisionService.decide(valid, "UNKNOWN")

    def test_contract_rejects_thresholds_multilabel_and_unsafe_refused_presentation(self):
        original = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        cases = []
        with_thresholds = copy.deepcopy(original)
        with_thresholds["secondary_probability_thresholds"] = {"AF": 0.5}
        cases.append(with_thresholds)
        alerts_enabled = copy.deepcopy(original)
        alerts_enabled["secondary_alerts_enabled"] = True
        cases.append(alerts_enabled)
        multilabel = copy.deepcopy(original)
        multilabel["multi_label_decision_enabled"] = True
        cases.append(multilabel)
        refused_label = copy.deepcopy(original)
        refused_label["safety_contract"]["REFUSED"]["display_primary_label"] = True
        cases.append(refused_label)
        patient_probabilities = copy.deepcopy(original)
        patient_probabilities["safety_contract"]["REFUSED"][
            "probability_visibility"
        ] = "authorized_viewers"
        cases.append(patient_probabilities)

        for index, malformed in enumerate(cases):
            with self.subTest(case=index), tempfile.TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "decision.json"
                path.write_text(json.dumps(malformed), encoding="utf-8")
                with self.assertRaises(ValueError):
                    DecisionService.load_contract(path)

    def test_database_migration_and_api_schema_are_additive(self):
        migration = MIGRATION_PATH.read_text(encoding="utf-8").lower()
        fields = {
            "decision_contract_version",
            "decision_mode",
            "decision_artifact_sha256",
            "secondary_alerts_json",
        }
        for field in fields:
            with self.subTest(field=field):
                self.assertTrue(hasattr(SessionResult, field))
                self.assertIn(f"add column if not exists {field}", migration)
        self.assertIn("decision", AIAnalysisResponse.model_fields)
        self.assertIn("result_valid", SummarySchema.model_fields)
        self.assertIn("display_primary_label", SummarySchema.model_fields)
        self.assertIn("secondary_alerts", DecisionSchema.model_fields)


if __name__ == "__main__":
    unittest.main()
