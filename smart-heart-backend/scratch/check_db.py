import os
import sys
from sqlalchemy.orm import Session

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from database.session import SessionLocal
from database.models import EcgWindow

def check():
    db = SessionLocal()
    try:
        session_id = "e17fd1a8-d5d0-4fb6-a440-3d6236431e2b"
        print(f"Checking session: {session_id}")
        windows = db.query(EcgWindow).filter(EcgWindow.session_id == session_id).all()
        for idx, w in enumerate(windows):
            print(f"\nWindow {idx+1}: {w.window_id}")
            print(f"  w.rr_feature via relationship: {w.rr_feature}")
            if w.rr_feature:
                print(f"    hr_avg: {w.rr_feature.hr_avg}")
            print(f"  w.ai_analysis via relationship: {w.ai_analysis}")
            if w.ai_analysis:
                print(f"    prediction_label: {w.ai_analysis.prediction_label}")
    finally:
        db.close()

if __name__ == "__main__":
    check()
