import requests

BASE_URL = "http://localhost:8000/v1"

def test_flow():
    # 1. Login as the patient to get the JWT token
    print("--- 1. Logging in as Patient (0987654321) ---")
    login_payload = {
        "phone": "0987654321",
        "password": "password123"
    }
    try:
        r_login = requests.post(f"{BASE_URL}/auth/login", json=login_payload)
        print(f"Login Status: {r_login.status_code}")
        print(f"Login Response: {r_login.text}")
        if r_login.status_code != 200:
            return
            
        token = r_login.json()["access_token"]
        
        # 2. Call the permission grant endpoint
        print("\n--- 2. Granting permission to docter1@test.com ---")
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        grant_payload = {
            "email": "docter1@test.com",
            "permission_type": "clinical_monitoring"
        }
        r_grant = requests.post(f"{BASE_URL}/permissions/grant", json=grant_payload, headers=headers)
        print(f"Grant Status: {r_grant.status_code}")
        print(f"Grant Response: {r_grant.text}")
        
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_flow()
