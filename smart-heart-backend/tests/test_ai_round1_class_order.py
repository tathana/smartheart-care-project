import json
import unittest
from pathlib import Path


BASELINES = Path(__file__).resolve().parent / "baselines"
ROUND0 = json.loads((BASELINES / "ai_baseline_81018e9.json").read_text(encoding="utf-8"))
ROUND1 = json.loads((BASELINES / "ai_round1_class_order.json").read_text(encoding="utf-8"))


class AiRound1ClassOrderRegressionTest(unittest.TestCase):
    def test_model_and_configuration_artifacts_are_unchanged(self):
        self.assertEqual(ROUND1["checksums_sha256"], ROUND0["checksums_sha256"])

    def test_fixture_coverage_is_unchanged(self):
        self.assertEqual(set(ROUND1["fixtures"]), set(ROUND0["fixtures"]))

    def test_rhythm_semantics_are_corrected_without_changing_normal_or_af(self):
        for fixture_id, round0_fixture in ROUND0["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                old = round0_fixture["outputs"]["rhythm_probabilities_by_current_backend_keys"]
                new = ROUND1["fixtures"][fixture_id]["outputs"][
                    "rhythm_probabilities_by_current_backend_keys"
                ]
                self.assertEqual(new["normal"], old["normal"])
                self.assertEqual(new["af"], old["af"])
                self.assertEqual(new["pvc"], old["pac"])
                self.assertEqual(new["pac"], old["pvc"])

    def test_fusion_input_uses_corrected_canonical_prefix(self):
        for fixture_id, fixture in ROUND1["fixtures"].items():
            with self.subTest(fixture=fixture_id):
                output = fixture["outputs"]
                calibrated = output["rhythm_calibrated_by_current_backend_keys"]
                self.assertEqual(
                    output["fusion_input_20d"][:4],
                    [
                        calibrated["normal_cal"],
                        calibrated["af_cal"],
                        calibrated["pvc_cal"],
                        calibrated["pac_cal"],
                    ],
                )


if __name__ == "__main__":
    unittest.main()
