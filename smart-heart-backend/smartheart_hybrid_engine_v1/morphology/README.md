# Morphology Reasoning Module (Phase 1b)

This module acts as a clean **beat-level evidence generator** for the SmartHeart Hybrid Engine.

## Inference Flow
1. **Detect R-peak:** Identify the R-peak in the ECG signal.
2. **Crop Beat:** Extract a 3-second window (300 timesteps at 100Hz) centered perfectly on the R-peak.
3. **Normalize:** Apply Z-score normalization to the extracted beat.
4. **Run Morphology Model:** Pass the beat through the ResNet1D model (`weights.pt`).
5. **Output Probabilities:** The model will return 3 probabilities corresponding to the output schema.

## Output Structure
The model outputs probabilities for 3 classes:
- `p_prob`: Probability of abnormal P-wave (e.g., PAC, absent in AF).
- `qrs_prob`: Probability of abnormal QRS-complex (e.g., PVC).
- `t_prob`: Probability of abnormal T-wave.

**Note:**
Signal quality estimation is currently handled separately and is not included in the current morphology model outputs. Future versions may integrate explicit signal quality estimation into the morphology reasoning branch.

## ⚠️ Important Note on Architecture
This module **MUST NOT** include any aggregation logic (e.g., max pooling over time, top-k selection, or ratio calculation). It is strictly responsible for *beat-level* abnormality detection. Aggregation over a 10s window must be handled by the downstream Hybrid Engine (e.g., Fusion MLP).
