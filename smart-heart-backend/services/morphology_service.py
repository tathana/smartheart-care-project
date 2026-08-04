import logging
import torch
import numpy as np
import os
import json

logger = logging.getLogger(__name__)

class MorphologyService:
    """
    STEP D3 & D4: Morphology Model Execution & Feature Aggregation (Beat-Level Morphology Analyzer)
    Extracts individual beats (300 samples: [-100, +200] around R-peak),
    normalizes via Z-score, runs inference on ResNet1D_Morph, and aggregates features.
    """
    _instance = None

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.is_loaded = False
        self.thresholds = {"P_THR": 0.90, "QRS_THR": 0.775, "T_THR": 0.775}
        
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_model(self, base_dir: str = "smartheart_hybrid_engine_v1/morphology"):
        logger.info("[MorphologyService] Loading Beat-Level Morphology Analyzer (ResNet1D_Morph)...")
        weights_path = os.path.join(base_dir, "weights.pt")
        thresholds_path = os.path.join(base_dir, "thresholds_phase1b.json")
        
        if os.path.exists(thresholds_path):
            with open(thresholds_path, "r") as f:
                self.thresholds = json.load(f)
                
        from smartheart_hybrid_engine_v1.morphology.morphology_model import ResNet1D_Morph
        self.model = ResNet1D_Morph(in_channels=1, num_classes=3).to(self.device)
        
        if os.path.exists(weights_path):
            logger.info(f"[MorphologyService] Loading morphology weights from {weights_path}")
            try:
                state_dict = torch.load(weights_path, map_location=self.device)
                self.model.load_state_dict(state_dict, strict=True)
                self.model.eval()
                self.is_loaded = True
                logger.info("[MorphologyService] Beat-Level Morphology Analyzer dry load SUCCESS (strict=True passed perfectly!)")
            except Exception as e:
                logger.error(f"[MorphologyService] Failed to load morphology weights: {e}")
                raise e
        else:
            # Fail closed: without real weights the analyzer would fabricate
            # morphology/stability and silently satisfy the stability safety gate.
            logger.error(f"[MorphologyService] Weights file not found at {weights_path}!")
            raise FileNotFoundError(f"Morphology weights not found at {weights_path}")

    def extract_and_analyze_beats(self, signal: np.ndarray, rpeaks: list, session_id: str) -> dict:
        logger.info(f"[MorphologyService] Analyzing {len(rpeaks)} beats for morphology abnormalities...")
        
        if not self.is_loaded:
            # Fail closed rather than fabricate a high stability that would bypass
            # the morphology safety gate.
            logger.error("[MorphologyService] Model not loaded; refusing to fabricate morphology features.")
            raise RuntimeError("Morphology model is not loaded")
            
        beat_length = 300
        pre_r = 100
        post_r = 200
        total_len = len(signal)
        
        beat_tensors = []
        
        for r in rpeaks:
            start_idx = r - pre_r
            end_idx = r + post_r
            
            # Slice with bounds protection and zero-padding if needed
            if start_idx < 0 or end_idx > total_len:
                slice_raw = np.zeros(beat_length, dtype=np.float32)
                valid_start = max(0, start_idx)
                valid_end = min(total_len, end_idx)
                slice_data = signal[valid_start:valid_end]
                
                insert_start = max(0, -start_idx)
                insert_end = insert_start + len(slice_data)
                slice_raw[insert_start:insert_end] = slice_data
            else:
                slice_raw = signal[start_idx:end_idx].copy()
                
            # Z-score normalization per beat
            std_val = np.std(slice_raw)
            if std_val > 1e-6:
                slice_norm = (slice_raw - np.mean(slice_raw)) / std_val
            else:
                slice_norm = slice_raw - np.mean(slice_raw)
                
            beat_tensors.append(slice_norm)
            
        if not beat_tensors:
            return {"p_abn_max": 0.0, "qrs_abn_ratio": 0.0, "t_abn_max": 0.0, "morphology_stability": 1.0, "beats_indices": []}
            
        # Batch inference
        batch_tensor = torch.tensor(np.array(beat_tensors, dtype=np.float32)).unsqueeze(1).to(self.device) # (N, 1, 300)
        
        with torch.no_grad():
            logits = self.model(batch_tensor) # (N, 3)
            # Sigmoid for multi-label independent wave abnormality probabilities
            probs = torch.sigmoid(logits).cpu().numpy() # (N, 3)
            
        # Save intermediate artifacts
        debug_dir = "artifacts/debug"
        os.makedirs(debug_dir, exist_ok=True)
        try:
            np.save(os.path.join(debug_dir, f"{session_id}_morphology_probs.npy"), probs)
        except Exception as e:
            logger.warning(f"[MorphologyService] Failed to save morphology probs artifact: {e}")
            
        # STEP D4: Feature Aggregation
        p_probs = probs[:, 0]
        qrs_probs = probs[:, 1]
        t_probs = probs[:, 2]
        
        p_abn_max = float(np.max(p_probs))
        t_abn_max = float(np.max(t_probs))
        
        qrs_thr = self.thresholds.get("QRS_THR", 0.775)
        qrs_abn_count = int(np.sum(qrs_probs > qrs_thr))
        qrs_abn_ratio = float(qrs_abn_count / len(rpeaks)) if len(rpeaks) > 0 else 0.0
        
        # Stability metric: how uniform the beat probabilities are across time
        stability = float(1.0 - np.std(qrs_probs))
        stability = max(0.0, min(1.0, stability))
        
        logger.info(f"[MorphologyService] Aggregation PASS -> p_max: {p_abn_max:.2f}, qrs_ratio: {qrs_abn_ratio:.2f}, t_max: {t_abn_max:.2f}, stability: {stability:.2f}")
        
        return {
            "p_abn_max": p_abn_max,
            "qrs_abn_ratio": qrs_abn_ratio,
            "t_abn_max": t_abn_max,
            "morphology_stability": stability,
            "beats_indices": rpeaks,
            "per_beat_probs": probs.tolist()
        }
