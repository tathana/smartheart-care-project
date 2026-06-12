from .base import Base
from .session import engine
from .models import *  # This imports all models so Base.metadata knows about them

def init_db():
    # ใน Phase Development หรือ Testing สามารถใช้คำสั่งข้างล่างเพื่อบังคับสร้าง Table ได้
    # แต่ใน Docker เราใช้ schema.sql ผ่าน /docker-entrypoint-initdb.d ไปแล้ว
    # Base.metadata.create_all(bind=engine)
    pass
