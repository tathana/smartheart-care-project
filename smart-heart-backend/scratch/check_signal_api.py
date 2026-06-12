import urllib.request
import json

session_id = "e17fd1a8-d5d0-4fb6-a440-3d6236431e2b"
url = f"http://localhost:8000/v1/sessions/{session_id}/signal"
try:
    with urllib.request.urlopen(url) as response:
        html = response.read()
        data = json.loads(html)
        print("API Response structure:")
        print("Keys in response:", data.keys())
        print("Signal points count:", len(data.get("signal", [])))
        print("R-peaks count:", len(data.get("r_peaks", [])))
        print("Window boundaries count:", len(data.get("window_boundaries", [])))
except Exception as e:
    print("Error querying API:", e)
    if hasattr(e, 'read'):
        print("Detail:", e.read().decode())
