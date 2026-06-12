import urllib.request
import json

url = "http://localhost:8000/v1/analysis/e17fd1a8-d5d0-4fb6-a440-3d6236431e2b"
try:
    with urllib.request.urlopen(url) as response:
        html = response.read()
        data = json.loads(html)
        print("API Response structure:")
        print("Keys in response:", data.keys())
        print("\nWindow details count:", len(data.get("window_details", [])))
        if data.get("window_details"):
            w1 = data["window_details"][0]
            print("\nFirst Window details:")
            print(json.dumps(w1, indent=2))
except Exception as e:
    print("Error querying API:", e)
