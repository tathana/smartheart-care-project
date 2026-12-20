import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Use environment variable or fallback to local test DB URL
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://myuser:mypassword@localhost:5432/smartheart_db")

# Force the psycopg2 driver explicitly: newer SQLAlchemy versions default an
# unqualified "postgresql://" URL to the psycopg (v3) driver, which isn't installed.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
