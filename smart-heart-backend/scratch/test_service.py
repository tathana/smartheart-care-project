import os
import sys
import json

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from database.session import SessionLocal
from services.analysis_service import AnalysisService

def test():
    db = SessionLocal()
    try:
        session_id = "e17fd1a8-d5d0-4fb6-a440-3d6236431e2b"
        response = AnalysisService.get_analysis_by_session_id(db, session_id)
        print("Pydantic response window_details[0]:")
        w0 = response.window_details[0]
        print("w0 object representation:", repr(w0))
        print("w0 rr_feature type:", type(w0.rr_feature), repr(w0.rr_feature))
        print("w0 ai_analysis type:", type(w0.ai_analysis), repr(w0.ai_analysis))
        
        # Serialize to dict/json
        # Under Pydantic v2:
        if hasattr(response, "model_dump"):
            dumped = response.model_dump()
        else:
            dumped = response.dict()
            
        print("\nSerialized window_details[0] dict:")
        print(json.dumps(dumped["window_details"][0], indent=2, default=str))
    finally:
        db.close()

if __name__ == "__main__":
    test()
