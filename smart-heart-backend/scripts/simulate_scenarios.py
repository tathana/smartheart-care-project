import requests
import numpy as np
import uuid
import os
import subprocess
from datetime import datetime, timedelta

API_URL = "http://localhost:8000/v1/sessions"

def setup_mock_db(user_id, device_id):
    try:
        sql = f"""
        INSERT INTO roles (role_id, role_name) VALUES ('mock_role', 'Patient') ON CONFLICT DO NOTHING;
        INSERT INTO users (user_id, role_id, email, password_hash) VALUES ('{user_id}', 'mock_role', '{user_id}@test.com', 'hash') ON CONFLICT DO NOTHING;
        INSERT INTO devices (device_id, user_id) VALUES ('{device_id}', '{user_id}') ON CONFLICT DO NOTHING;
        """
        # Run command natively on Windows using psql directly or docker if PostgreSQL is in docker
        # Try docker command first, fallback to native psql
        cmd = ["docker", "exec", "-i", "smartheart_db", "psql", "-U", "myuser", "-d", "smartheart_db", "-c", sql]
        subprocess.run(cmd, check=True, capture_output=True)
    except Exception:
        # Fallback to native psql command if not in docker
        try:
            os.environ["PGPASSWORD"] = "mypassword"
            subprocess.run(["psql", "-U", "myuser", "-h", "localhost", "-d", "smartheart_db", "-c", sql], check=True, capture_output=True)
        except Exception as e:
            print(f"[DB Setup Warning] Database initialization skipped (assuming mock user already exists): {e}")

def create_payload(session_id, user_id, device_id, ecg_data, sqi_score):
    now = datetime.utcnow()
    return {
        "session_id": session_id,
        "device_id": device_id,
        "user_id": user_id,
        "start_time": now.isoformat() + "Z",
        "end_time": (now + timedelta(seconds=10)).isoformat() + "Z",
        "source_sampling_rate": 125,
        "mobile_sqi_score": sqi_score,
        "health_note": {
            "symptom": "none",
            "severity": "none",
            "description": "Simulation Test Run"
        },
        "ecg_data": ecg_data
    }

# --- Signal Generators ---

def generate_clean_ecg(fs=125, duration=10):
    t = np.linspace(0, duration, fs * duration)
    # Simulate a heartbeat waveform: QRS complex using thin gaussians + P/T wave using wider gaussians
    # 72 BPM -> period = 125 / 1.2 Hz = ~104 samples per beat. Let's place QRS complexes at regular intervals.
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
        
    # Add minimal white noise
    noise = np.random.normal(0, 0.05, len(t))
    return (signal + noise).tolist()

def generate_noisy_ecg(fs=125, duration=10):
    t = np.linspace(0, duration, fs * duration)
    # Clean ECG base
    signal = np.array(generate_clean_ecg(fs, duration))
    # Massive high-frequency noise + motion artifact baseline wander
    high_freq_noise = np.random.normal(0, 1.2, len(t))
    baseline_wander = 2.0 * np.sin(2 * np.pi * 0.2 * t)
    return (signal + high_freq_noise + baseline_wander).tolist()

def generate_flatline_ecg(fs=125, duration=10):
    # Almost dead silence (low-amplitude noise)
    return np.random.normal(0, 0.02, fs * duration).tolist()

def generate_low_stability_ecg(fs=125, duration=10):
    # Alternates between clean and massive artifact sections (unstable electrodes)
    signal = np.array(generate_clean_ecg(fs, duration))
    # Add burst noise in the middle 3-7 seconds
    burst = np.zeros(len(signal))
    burst[3 * fs : 7 * fs] = np.random.normal(0, 2.5, 4 * fs)
    return (signal + burst).tolist()

def generate_high_uncertainty_ecg(fs=125, duration=10):
    t = np.linspace(0, duration, fs * duration)
    # Random structured waveform that confuses the classifier (doesn't look like sinus rhythm nor clear AF)
    weird_signal = np.sin(2 * np.pi * 4.0 * t) * 0.5 + np.sin(2 * np.pi * 1.5 * t) * 0.8
    noise = np.random.normal(0, 0.2, len(t))
    return (weird_signal + noise).tolist()

# --- Run Scenarios ---

def run_scenarios():
    print("=" * 60)
    print("SMARTHEART CLINICAL DEMO SCENARIO VALIDATION RUN")
    print("=" * 60)
    
    # Check if API is running
    try:
        requests.get("http://localhost:8000/")
    except requests.exceptions.ConnectionError:
        print("[-] Error: Backend server is not running on http://localhost:8000. Please start uvicorn first.")
        return

    user_id = "test_user_uuid_val_001"
    device_id = "test_device_uuid_val_001"
    setup_mock_db(user_id, device_id)

    cases = [
        {"name": "CASE A: Normal Clean ECG", "sqi": 0.95, "data": generate_clean_ecg()},
        {"name": "CASE B: Motion Artifact (Noisy)", "sqi": 0.40, "data": generate_noisy_ecg()},
        {"name": "CASE C: Flatline (Disconnected)", "sqi": 0.20, "data": generate_flatline_ecg()},
        {"name": "CASE D: Low Stability (Electrode Drop)", "sqi": 0.50, "data": generate_low_stability_ecg()},
        {"name": "CASE E: High Uncertainty / Confusing wave", "sqi": 0.95, "data": generate_high_uncertainty_ecg()}
    ]

    report_lines = [
        "# 🏥 SmartHeart Clinical Hardening Validation & Scenarios Report",
        f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "This report aggregates the execution results of the 5 distinct clinical safety scenarios uploaded end-to-end to the FastAPI backend.",
        "",
        "| Scenario Name | Mobile SQI | API Status | Refusal Gating Result | Final Label | Risk Level | Replay Visual |",
        "|---|---|---|---|---|---|---|",
    ]

    for case in cases:
        session_id = str(uuid.uuid4())
        print(f"\n[+] Executing: {case['name']}...")
        payload = create_payload(session_id, user_id, device_id, case["data"], case["sqi"])
        
        response = requests.post(API_URL, json=payload)
        status_code = response.status_code
        
        print(f"    - API Response Code: {status_code}")
        
        if status_code in (200, 201):
            # Fetch backend clinical analysis
            analysis_url = f"http://localhost:8000/v1/analysis/{session_id}"
            analysis_resp = requests.get(analysis_url)
            analysis_data = analysis_resp.json()
            
            summary_data = analysis_data.get("summary", {})
            label = summary_data.get("prediction_label", "UNKNOWN")
            risk = summary_data.get("risk_level", "UNKNOWN")
            rec = summary_data.get("recommendation", "")
            
            print(f"    - Final Aggregation: {label} (Risk: {risk})")
            print(f"    - Recommendation: {rec}")
            
            # Generate visual debug plot
            print(f"    - Generating visual plot...")
            subprocess.run(["python", "scripts/visualize_session.py", session_id], capture_output=True)
            
            visual_link = f"[Plot](file:///d:/Capstone%20Project/smart-heart-backend/storage/visuals/{session_id}.png)"
            refusal_result = "REFUSED" if label.lower() == "unknown" else "PASSED"
            
            report_lines.append(
                f"| {case['name']} | {case['sqi']:.2f} | {status_code} | {refusal_result} | {label} | {risk} | {visual_link} |"
            )
        else:
            print(f"    - API Error: {response.text}")
            report_lines.append(
                f"| {case['name']} | {case['sqi']:.2f} | {status_code} | BLOCKED | - | - | - |"
            )

    # Save validation report markdown
    os.makedirs("artifacts", exist_ok=True)
    report_path = "artifacts/validation_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
        
    print("\n" + "=" * 60)
    print(f"[+] Completed! Markdown validation report created at: {report_path}")
    print("=" * 60)

if __name__ == "__main__":
    run_scenarios()
