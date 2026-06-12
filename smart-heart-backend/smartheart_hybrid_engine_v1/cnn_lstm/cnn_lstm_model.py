import torch
import torch.nn as nn
import torch.nn.functional as F

class CNN_LSTM(nn.Module):
    """
    Hybrid CNN + LSTM: CNN extracts features, LSTM reasons over time.
    Standardized for 10s ECG windows (1000 samples @ 100Hz).
    """
    def __init__(self, num_classes=4, hidden_dim=128, num_layers=1, bidirectional=True):
        super(CNN_LSTM, self).__init__()
        self.conv_feat = nn.Sequential(
            nn.Conv1d(1, 64, kernel_size=15, padding=7),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.MaxPool1d(4),
            nn.Conv1d(64, 128, kernel_size=7, padding=3),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.MaxPool1d(4)
        )
        # Input to LSTM: 1000 / 4 / 4 = 62 steps, 128 features
        self.lstm = nn.LSTM(128, hidden_dim, num_layers=num_layers, batch_first=True, bidirectional=bidirectional)
        
        direction_factor = 2 if bidirectional else 1
        self.fc = nn.Linear(hidden_dim * direction_factor, num_classes)

    def forward(self, x):
        # x is expected to be (batch, channels, length) -> (1, 1, 1000)
        x = self.conv_feat(x) # -> (batch, 128, 62)
        x = x.transpose(1, 2) # -> (batch, 62, 128)
        out, _ = self.lstm(x) # -> (batch, 62, hidden_dim * direction_factor)
        out = self.fc(out[:, -1, :]) # Take the last step for classification -> (batch, num_classes)
        return out
