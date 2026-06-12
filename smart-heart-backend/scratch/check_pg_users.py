import os
import sys
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://myuser:mypassword@localhost:5432/smartheart_db")

def check_pg():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        print("--- Registered Users in PostgreSQL ---")
        users = conn.execute(text("SELECT user_id, full_name, email, phone, role_id FROM users;")).fetchall()
        for u in users:
            print(f"ID: {u[0]} | Name: {u[1]} | Email: {u[2]} | Phone: {u[3]} | Role: {u[4]}")
            
        print("\n--- Active Permissions in PostgreSQL ---")
        perms = conn.execute(text("SELECT permission_id, owner_user_id, viewer_user_id, permission_type FROM access_permissions;")).fetchall()
        for p in perms:
            print(f"PermID: {p[0]} | Owner ID: {p[1]} | Viewer ID: {p[2]} | Type: {p[3]}")

if __name__ == "__main__":
    check_pg()
