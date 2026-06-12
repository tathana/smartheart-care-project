import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://myuser:mypassword@localhost:5432/smartheart_db")

def update_email():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            # Update user email
            result = conn.execute(
                text("UPDATE users SET email = :new_email WHERE email = :old_email;"),
                {"new_email": "docter1@test.com", "old_email": "doctor1@test.com"}
            )
            # Commit connection
            conn.execute(text("COMMIT;"))
            print("Successfully updated user email in PostgreSQL from doctor1@test.com to docter1@test.com!")
        except Exception as e:
            print(f"Error updating email: {e}")

if __name__ == "__main__":
    update_email()
