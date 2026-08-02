import hashlib
import json
import math
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = BACKEND_ROOT / "tests" / "baselines" / "ai_baseline_81018e9.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def numeric_values(value):
    if isinstance(value, dict):
        for child in value.values():
            yield from numeric_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from numeric_values(child)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield float(value)


class AiBaselineContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    def test_baseline_file_identity(self):
        self.assertEqual(
            sha256(BASELINE_PATH),
            "b44819d618326671ebf7c2acabc586b3c1e19096e44b9f7139e7fbd60b54082b",
        )

    def test_frozen_pre_fix_artifacts(self):
        expected = {
            "rhythm_checkpoint": "9b8205335481e79e5ae3e2a15244276f9a75b261dc5f14a3d9d00da6e26d131e",
            "morphology_checkpoint": "5f0256ef0877cbeea5fa8238347aa0a00be40447499caa6dcf10b21544ff8b81",
            "fusion_checkpoint": "e20896064f83090d3c346e6697653d36801c77622cd528593df3dd91417c7609",
            "rhythm_calibration": "c4110018ae8edcf2c68abe18aef56a8914e61c0da29981836cc098f455f4cb88",
        }
        for key, value in expected.items():
            self.assertEqual(self.baseline["checksums_sha256"][key], value)

    def test_fixture_shapes_and_finite_outputs(self):
        self.assertEqual(len(self.baseline["fixtures"]), 9)
        for fixture in self.baseline["fixtures"].values():
            outputs = fixture["outputs"]
            self.assertEqual(len(outputs["morphology_vector_16d"]), 16)
            self.assertEqual(len(outputs["fusion_input_20d"]), 20)
            self.assertEqual(len(outputs["fusion_logits"]), 4)
            self.assertEqual(len(outputs["fusion_probabilities_model_order"]), 4)
            self.assertTrue(all(math.isfinite(number) for number in numeric_values(outputs)))

    def test_synthetic_safety_expectations(self):
        fixtures = self.baseline["fixtures"]
        self.assertEqual(fixtures["synthetic_clean"]["outputs"]["safety"]["decision"], "PASSED")
        self.assertIn("flatline", fixtures["synthetic_flatline"]["outputs"]["safety"]["failed_gates"])
        self.assertIn("beats_count", fixtures["synthetic_insufficient_beats"]["outputs"]["safety"]["failed_gates"])
        self.assertIn("mobile_sqi", fixtures["synthetic_low_sqi"]["outputs"]["safety"]["failed_gates"])


if __name__ == "__main__":
    unittest.main()
