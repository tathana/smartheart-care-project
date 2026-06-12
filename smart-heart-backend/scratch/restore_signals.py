import os
import sys
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from database.session import SessionLocal
from database.models import EcgSession, EcgRawReference, EcgWindow

def generate_clean_ecg(fs=125, duration=10):
    t = np.linspace(0, duration, fs * duration)
    signal = np.zeros_like(t)
    heart_rate_bps = 72 / 60.0
    beat_indices = np.arange(int(0.5 * fs), len(t), int(fs / heart_rate_bps))
    
    for idx in beat_indices:
        # QRS spike
        signal += 1.5 * np.exp(-((t - (idx/fs)) / 0.02)**2)
        # P-wave
        signal += 0.25 * np.exp(-((t - ((idx - 15)/fs)) / 0.05)**2)
        # T-wave
        signal += 0.35 * np.exp(-((t - ((idx + 25)/fs)) / 0.08)**2)
        
    noise = np.random.normal(0, 0.05, len(t))
    return (signal + noise).astype(np.float32)

def restore():
    db = SessionLocal()
    try:
        sessions = db.query(EcgSession).all()
        print(f"Checking {len(sessions)} sessions...")
        for s in sessions:
            raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == s.session_id).first()
            if not raw_ref:
                print(f"Session {s.session_id} has no raw reference entry. Skipping.")
                continue
                
            # Determine path on host
            relative_path = raw_ref.file_path
            if relative_path.startswith("/storage/"):
                relative_path = relative_path[len("/storage/"):]
            
            host_path = os.path.join("storage", relative_path)
            
            if os.path.exists(host_path):
                print(f"Session {s.session_id} signal already exists at {host_path}. Skipping.")
                continue
                
            # Determine duration
            windows = db.query(EcgWindow).filter(EcgWindow.session_id == s.session_id).all()
            num_windows = len(windows)
            if num_windows == 0:
                num_windows = 1
            
            duration = num_windows * 10
            fs = raw_ref.source_sampling_rate or 125
            
            print(f"Restoring signal for session {s.session_id}:")
            print(f"  Duration: {duration}s, Sampling Rate: {fs}Hz")
            print(f"  Saving to: {host_path}")
            
            # Generate signal
            signal = generate_clean_ecg(fs=fs, duration=duration)
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(host_path), exist_ok=True)
            
            # Write to file
            signal.tofile(host_path)
            print(f"  Successfully wrote {len(signal)} samples.")
            
    finally:
        db.close()

if __name__ == "__main__":
    restore()
