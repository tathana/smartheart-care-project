import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from services.inference_service import InferenceService
from services.model_loader_service import ModelLoaderService
from services.preprocess_service import EXPECTED_PIPELINE_ORDER, PreprocessService


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = (
    BACKEND_ROOT
    / "smartheart_hybrid_engine_v1"
    / "preprocessing"
    / "preprocessing_config.json"
)


def waveform(samples: int, fs: int = 100) -> np.ndarray:
    t = np.arange(samples, dtype=np.float64) / fs
    return np.sin(2 * np.pi * 1.2 * t) + 0.2 * np.sin(2 * np.pi * 8.0 * t)


class AiRound7PreprocessingContractTest(unittest.TestCase):
    def setUp(self):
        self.debug_patch = patch.object(PreprocessService, "_save_debug_artifact")
        self.debug_patch.start()

    def tearDown(self):
        self.debug_patch.stop()

    def test_frozen_config_and_model_loader_share_one_contract(self):
        config, artifact_hash = PreprocessService.load_contract()
        loader = ModelLoaderService()
        self.assertEqual(config["pipeline_order"], EXPECTED_PIPELINE_ORDER)
        self.assertEqual(config["contract_version"], "smartheart-preprocessing-v1.0.0")
        self.assertEqual(loader.preprocessing_contract["version"], config["contract_version"])
        self.assertEqual(loader.preprocessing_contract["artifact_sha256"], artifact_hash)
        self.assertEqual(loader.preprocessing_contract["window_size"], 1000)
        self.assertEqual(loader.preprocessing_contract["normalization_scope"], "per_window")

    def test_multisession_windows_are_normalized_independently(self):
        first = waveform(1000) + 50.0
        second = 3.0 * waveform(1000) - 80.0
        output, audit = PreprocessService.process_with_audit(
            np.concatenate([first, second]), 100, "round7-multi"
        )
        windows = output.reshape(-1, 1000)
        self.assertEqual(output.dtype, np.float32)
        self.assertEqual(windows.shape, (2, 1000))
        for window in windows:
            self.assertAlmostEqual(float(np.mean(window)), 0.0, places=6)
            self.assertAlmostEqual(float(np.std(window)), 1.0, places=6)
            self.assertTrue(np.isfinite(window).all())
        self.assertEqual(audit["normalization_scope"], "per_window")
        self.assertEqual(audit["bandpass_application_count"], 1)

    def test_partial_final_window_is_retained_and_right_padded(self):
        output, audit = PreprocessService.process_with_audit(
            waveform(1251, fs=125), 125, "round7-tail"
        )
        self.assertEqual(output.shape, (2000,))
        self.assertEqual(audit["resampled_samples"], 1001)
        self.assertEqual(audit["window_count"], 2)
        self.assertEqual(audit["windows"][1]["valid_samples_before_padding"], 1)
        self.assertEqual(audit["windows"][1]["padded_samples"], 999)

    def test_non_finite_values_are_interpolated_without_mutating_input(self):
        source = waveform(1000)
        source[[0, 100, 500, 999]] = [np.nan, np.inf, -np.inf, np.nan]
        original = source.copy()
        output, audit = PreprocessService.process_with_audit(source, 100, "round7-finite")
        self.assertEqual(audit["non_finite_replaced"], 4)
        self.assertTrue(np.isfinite(output).all())
        self.assertTrue(np.isnan(original[0]))
        self.assertTrue(np.isposinf(original[100]))

    def test_empty_and_all_non_finite_inputs_are_safe_zero_windows(self):
        for source in (np.array([]), np.full(20, np.nan)):
            with self.subTest(size=source.size):
                output, audit = PreprocessService.process_with_audit(
                    source, 100, "round7-empty"
                )
                self.assertEqual(output.shape, (1000,))
                self.assertEqual(output.dtype, np.float32)
                self.assertTrue(np.array_equal(output, np.zeros(1000, dtype=np.float32)))
                self.assertEqual(audit["window_count"], 1)

    def test_bandpass_is_applied_once_before_window_processing(self):
        original = PreprocessService._apply_bandpass_filter
        with patch.object(
            PreprocessService,
            "_apply_bandpass_filter",
            wraps=original,
        ) as bandpass:
            PreprocessService.process(waveform(2500), 100, "round7-once")
        bandpass.assert_called_once()

    def test_window_creation_does_not_preprocess_or_pad_again(self):
        processed = PreprocessService.process(waveform(1500), 100, "round7-windowing")
        session = type("Session", (), {"start_time": __import__("datetime").datetime(2026, 8, 2)})()
        with patch.object(PreprocessService, "process", side_effect=AssertionError("duplicate")):
            windows = InferenceService._create_windows(processed, session)
        self.assertEqual(len(windows), 2)
        self.assertTrue(np.shares_memory(windows[0]["signal"], processed))
        with self.assertRaisesRegex(ValueError, "complete 1000-sample"):
            InferenceService._create_windows(np.zeros(1001, dtype=np.float32), session)

    def test_tensor_contract_rejects_wrong_dtype_non_finite_and_non_normalized(self):
        loader = ModelLoaderService()
        valid = PreprocessService.process(waveform(1000), 100, "round7-tensor")
        tensor = loader.verify_contract_and_prepare_tensor(valid)
        self.assertEqual(tuple(tensor.shape), (1, 1, 1000))
        self.assertEqual(str(tensor.dtype), "torch.float32")
        with self.assertRaisesRegex(ValueError, "Expected float32"):
            loader.verify_contract_and_prepare_tensor(valid.astype(np.float64))
        invalid = valid.copy()
        invalid[10] = np.nan
        with self.assertRaisesRegex(ValueError, "finite"):
            loader.verify_contract_and_prepare_tensor(invalid)
        with self.assertRaisesRegex(ValueError, "mean mismatch"):
            loader.verify_contract_and_prepare_tensor(np.ones(1000, dtype=np.float32))

    def test_malformed_or_reordered_contract_fails_closed(self):
        original = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        cases = []
        wrong_version = copy.deepcopy(original)
        wrong_version["contract_version"] = "unknown"
        cases.append(wrong_version)
        reordered = copy.deepcopy(original)
        reordered["pipeline_order"][0:2] = reversed(reordered["pipeline_order"][0:2])
        cases.append(reordered)
        duplicate_filter = copy.deepcopy(original)
        duplicate_filter["bandpass"]["application_count"] = 2
        cases.append(duplicate_filter)
        session_zscore = copy.deepcopy(original)
        session_zscore["normalization"]["scope"] = "session"
        cases.append(session_zscore)
        drop_tail = copy.deepcopy(original)
        drop_tail["include_partial_final_window"] = False
        cases.append(drop_tail)

        for index, malformed in enumerate(cases):
            with self.subTest(case=index), tempfile.TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "preprocessing.json"
                path.write_text(json.dumps(malformed), encoding="utf-8")
                with self.assertRaises(ValueError):
                    PreprocessService.load_contract(path)

    def test_invalid_source_rate_or_signal_dimensions_fail(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            PreprocessService.process(waveform(1000), 0)
        with self.assertRaisesRegex(ValueError, "one-dimensional"):
            PreprocessService.process(np.zeros((2, 1000)), 100)


if __name__ == "__main__":
    unittest.main()
