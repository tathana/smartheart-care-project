"""Single-primary decision contract for the SmartHeart engineering prototype."""

from __future__ import annotations

import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path


EXPECTED_CONTRACT_VERSION = "smartheart-decision-v1.0.0"
DECISION_MODE = "single_primary_argmax_with_probability_indicators"
CLASS_ORDER = ("Normal", "AF", "PVC", "PAC")
PROBABILITY_KEYS = ("normal", "af", "pvc", "pac")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@lru_cache(maxsize=4)
def _load_contract_cached(path: str, mtime_ns: int, size: int) -> tuple[str, str]:
    del mtime_ns, size
    contract_path = Path(path)
    config = json.loads(contract_path.read_text(encoding="utf-8"))
    if config.get("contract_version") != EXPECTED_CONTRACT_VERSION:
        raise ValueError(f"Decision contract version must be {EXPECTED_CONTRACT_VERSION}")
    if config.get("decision_mode") != DECISION_MODE:
        raise ValueError("Decision mode must remain single-primary argmax")
    if config.get("class_order") != list(CLASS_ORDER):
        raise ValueError(f"Decision class order must be {list(CLASS_ORDER)}")
    if config.get("probability_source") != "session_mean_post_fusion_calibrated_probabilities":
        raise ValueError("Primary decision must use session-mean post-fusion calibrated probabilities")
    if config.get("primary_label_rule") != "argmax_with_class_order_tie_break":
        raise ValueError("Primary label rule must be deterministic argmax")
    if config.get("secondary_alerts_enabled") is not False:
        raise ValueError("Secondary probability alerts are not enabled in this prototype")
    if config.get("secondary_probability_thresholds") is not None:
        raise ValueError("Decision contract must not define unvalidated secondary thresholds")
    if config.get("multi_label_decision_enabled") is not False:
        raise ValueError("Full multi-label decision is not enabled")

    safety = config.get("safety_contract", {})
    if set(safety) != {"PASSED", "REFUSED"}:
        raise ValueError("Decision safety contract must contain PASSED and REFUSED")
    if safety["PASSED"].get("result_valid") is not True:
        raise ValueError("PASSED decisions must be valid")
    refused = safety["REFUSED"]
    required_refused = {
        "result_valid": False,
        "display_primary_label": False,
        "probability_visibility": "doctor_audit_only",
        "raw_ecg_visibility": "authorized_viewers",
        "stored_primary_label": "Unknown",
        "stored_risk_level": "Unknown",
    }
    if any(refused.get(key) != value for key, value in required_refused.items()):
        raise ValueError("REFUSED presentation/audit contract is invalid")
    return json.dumps(config, sort_keys=True), _sha256(contract_path)


class DecisionService:
    DEFAULT_CONFIG = (
        Path(__file__).resolve().parents[1]
        / "smartheart_hybrid_engine_v1"
        / "decision"
        / "decision_contract.json"
    )

    @staticmethod
    def load_contract(path: str | Path | None = None) -> tuple[dict, str]:
        contract_path = Path(path or DecisionService.DEFAULT_CONFIG).resolve()
        stat = contract_path.stat()
        serialized, digest = _load_contract_cached(
            str(contract_path), stat.st_mtime_ns, stat.st_size
        )
        return json.loads(serialized), digest

    @staticmethod
    def decide(
        calibrated_probabilities: dict[str, float],
        safety_decision: str,
        config_path: str | Path | None = None,
    ) -> dict:
        config, artifact_hash = DecisionService.load_contract(config_path)
        if set(calibrated_probabilities) != set(PROBABILITY_KEYS):
            raise ValueError(f"Decision probabilities must contain exactly {list(PROBABILITY_KEYS)}")
        probabilities = {key: float(calibrated_probabilities[key]) for key in PROBABILITY_KEYS}
        if any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for value in probabilities.values()):
            raise ValueError("Decision probabilities must be finite and within [0,1]")
        if safety_decision not in ("PASSED", "REFUSED"):
            raise ValueError("safety_decision must be PASSED or REFUSED")

        primary_key = max(PROBABILITY_KEYS, key=lambda key: probabilities[key])
        calculated_primary = CLASS_ORDER[PROBABILITY_KEYS.index(primary_key)]
        valid = safety_decision == "PASSED"
        return {
            "contract_version": config["contract_version"],
            "artifact_sha256": artifact_hash,
            "decision_mode": config["decision_mode"],
            "probability_source": config["probability_source"],
            "result_valid": valid,
            "calculated_primary_label": calculated_primary,
            "display_primary_label": calculated_primary if valid else None,
            "stored_primary_label": calculated_primary if valid else "Unknown",
            "secondary_alerts": [],
            "secondary_probability_thresholds_enabled": False,
            "multi_label_decision_enabled": False,
            "probabilities_visibility": (
                "authorized_viewers" if valid else "doctor_audit_only"
            ),
            "raw_ecg_available_to_authorized_viewers": True,
        }
