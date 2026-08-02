import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path
import shutil

import torch

from smartheart_hybrid_engine_v1.class_contract import validate_fusion_checkpoint_manifest
from smartheart_hybrid_engine_v1.fusion.fusion_model import FusionMLP


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINES = BACKEND_ROOT / "tests" / "baselines"
ROUND1 = json.loads((BASELINES / "ai_round1_class_order.json").read_text(encoding="utf-8"))
ROUND2 = json.loads((BASELINES / "ai_round2_corrected_fusion.json").read_text(encoding="utf-8"))
CHECKPOINT = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_weights.pt"
EXPECTED_CORRECTED_HASH = "1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811"


class AiRound2CorrectedFusionTest(unittest.TestCase):
    def test_checkpoint_hash_and_manifest_provenance(self):
        self.assertEqual(hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest(), EXPECTED_CORRECTED_HASH)
        manifest = validate_fusion_checkpoint_manifest(CHECKPOINT)
        self.assertEqual(
            manifest["active_checkpoint"]["source_experiment"],
            "phase2d_corrected_holdout_fusion",
        )
        self.assertEqual(manifest["active_checkpoint"]["class_order"], ["Normal", "AF", "PVC", "PAC"])

    def test_checkpoint_strict_load_output_contract(self):
        model = FusionMLP(input_dim=20, hidden_dim=64, num_classes=4)
        state_dict = torch.load(CHECKPOINT, map_location="cpu")
        model.load_state_dict(state_dict, strict=True)
        model.eval()
        with torch.no_grad():
            output = model(torch.zeros(20, dtype=torch.float32))
        self.assertEqual(tuple(output.shape), (4,))
        self.assertTrue(bool(torch.isfinite(output).all()))

    def test_only_fusion_checkpoint_artifact_changed_from_round1(self):
        changed = {
            name
            for name, round1_hash in ROUND1["checksums_sha256"].items()
            if ROUND2["checksums_sha256"][name] != round1_hash
        }
        self.assertEqual(changed, {"fusion_checkpoint"})
        self.assertEqual(ROUND2["checksums_sha256"]["fusion_checkpoint"], EXPECTED_CORRECTED_HASH)

    def test_all_pre_fusion_values_are_identical_to_round1(self):
        self.assertEqual(set(ROUND2["fixtures"]), set(ROUND1["fixtures"]))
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
        )
        for fixture_id, round1_fixture in ROUND1["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = round1_fixture["outputs"]
                after = ROUND2["fixtures"][fixture_id]["outputs"]
                for field in unchanged_fields:
                    self.assertEqual(after[field], before[field], field)

    def test_corrected_checkpoint_changes_fusion_outputs_and_they_are_finite(self):
        for fixture_id, round1_fixture in ROUND1["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                before = round1_fixture["outputs"]
                after = ROUND2["fixtures"][fixture_id]["outputs"]
                self.assertNotEqual(after["fusion_logits"], before["fusion_logits"])
                self.assertEqual(len(after["fusion_logits"]), 4)
                self.assertTrue(all(math.isfinite(value) for value in after["fusion_logits"]))
                probabilities = after["fusion_probabilities_model_order"]
                self.assertEqual(set(probabilities), {"Normal", "AF", "PVC", "PAC"})
                self.assertTrue(all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in probabilities.values()))

    def test_manifest_validation_rejects_a_tampered_checkpoint(self):
        with tempfile.TemporaryDirectory(prefix="smartheart-fusion-contract-") as temp_dir:
            folder = Path(temp_dir)
            copied = folder / "fusion_weights.pt"
            shutil.copyfile(CHECKPOINT, copied)
            shutil.copyfile(CHECKPOINT.parent / "fusion_checkpoint_manifest.json", folder / "fusion_checkpoint_manifest.json")
            with copied.open("ab") as handle:
                handle.write(b"tampered")
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                validate_fusion_checkpoint_manifest(copied)


if __name__ == "__main__":
    unittest.main()
