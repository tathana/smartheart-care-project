import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from database.models import SessionResult
from schemas.analysis_schema import PipelineStatusSchema, SummarySchema
from services.safety_gate_service import SafetyGateService, refusal_messages


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CONFIG = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "safety" / "safety_gate.json"
MIGRATION = BACKEND_ROOT / "migrations" / "20260802_add_safety_gate_audit.sql"
EXPECTED_CONFIG_HASH = "bed0bf0423d5f98fd129609de051814efcf2f6bc9c68efe088110212f602566c"


def signal_with_std(value: float) -> np.ndarray:
    return np.asarray([-value, value], dtype=np.float64)


class SafetyGateContractTests(unittest.TestCase):
    def test_notebook17_provenance_and_exact_thresholds(self):
        config, digest = SafetyGateService.load_config(CONFIG)
        self.assertEqual(digest, EXPECTED_CONFIG_HASH)
        self.assertEqual(hashlib.sha256(CONFIG.read_bytes()).hexdigest(), EXPECTED_CONFIG_HASH)
        self.assertEqual(config["gate_version"], "phase2g-notebook17-v1.0.0")
        self.assertEqual(
            config["source_validation_manifest_sha256"],
            "939b790c45ba21fd4d63e005fa946eccccce51bfa7031ca9bccbf9a2e8fac72c",
        )
        self.assertEqual(
            config["thresholds"],
            {
                "flatline_std_min": 0.05,
                "mobile_sqi_min": 0.6,
                "beats_count_min": 3,
                "stability_min": 0.35,
            },
        )
        self.assertTrue(config["not_clinical_validation"])
        self.assertFalse(config["ai_uncertainty"]["used_as_refusal_gate"])

    def test_exact_threshold_boundaries_pass(self):
        audit = SafetyGateService.evaluate(signal_with_std(0.05), 0.60, 3, 0.35, 0.50)
        self.assertEqual(audit["decision"], "PASSED")
        self.assertEqual(audit["failed_gates"], [])
        self.assertTrue(all(gate["comparator"] == ">=" for gate in audit["gates"].values()))
        self.assertTrue(all(gate["status"] == "PASSED" for gate in audit["gates"].values()))

    def test_each_gate_fails_only_below_its_minimum(self):
        cases = {
            "flatline": (signal_with_std(0.049), 0.95, 10, 0.90),
            "mobile_sqi": (signal_with_std(0.20), 0.59, 10, 0.90),
            "beats_count": (signal_with_std(0.20), 0.95, 2, 0.90),
            "stability": (signal_with_std(0.20), 0.95, 10, 0.34),
        }
        for expected_gate, (signal, sqi, beats, stability) in cases.items():
            with self.subTest(gate=expected_gate):
                audit = SafetyGateService.evaluate(signal, sqi, beats, stability, 0.50)
                self.assertEqual(audit["decision"], "REFUSED")
                self.assertEqual(audit["failed_gates"], [expected_gate])
                self.assertEqual(len(refusal_messages(audit)), 1)

    def test_all_failed_gates_are_reported_in_deterministic_order(self):
        audit = SafetyGateService.evaluate(signal_with_std(0.01), 0.20, 1, 0.10, 0.20)
        self.assertEqual(audit["failed_gates"], ["flatline", "mobile_sqi", "beats_count", "stability"])
        self.assertEqual(len(refusal_messages(audit)), 4)

    def test_high_uncertainty_warns_but_never_refuses(self):
        audit = SafetyGateService.evaluate(signal_with_std(0.20), 0.95, 10, 0.90, 0.95)
        self.assertEqual(audit["decision"], "PASSED")
        self.assertEqual(audit["failed_gates"], [])
        self.assertEqual(audit["warnings"], ["High model uncertainty — interpret with caution"])
        self.assertFalse(audit["indicators"]["uncertainty"]["used_as_refusal_gate"])
        self.assertEqual(audit["indicators"]["uncertainty"]["status"], "WARNING")

    def test_movesense_scale_limitation_is_machine_readable(self):
        audit = SafetyGateService.evaluate(signal_with_std(100.0), 0.95, 10, 0.90, 0.20)
        amplitude = audit["raw_amplitude_contract"]
        self.assertEqual(amplitude["notebook_validation_unit"], "simulated unitless amplitude")
        self.assertFalse(amplitude["threshold_transfer_to_movesense_scale_validated"])
        self.assertTrue(audit["not_clinical_validation"])

    def test_invalid_configurations_fail_closed(self):
        valid = json.loads(CONFIG.read_text(encoding="utf-8"))
        cases = {
            "wrong_version": {"gate_version": "unknown"},
            "clinical_claim": {"not_clinical_validation": False},
            "uncertainty_refusal": {"ai_uncertainty": {"used_as_refusal_gate": True}},
            "bad_comparator": {
                "comparators": {
                    "flatline": "pass_if_greater_than",
                    "mobile_sqi": "pass_if_greater_than_or_equal",
                    "beats_count": "pass_if_greater_than_or_equal",
                    "stability": "pass_if_greater_than_or_equal",
                }
            },
            "missing_threshold": {
                "thresholds": {"flatline_std_min": 0.05, "mobile_sqi_min": 0.6, "beats_count_min": 3}
            },
            "movesense_claim": {
                "raw_amplitude_contract": {"threshold_transfer_to_movesense_scale_validated": True}
            },
        }
        with tempfile.TemporaryDirectory(prefix="smartheart-safety-invalid-") as temp_dir:
            for name, replacement in cases.items():
                with self.subTest(case=name):
                    config = dict(valid)
                    config.update(replacement)
                    path = Path(temp_dir) / f"{name}.json"
                    path.write_text(json.dumps(config), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        SafetyGateService.load_config(path)

    def test_runtime_observations_must_be_valid(self):
        with self.assertRaisesRegex(ValueError, "non-empty and finite"):
            SafetyGateService.evaluate([], 0.95, 10, 0.90, 0.20)
        with self.assertRaisesRegex(ValueError, "finite"):
            SafetyGateService.evaluate([0.0, 1.0], np.nan, 10, 0.90, 0.20)
        with self.assertRaisesRegex(ValueError, "non-negative"):
            SafetyGateService.evaluate([0.0, 1.0], 0.95, -1, 0.90, 0.20)

    def test_database_and_api_audit_contracts_exist(self):
        columns = SessionResult.__table__.columns
        for name in (
            "safety_gate_version",
            "safety_decision",
            "safety_failed_gates_json",
            "safety_warnings_json",
            "safety_audit_json",
        ):
            self.assertIn(name, columns)
        migration_sql = MIGRATION.read_text(encoding="utf-8")
        self.assertEqual(migration_sql.count("ADD COLUMN IF NOT EXISTS"), 5)
        self.assertIn("warnings", SummarySchema.model_fields)
        self.assertIn("safety_gate_version", PipelineStatusSchema.model_fields)
        self.assertIn("failed_safety_gates", PipelineStatusSchema.model_fields)
        self.assertIn("safety_warnings", PipelineStatusSchema.model_fields)


if __name__ == "__main__":
    unittest.main()
