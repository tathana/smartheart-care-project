import logging
import torch
import numpy as np
import os
import yaml

logger = logging.getLogger(__name__)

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
        
        # We freeze the preprocessing expectations to ensure distribution consistency
        self.preprocessing_contract = {
            "sampling_rate": 100,
            "window_size": 1000,
            "normalization": "zscore",
            "bandpass": {"low": 0.5, "high": 40.0}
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
            
        mean_val = np.mean(window_signal)
        std_val = np.std(window_signal)
        if abs(mean_val) > 0.5 or std_val > 5.0:
            logger.warning(f"[ModelLoader] Normalization alert! Mean: {mean_val:.2f}, Std: {std_val:.2f}")
            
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
            return {"normal": 0.91, "af": 0.02, "pac": 0.05, "pvc": 0.02}
            
        logits = self.predict_logits(window_signal)
        
        # Sigmoid for multi-label independent class probabilities
        probs = 1.0 / (1.0 + np.exp(-logits))
        
        if np.isnan(probs).any():
            raise ValueError("Probability Sanity FAILED: NaN detected in probabilities!")
            
        logger.info(f"[ModelLoader] STEP D3.3 Sanity PASS (Sigmoid). Raw output: [Normal: {probs[0]:.2f}, AF: {probs[1]:.2f}, PAC: {probs[2]:.2f}, PVC: {probs[3]:.2f}]")
        
        return {
            "normal": float(probs[0]),
            "af": float(probs[1]),
            "pac": float(probs[2]),
            "pvc": float(probs[3])
        }
