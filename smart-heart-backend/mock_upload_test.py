import requests
import numpy as np
import uuid
import math
from datetime import datetime, timedelta

API_URL = "http://localhost:8000/v1/sessions"

def generate_dummy_ecg(duration_sec=10, fs=125):
    """Generates a realistic sine wave with some noise to simulate an ECG signal."""
    t = np.linspace(0, duration_sec, int(fs * duration_sec))
    # Simple simulated heart beat (approx 1 Hz sin wave) + high freq noise
    clean_signal = np.sin(2 * np.pi * 1.0 * t) * 1.5 
    noise = np.random.normal(0, 0.1, len(t))
    signal = clean_signal + noise
    return signal.tolist()

import subprocess

def setup_mock_db(user_id, device_id):
    try:
        sql = f"""
        INSERT INTO roles (role_id, role_name) VALUES ('mock_role', 'Patient') ON CONFLICT DO NOTHING;
        INSERT INTO users (user_id, role_id, email, password_hash) VALUES ('{user_id}', 'mock_role', '{user_id}@test.com', 'hash') ON CONFLICT DO NOTHING;
        INSERT INTO devices (device_id, user_id) VALUES ('{device_id}', '{user_id}') ON CONFLICT DO NOTHING;
        """
        subprocess.run(["docker", "exec", "-i", "smartheart_db", "psql", "-U", "myuser", "-d", "smartheart_db", "-c", sql], check=True, capture_output=True)
    except Exception as e:
        print(f"Failed to setup mock db: {e}")

def get_base_payload():
    now = datetime.utcnow()
    user_id = str(uuid.uuid4())
    device_id = str(uuid.uuid4())
    setup_mock_db(user_id, device_id)
    return {
        "session_id": str(uuid.uuid4()),
        "device_id": device_id,
        "user_id": user_id,
        "start_time": now.isoformat() + "Z",
        "end_time": (now + timedelta(seconds=10)).isoformat() + "Z",
        "source_sampling_rate": 125,
        "mobile_sqi_score": 0.95,
        "health_note": {
            "symptom": "palpitation",
            "severity": "mild",
            "description": "Testing from mock script"
        },
        "ecg_data": generate_dummy_ecg()
    }

def print_result(case_name, response):
    print(f"=== {case_name} ===")
    print(f"Status Code: {response.status_code}")
    try:
        data = response.json()
        print(f"Response: {data}")
        print("-" * 50)
        return data
    except Exception:
        print(f"Response: {response.text}")
        print("-" * 50)
        return None

def test_case_1_valid_upload():
    payload = get_base_payload()
    response = requests.post(API_URL, json=payload)
    return print_result("CASE 1: Valid Upload (Should pass 201 Created)", response)

def test_case_6_get_analysis(session_id):
    if not session_id:
        return
    analysis_url = f"http://localhost:8000/v1/analysis/{session_id}"
    response = requests.get(analysis_url)
    print_result("CASE 6: Get Analysis (Should pass 200 OK with Fake AI Result)", response)

def test_case_2_empty_ecg():
    payload = get_base_payload()
    payload["ecg_data"] = []
    response = requests.post(API_URL, json=payload)
    print_result("CASE 2: Empty ECG (Should fail 400 Bad Request)", response)

def test_case_3_nan_ecg():
    payload = get_base_payload()
    # JSON standard does not support actual NaN floats, so we send an invalid string or 'NaN'
    # to trigger Pydantic's validation error on the backend.
    payload["ecg_data"][5] = "NaN"
    response = requests.post(API_URL, json=payload)
    print_result("CASE 3: NaN Values in ECG (Should fail 422 Unprocessable Entity - Pydantic block)", response)

def test_case_4_invalid_sqi():
    payload = get_base_payload()
    payload["mobile_sqi_score"] = 1.5 # over 1.0 limit
    response = requests.post(API_URL, json=payload)
    print_result("CASE 4: Invalid SQI > 1.0 (Should fail 422 Unprocessable Entity)", response)

def test_case_5_missing_fields():
    payload = get_base_payload()
    del payload["device_id"]
    response = requests.post(API_URL, json=payload)
    print_result("CASE 5: Missing Fields [device_id] (Should fail 422 Unprocessable Entity)", response)

if __name__ == "__main__":
    print("Starting SmartHeart Mock Upload Tests...\n")
    try:
        # Check if API is up
        requests.get("http://localhost:8000/")
    except requests.exceptions.ConnectionError:
        print("Error: API is not reachable. Please start Docker (docker compose up) first.")
        exit(1)
        
    result = test_case_1_valid_upload()
    if result and "session_id" in result:
        test_case_6_get_analysis(result["session_id"])
        
    test_case_2_empty_ecg()
    test_case_3_nan_ecg()
    test_case_4_invalid_sqi()
    test_case_5_missing_fields()
    
    print("All test cases executed. Please verify the logs and DBeaver.")
