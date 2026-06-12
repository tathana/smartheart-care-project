import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from database.session import SessionLocal
from database.models import EcgSession, EcgRawReference

def list_all():
    db = SessionLocal()
    try:
        sessions = db.query(EcgSession).all()
        print(f"Total sessions: {len(sessions)}")
        for s in sessions:
            print(f"\nSession: {s.session_id}")
            print(f"  Status: {s.status}")
            print(f"  Start: {s.start_time}")
            raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == s.session_id).first()
            if raw_ref:
                print(f"  File: {raw_ref.file_path}")
                # check inside container
                # Note: relative to host we check by replacing /storage with storage
                host_path = raw_ref.file_path
                if host_path.startswith("/storage/"):
                    host_path = "storage/" + host_path[len("/storage/"):]
                print(f"  File exists on host: {os.path.exists(host_path)}")
            else:
                print("  No raw reference found!")
    finally:
        db.close()

if __name__ == "__main__":
    list_all()
