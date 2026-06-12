"""
SmartHeart Backend - Database Initialization Script
Inserts required seed data (default user + device) if not already present.
Run this ONCE after `docker-compose up` to prepare the database.
"""
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

from database.session import SessionLocal
from database.models import Role, User, Device

SEED_ROLE_ID = "role_patient"
SEED_USER_ID = "11111111-1111-1111-1111-111111111111"
SEED_DEVICE_ID = "22222222-2222-2222-2222-222222222222"

def seed_database():
    db = SessionLocal()
    try:
        print("[Seed] Checking existing data...")

        # 1. Create default role
        role = db.query(Role).filter(Role.role_id == SEED_ROLE_ID).first()
        if not role:
            role = Role(role_id=SEED_ROLE_ID, role_name="Patient")
            db.add(role)
            print("[Seed] Created role: Patient")
        else:
            print("[Seed] Role already exists, skipping.")

        # 2. Create default user
        user = db.query(User).filter(User.user_id == SEED_USER_ID).first()
        if not user:
            user = User(
                user_id=SEED_USER_ID,
                role_id=SEED_ROLE_ID,
                full_name="SmartHeart Test Patient",
                email="patient@smartheart.local",
                password_hash="$2b$12$placeholder_hash_not_for_login",
                gender="Unknown",
            )
            db.add(user)
            print(f"[Seed] Created default user: {SEED_USER_ID}")
        else:
            print("[Seed] User already exists, skipping.")

        # 3. Create default device
        device = db.query(Device).filter(Device.device_id == SEED_DEVICE_ID).first()
        if not device:
            device = Device(
                device_id=SEED_DEVICE_ID,
                user_id=SEED_USER_ID,
                device_serial="MOVESENSE-DEFAULT-001",
                model="Movesense Medical"
            )
            db.add(device)
            print(f"[Seed] Created default device: {SEED_DEVICE_ID}")
        else:
            print("[Seed] Device already exists, skipping.")

        db.commit()
        print("[Seed] ✅ Database seed completed successfully!")

    except Exception as e:
        db.rollback()
        print(f"[Seed] ❌ Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
