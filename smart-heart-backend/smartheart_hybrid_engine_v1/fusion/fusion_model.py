import torch
import torch.nn as nn

class FusionMLP(nn.Module):
    """
    3-Stage Hybrid ECG Prediction late fusion MLP.
    Fuses 4 rhythm probabilities (calibrated) with 16 morphology features.
    """
    def __init__(self, input_dim=20, hidden_dim=64, num_classes=4):
        super(FusionMLP, self).__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, num_classes)
        )
        
    def forward(self, x):
        # Handle 1D input by unsqueezing to 2D for BatchNorm1d if batch size is 1 during inference
        is_single = len(x.shape) == 1
        if is_single:
            x = x.unsqueeze(0)
            
        # BatchNorm1d requires training=False or more than 1 sample to calculate batch stats if training.
        # During inference (eval mode), it uses running statistics so it works with batch size 1.
        out = self.net(x)
        
        if is_single:
            out = out.squeeze(0)
        return out
