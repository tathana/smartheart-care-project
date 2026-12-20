import logging
import torch
import numpy as np
import os
import yaml

logger = logging.getLogger(__name__)

# Cap PyTorch's intra-op thread pool: on a single-CPU, memory-constrained
# instance (e.g. Render's free tier), each extra thread's BLAS buffers add to
# baseline RSS for no speed benefit, since there's no spare core to use.
torch.set_num_threads(1)

class ModelLoaderService:
    """
    STEP D2: AI Model Integration
    Responsible for loading PyTorch weights, handling device placement,
    managing eval mode, and performing Tensor Contract Verification BEFORE inference.
    """
    _instance = None
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.fusion_model = None
        self.config = None
        self.is_loaded = False
        
        # One versioned source of truth is shared by preprocessing and tensor validation.
        from services.preprocess_service import PreprocessService
        preprocessing_config, preprocessing_hash = PreprocessService.load_contract()
        self.preprocessing_contract = {
            "version": preprocessing_config["contract_version"],
            "artifact_sha256": preprocessing_hash,
            "sampling_rate": preprocessing_config["target_sampling_rate_hz"],
            "window_size": preprocessing_config["window_size_samples"],
            "normalization": preprocessing_config["normalization"]["method"],
            "normalization_scope": preprocessing_config["normalization"]["scope"],
            "bandpass": {
                "low": preprocessing_config["bandpass"]["low_hz"],
                "high": preprocessing_config["bandpass"]["high_hz"],
            },
        }
        
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_model(self, config_path: str, weights_path: str, fusion_weights_path: str = "smartheart_hybrid_engine_v1/fusion/fusion_weights.pt"):
        """
        Loads the PyTorch model into memory, sets to eval(), and moves to device.
        Loads both CNN-LSTM (rhythm) and FusionMLP models.
        """
        logger.info("[ModelLoader] Initializing AI Brain (Rhythm + Fusion)...")

        # A checkpoint can load successfully even when callers interpret PVC/PAC
        # in the wrong positions. Validate that semantic contract before loading.
        from smartheart_hybrid_engine_v1.class_contract import (
            validate_fusion_checkpoint_manifest,
            validate_fusion_feature_schema,
        )
        fusion_schema_path = os.path.join(os.path.dirname(fusion_weights_path), "feature_schema.json")
        validate_fusion_feature_schema(fusion_schema_path)
        fusion_manifest = validate_fusion_checkpoint_manifest(fusion_weights_path)
        logger.info(
            "[ModelLoader] Fusion provenance PASS: %s (%s)",
            fusion_manifest["active_checkpoint"]["source_experiment"],
            fusion_manifest["active_checkpoint"]["sha256"],
        )
        
        # Load Config
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                self.config = yaml.safe_load(f)
            logger.info(f"[ModelLoader] Loaded config: {self.config.get('model', {}).get('name')}")
            
        # Instantiate PyTorch CNN-LSTM class
        from smartheart_hybrid_engine_v1.cnn_lstm.cnn_lstm_model import CNN_LSTM
        
        num_classes = self.config.get("model", {}).get("params", {}).get("num_classes", 4)
        hidden_dim = self.config.get("model", {}).get("params", {}).get("hidden_dim", 128)
        num_layers = self.config.get("model", {}).get("params", {}).get("num_layers", 1)
        bidirectional = self.config.get("model", {}).get("params", {}).get("bidirectional", True)
        
        self.model = CNN_LSTM(
            num_classes=num_classes,
            hidden_dim=hidden_dim,
            num_layers=num_layers,
            bidirectional=bidirectional
        ).to(self.device)
        
        # Load CNN-LSTM weights
        if os.path.exists(weights_path):
            logger.info(f"[ModelLoader] STEP D3.1: Dry Load Test from {weights_path} to {self.device}")
            try:
                state_dict = torch.load(weights_path, map_location=self.device)
                self.model.load_state_dict(state_dict, strict=True)
                self.model.eval() # CRITICAL: disable dropout/batchnorm for inference
                logger.info("[ModelLoader] Rhythm weights dry load SUCCESS (strict=True passed perfectly!)")
            except Exception as e:
                logger.error(f"[ModelLoader] Rhythm weights load FAILED: {e}")
                raise e
        else:
            logger.error(f"[ModelLoader] Rhythm weights file not found at {weights_path}")
            raise FileNotFoundError(f"Rhythm weights file not found at {weights_path}")

        # Instantiate & Load FusionMLP
        from smartheart_hybrid_engine_v1.fusion.fusion_model import FusionMLP
        self.fusion_model = FusionMLP(input_dim=20, hidden_dim=64, num_classes=4).to(self.device)
        
        if os.path.exists(fusion_weights_path):
            logger.info(f"[ModelLoader] Loading Fusion weights from {fusion_weights_path} to {self.device}")
            try:
                fusion_state_dict = torch.load(fusion_weights_path, map_location=self.device)
                self.fusion_model.load_state_dict(fusion_state_dict, strict=True)
                self.fusion_model.eval()
                logger.info("[ModelLoader] Fusion weights load SUCCESS (strict=True passed perfectly!)")
            except Exception as e:
                logger.error(f"[ModelLoader] Fusion weights load FAILED: {e}")
                raise e
        else:
            logger.error(f"[ModelLoader] Fusion weights file not found at {fusion_weights_path}")
            raise FileNotFoundError(f"Fusion weights file not found at {fusion_weights_path}")

        # Validate both calibration artifacts against the exact checkpoints at
        # startup so a bad deployment fails before accepting inference work.
        from smartheart_hybrid_engine_v1.calibration_contract import (
            load_fusion_temperatures,
            load_rhythm_temperatures,
        )
        rhythm_calibration_path = os.path.join(os.path.dirname(weights_path), "calibration.json")
        fusion_calibration_path = os.path.join(
            os.path.dirname(fusion_weights_path), "fusion_calibration.json"
        )
        _, rhythm_calibration = load_rhythm_temperatures(
            rhythm_calibration_path, weights_path
        )
        _, fusion_calibration = load_fusion_temperatures(
            fusion_calibration_path, fusion_weights_path
        )
        logger.info(
            "[ModelLoader] Calibration provenance PASS: rhythm=%s, fusion=%s",
            rhythm_calibration["method"],
            fusion_calibration["method"],
        )

        self.is_loaded = True
        logger.info("[ModelLoader] AI Brain (Rhythm + Fusion) fully operational.")

    def verify_contract_and_prepare_tensor(self, window_signal: np.ndarray) -> torch.Tensor:
        """
        STEP D2.5: Tensor Contract Verification.
        """
        logger.info("[ModelLoader] Verifying Tensor Contract...")
        
        if not isinstance(window_signal, np.ndarray):
            raise TypeError(f"Expected numpy array, got {type(window_signal)}")
            
        expected_len = self.preprocessing_contract["window_size"]
        if window_signal.shape != (expected_len,):
            raise ValueError(f"Shape mismatch! Expected ({expected_len},), got {window_signal.shape}")
            
        if not np.issubdtype(window_signal.dtype, np.floating):
            raise ValueError(f"Dtype mismatch! Expected float, got {window_signal.dtype}")
        if window_signal.dtype != np.float32:
            raise ValueError(f"Dtype mismatch! Expected float32, got {window_signal.dtype}")
        if not np.isfinite(window_signal).all():
            raise ValueError("Tensor contract requires finite window values")
            
        mean_val = np.mean(window_signal)
        std_val = np.std(window_signal)
        if abs(mean_val) > 1e-5:
            raise ValueError(f"Per-window Z-score mean mismatch: {mean_val}")
        if not (np.isclose(std_val, 1.0, atol=1e-5) or np.isclose(std_val, 0.0)):
            raise ValueError(f"Per-window Z-score std mismatch: {std_val}")
            
        tensor = torch.tensor(window_signal, dtype=torch.float32)
        tensor = tensor.unsqueeze(0).unsqueeze(0) # (1, 1, 1000)
        tensor = tensor.to(self.device)
        
        logger.info(f"[ModelLoader] Tensor Contract PASS. Shape: {tuple(tensor.shape)}, dtype: {tensor.dtype}")
        return tensor

    def predict_logits(self, window_signal: np.ndarray) -> np.ndarray:
        """
        Verify tensor contract and execute rhythm model to get raw logits.
        """
        tensor = self.verify_contract_and_prepare_tensor(window_signal)
        
        if not self.is_loaded or self.model is None:
            raise RuntimeError("[ModelLoader] Rhythm model not fully loaded!")
            
        with torch.no_grad():
            logits = self.model(tensor) # (1, 4)
            if logits.shape != (1, 4):
                raise ValueError(f"Output shape mismatch! Expected (1, 4), got {logits.shape}")
            return logits.cpu().numpy()[0]

    def predict(self, window_signal: np.ndarray) -> dict:
        """
        STEP D3.2 & D3.3: End-to-end rhythm model prediction returning raw Sigmoid probabilities.
        """
        if not self.is_loaded:
            logger.warning("[ModelLoader] Model not fully loaded. Returning fake prob.")
            return {"normal": 0.91, "af": 0.02, "pvc": 0.05, "pac": 0.02}
            
        logits = self.predict_logits(window_signal)
        
        # Sigmoid for multi-label independent class probabilities
        probs = 1.0 / (1.0 + np.exp(-logits))
        
        if np.isnan(probs).any():
            raise ValueError("Probability Sanity FAILED: NaN detected in probabilities!")
            
        from smartheart_hybrid_engine_v1.class_contract import CLASS_LABELS, probability_dict

        mapped = probability_dict(probs)
        formatted = ", ".join(
            f"{label}: {mapped[key]:.2f}"
            for label, key in zip(CLASS_LABELS, ("normal", "af", "pvc", "pac"))
        )
        logger.info(f"[ModelLoader] STEP D3.3 Sanity PASS (Sigmoid). Raw output: [{formatted}]")
        return mapped
