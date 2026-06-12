import hashlib
from passlib.hash import bcrypt

def test_pwds():
    hash_pttest1 = "$2b$12$8oJLEq/5homnr/LljrzY1ugvCwFboN/N2Spktn8YzoNY.A36LQeT2"
    hash_docter1 = "$2b$12$MlBnU5./KC54TjAVpLf0j.JRLPDt4xGmb2eITiJ6xlxWVLpKx6Nm6"
    
    candidates = ["password123", "password", "pttest1", "docter1", "doctor1", "123456", "1234567"]
    
    print("Testing pttest1 candidates:")
    for c in candidates:
        sha_hex = hashlib.sha256(c.encode("utf-8")).hexdigest()
        if bcrypt.verify(sha_hex, hash_pttest1):
            print(f"MATCH found for pttest1: {c}")
            break
        # Also try raw candidate
        if bcrypt.verify(c, hash_pttest1):
            print(f"MATCH found (raw) for pttest1: {c}")
            break
            
    print("\nTesting docter1 candidates:")
    for c in candidates:
        sha_hex = hashlib.sha256(c.encode("utf-8")).hexdigest()
        if bcrypt.verify(sha_hex, hash_docter1):
            print(f"MATCH found for docter1: {c}")
            break
        if bcrypt.verify(c, hash_docter1):
            print(f"MATCH found (raw) for docter1: {c}")
            break

if __name__ == "__main__":
    test_pwds()
