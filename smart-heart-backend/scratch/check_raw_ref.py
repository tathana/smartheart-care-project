import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from database.session import SessionLocal
from database.models import EcgRawReference

def check():
    db = SessionLocal()
    try:
        session_id = "e17fd1a8-d5d0-4fb6-a440-3d6236431e2b"
        raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == session_id).first()
        if raw_ref:
            print("EcgRawReference fields:")
            print(f"  raw_reference_id: {raw_ref.raw_reference_id}")
            print(f"  file_path: {raw_ref.file_path}")
            print(f"  source_sampling_rate: {raw_ref.source_sampling_rate}")
            print(f"  checksum: {raw_ref.checksum}")
            
            # Check if file exists
            # Note: inside container the workspace is at /app, and on host it is at d:/Capstone Project/smart-heart-backend
            print(f"\nChecking path locally (host): {raw_ref.file_path}")
            print(f"  Exists on host: {os.path.exists(raw_ref.file_path)}")
        else:
            print("No EcgRawReference found!")
    finally:
        db.close()

if __name__ == "__main__":
    check()
