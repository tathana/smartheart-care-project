import numpy as np
import pandas as pd
import json

class MorphologyAggregator:
    """
    Production-grade morphology feature aggregator.
    Transforms beat-level probabilities into window-level feature vectors.
    """
    def __init__(self, threshold_path: str):
        # Load thresholds
        with open(threshold_path, 'r', encoding='utf-8') as f:
            thresholds = json.load(f)
        
        self.p_thr = thresholds.get('p_threshold', 0.8)
        self.qrs_thr = thresholds.get('qrs_threshold', 0.95)
        self.t_thr = thresholds.get('t_threshold', 0.95)
        
        # Lock feature order to ensure deployment consistency
        self.feature_schema = [
            'num_beats', 
            'p_max', 'p_mean', 'p_top3_mean', 'p_abnormal_count', 'p_abnormal_ratio',
            'qrs_max', 'qrs_mean', 'qrs_top3_mean', 'qrs_abnormal_count', 'qrs_abnormal_ratio',
            't_max', 't_mean', 't_top3_mean', 't_abnormal_count', 't_abnormal_ratio'
        ]

    def aggregate_window(self, window_beats_df: pd.DataFrame) -> dict:
        """
        Aggregates beats falling within a 10s window.
        Returns a dictionary matching the feature_schema.
        """
        features = {'num_beats': len(window_beats_df)}
        
        # Default initialization (Neutral state)
        for c in ['p', 'qrs', 't']:
            features.update({
                f'{c}_max': 0.5, 
                f'{c}_mean': 0.5, 
                f'{c}_top3_mean': 0.5, 
                f'{c}_abnormal_count': 0,
                f'{c}_abnormal_ratio': 0.0
            })
            
        if window_beats_df.empty:
            return features
            
        for c, thr in zip(['p', 'qrs', 't'], [self.p_thr, self.qrs_thr, self.t_thr]):
            probs = window_beats_df[f"{c}_prob"].values
            
            features[f"{c}_max"] = np.max(probs)
            features[f"{c}_mean"] = np.mean(probs)
            features[f"{c}_abnormal_count"] = int(np.sum(probs > thr))
            
            # Top-k pooling
            top_k = sorted(probs, reverse=True)[:3]
            features[f"{c}_top3_mean"] = np.mean(top_k)
            
            # Density ratio
            features[f"{c}_abnormal_ratio"] = features[f"{c}_abnormal_count"] / features['num_beats']
            
        return features
        
    def get_ordered_feature_vector(self, aggregated_dict: dict) -> np.ndarray:
        """Returns the features as a strict numpy array for the model"""
        return np.array([aggregated_dict[f] for f in self.feature_schema], dtype=np.float32)
