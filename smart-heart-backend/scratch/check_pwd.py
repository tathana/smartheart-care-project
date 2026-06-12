import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://myuser:mypassword@localhost:5432/smartheart_db")

def check_pwd():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        print("--- Password Hashes in PostgreSQL ---")
        users = conn.execute(text("SELECT email, password_hash FROM users WHERE email IN ('pttest1@test.com', 'docter1@test.com');")).fetchall()
        for u in users:
            print(f"Email: {u[0]} | Hash: {u[1]}")

if __name__ == "__main__":
    check_pwd()
