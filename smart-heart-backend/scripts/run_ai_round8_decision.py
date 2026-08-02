"""Generate the deterministic local-only Round 8 decision-contract report."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = (
    BACKEND_ROOT / "tests" / "baselines" / "ai_round8_decision_contract.json"
)


def sha256(relative_path: str) -> str:
    return hashlib.sha256((BACKEND_ROOT / relative_path).read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    sys.path.insert(0, str(BACKEND_ROOT))

    from schemas.analysis_schema import AIAnalysisResponse, DecisionSchema, SummarySchema
    from services.decision_service import DecisionService

    example = {"normal": 0.82, "af": 0.71, "pvc": 0.08, "pac": 0.15}
    passed = DecisionService.decide(example, "PASSED")
    refused = DecisionService.decide(example, "REFUSED")
    report = {
        "report_version": "round8-decision-regression-v1",
        "execution_scope": "local engineering contract; no threshold fitting or clinical validation",
        "gcp_touched": False,
        "decision_contract": {
            "artifact_sha256": sha256(
                "smartheart_hybrid_engine_v1/decision/decision_contract.json"
            ),
            "contract_version": passed["contract_version"],
            "decision_mode": passed["decision_mode"],
            "class_order": ["Normal", "AF", "PVC", "PAC"],
            "probability_source": passed["probability_source"],
            "secondary_probability_thresholds": None,
            "secondary_alerts_enabled": False,
            "multi_label_decision_enabled": False,
        },
        "examples": {
            "input_probabilities": example,
            "passed": passed,
            "refused": refused,
            "tie_break_all_equal": DecisionService.decide(
                {"normal": 0.5, "af": 0.5, "pvc": 0.5, "pac": 0.5}, "PASSED"
            ),
        },
        "viewer_contract": {
            "PASSED": {
                "patient": "primary_and_probabilities",
                "caregiver": "primary_and_probabilities",
                "doctor": "primary_and_probabilities",
            },
            "REFUSED": {
                "patient": "raw_ecg_and_safety_only",
                "caregiver": "raw_ecg_and_safety_only",
                "doctor": "raw_ecg_safety_and_invalid_ai_audit",
            },
        },
        "api_schema": {
            "analysis_has_decision": "decision" in AIAnalysisResponse.model_fields,
            "probabilities_nullable": not AIAnalysisResponse.model_fields[
                "probabilities"
            ].is_required(),
            "summary_has_result_valid": "result_valid" in SummarySchema.model_fields,
            "summary_has_display_primary_label": (
                "display_primary_label" in SummarySchema.model_fields
            ),
            "decision_fields": sorted(DecisionSchema.model_fields),
        },
        "database_audit_fields": [
            "decision_contract_version",
            "decision_mode",
            "decision_artifact_sha256",
            "secondary_alerts_json",
        ],
        "migration": "migrations/20260802_add_decision_contract_audit.sql",
        "unchanged_ai_artifact_sha256": {
            "rhythm_checkpoint": sha256(
                "smartheart_hybrid_engine_v1/cnn_lstm/weights.pt"
            ),
            "rhythm_calibration": sha256(
                "smartheart_hybrid_engine_v1/cnn_lstm/calibration.json"
            ),
            "morphology_checkpoint": sha256(
                "smartheart_hybrid_engine_v1/morphology/weights.pt"
            ),
            "fusion_checkpoint": sha256(
                "smartheart_hybrid_engine_v1/fusion/fusion_weights.pt"
            ),
            "fusion_calibration": sha256(
                "smartheart_hybrid_engine_v1/fusion/fusion_calibration.json"
            ),
            "safety_gate": sha256(
                "smartheart_hybrid_engine_v1/safety/safety_gate.json"
            ),
            "preprocessing": sha256(
                "smartheart_hybrid_engine_v1/preprocessing/preprocessing_config.json"
            ),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
