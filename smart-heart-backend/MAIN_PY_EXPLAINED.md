# `main.py` — อธิบายโค้ดแบบประกบตัวต่อตัว (บรรทัดต่อบรรทัด)

> เอกสารนี้อธิบาย **ทุกบรรทัด** ของ `main.py` (536 บรรทัด)
> อ่านจบแล้วต้องเขียนไฟล์นี้ขึ้นมาใหม่เองได้ และตอบคำถามกรรมการได้ว่า "บรรทัดนี้มีไว้ทำไม"
>
> รูปแบบ: แสดงโค้ดจริงเป็นบล็อก → ตามด้วยคำอธิบายทีละบรรทัด → ปิดท้ายด้วย "ทำไมต้องเขียนแบบนี้"

---

## สารบัญ

- [ส่วนที่ 0: FastAPI 101 — 6 แนวคิดที่ต้องเข้าใจก่อน](#ส่วนที่-0-fastapi-101--6-แนวคิดที่ต้องเข้าใจก่อน)
- [ส่วนที่ 1: บรรทัด 1–19 — Imports](#ส่วนที่-1-บรรทัด-119--imports)
- [ส่วนที่ 2: บรรทัด 21–30 — Logging และ ENVIRONMENT](#ส่วนที่-2-บรรทัด-2130--logging-และ-environment)
- [ส่วนที่ 3: บรรทัด 32–62 — สร้าง app และตั้งค่า CORS](#ส่วนที่-3-บรรทัด-3262--สร้าง-app-และตั้งค่า-cors)
- [ส่วนที่ 4: บรรทัด 64–171 — auto_seed_database()](#ส่วนที่-4-บรรทัด-64171--auto_seed_database)
- [ส่วนที่ 5: บรรทัด 174–176 — Health Check](#ส่วนที่-5-บรรทัด-174176--health-check)
- [ส่วนที่ 6: บรรทัด 179–191 — Authentication (3 endpoints)](#ส่วนที่-6-บรรทัด-179191--authentication-3-endpoints)
- [ส่วนที่ 7: บรรทัด 194–285 — Permissions (3 endpoints)](#ส่วนที่-7-บรรทัด-194285--permissions-3-endpoints)
- [ส่วนที่ 8: บรรทัด 288–347 — รายชื่อผู้ป่วย](#ส่วนที่-8-บรรทัด-288347--รายชื่อผู้ป่วย)
- [ส่วนที่ 9: บรรทัด 352–377 — อัปโหลด ECG](#ส่วนที่-9-บรรทัด-352377--อัปโหลด-ecg)
- [ส่วนที่ 10: บรรทัด 380–398 — สถิติ Dashboard](#ส่วนที่-10-บรรทัด-380398--สถิติ-dashboard)
- [ส่วนที่ 11: บรรทัด 401–453 — รายการเซสชัน](#ส่วนที่-11-บรรทัด-401453--รายการเซสชัน)
- [ส่วนที่ 12: บรรทัด 456–470 — สถานะประมวลผล + การแจ้งเตือน](#ส่วนที่-12-บรรทัด-456470--สถานะประมวลผล--การแจ้งเตือน)
- [ส่วนที่ 13: บรรทัด 473–521 — สัญญาณดิบ + ผลระดับ beat](#ส่วนที่-13-บรรทัด-473521--สัญญาณดิบ--ผลระดับ-beat)
- [ส่วนที่ 14: บรรทัด 524–535 — ผลวิเคราะห์ AI ฉบับเต็ม](#ส่วนที่-14-บรรทัด-524535--ผลวิเคราะห์-ai-ฉบับเต็ม)
- [ส่วนที่ 15: แพตเทิร์นที่ใช้ซ้ำ — สรุปเพื่อเขียนใหม่เอง](#ส่วนที่-15-แพตเทิร์นที่ใช้ซ้ำ--สรุปเพื่อเขียนใหม่เอง)
- [ส่วนที่ 16: จุดที่ควรรู้ว่ายังไม่สมบูรณ์](#ส่วนที่-16-จุดที่ควรรู้ว่ายังไม่สมบูรณ์)

---

## ส่วนที่ 0: FastAPI 101 — 6 แนวคิดที่ต้องเข้าใจก่อน

ถ้าเข้าใจ 6 ข้อนี้ ที่เหลือในไฟล์จะเป็นการทำซ้ำแพตเทิร์นเดิมทั้งหมด

### 0.1 Decorator (ตัวประดับ) — `@app.get(...)`

**Decorator** คือสัญลักษณ์ `@` ที่วางไว้เหนือฟังก์ชัน แปลว่า "เอาฟังก์ชันข้างล่างไปลงทะเบียนกับสิ่งนี้"

```python
@app.get("/v1/patients")     # ← decorator: ลงทะเบียนว่า URL นี้ให้เรียกฟังก์ชันข้างล่าง
def list_patients():         # ← ฟังก์ชันจริง
    ...
```

อ่านว่า: *"เมื่อมีคนส่งคำขอแบบ GET มาที่ `/v1/patients` ให้รันฟังก์ชัน `list_patients`"*

เราไม่เคยเรียก `list_patients()` เองเลย — FastAPI เรียกให้ ตัวเราแค่ **ลงทะเบียนไว้**
รูปแบบนี้เรียกว่า **Inversion of Control** (การกลับด้านการควบคุม) คือเฟรมเวิร์กเป็นคนคุมจังหวะ ไม่ใช่โค้ดเรา

### 0.2 HTTP Method — `get` กับ `post` ต่างกันยังไง

| Method | ใช้เมื่อ | มีผลเปลี่ยนข้อมูลไหม | ส่งข้อมูลยังไง |
|---|---|---|---|
| `GET` | **ขอดู** ข้อมูล | ไม่ | ผ่าน URL (`?user_id=xxx`) |
| `POST` | **ส่ง/สร้าง** ข้อมูล | ใช่ | ผ่าน **body** (ก้อน JSON แนบมากับคำขอ) |

ในไฟล์นี้: `GET` 11 ตัว, `POST` 5 ตัว — ตรงตามหลัก คือทุกอย่างที่เปลี่ยนข้อมูล (สมัคร, ล็อกอิน, ให้สิทธิ์, ยกเลิกสิทธิ์, อัปโหลด) เป็น `POST` หมด

### 0.3 Dependency Injection — `Depends(...)` ★ สำคัญที่สุด

**Dependency Injection (DI)** แปลตรงตัวว่า "การฉีดสิ่งที่ต้องพึ่งพาเข้ามา"
หมายถึง: แทนที่ฟังก์ชันจะไป**หา**ของที่ต้องใช้เอง เราให้เฟรมเวิร์ก**เตรียมมาเสิร์ฟถึงที่**

**ถ้าไม่มี DI** ต้องเขียนซ้ำแบบนี้ในทุก endpoint:
```python
def list_patients():
    db = SessionLocal()                    # เปิด DB เอง
    token = request.headers.get("Authorization")
    user = decode_and_verify(token)        # ตรวจ token เอง
    if not user: raise HTTPException(401)
    try:
        ...งานจริง...
    finally:
        db.close()                         # ปิด DB เอง (ลืมเมื่อไหร่ = ระบบล่ม)
```

**เมื่อมี DI** เหลือแค่นี้:
```python
def list_patients(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ...งานจริง...        # db พร้อมใช้ + current_user ผ่านการตรวจแล้ว
```

FastAPI อ่านลายเซ็นฟังก์ชัน เห็น `Depends(get_db)` → ไปเรียก `get_db()` ให้ก่อน → เอาผลลัพธ์ยัดใส่พารามิเตอร์ `db`
ถ้า dependency โยน error (เช่น token ไม่ผ่าน) ฟังก์ชันหลักจะ **ไม่ถูกเรียกเลย** — เป็นด่านกรองอัตโนมัติ

**`get_db` ทำงานยังไง** (จาก `database/session.py`):
```python
def get_db():
    db = SessionLocal()
    try:
        yield db          # ← ส่ง db ออกไปให้ endpoint ใช้ แล้ว "หยุดรอ" ตรงนี้
    finally:
        db.close()        # ← พอ endpoint ทำงานเสร็จ (หรือ error) ค่อยกลับมารันบรรทัดนี้
```
คำว่า `yield` (ไม่ใช่ `return`) ทำให้ฟังก์ชันหยุดค้างไว้กลางทางได้ FastAPI จะกลับมารัน `finally` ให้เสมอ
→ **การันตีว่าการเชื่อมต่อ DB ถูกปิดทุกครั้ง แม้เกิด error** ซึ่งเป็นเรื่องสำคัญมาก เพราะ connection มีจำกัด

### 0.4 Type Hint — `request: RegisterRequest`

เครื่องหมาย `:` หลังชื่อพารามิเตอร์คือการบอกชนิดข้อมูล ปกติใน Python เป็นแค่คำใบ้เฉย ๆ
แต่ **FastAPI ใช้มันทำงานจริง** โดยดูว่าชนิดนั้นเป็นอะไร แล้วตัดสินใจว่าจะหาค่าจากไหน:

| เขียนว่า | FastAPI ตีความว่า | หาค่าจาก |
|---|---|---|
| `session_id: str` และ URL มี `{session_id}` | **Path parameter** | ส่วนหนึ่งของ URL |
| `user_id: Optional[str] = None` | **Query parameter** | ท้าย URL `?user_id=xxx` |
| `request: RegisterRequest` (เป็น Pydantic model) | **Request body** | JSON ที่แนบมา |
| `db: Session = Depends(...)` | **Dependency** | เรียกฟังก์ชันที่ระบุ |

### 0.5 `response_model=...` — สัญญาขาออก

```python
@app.get("/v1/auth/me", response_model=UserMeResponse)
```
บอกว่า "ข้อมูลที่ตอบกลับต้องมีหน้าตาตาม `UserMeResponse`" FastAPI จะ:
1. **กรองฟิลด์ส่วนเกินทิ้ง** — สำคัญมากด้านความปลอดภัย เช่นคืน object `User` ที่มี `password_hash` อยู่ข้างใน แต่ `UserMeResponse` ไม่ได้ประกาศฟิลด์นั้น → **รหัสผ่านที่แฮชแล้วจะไม่หลุดออกไป**
2. แปลงชนิดข้อมูลให้ถูก (เช่น `datetime` → ข้อความ ISO)
3. เอาไปสร้างเอกสาร API อัตโนมัติ

### 0.6 เอกสาร API อัตโนมัติ + `tags`

FastAPI สร้างหน้าเว็บทดสอบ API ให้ฟรีที่ `http://localhost:8000/docs` (มาตรฐานชื่อ **Swagger UI**)
พารามิเตอร์ `tags=["Auth"]` คือการจัดกลุ่มในหน้านั้น ให้ endpoint ที่เกี่ยวข้องกันอยู่ด้วยกัน

> 💡 **เคล็ดลับตอนสอบ:** ถ้ากรรมการอยากเห็น API ให้เปิด `/docs` แล้วกดทดสอบสด ๆ ได้เลย ไม่ต้องเตรียม Postman

---

## ส่วนที่ 1: บรรทัด 1–19 — Imports

```python
1   import logging
2   import os
3   import uuid
4   from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks
5   from sqlalchemy.orm import Session
6   from database.session import get_db
7   from schemas.upload_schema import SessionUploadRequest, SessionUploadResponse
8   from schemas.analysis_schema import AIAnalysisResponse
9   from services.upload_service import UploadService
10  from services.analysis_service import AnalysisService
11
12  # Import auth schemas and services
13  from schemas.auth_schema import RegisterRequest, LoginRequest, TokenResponse, UserMeResponse, PatientListItem
14  from schemas.common_schema import BaseResponse
15  from services.auth_service import AuthService
16  from services.security import get_current_user, RoleChecker
17  from services.permission_service import PermissionService
18  from database.models import User, AccessPermission, Alert, EcgSession
19  from schemas.alert_schema import AlertListSchema, ProcessingStatusSchema
```

### กลุ่ม A — ไลบรารีมาตรฐานของ Python (บรรทัด 1–3)

| บรรทัด | โมดูล | ใช้ทำอะไรในไฟล์นี้ |
|---|---|---|
| 1 | `logging` | ระบบบันทึก log มาตรฐาน — ดีกว่า `print()` เพราะแยกระดับความสำคัญได้ (INFO/WARNING/ERROR), ใส่เวลาให้อัตโนมัติ, และปิด/เปิดตามสภาพแวดล้อมได้ |
| 2 | `os` | อ่าน **environment variable** (ค่าตั้งค่าจากภายนอกโปรแกรม) ผ่าน `os.getenv()` |
| 3 | `uuid` | สร้างรหัสสุ่มที่ไม่ซ้ำกัน ใช้ตอนตั้ง `permission_id` ในบรรทัด 248 |

> **UUID (Universally Unique Identifier)** = รหัส 128 บิต สุ่มขึ้นมาแล้วโอกาสซ้ำต่ำมากจนถือว่าไม่ซ้ำ
> ข้อดีเทียบกับเลข auto-increment (1, 2, 3...): เดาไม่ได้ (คนอื่นเดา id ผู้ป่วยคนถัดไปไม่ได้) และสร้างจากฝั่งไหนก็ได้โดยไม่ต้องถาม DB ว่าเลขล่าสุดคืออะไร

### กลุ่ม B — FastAPI (บรรทัด 4)

| ชื่อ | คืออะไร |
|---|---|
| `FastAPI` | คลาสหลัก ใช้สร้าง `app` (บรรทัด 34) |
| `Depends` | ตัวประกาศ dependency (ดูข้อ 0.3) |
| `HTTPException` | ข้อผิดพลาดที่แปลงเป็นคำตอบ HTTP ให้ผู้ใช้ ไม่ใช่ error ที่ทำให้เซิร์ฟเวอร์ล่ม |
| `status` | ค่าคงที่ของรหัสสถานะ HTTP เช่น `status.HTTP_403_FORBIDDEN` (= 403) — เขียนแบบนี้อ่านเข้าใจกว่าใส่ตัวเลขดิบ |
| `BackgroundTasks` | ตัวจัดคิวงานที่จะรัน **หลัง** ตอบผู้ใช้ไปแล้ว (ใช้ในบรรทัด 353) |

**รหัสสถานะ HTTP ที่ใช้ในไฟล์นี้ — ต้องอธิบายได้ทุกตัว:**

| รหัส | ชื่อ | แปลว่า | ใช้ตรงไหน |
|---|---|---|---|
| 200 | OK | สำเร็จ | ค่าเริ่มต้นของ `GET` |
| 201 | Created | สร้างของใหม่สำเร็จ | สมัครสมาชิก (บรรทัด 181), อัปโหลด (บรรทัด 352) |
| 400 | Bad Request | ลูกค้าส่งข้อมูลผิด | บรรทัด 371 |
| 401 | Unauthorized | **ไม่รู้ว่าคุณเป็นใคร** (ไม่มี token / token เสีย) | ใน `get_current_user` |
| 403 | Forbidden | **รู้ว่าคุณเป็นใคร แต่คุณไม่มีสิทธิ์** | บรรทัด 389, 395, 406, 413, 460, 483, 499, 531 |
| 404 | Not Found | ไม่เจอสิ่งที่ขอ | บรรทัด 230, 268, 279 |
| 422 | Unprocessable Entity | รูปแบบข้อมูลไม่ตรง schema | FastAPI สร้างเองอัตโนมัติ |
| 500 | Internal Server Error | ระบบเราพัง | บรรทัด 374, 377 |

> ⚠️ **401 vs 403 เป็นคำถามคลาสสิก:** 401 = "ยังไม่ได้แสดงตัว" / 403 = "แสดงตัวแล้ว แต่ห้ามเข้า"

### กลุ่ม C — ฐานข้อมูล (บรรทัด 5–6, 18)

- บรรทัด 5: `Session` จาก SQLAlchemy = "การสนทนาหนึ่งครั้งกับฐานข้อมูล" ใช้เป็น type hint
- บรรทัด 6: `get_db` = ฟังก์ชันที่เปิด/ปิด session ให้อัตโนมัติ (ดูข้อ 0.3)
- บรรทัด 18: **นำเข้าตาราง 4 ตัวที่ `main.py` query ตรง ๆ** — `User`, `AccessPermission`, `Alert`, `EcgSession`

> ⚠️ ข้อสังเกตเชิงสถาปัตยกรรม: การที่ `main.py` query DB ตรง ๆ ได้ แปลว่าชั้น API แอบข้ามชั้น service ไปคุยกับชั้น data โดยตรง ซึ่งขัดหลัก 3 ชั้นเล็กน้อย โค้ดที่สะอาดกว่าควรย้ายไปเป็น `PermissionService.list_for_owner(db, user)` ฯลฯ — **จุดนี้เตรียมตอบไว้ได้ ถ้ากรรมการถามว่า "จะปรับปรุงอะไรต่อ"**

### กลุ่ม D — Schemas และ Services (บรรทัด 7–10, 13–17, 19)

สังเกตแพตเทิร์นการนำเข้า: `schemas.*` = แบบฟอร์ม, `services.*` = ตรรกะ
บรรทัด 16 นำเข้า `RoleChecker` มาแต่ **ไม่ได้ถูกใช้เลยในไฟล์นี้** (โค้ดค้างจากตอนออกแบบ) — ปกติควรลบทิ้ง

### 💡 ทำไม import กระจัดกระจาย?

สังเกตว่ามี `import` โผล่กลางไฟล์อีกหลายจุด: บรรทัด 32, 196–197, 288–289, 383, 418, 462, 469, 485, 501
เป็น 2 กรณีคนละเหตุผล:

1. **Import กลางไฟล์ระดับโมดูล** (32, 196–197, 288–289) — เกิดจากการเขียนเพิ่มทีหลังแล้วไม่ได้ย้ายขึ้นข้างบน **เป็นสไตล์ที่ไม่ดี** ควรรวมไว้บนสุด (มาตรฐาน PEP 8)
2. **Import ในฟังก์ชัน** (383, 418, 462, 469, 485, 501) — อันนี้ **ตั้งใจ** เพราะ:
   - **หลีกเลี่ยง circular import** (การนำเข้าวนกัน: A ต้องการ B, B ต้องการ A → พังทั้งคู่) การเลื่อนไปนำเข้าตอนฟังก์ชันถูกเรียก แก้ปัญหานี้ได้
   - **สตาร์ตเซิร์ฟเวอร์เร็วขึ้น** — โมดูลหนัก ๆ (ที่ลากเอา torch/numpy มาด้วย) จะโหลดก็ต่อเมื่อมีคนเรียกใช้จริง

---

## ส่วนที่ 2: บรรทัด 21–30 — Logging และ ENVIRONMENT

```python
21  # Configure logging
22  logging.basicConfig(
23      level=logging.INFO,
24      format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
25  )
26  logger = logging.getLogger(__name__)
27
28  # Deployment environment: "production" enables fail-closed security behaviour
29  # (no seed data, JWT_SECRET required). Defaults to development.
30  ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
```

### บรรทัด 22–25: ตั้งค่าระบบ log

| บรรทัด | อธิบาย |
|---|---|
| 23 | `level=logging.INFO` = แสดง log ตั้งแต่ระดับ INFO ขึ้นไป |
| 24 | กำหนดรูปแบบข้อความ |

**ระดับของ log เรียงจากเบาไปหนัก:**
```
DEBUG  →  INFO  →  WARNING  →  ERROR  →  CRITICAL
รายละเอียด   เหตุการณ์ปกติ   น่าสงสัย    ผิดพลาด    ระบบล่ม
ยิบย่อย      ที่อยากรู้      แต่ไปต่อได้
     └── ถูกซ่อน ────┘└─────── แสดง (เพราะตั้ง level=INFO) ──────┘
```

**รหัสในสตริงรูปแบบ:**

| รหัส | แทนค่า | ตัวอย่างผลลัพธ์ |
|---|---|---|
| `%(asctime)s` | เวลา | `2026-08-16 10:30:45,123` |
| `%(levelname)s` | ระดับ | `INFO` |
| `%(name)s` | ชื่อ logger | `main` |
| `%(message)s` | ข้อความ | `Received upload request...` |

ผลลัพธ์จริง:
```
2026-08-16 10:30:45,123 [INFO] main - Received upload request for session: abc-123
```

### บรรทัด 26: `logger = logging.getLogger(__name__)`

`__name__` เป็นตัวแปรพิเศษของ Python = ชื่อโมดูลปัจจุบัน (ที่นี่คือ `"main"`)

**ทำไมต้องสร้าง logger แยกต่อไฟล์ ไม่ใช้ `logging.info()` ตรง ๆ?**
เพราะทุกไฟล์เขียนแบบเดียวกัน (`services/inference_service.py` ก็ได้ logger ชื่อ `services.inference_service`)
ทำให้เวลาอ่าน log รู้ทันทีว่า**ข้อความนี้มาจากไฟล์ไหน** และปรับระดับ log แยกรายไฟล์ได้ทีหลัง

### บรรทัด 30: `ENVIRONMENT` — สวิตช์ปลอดภัยของทั้งระบบ

```python
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
```

แกะทีละส่วน:

| ส่วน | ทำอะไร |
|---|---|
| `os.getenv("ENVIRONMENT", "development")` | อ่านตัวแปรสภาพแวดล้อมชื่อ `ENVIRONMENT`; **ถ้าไม่มี ให้ใช้ `"development"`** |
| `.strip()` | ตัดช่องว่างหน้า-หลังทิ้ง (กันกรณีตั้งค่าเป็น `" production "` เผลอมีเว้นวรรค) |
| `.lower()` | แปลงเป็นตัวพิมพ์เล็ก (`"PRODUCTION"` → `"production"`) |

**`.strip().lower()` คือการเขียนโค้ดเชิงป้องกัน (defensive programming)** — คนตั้งค่าอาจพิมพ์ผิดรูปแบบ เราทำให้ทนทานไว้ก่อน

**ค่านี้ควบคุมพฤติกรรมความปลอดภัย 2 อย่าง:**

| พฤติกรรม | development | production |
|---|---|---|
| ใส่ข้อมูลตัวอย่าง (seed) | ✅ ใส่ | ❌ ไม่ใส่ |
| ต้องตั้ง `JWT_SECRET` ไหม | ไม่ต้อง (มีค่าสำรอง) | **ต้อง ไม่งั้นไม่ยอมสตาร์ต** |

> **Fail-closed** (ล้มแบบปิด) = หลักการออกแบบความปลอดภัย: เมื่อไม่แน่ใจ ให้**ปฏิเสธ**ไว้ก่อน
> ตรงข้ามคือ **fail-open** (เมื่อไม่แน่ใจให้ผ่าน) ซึ่งอันตราย
> ที่นี่ถ้าลืมตั้ง `JWT_SECRET` บนเซิร์ฟเวอร์จริง ระบบจะ**ไม่ยอมเปิดเลย** ดีกว่าเปิดแล้วใช้กุญแจที่ทุกคนบน GitHub รู้

---

## ส่วนที่ 3: บรรทัด 32–62 — สร้าง app และตั้งค่า CORS

```python
32  from fastapi.middleware.cors import CORSMiddleware
33
34  app = FastAPI(
35      title="SmartHeart Backend API",
36      description="Core backend orchestrator for SmartHeart Clinical ECG Reasoning Framework",
37      version="1.0.0"
38  )
```

### บรรทัด 34–38: สร้างแอปพลิเคชัน

`app` คือ **ตัวแอปทั้งก้อน** — ทุก endpoint จะไปลงทะเบียนกับตัวแปรนี้
ชื่อ `app` สำคัญ เพราะคำสั่งรันใน Dockerfile คือ:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```
`main:app` อ่านว่า *"ในไฟล์ `main.py` ให้หาตัวแปรชื่อ `app`"* — ถ้าเปลี่ยนชื่อตัวแปร ต้องแก้คำสั่งนี้ด้วย

> **Uvicorn** = **ASGI server** (Asynchronous Server Gateway Interface) คือโปรแกรมที่คอยรับคำขอ HTTP จริง ๆ จากเครือข่าย แล้วส่งต่อให้ FastAPI
> เปรียบเทียบ: **Uvicorn = พนักงานรับโทรศัพท์** / **FastAPI = ระบบจัดสายไปยังแผนกที่ถูกต้อง**

พารามิเตอร์ 3 ตัว (`title`, `description`, `version`) ไม่มีผลต่อการทำงาน — ใช้แสดงบนหน้า `/docs` เท่านั้น

### บรรทัด 44–54: กำหนดรายชื่อโดเมนที่อนุญาต

```python
44  _allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "").strip()
45  if _allowed_origins_env:
46      ALLOWED_ORIGINS = [o.strip() for o in _allowed_origins_env.split(",") if o.strip()]
47  else:
48      # Development default: local dashboard dev servers only.
49      ALLOWED_ORIGINS = [
50          "http://localhost:5173",
51          "http://127.0.0.1:5173",
52          "http://localhost:3000",
53          "http://127.0.0.1:3000",
54      ]
```

| บรรทัด | อธิบาย |
|---|---|
| 44 | อ่านค่า `ALLOWED_ORIGINS` จาก environment; ถ้าไม่มีได้สตริงว่าง |
| 45 | สตริงว่างใน Python ถือเป็น "เท็จ" → `if` นี้แปลว่า "ถ้ามีการตั้งค่ามาจริง" |
| 46 | แยกด้วยเครื่องหมายจุลภาค แล้วตัดช่องว่างทีละตัว |
| 49–54 | ไม่ได้ตั้งค่า → ใช้ค่าเริ่มต้นสำหรับเครื่องพัฒนา |

**แกะบรรทัด 46 ทีละขั้น** (เทคนิคชื่อ **list comprehension** = การสร้างลิสต์ในบรรทัดเดียว):
```python
"http://a.com, http://b.com"
    .split(",")        →  ["http://a.com", " http://b.com"]      # แยกด้วยจุลภาค
    for o in ...       →  วนทีละตัว
    o.strip()          →  ["http://a.com", "http://b.com"]       # ตัดช่องว่างหน้า-หลัง
    if o.strip()       →  ตัดตัวที่เป็นค่าว่างทิ้ง (กันกรณีพิมพ์ ",," ติดกัน)
```

**ทำไม `localhost` กับ `127.0.0.1` ต้องใส่ทั้งคู่ ทั้งที่หมายถึงเครื่องเดียวกัน?**
เพราะเบราว์เซอร์เทียบ origin แบบ **ตรงตัวอักษร** — `http://localhost:5173` กับ `http://127.0.0.1:5173` ถือเป็นคนละ origin
ส่วน `5173` คือ port ของ **Vite** (เครื่องมือพัฒนาเว็บ) และ `3000` ของ React/Next.js

### บรรทัด 56–62: ติดตั้ง CORS Middleware

```python
56  app.add_middleware(
57      CORSMiddleware,
58      allow_origins=ALLOWED_ORIGINS,
59      allow_credentials=True,
60      allow_methods=["*"],
61      allow_headers=["*"],
62  )
```

> **Middleware** = โค้ดที่แทรกอยู่ "ระหว่างทาง" ของทุกคำขอ ทำงานทั้งขาเข้าและขาออก
> ```
> คำขอเข้า → [Middleware] → endpoint → [Middleware] → คำตอบออก
> ```
> เปรียบเหมือน **ยามหน้าตึก** — ทุกคนที่เข้า-ออกต้องผ่าน โดยที่แต่ละห้องไม่ต้องมียามของตัวเอง

**CORS คืออะไร อธิบายให้เห็นภาพ:**

เบราว์เซอร์มีกฎความปลอดภัยชื่อ **Same-Origin Policy** = *"เว็บจากโดเมน A ห้ามอ่านข้อมูลจากโดเมน B"*
กฎนี้มีไว้กันกรณี: คุณเปิดเว็บธนาคารค้างไว้ แล้วเผลอเปิดเว็บอันตรายอีกแท็บ — ถ้าไม่มีกฎนี้ เว็บอันตรายจะยิงคำขอไปที่ธนาคารโดยใช้ cookie ของคุณได้เลย

แต่ระบบเราจำเป็นต้องข้ามโดเมนจริง ๆ (Dashboard อยู่คนละที่กับ API) จึงต้องให้ backend **ประกาศอนุญาตอย่างชัดเจน** ผ่าน CORS

| พารามิเตอร์ | ความหมาย | ระดับความเสี่ยง |
|---|---|---|
| `allow_origins=ALLOWED_ORIGINS` | เฉพาะโดเมนในลิสต์เท่านั้น | ✅ ปลอดภัย (ถ้าเป็น `["*"]` = เปิดให้ทุกเว็บในโลก อันตรายมาก) |
| `allow_credentials=True` | ให้ส่ง cookie / Authorization header ข้ามโดเมนได้ | ⚠️ ต้องใช้คู่กับ allow-list เสมอ |
| `allow_methods=["*"]` | อนุญาตทุก method (GET, POST, ...) | ยอมรับได้ |
| `allow_headers=["*"]` | อนุญาตทุก header | ยอมรับได้ |

> 📌 **กฎเหล็กที่ควรรู้:** ตามข้อกำหนดของ CORS **`allow_credentials=True` ใช้ร่วมกับ `allow_origins=["*"]` ไม่ได้** เบราว์เซอร์จะบล็อกทันที ดังนั้นการมี allow-list ที่นี่ไม่ใช่แค่ "ดี" แต่ "จำเป็น"

> 📌 **จุดที่คอมเมนต์บรรทัด 42–43 อธิบายไว้:** แอปมือถือเป็น native client **ไม่ส่ง Origin header** → CORS ไม่มีผลกับแอปมือถือเลย การเข้มงวดตรงนี้จึงกระทบเฉพาะเว็บ Dashboard ซึ่งเป็นสิ่งที่เราต้องการพอดี

---

## ส่วนที่ 4: บรรทัด 64–171 — `auto_seed_database()`

ฟังก์ชันที่ยาวที่สุดในไฟล์ (108 บรรทัด) ทำหน้าที่ **ใส่ข้อมูลตัวอย่างตอนเปิดเซิร์ฟเวอร์**

### 4.1 บรรทัด 64: Startup Event

```python
64  @app.on_event("startup")
65  def auto_seed_database():
```

`@app.on_event("startup")` = "รันฟังก์ชันนี้**หนึ่งครั้ง** ตอนเซิร์ฟเวอร์เริ่มทำงาน ก่อนรับคำขอแรก"

> ⚠️ **จุดที่ควรรู้:** `on_event` ถูกประกาศเป็น **deprecated** (เลิกใช้ในอนาคต) ในเวอร์ชันใหม่ของ FastAPI
> วิธีที่แนะนำปัจจุบันคือ **lifespan context manager**:
> ```python
> from contextlib import asynccontextmanager
>
> @asynccontextmanager
> async def lifespan(app: FastAPI):
>     auto_seed_database()   # โค้ดก่อนเปิดรับคำขอ
>     yield
>     # โค้ดตอนปิดเซิร์ฟเวอร์ วางตรงนี้
>
> app = FastAPI(lifespan=lifespan)
> ```
> ตอนนี้ยังใช้ `on_event` ได้ปกติ แต่ถ้ากรรมการถาม "รู้ไหมว่ามีวิธีใหม่" ตอบได้จะดูดีมาก

### 4.2 บรรทัด 73–79: ด่านตรวจก่อนใส่ข้อมูล ★

```python
73      seed_enabled = (
74          os.getenv("SEED_DEV_DATA", "").strip().lower() == "true"
75          or ENVIRONMENT != "production"
76      )
77      if not seed_enabled:
78          logger.info("[Startup] Seeding disabled (ENVIRONMENT=production and SEED_DEV_DATA not set).")
79          return
```

ตรรกะ: จะใส่ข้อมูลตัวอย่างก็ต่อเมื่อ **(ตั้ง `SEED_DEV_DATA=true` ชัดเจน) หรือ (ไม่ใช่ production)**

ตารางความจริง:

| ENVIRONMENT | SEED_DEV_DATA | ใส่ข้อมูลตัวอย่าง? |
|---|---|---|
| development | (ไม่ตั้ง) | ✅ ใช่ |
| development | true | ✅ ใช่ |
| **production** | **(ไม่ตั้ง)** | ❌ **ไม่** ← กรณีที่ป้องกัน |
| production | true | ✅ ใช่ (ต้องตั้งใจตั้งเองเท่านั้น) |

**ทำไมเรื่องนี้สำคัญมาก?**
บรรทัด 97 สร้างบัญชี 3 ตัวด้วยรหัสผ่าน `"password123"` และอีเมลที่เดาได้ (`doctor@smartheart.local`)
ถ้าโค้ดนี้รันบนเซิร์ฟเวอร์จริง = **ใครก็ตามที่อ่านซอร์สโค้ดจะล็อกอินเป็นหมอในระบบจริงได้ทันที**
ด่านนี้จึงเป็นการปิดช่องโหว่ระดับวิกฤต

> 💬 **ประโยคที่ใช้ตอบกรรมการได้:** "โค้ดชุดนี้ออกแบบให้ปลอดภัยโดยค่าเริ่มต้น (secure by default) — ข้อมูลทดสอบมีอยู่เพื่อความสะดวกในการพัฒนา แต่ถูกล็อกไม่ให้หลุดขึ้น production โดยอัตโนมัติ ต้องตั้งใจเปิดเองเท่านั้นถึงจะทำงาน"

### 4.3 บรรทัด 81–84: เปิดการเชื่อมต่อ DB แบบเอง

```python
81      from database.session import SessionLocal
82      from database.models import Role, User, Device, AccessPermission
83      from services.security import get_password_hash
84      db = SessionLocal()
```

**ทำไมตรงนี้ไม่ใช้ `Depends(get_db)` เหมือน endpoint อื่น?**
เพราะ `Depends` ทำงานได้เฉพาะกับ endpoint ที่รับคำขอ HTTP เข้ามา แต่ฟังก์ชันนี้ไม่ใช่ endpoint — มันถูก FastAPI เรียกตอนสตาร์ต ไม่มีคำขอเข้ามาให้ inject
จึงต้อง **เปิด session เอง (บรรทัด 84) และปิดเอง (บรรทัด 171)**

### 4.4 บรรทัด 85–95: โครงสร้าง try/except/finally + ใส่ Role

```python
85      try:
86          # Seed Roles
87          roles = [
88              ("role_patient", "Patient"),
89              ("role_doctor", "Doctor"),
90              ("role_caregiver", "Caregiver")
91          ]
92          for role_id, role_name in roles:
93              if not db.query(Role).filter_by(role_id=role_id).first():
94                  db.add(Role(role_id=role_id, role_name=role_name))
95          db.commit()
```

**แกะบรรทัด 93 ทีละคำ** — นี่คือรูปแบบ query ของ SQLAlchemy ที่ใช้ซ้ำทั้งไฟล์:

| ส่วน | ทำอะไร | เทียบกับ SQL |
|---|---|---|
| `db.query(Role)` | เริ่มค้นจากตาราง `roles` | `SELECT * FROM roles` |
| `.filter_by(role_id=role_id)` | กรองเงื่อนไข | `WHERE role_id = ...` |
| `.first()` | เอาแถวแรก; ถ้าไม่มีคืน `None` | `LIMIT 1` |
| `if not ...` | ถ้าไม่มีแถวนั้น | — |

รวมแล้วอ่านว่า: *"ถ้ายังไม่มี role นี้ ค่อยเพิ่ม"*

### ★ แนวคิดสำคัญ: Idempotent (ทำซ้ำได้ผลเดิม)

การเช็ก `if not ... .first()` ก่อน `add` ทุกครั้ง ทำให้ฟังก์ชันนี้เป็น **idempotent**
แปลว่า **รันกี่รอบก็ได้ผลเหมือนกัน ไม่เกิดข้อมูลซ้ำ**

สำคัญเพราะ: `docker compose restart` ทีไร ฟังก์ชันนี้จะรันใหม่ทุกครั้ง
ถ้าไม่เช็กก่อน รีสตาร์ต 10 ครั้ง = ได้ user ซ้ำ 10 ชุด (หรือ error ว่า primary key ซ้ำ)

> 💬 **คำว่า idempotent เป็นศัพท์ที่ใช้บ่อยในงานระบบ** จำไว้ตอบได้จะดูเป็นมืออาชีพ — ตัวอย่างอื่นเช่น คำสั่ง `PUT` ใน REST API ก็ควรเป็น idempotent

### 4.5 บรรทัด 97: แฮชรหัสผ่าน

```python
97          hashed_pwd = get_password_hash("password123")
```

ฟังก์ชันนี้ (จาก `services/security.py`) ใช้ **bcrypt**:
```python
def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()                       # สุ่ม "เกลือ" ขึ้นมาใหม่ทุกครั้ง
    hashed = bcrypt.hashpw(password.encode(), salt)
    return hashed.decode('utf-8')
```

**Hash** = แปลงข้อความเป็นค่ามั่ว ๆ แบบ **ทางเดียว** (ย้อนกลับไม่ได้)
`"password123"` → `"$2b$12$KIXxPfNc8..."`

ตอนล็อกอิน ระบบไม่ได้ถอดรหัส แต่เอารหัสผ่านที่ผู้ใช้พิมพ์มาแฮชใหม่แล้ว**เทียบค่า**

**Salt (เกลือ)** = ค่าสุ่มที่ผสมเข้าไปก่อนแฮช ทำให้:
- คนละคนใช้รหัสผ่านเดียวกัน แต่ได้ค่าแฮชคนละอัน
- **กัน rainbow table attack** = การโจมตีโดยใช้ตารางที่คำนวณค่าแฮชของรหัสผ่านยอดฮิตไว้ล่วงหน้า พอมี salt สุ่ม ตารางสำเร็จรูปใช้ไม่ได้เลย

> **ทำไมต้อง bcrypt ไม่ใช้ MD5/SHA-256?**
> เพราะ MD5/SHA เร็วเกินไป — GPU สมัยใหม่ลองเดาได้หลายพันล้านครั้งต่อวินาที
> bcrypt ออกแบบให้ **ช้าโดยตั้งใจ** และปรับความช้าได้ (cost factor) ทำให้การเดาสุ่มไม่คุ้ม

### 4.6 บรรทัด 99–144: สร้าง User 3 คน + Device 1 เครื่อง

```python
100         patient_id = "11111111-1111-1111-1111-111111111111"
101         if not db.query(User).filter_by(user_id=patient_id).first():
102             db.add(User(
103                 user_id=patient_id,
104                 role_id="role_patient",
105                 full_name="SmartHeart Test Patient",
106                 email="patient@smartheart.local",
107                 phone="0812345678",
108                 password_hash=hashed_pwd,
109                 gender="Unknown"
110             ))
```

โครงสร้างเดียวกันซ้ำ 3 รอบ:

| ผู้ใช้ | UUID | role | อีเมล |
|---|---|---|---|
| ผู้ป่วย | `1111...` | `role_patient` | `patient@smartheart.local` |
| หมอ | `3333...` | `role_doctor` | `doctor@smartheart.local` |
| ผู้ดูแล | `4444...` | `role_caregiver` | `caregiver@smartheart.local` |
| อุปกรณ์ | `2222...` | — | Movesense Medical |

**ทำไมใช้ UUID ซ้ำตัวเลขแบบ `1111-1111-...`?**
เป็น UUID ที่ **จำง่ายและพิมพ์มือได้** ตอนทดสอบ ไม่ต้องคัดลอกค่าสุ่มยาว ๆ
รูปแบบยังถูกต้องตามมาตรฐาน UUID (8-4-4-4-12 ตัวอักษร) จึงเก็บลงคอลัมน์ที่เป็น UUID ได้

**ข้อสังเกต:** `db.add()` เรียกหลายครั้งแต่ `db.commit()` แค่ครั้งเดียว (บรรทัด 146) — นี่คือ **transaction** = "ทำทั้งหมด หรือไม่ทำเลย" ถ้าพังกลางทาง ไม่มีอะไรถูกบันทึกเลย ไม่เกิดสภาพครึ่ง ๆ กลาง ๆ

### 4.7 บรรทัด 148–165: ให้สิทธิ์ล่วงหน้า

```python
149         if not db.query(AccessPermission).filter_by(owner_user_id=patient_id, viewer_user_id=doctor_id).first():
150             db.add(AccessPermission(
151                 permission_id="perm_patient_to_doctor",
152                 owner_user_id=patient_id,
153                 viewer_user_id=doctor_id,
154                 permission_type="clinical_monitoring"
155             ))
```

สร้างความสัมพันธ์ 2 เส้น: ผู้ป่วย → หมอ (`clinical_monitoring`) และ ผู้ป่วย → ผู้ดูแล (`personal_care`)

**โครงสร้างตาราง `access_permissions` — ต้องอธิบายได้:**
```
owner_user_id  = เจ้าของข้อมูล (ผู้ป่วย) — คนที่ให้สิทธิ์
viewer_user_id = คนที่ได้รับสิทธิ์ดู
permission_type = ประเภทความสัมพันธ์
```
ทิศทางสำคัญมาก: **สิทธิ์ไหลจาก owner → viewer เท่านั้น** และเป็นการออกแบบแบบ **many-to-many** (ผู้ป่วย 1 คนให้สิทธิ์หมอได้หลายคน / หมอ 1 คนดูผู้ป่วยได้หลายคน) โดยใช้ตารางกลางเชื่อม

### 4.8 บรรทัด 167–171: จัดการข้อผิดพลาด

```python
167     except Exception as e:
168         db.rollback()
169         logger.warning(f"[Startup] Seed check failed (non-fatal): {e}")
170     finally:
171         db.close()
```

| บรรทัด | ทำอะไร | ทำไม |
|---|---|---|
| 168 | `db.rollback()` = ยกเลิกทุกอย่างที่ทำไปในรอบนี้ | ไม่ให้เหลือข้อมูลค้างครึ่ง ๆ กลาง ๆ |
| 169 | log ระดับ **warning** ไม่ใช่ error | คำว่า "non-fatal" = ไม่ร้ายแรงถึงตาย |
| 171 | `finally` = รันเสมอ ไม่ว่าจะสำเร็จหรือพัง | การันตีว่า connection ถูกปิด |

**ทำไม seed พังแล้วไม่ทำให้เซิร์ฟเวอร์ล่ม?**
เพราะ seed เป็นแค่ "ความสะดวก" ไม่ใช่ฟังก์ชันหลัก
ถ้า seed พังแต่ระบบยังเปิดรับคำขอได้ = ดีกว่าปิดทั้งระบบเพราะเรื่องรอง
(ตรงข้ามกับกรณี `JWT_SECRET` ที่**ต้องพังทันที** เพราะเป็นเรื่องความปลอดภัย — สังเกตว่าโค้ดเลือกท่าทีต่างกันตามความสำคัญ นี่คือการออกแบบที่คิดมาแล้ว)

---

## ส่วนที่ 5: บรรทัด 174–176 — Health Check

```python
174 @app.get("/", tags=["Health"])
175 def read_root():
176     return {"status": "SmartHeart Core API is running", "layer": "Contracts & Orchestration"}
```

Endpoint ที่ง่ายที่สุด แต่ **จำเป็นในการใช้งานจริง**

**ใครเรียก endpoint นี้บ้าง:**
1. **Docker healthcheck** — ใน `docker-compose.yml`:
   ```yaml
   healthcheck:
     test: ["CMD-SHELL", "curl -f http://localhost:8000/ || exit 1"]
     interval: 30s
   ```
   Docker ยิงทุก 30 วินาที ถ้าไม่ตอบ → ทำเครื่องหมายว่า container ไม่แข็งแรง → รีสตาร์ตให้อัตโนมัติ
2. **Load balancer / Nginx** — ใช้ตัดสินว่าจะส่ง traffic มาเครื่องนี้ไหม
3. **คนเรา** — เปิดดูเร็ว ๆ ว่าเซิร์ฟเวอร์ยังมีชีวิต

**สังเกต 2 อย่าง:**
- **ไม่มี `Depends(get_current_user)`** = ไม่ต้องล็อกอิน — ถูกต้อง เพราะ Docker ไม่มี token
- **ไม่แตะฐานข้อมูล** = ตอบเร็วมาก และไม่ไปเพิ่มภาระ DB ทุก 30 วินาที

> 💡 **ประเด็นที่อาจถูกถาม:** "health check ควรเช็ก DB ด้วยไหม?"
> มี 2 สำนัก — **liveness** (ตัวโปรแกรมยังไม่ค้างไหม → ไม่ควรเช็ก DB) vs **readiness** (พร้อมรับงานจริงไหม → ควรเช็ก DB)
> ตัวนี้เป็น liveness ซึ่งเหมาะกับการใช้คู่ `restart: always` ของ Docker

---

## ส่วนที่ 6: บรรทัด 179–191 — Authentication (3 endpoints)

```python
179 # --- Authentication Endpoints ---
180
181 @app.post("/v1/auth/register", response_model=UserMeResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
182 def register_user(request: RegisterRequest, db: Session = Depends(get_db)):
183     return AuthService.register_user(db=db, request=request)
184
185 @app.post("/v1/auth/login", response_model=TokenResponse, tags=["Auth"])
186 def login_user(request: LoginRequest, db: Session = Depends(get_db)):
187     return AuthService.login_user(db=db, request=request)
188
189 @app.get("/v1/auth/me", response_model=UserMeResponse, tags=["Auth"])
190 def get_current_user_profile(current_user: User = Depends(get_current_user)):
191     return current_user
```

**3 endpoint นี้คือตัวอย่างที่ดีที่สุดของสถาปัตยกรรมแบบแยกชั้น — ตัวละ 1 บรรทัด**

### 6.1 `/v1/auth/register` — แกะ decorator ทีละพารามิเตอร์

```python
@app.post(                                    # ① วิธี: POST (สร้างของใหม่)
    "/v1/auth/register",                      # ② ที่อยู่
    response_model=UserMeResponse,            # ③ รูปแบบคำตอบ
    status_code=status.HTTP_201_CREATED,      # ④ รหัสสถานะเมื่อสำเร็จ = 201
    tags=["Auth"]                             # ⑤ กลุ่มในหน้า /docs
)
```

**③ `response_model=UserMeResponse` — ป้องกันข้อมูลรั่ว**

`AuthService.register_user()` คืน object `User` ซึ่งมีฟิลด์ `password_hash` อยู่ข้างใน
แต่ `UserMeResponse` ประกาศไว้แค่ 8 ฟิลด์ (user_id, email, phone, full_name, role_id, gender, date_of_birth, age)
→ FastAPI **กรอง `password_hash` ทิ้งอัตโนมัติ** ผู้ใช้ไม่มีทางเห็น

> 💬 นี่คือสิ่งที่เรียกว่า **secure by design** — ความปลอดภัยเกิดจากโครงสร้าง ไม่ใช่จากการที่โปรแกรมเมอร์ต้องจำว่า "อย่าลืมลบ password ก่อนส่ง"

**④ `status_code=201`** — มาตรฐาน REST บอกว่า "สร้างทรัพยากรใหม่สำเร็จ" ควรตอบ 201 ไม่ใช่ 200 (ถ้าไม่ระบุ FastAPI จะใช้ 200)

**สังเกตว่า endpoint นี้ไม่มี `Depends(get_current_user)`** — ถูกต้อง เพราะคนยังไม่มีบัญชี จะให้ล็อกอินก่อนสมัครไม่ได้

**สิ่งที่ `RegisterRequest` ตรวจให้เราฟรี ๆ** (จาก `schemas/auth_schema.py`):
```python
password: str = Field(..., min_length=6, ...)
```
`...` (Ellipsis) แปลว่า **จำเป็นต้องมี** / `min_length=6` = สั้นกว่า 6 ตัวถูกปฏิเสธด้วย 422 อัตโนมัติ
→ **ไม่ต้องเขียน `if len(password) < 6` เองเลย**

### 6.2 `/v1/auth/login`

```python
@app.post("/v1/auth/login", response_model=TokenResponse, tags=["Auth"])
def login_user(request: LoginRequest, db: Session = Depends(get_db)):
    return AuthService.login_user(db=db, request=request)
```

**ไม่มี `status_code`** → ใช้ค่าเริ่มต้น 200 — ถูกต้อง เพราะการล็อกอินไม่ได้สร้างทรัพยากรใหม่

**`LoginRequest` รับได้ทั้งอีเมลและเบอร์โทร:**
```python
class LoginRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    password: str
```
รองรับ 2 ทาง: Dashboard ของหมอใช้อีเมล / แอปมือถือของผู้ป่วยใช้เบอร์โทร

**สิ่งที่ตอบกลับ (`TokenResponse`):**
```python
access_token: str       # ★ บัตรผ่าน JWT
token_type: str = "bearer"
user_id: str
role_id: str            # ให้ฝั่งหน้าจอรู้ว่าจะแสดง UI แบบหมอหรือแบบผู้ป่วย
full_name: str
```

**JWT หน้าตาเป็นยังไง** — 3 ส่วนคั่นด้วยจุด:
```
eyJhbGciOiJIUzI1NiJ9  .  eyJzdWIiOiIxMTExIiwiZXhwIjoxNzI...  .  4pcPyMD09olPSyXn
└──── Header ────┘      └──────── Payload ─────────┘      └── Signature ──┘
  อัลกอริทึม              ข้อมูล: sub=user_id, exp=วันหมดอายุ    ลายเซ็นดิจิทัล
```

⚠️ **จุดที่คนเข้าใจผิดบ่อย:** Payload แค่เข้ารหัสแบบ Base64 ซึ่ง **ใครก็ถอดอ่านได้** — JWT ไม่ได้ปกปิดข้อมูล!
ความปลอดภัยอยู่ที่ **Signature** ต่างหาก: ถ้าใครแก้ payload (เช่นเปลี่ยน user_id เป็นของคนอื่น) ลายเซ็นจะไม่ตรง เพราะเซ็นด้วย `SECRET_KEY` ที่มีแต่เซิร์ฟเวอร์รู้
→ **สรุป: JWT ป้องกันการปลอมแปลง (integrity) ไม่ได้ป้องกันการอ่าน (confidentiality)** ห้ามใส่ข้อมูลลับใน payload

จาก `security.py`: อัลกอริทึม `HS256`, อายุ `ACCESS_TOKEN_EXPIRE_MINUTES = 1440` = **24 ชั่วโมง**

### 6.3 `/v1/auth/me` — endpoint ที่ฉลาดที่สุดในไฟล์

```python
@app.get("/v1/auth/me", response_model=UserMeResponse, tags=["Auth"])
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user
```

**ไม่มี `db` เลย!** เพราะ `get_current_user` ได้ query DB มาให้แล้ว
งานทั้งหมดเกิดใน dependency:

```python
def get_current_user(token = Depends(oauth2_scheme), db = Depends(get_db)) -> User:
    credentials_exception = HTTPException(401, "Could not validate credentials", ...)
    if not token:
        raise credentials_exception                        # ① ไม่มี token
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])   # ② ตรวจลายเซ็น + วันหมดอายุ
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception                    # ③ token ไม่มีข้อมูลผู้ใช้
    except JWTError:
        raise credentials_exception                        # ④ ลายเซ็นผิด / หมดอายุ
    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        raise credentials_exception                        # ⑤ token ถูก แต่ผู้ใช้ถูกลบไปแล้ว
    return user
```

**5 ด่านตรวจ ทุกด่านโยน error เดียวกัน** — จงใจ! เพราะถ้าแยกข้อความ (เช่น "ไม่พบผู้ใช้" กับ "รหัสผ่านผิด") ผู้โจมตีจะใช้ความต่างนั้นไล่หาว่าบัญชีไหนมีจริง เรียกช่องโหว่นี้ว่า **user enumeration**

**`sub`** (subject) = ฟิลด์มาตรฐานของ JWT หมายถึง "ผู้ที่ token นี้พูดถึง"

**สังเกตด่าน ⑤:** ตรวจกับ DB ทุกครั้ง ไม่เชื่อ token อย่างเดียว → ถ้าผู้ใช้ถูกลบ token เก่าใช้ไม่ได้ทันที
แลกมาด้วยการ query DB 1 ครั้งต่อทุกคำขอ — เป็น **trade-off ระหว่างความปลอดภัยกับประสิทธิภาพ** ที่โปรเจกต์นี้เลือกข้างความปลอดภัย

> 💬 **คำถามที่กรรมการชอบถาม: "แล้ว logout ทำยังไง?"**
> JWT เป็น **stateless** (เซิร์ฟเวอร์ไม่เก็บสถานะว่าใครล็อกอินอยู่) จึง "ยกเลิก" token กลางคันไม่ได้โดยตรง
> วิธีปฏิบัติ: ฝั่งหน้าจอลบ token ทิ้ง / หรือทำ **blacklist** เก็บ token ที่ถูกยกเลิก / หรือใช้อายุสั้น + refresh token
> ระบบนี้ใช้วิธีแรก (ลบฝั่ง client) ซึ่งพอเพียงกับ scope ของโปรเจกต์

---

## ส่วนที่ 7: บรรทัด 194–285 — Permissions (3 endpoints)

**หัวใจความเป็นส่วนตัวของข้อมูลสุขภาพ** — ส่วนนี้ควบคุมว่าใครเห็นข้อมูลใครได้

### 7.1 บรรทัด 199–217: ดูรายชื่อคนที่เราให้สิทธิ์ไว้

```python
199 @app.get("/v1/permissions", response_model=List[PermissionResponse], tags=["Permissions"])
200 def list_permissions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
201     """List all users who have access to the current user's (patient's) data."""
202     perms = db.query(AccessPermission).filter(AccessPermission.owner_user_id == current_user.user_id).all()
203
204     response = []
205     for p in perms:
206         viewer = db.query(User).filter(User.user_id == p.viewer_user_id).first()
207         if viewer:
208             response.append(PermissionResponse(
209                 permission_id=p.permission_id,
210                 viewer_user_id=p.viewer_user_id,
211                 viewer_email=viewer.email,
212                 viewer_phone=viewer.phone,
213                 viewer_name=viewer.full_name,
214                 viewer_role=viewer.role_id,
215                 permission_type=p.permission_type
216             ))
217     return response
```

| บรรทัด | อธิบาย |
|---|---|
| 199 | `List[PermissionResponse]` = ตอบเป็น **อาเรย์** ของ object นี้ |
| 201 | ข้อความใน `"""..."""` คือ **docstring** — FastAPI เอาไปแสดงเป็นคำอธิบายในหน้า `/docs` อัตโนมัติ |
| 202 | ★ กรองด้วย `owner_user_id == current_user.user_id` — **หาจาก token ไม่ใช่จากพารามิเตอร์ที่ผู้ใช้ส่งมา** |
| 206 | ไป query ตาราง `users` เพิ่มเพื่อเอาชื่อ/อีเมล |
| 207 | เช็ก `if viewer` กันกรณีข้อมูลกำพร้า (permission ชี้ไปหา user ที่ถูกลบไปแล้ว) |

**★ บรรทัด 202 คือจุดความปลอดภัยที่สำคัญที่สุดของ endpoint นี้**

```python
# ✅ ที่โค้ดทำ — ปลอดภัย
filter(AccessPermission.owner_user_id == current_user.user_id)   # เอา id จาก token

# ❌ ถ้าเขียนแบบนี้ — ช่องโหว่ร้ายแรง
def list_permissions(owner_id: str, ...):
    filter(AccessPermission.owner_user_id == owner_id)           # เอา id จาก URL
```
แบบหลังผู้ใช้แค่เปลี่ยนเลขใน URL ก็ดูข้อมูลคนอื่นได้ทันที ช่องโหว่นี้มีชื่อว่า **IDOR (Insecure Direct Object Reference)** — เป็นช่องโหว่ที่พบบ่อยที่สุดอันดับต้น ๆ ในเว็บแอป

> 💬 **หลักการที่ควรจำ:** "อย่าเชื่อค่าที่ลูกค้าส่งมาเพื่อระบุตัวตน — ตัวตนต้องมาจาก token ที่เซิร์ฟเวอร์เซ็นเองเท่านั้น"

**⚠️ ปัญหาเชิงประสิทธิภาพในบรรทัด 206 — N+1 Query Problem**

```
1 query      → ดึง permission ทั้งหมด (สมมติได้ 50 แถว)
+ 50 queries → วนดึง user ทีละคน
= 51 queries ต่อ 1 คำขอ
```

**N+1** คือชื่อของปัญหานี้: query 1 ครั้งได้ N แถว แล้ววน query อีก N ครั้ง

**วิธีแก้แบบมาตรฐาน** — ใช้ `join` ให้ DB ทำงานให้ในครั้งเดียว:
```python
from sqlalchemy.orm import joinedload
perms = (db.query(AccessPermission)
           .filter(AccessPermission.owner_user_id == current_user.user_id)
           .options(joinedload(AccessPermission.viewer))     # ← ดึง user มาพร้อมกันเลย
           .all())
```
เหลือ query เดียว

> 💬 **เตรียมตอบ:** ที่ scope ปัจจุบัน (ผู้ป่วยหนึ่งคนให้สิทธิ์ไม่กี่คน) ผลกระทบยังน้อยมาก แต่ถ้าถามถึงการขยายระบบ ควรตอบว่ารู้ปัญหานี้และรู้วิธีแก้

### 7.2 บรรทัด 219–255: ให้สิทธิ์

```python
219 @app.post("/v1/permissions/grant", response_model=BaseResponse, tags=["Permissions"])
220 def grant_permission(request: GrantPermissionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
221     """Grant data access to a clinician or caregiver by email or phone."""
222     viewer = None
223     if request.email:
224         viewer = db.query(User).filter(User.email == request.email).first()
225     elif request.phone:
226         viewer = db.query(User).filter(User.phone == request.phone).first()
227
228     if not viewer:
229         raise HTTPException(
230             status_code=status.HTTP_404_NOT_FOUND,
231             detail="User not found with the provided email or phone"
232         )
```

**บรรทัด 222–226: ค้นหาคนที่จะให้สิทธิ์**
รูปแบบ `if / elif` = **อีเมลมาก่อน** ถ้าส่งมาทั้งคู่ ใช้อีเมล เบอร์โทรถูกละเลย

**บรรทัด 228–232: ไม่เจอ → 404**
`raise` ต่างจาก `return` ตรงที่หยุดการทำงานทันที บรรทัดที่เหลือไม่ถูกรัน
FastAPI จับ `HTTPException` แล้วแปลงเป็นคำตอบ JSON:
```json
{ "detail": "User not found with the provided email or phone" }
```

```python
234     # Check if already exists
235     existing = db.query(AccessPermission).filter(
236         AccessPermission.owner_user_id == current_user.user_id,
237         AccessPermission.viewer_user_id == viewer.user_id
238     ).first()
239
240     if existing:
241         return BaseResponse(status="success", message="Permission already granted to this user")
```

**บรรทัด 235–241: ★ ทำให้เป็น idempotent อีกครั้ง**
ถ้าให้สิทธิ์ซ้ำคนเดิม → คืน **success** ไม่ใช่ error

**ทำไมคืน success ไม่คืน 409 Conflict?**
เพราะจากมุมผู้ใช้ ผลลัพธ์ที่ต้องการ ("หมอคนนี้ดูข้อมูลผมได้") **เกิดขึ้นแล้ว**
ถ้ากดปุ่มซ้ำเพราะเน็ตช้าแล้วขึ้น error แดง ผู้ใช้จะสับสนโดยไม่จำเป็น
→ เป็นการออกแบบที่เน้นประสบการณ์ผู้ใช้ และทำให้แอปมือถือ **ลองส่งซ้ำได้อย่างปลอดภัย** (retry-safe) ตอนสัญญาณไม่ดี

**สังเกตบรรทัด 236–237:** ใส่หลายเงื่อนไขใน `.filter()` คั่นด้วยจุลภาค = เชื่อมด้วย **AND** อัตโนมัติ

```python
243     perm_type = request.permission_type
244     if not perm_type:
245         perm_type = "clinical_monitoring" if viewer.role_id == "role_doctor" else "personal_care"
```

**บรรทัด 243–245: เดาประเภทสิทธิ์ให้อัตโนมัติ**
บรรทัด 245 เป็น **ternary operator** (การเขียน if-else ในบรรทัดเดียว) อ่านว่า:
> "ถ้า role เป็นหมอ → `clinical_monitoring` ไม่งั้น → `personal_care`"

เท่ากับ:
```python
if viewer.role_id == "role_doctor":
    perm_type = "clinical_monitoring"
else:
    perm_type = "personal_care"
```

```python
247     new_perm = AccessPermission(
248         permission_id=f"perm_{uuid.uuid4().hex[:8]}",
249         owner_user_id=current_user.user_id,
250         viewer_user_id=viewer.user_id,
251         permission_type=perm_type
252     )
253     db.add(new_perm)
254     db.commit()
255     return BaseResponse(status="success", message=f"Successfully granted access to {viewer.full_name or viewer.email}")
```

**แกะบรรทัด 248:**

| ส่วน | ผลลัพธ์ |
|---|---|
| `uuid.uuid4()` | UUID สุ่ม เช่น `a3f5c891-...-...` |
| `.hex` | ตัดขีดออก → `a3f5c891b2d4...` (32 ตัวอักษร) |
| `[:8]` | เอา 8 ตัวแรก → `a3f5c891` |
| `f"perm_{...}"` | **f-string** (การแทรกตัวแปรในข้อความ) → `perm_a3f5c891` |

> ⚠️ **ข้อสังเกตที่ควรรู้:** ตัด UUID เหลือ 8 ตัว = มีความเป็นไปได้ 16^8 ≈ 4.3 พันล้านค่า ซึ่งตามหลัก **birthday paradox** โอกาสชนกันเริ่มมีนัยสำคัญเมื่อมีข้อมูลราว ~65,000 แถว
> ที่ scope ของโปรเจกต์นี้ยังปลอดภัยมาก แต่ถ้าจะขยายจริงควรใช้ UUID เต็ม หรือใส่ **unique constraint** ที่ระดับ DB ให้จับการชนกันแทน

**บรรทัด 255:** `viewer.full_name or viewer.email`
ตัวดำเนินการ `or` ใน Python คืนค่า**ตัวซ้ายถ้าเป็นจริง ไม่งั้นคืนตัวขวา**
→ ถ้าไม่มีชื่อเต็ม (เป็น `None`) ให้ใช้อีเมลแทน เพื่อไม่ให้ข้อความออกมาเป็น "granted access to None"

### 7.3 บรรทัด 257–285: ยกเลิกสิทธิ์

โครงสร้างเหมือน grant แต่กลับด้าน:

```python
272     perm = db.query(AccessPermission).filter(
273         AccessPermission.owner_user_id == current_user.user_id,
274         AccessPermission.viewer_user_id == viewer.user_id
275     ).first()
276
277     if not perm:
278         raise HTTPException(status_code=404, detail="No active permission found for this user")
279
283     db.delete(perm)
284     db.commit()
```

**เปรียบเทียบ grant กับ revoke:**

| กรณี | grant | revoke |
|---|---|---|
| ไม่เจอผู้ใช้ | 404 | 404 |
| มีสิทธิ์อยู่แล้ว | ✅ success (idempotent) | ลบทิ้ง |
| **ไม่มีสิทธิ์อยู่** | สร้างใหม่ | ❌ **404** |

⚠️ **ตรงนี้ไม่สมมาตร** — revoke ที่ไม่มีอะไรให้ลบ ควรจะเป็น idempotent เหมือน grant ด้วย (ผลลัพธ์ที่ต้องการคือ "หมอคนนี้ดูไม่ได้" ซึ่งเป็นจริงอยู่แล้ว) แต่โค้ดกลับโยน 404
เป็นจุดเล็ก ๆ ที่ปรับปรุงได้ ถ้ากรรมการถามถึงความสม่ำเสมอของ API

**`db.delete(perm)` = ลบจริง (hard delete)**
ทางเลือกที่ระบบการแพทย์มักใช้คือ **soft delete** — เพิ่มคอลัมน์ `revoked_at` แล้วบันทึกเวลาแทนการลบ
ข้อดี: เก็บประวัติได้ว่า "หมอ ก. เคยเข้าถึงข้อมูลช่วง 1–15 ส.ค." ซึ่งเป็นสิ่งที่ **การตรวจสอบย้อนหลัง (audit) ทางการแพทย์ต้องการ**
→ เป็นข้อเสนอปรับปรุงที่ดีมากถ้าถูกถามว่า "จะพัฒนาต่อยังไง"

---

## ส่วนที่ 8: บรรทัด 288–347 — รายชื่อผู้ป่วย

Endpoint ที่ซับซ้อนที่สุดในไฟล์ (56 บรรทัด) — Dashboard ของหมอใช้ตัวนี้เป็นหน้าแรก

### 8.1 บรรทัด 297–302: แยกตรรกะตามบทบาท ★

```python
291 @app.get("/v1/patients", response_model=List[PatientListItem], tags=["Patients"])
292 def list_patients(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
297     if current_user.role_id == "role_patient":
298         patients = [current_user]
299     else:
300         permissions = db.query(AccessPermission).filter(AccessPermission.viewer_user_id == current_user.user_id).all()
301         owner_ids = [p.owner_user_id for p in permissions]
302         patients = db.query(User).filter(User.user_id.in_(owner_ids)).all()
```

**อธิบายเป็นภาพ:**
```
ถ้าเป็นผู้ป่วย  →  เห็นแค่ตัวเอง  →  patients = [ตัวเอง]

ถ้าเป็นหมอ/ผู้ดูแล →  ① หา permission ที่ตัวเองเป็น viewer
                    ② ดึงรายชื่อ owner_id ออกมา
                    ③ ดึงข้อมูล user ของ id เหล่านั้น
```

| บรรทัด | จุดสำคัญ |
|---|---|
| 298 | ห่อด้วย `[ ]` เพื่อให้เป็นลิสต์ จะได้วน `for` เหมือนกันในโค้ดข้างล่าง — **หลีกเลี่ยงการเขียนสองสาขาแยกกัน** |
| 300 | ★ กรองด้วย `viewer_user_id` (ไม่ใช่ `owner_user_id` แบบ `/v1/permissions`) เพราะที่นี่เรามองจากมุมคนดู |
| 301 | list comprehension ดึงเฉพาะ `owner_user_id` ออกมาเป็นลิสต์ |
| 302 | `.in_(owner_ids)` = SQL `WHERE user_id IN (...)` — ดึงหลายคนในครั้งเดียว **ไม่ใช่ N+1** ✅ |

> ⚠️ **ข้อควรระวังที่ควรรู้ไว้:** ถ้า `owner_ids` เป็นลิสต์ว่าง (หมอที่ยังไม่มีใครให้สิทธิ์) `.in_([])` จะได้ผลลัพธ์ว่าง — ซึ่งถูกต้อง ไม่ error แต่บาง DB จะเตือน

### 8.2 บรรทัด 306–309: คำนวณอายุจากวันเกิด

```python
306         age = None
307         if p.date_of_birth:
308             today = date.today()
309             age = today.year - p.date_of_birth.year - ((today.month, today.day) < (p.date_of_birth.month, p.date_of_birth.day))
```

**บรรทัด 309 คือโค้ดที่ฉลาดที่สุดในไฟล์** ต้องแกะให้ออก

ปัญหา: ลบปีเฉย ๆ ไม่พอ เพราะถ้ายังไม่ถึงวันเกิดปีนี้ ต้องลบอีก 1

```python
(today.month, today.day) < (p.date_of_birth.month, p.date_of_birth.day)
```

Python เปรียบเทียบ **tuple** แบบพจนานุกรม — เทียบตัวแรกก่อน ถ้าเท่ากันค่อยเทียบตัวถัดไป

**ตัวอย่าง: เกิด 25 ธ.ค. 2000, วันนี้คือ 16 ส.ค. 2026**
```
2026 - 2000 = 26
(8, 16) < (12, 25) ?  →  8 < 12  →  True
True ใน Python มีค่าเท่ากับ 1  →  26 - 1 = 25 ปี  ✅ ถูกต้อง (ยังไม่ถึงวันเกิด)
```

**ตัวอย่าง: เกิด 1 ม.ค. 2000, วันนี้คือ 16 ส.ค. 2026**
```
2026 - 2000 = 26
(8, 16) < (1, 1) ?  →  8 < 1  →  False = 0  →  26 - 0 = 26 ปี  ✅ ถูกต้อง (ผ่านวันเกิดแล้ว)
```

> 💬 **เกร็ดที่ทำให้ดูรู้จริง:** ใน Python `True` เป็น subclass ของ `int` และมีค่า 1 จึงเอามาลบตรง ๆ ได้ เป็นสำนวนที่นิยมในการคำนวณอายุ

**บรรทัด 306–307:** ถ้าไม่มีวันเกิด ให้อายุเป็น `None` ไม่ใช่ 0 — **`None` แปลว่า "ไม่รู้" ส่วน 0 แปลว่า "อายุศูนย์ปี"** ซึ่งคนละความหมาย และ Dashboard จะแสดงเป็น "—" ได้ถูกต้อง

### 8.3 บรรทัด 311–331: ดึงข้อมูลเซสชันล่าสุด

```python
311         sessions = db.query(EcgSession).filter(EcgSession.user_id == p.user_id).order_by(EcgSession.start_time.desc()).all()
312         total_sessions = len(sessions)
313
320         if total_sessions > 0:
321             last_s = sessions[0]
322             last_session_time = last_s.start_time
323             last_session_status = last_s.status
324             if last_s.status == "completed" and last_s.session_result:
325                 last_session_ai_label = last_s.session_result.final_label
326             last_session_requires_attention = db.query(Alert).filter(
327                 Alert.session_id == last_s.session_id,
328                 Alert.alert_type == "high_risk_attention",
329                 Alert.status == "open",
330             ).first() is not None
331             last_session_hr = last_s.avg_heart_rate
```

| บรรทัด | อธิบาย |
|---|---|
| 311 | `.order_by(...desc())` = เรียงจากใหม่ไปเก่า → `sessions[0]` คือล่าสุดเสมอ |
| 321 | เอาตัวแรก = เซสชันล่าสุด |
| 324 | **เช็ก 2 ชั้น** — ต้อง `completed` **และ** ต้องมี `session_result` จริง ถ้าเช็กแค่สถานะแล้ว `session_result` เป็น `None` จะเกิด `AttributeError` ทันที |
| 326–330 | มี alert ประเภท `high_risk_attention` ที่ยัง `open` อยู่ไหม |
| 330 | `.first() is not None` = แปลงผลลัพธ์เป็น **True/False** สะอาด ๆ |

**บรรทัด 324 — `last_s.session_result` มาจากไหน?**
เป็น **relationship** ของ SQLAlchemy = การประกาศความสัมพันธ์ระหว่างตารางใน `models.py`
พอเขียน `session.session_result` SQLAlchemy จะไป query ตาราง `session_results` ให้อัตโนมัติ **โดยเราไม่ต้องเขียน JOIN เอง** — นี่คือประโยชน์หลักของ ORM

**⚠️ ปัญหาประสิทธิภาพร้ายแรงในบรรทัด 311**

```python
sessions = db.query(EcgSession).filter(...).all()   # ดึงเซสชัน "ทั้งหมด"
total_sessions = len(sessions)                       # แต่ใช้แค่จำนวน
last_s = sessions[0]                                 # กับตัวแรกตัวเดียว
```

ถ้าผู้ป่วยมี 1,000 เซสชัน → ดึงมาทั้ง 1,000 แถวเข้าหน่วยความจำ เพื่อใช้แค่ 1 แถว + 1 ตัวเลข

**วิธีแก้:**
```python
total_sessions = db.query(EcgSession).filter(EcgSession.user_id == p.user_id).count()   # นับใน DB
last_s = (db.query(EcgSession).filter(EcgSession.user_id == p.user_id)
            .order_by(EcgSession.start_time.desc()).first())                            # เอาแถวเดียว
```

**และมี N+1 ซ้อนอีกชั้น** — วนลูป `for p in patients` แล้วข้างในมี query 2 ครั้ง (บรรทัด 311, 326)
หมอที่ดูแลผู้ป่วย 20 คน → 1 + 1 + (20 × 2) = **42 queries ต่อการเปิดหน้าเดียว**

> 💬 **นี่คือประเด็นที่กรรมการสาย software engineering น่าจะจับ** ควรตอบแบบนี้:
> *"ตอนนี้ endpoint นี้มีปัญหา N+1 query อยู่ครับ ที่ scale ปัจจุบัน (ผู้ป่วยหลักสิบ) ยังตอบได้ในเวลาที่ยอมรับได้ แต่ถ้าขยายจริง แผนคือใช้ `joinedload` ดึงความสัมพันธ์มาพร้อมกัน และเปลี่ยนการนับเป็น `.count()` แทนการดึงทั้งตารางมานับใน Python ครับ"*

### 8.4 บรรทัด 333–347: ประกอบคำตอบ

```python
333         result.append(PatientListItem(
334             user_id=p.user_id,
...
346         ))
347     return result
```

สร้าง object ตาม schema แล้วใส่ลิสต์ — **ค่าเริ่มต้นทั้ง 5 ตัวถูกตั้งเป็น `None`/`False` ไว้ที่บรรทัด 314–318 ก่อนเข้าเงื่อนไข** เพื่อกันกรณีผู้ป่วยที่ยังไม่มีเซสชันเลย (`total_sessions == 0`) แล้วตัวแปรไม่ถูกกำหนดค่า → `NameError`
เป็นแพตเทิร์นที่ควรจำ: **ประกาศค่าเริ่มต้นก่อน แล้วค่อยเขียนทับในเงื่อนไข**

---

## ส่วนที่ 9: บรรทัด 352–377 — อัปโหลด ECG

**Endpoint ที่สำคัญที่สุดของระบบ** — เป็นจุดที่ข้อมูลจริงเข้าสู่ระบบ

```python
352 @app.post("/v1/sessions", response_model=SessionUploadResponse, status_code=status.HTTP_201_CREATED, tags=["Sessions"])
353 def upload_session(request: SessionUploadRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
```

### 9.1 บรรทัด 353: พารามิเตอร์ 4 ตัว 4 ที่มา

| พารามิเตอร์ | ชนิด | FastAPI หาค่าจากไหน |
|---|---|---|
| `request` | `SessionUploadRequest` (Pydantic) | **body** ของคำขอ |
| `background_tasks` | `BackgroundTasks` | **FastAPI สร้างให้เอง** (ชนิดพิเศษ) |
| `db` | `Session` + `Depends` | dependency |
| `current_user` | `User` + `Depends` | dependency (ต้องมี token) |

FastAPI แยกแยะได้จาก **type hint** ล้วน ๆ ตามที่อธิบายในข้อ 0.4

### 9.2 บรรทัด 359–364: ป้องกันการปลอมตัว ★★

```python
359     if request.user_id != current_user.user_id:
360         logger.warning(
361             f"Upload user_id mismatch (token={current_user.user_id}, body={request.user_id}); "
362             "attributing session to the authenticated user."
363         )
364         request.user_id = current_user.user_id
```

**นี่คือ 6 บรรทัดที่สำคัญที่สุดด้านความปลอดภัยในไฟล์ทั้งไฟล์**

**ปัญหาที่กำลังป้องกัน:**
`SessionUploadRequest` มีฟิลด์ `user_id` ให้ client ส่งมา
ถ้าไม่มีการตรวจ ผู้โจมตีที่มีบัญชีของตัวเองสามารถส่ง:
```json
{ "session_id": "xxx", "user_id": "รหัสของผู้ป่วยคนอื่น", "ecg_data": [...] }
```
→ **ยัดข้อมูล ECG ปลอมเข้าเวชระเบียนของคนอื่นได้** ซึ่งในบริบทการแพทย์คือความเสียหายร้ายแรงมาก (หมออาจตัดสินใจรักษาผิดจากข้อมูลปลอม)

**วิธีที่โค้ดนี้แก้:**
```python
request.user_id = current_user.user_id   # เขียนทับด้วยค่าจาก token เสมอ
```
**ไม่ว่า client จะส่งอะไรมา ค่าจะถูกแทนที่ด้วยเจ้าของ token เสมอ** → ปลอมไม่ได้

**ทำไมเลือก "เขียนทับ" ไม่ใช่ "โยน 403"?**

| ทางเลือก | ผลลัพธ์ |
|---|---|
| โยน 403 | ปลอดภัยเท่ากัน แต่ถ้าแอปมือถือมีบั๊กเล็กน้อย (เช่นส่ง user_id ที่ค้างจากบัญชีเก่า) ผู้ใช้จริงจะอัปโหลดไม่ได้เลย |
| **เขียนทับ + log warning** ← ที่เลือก | ปลอดภัยเท่ากัน + ผู้ใช้ยังใช้งานได้ + ทีมพัฒนายังเห็นร่องรอยใน log ว่ามีความผิดปกติ |

**บรรทัด 360–363: `logger.warning` ไม่ใช่ `info`**
เพราะเหตุการณ์นี้ "ไม่ปกติ" — อาจเป็นบั๊กของแอป หรืออาจเป็นการโจมตี
การ log ทั้งค่าจาก token และจาก body ทำให้สืบสวนย้อนหลังได้ว่าเกิดอะไรขึ้น
> นี่คือหลักการ **security logging** — บันทึกเหตุการณ์น่าสงสัยไว้เสมอ แม้จะจัดการมันแล้วก็ตาม

### 9.3 บรรทัด 365–368: เรียก service

```python
365     logger.info(f"Received upload request for session: {request.session_id}")
366     try:
367         response = UploadService.process_upload(db=db, request=request, background_tasks=background_tasks)
368         return response
```

`background_tasks` ถูกส่งต่อเข้าไปใน service เพื่อให้ service เป็นคนลงคิวงาน AI

**BackgroundTasks ทำงานยังไง:**
```
    รับคำขอ  →  บันทึกไฟล์ + สร้างแถว DB  →  ตอบ 201 กลับแอปทันที
                                                      ↓
                                        (หลังคำตอบถูกส่งแล้ว)
                                                      ↓
                                          รัน AI pipeline (หลายวินาที)
```
ถ้าไม่ทำแบบนี้ ผู้ใช้ต้องกดค้างรอ AI ทำงานเสร็จ = แอปดูเหมือนค้าง

> ⚠️ **ข้อจำกัดที่ควรรู้:** `BackgroundTasks` รันอยู่ใน process เดียวกับเซิร์ฟเวอร์ ถ้าเซิร์ฟเวอร์ถูกรีสตาร์ตกลางคัน **งานที่ค้างอยู่จะหายไป** ไม่มีการลองใหม่อัตโนมัติ
> ระบบที่ต้องการความทนทานสูงจะใช้ **task queue** จริงจัง เช่น Celery + Redis ซึ่งเก็บคิวไว้นอก process และลองใหม่ได้
> → เป็นคำตอบที่ดีมากถ้าถูกถามว่า "ถ้าเซิร์ฟเวอร์ล่มตอน AI กำลังรันจะเป็นยังไง"
> (แต่ก็ตอบต่อได้ว่า: สถานะจะค้างที่ `processing` และ `ProcessingStatusSchema` มีฟิลด์ `stalled` ไว้ตรวจจับกรณีนี้พอดี)

### 9.4 บรรทัด 369–377: จัดการข้อผิดพลาด 3 ระดับ

```python
369     except ValueError as ve:
370         logger.error(f"Validation or Processing Error for {request.session_id}: {ve}")
371         raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
372     except IOError as ie:
373         logger.error(f"Storage Error for {request.session_id}: {ie}")
374         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Storage mechanism failed.")
375     except Exception as e:
376         logger.error(f"Internal Server Error for {request.session_id}: {e}")
377         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An internal error occurred during upload.")
```

| Exception | หมายถึง | ตอบ | ใครผิด |
|---|---|---|---|
| `ValueError` | ข้อมูลไม่ถูกต้อง | **400** | ลูกค้า |
| `IOError` | เขียนไฟล์ไม่ได้ (ดิสก์เต็ม/สิทธิ์ไม่พอ) | **500** | เรา |
| `Exception` | อย่างอื่นทั้งหมด | **500** | เรา (ไม่รู้สาเหตุ) |

**★ กฎการเรียงลำดับ `except` — เฉพาะเจาะจงก่อน กว้างทีหลัง**
Python ตรวจจากบนลงล่าง ถ้าเอา `except Exception` ขึ้นก่อน มันจะจับทุกอย่างไปหมด บล็อกที่เหลือไม่มีวันทำงาน (`Exception` เป็นคลาสแม่ของทุก error)

**★ สังเกตความต่างของ `detail` — นี่คือประเด็นความปลอดภัย**

```python
detail=str(ve)                                    # 400: บอกรายละเอียดจริง
detail="Storage mechanism failed."                # 500: บอกกว้าง ๆ
detail="An internal error occurred during upload." # 500: บอกกว้าง ๆ
```

**ทำไม 400 บอกละเอียดได้ แต่ 500 บอกไม่ได้?**
- **400** = ลูกค้าส่งผิด → ต้องบอกให้ชัดว่าผิดตรงไหน ไม่งั้นแก้ไม่ถูก และข้อความนั้นมาจากการตรวจสอบของเราเอง ไม่มีข้อมูลภายใน
- **500** = ระบบเราพัง → ข้อความ error ดิบมักมีข้อมูลอ่อนไหว เช่น path ในเซิร์ฟเวอร์ (`/app/storage/...`), ชื่อตาราง, ข้อความ error ของ DB
  → ถ้าส่งออกไป = **ข้อมูลรั่ว (information disclosure)** ที่ผู้โจมตีใช้วางแผนต่อได้

**แต่รายละเอียดจริงไม่ได้หายไป** — บรรทัด 373, 376 บันทึกลง log ฝั่งเซิร์ฟเวอร์ครบถ้วน
> 💬 **หลักการที่ควรจำ:** *"ให้ผู้ใช้เห็นเท่าที่จำเป็น ให้ทีมพัฒนาเห็นทุกอย่าง"*

**ข้อสังเกต:** ทุกบรรทัด log มี `request.session_id` — เรียกว่า **correlation ID** ทำให้ตามรอยเคสหนึ่ง ๆ ผ่าน log หลายพันบรรทัดได้

**ความปลอดภัยที่ `SessionUploadRequest` ให้มาฟรี ๆ (จาก `upload_schema.py`):**
```python
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

@field_validator("session_id")
def _validate_session_id(cls, v):
    if not _SAFE_ID_RE.match(v):
        raise ValueError("session_id must contain only letters, digits, '-' or '_'")
```
**ป้องกัน path traversal attack** — เพราะ `session_id` ถูกนำไปใช้สร้างชื่อไฟล์บนดิสก์
ถ้าไม่กรอง ผู้โจมตีส่ง `session_id = "../../etc/passwd"` แล้วระบบอาจเขียนทับไฟล์สำคัญของเซิร์ฟเวอร์
regex นี้อนุญาตแค่ ตัวอักษร/ตัวเลข/ขีด/ขีดล่าง → จุดกับสแลชผ่านไม่ได้เลย

และ:
```python
mobile_sqi_score: float = Field(..., ge=0.0, le=1.0)
```
`ge` = greater or equal (≥), `le` = less or equal (≤) → บังคับให้อยู่ในช่วง 0–1 อัตโนมัติ

---

## ส่วนที่ 10: บรรทัด 380–398 — สถิติ Dashboard

```python
380 @app.get("/v1/sessions/stats", tags=["Sessions"])
381 def get_session_stats(user_id: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
382     """Aggregate statistics for the clinical dashboard overview."""
383     from services.stats_service import StatsService
384
385     # Check permissions
386     if current_user.role_id == "role_patient":
387         allowed_ids = [current_user.user_id]
388         if user_id and user_id != current_user.user_id:
389             raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this user's stats")
390     else:
391         permissions = db.query(AccessPermission).filter(AccessPermission.viewer_user_id == current_user.user_id).all()
392         allowed_ids = [p.owner_user_id for p in permissions]
393         if user_id:
394             if user_id not in allowed_ids:
395                 raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this user's stats")
396             allowed_ids = [user_id]
397
398     return StatsService.get_dashboard_stats(db, allowed_user_ids=allowed_ids)
```

### 10.1 ★ ลำดับการประกาศ route สำคัญมาก

```python
บรรทัด 380:  @app.get("/v1/sessions/stats")          ← ประกาศก่อน
บรรทัด 456:  @app.get("/v1/sessions/{session_id}/status")
```

FastAPI จับคู่ route **ตามลำดับที่ประกาศ จากบนลงล่าง เจอตัวแรกที่ตรงก็หยุด**

ถ้าสลับลำดับ แล้วมีคนเรียก `/v1/sessions/stats`:
```
❌ ถ้า {session_id} มาก่อน  →  จับคู่ได้! โดยตีความว่า session_id = "stats"
                             →  ไปหาเซสชันชื่อ "stats" ในฐานข้อมูล → ไม่เจอ → พัง
```

> 💬 **นี่เป็นบั๊กที่เจอบ่อยมากในงานจริงและหาสาเหตุยาก** จำกฎไว้: **route แบบตายตัว (static) ต้องประกาศก่อน route ที่มีตัวแปร (dynamic) เสมอ**

### 10.2 บรรทัด 381: Query Parameter

```python
user_id: Optional[str] = None
```
- ชนิดเป็น `str` ธรรมดา (ไม่ใช่ Pydantic model) + มีค่าเริ่มต้น → FastAPI ตีความเป็น **query parameter**
- `Optional[str] = None` = **ไม่บังคับส่ง**

การใช้งาน 2 แบบ:
```
GET /v1/sessions/stats                    → สถิติรวมของผู้ป่วยทุกคนที่ดูแล
GET /v1/sessions/stats?user_id=1111-...   → สถิติเฉพาะคนนั้น
```

### 10.3 บรรทัด 386–396: ตรรกะการอนุญาต — ต้องอ่านให้ขาด

**สาขาที่ 1 — ผู้ป่วย (386–389):**
```python
allowed_ids = [current_user.user_id]                    # เห็นได้แค่ตัวเอง
if user_id and user_id != current_user.user_id:
    raise HTTPException(403)                            # ขอดูคนอื่น → ปฏิเสธ
```

**สาขาที่ 2 — หมอ/ผู้ดูแล (390–396):**
```python
allowed_ids = [รายชื่อผู้ป่วยที่ให้สิทธิ์ไว้]              # ค่าเริ่มต้น: ทุกคนที่ดูแล
if user_id:                                             # ถ้าระบุเจาะจงมา
    if user_id not in allowed_ids:
        raise HTTPException(403)                        # ไม่อยู่ในรายชื่อ → ปฏิเสธ
    allowed_ids = [user_id]                             # อยู่ในรายชื่อ → แคบลงเหลือคนเดียว
```

**★ แพตเทิร์นสำคัญ: "สร้างรายชื่อที่อนุญาต แล้วค่อยกรองให้แคบลง"**

```
     ┌─────────────────────────────────────┐
     │  ① สร้าง allowed_ids จากสิทธิ์จริง     │  ← มาจาก DB
     └─────────────────────────────────────┘
                    ↓
     ┌─────────────────────────────────────┐
     │  ② ถ้าผู้ใช้ระบุเจาะจง เช็กว่าอยู่ในลิสต์ไหม │  ← ตรวจก่อน
     └─────────────────────────────────────┘
                    ↓
     ┌─────────────────────────────────────┐
     │  ③ แคบ allowed_ids ลงเหลือตัวที่ขอ     │  ← ค่อยแคบ
     └─────────────────────────────────────┘
```

หัวใจคือ: **ค่าที่ผู้ใช้ส่งมาใช้ได้แค่ "ทำให้แคบลง" ห้ามใช้ "ขยายสิทธิ์"**
ถ้าเขียนกลับกัน (เอา `user_id` ไป query ตรง ๆ แล้วค่อยเช็กทีหลัง) จะเกิดช่องโหว่ IDOR ทันที

**บรรทัด 383: import ในฟังก์ชัน**
`StatsService` ถูก import ตอนฟังก์ชันถูกเรียก ไม่ใช่ตอนสตาร์ต — ตามเหตุผลที่อธิบายในส่วนที่ 1

**ข้อสังเกต:** endpoint นี้**ไม่มี `response_model`** → คืน `dict` ดิบจาก service
ผลคือหน้า `/docs` ไม่รู้ว่าคำตอบมีฟิลด์อะไร และไม่มีการกรองฟิลด์อัตโนมัติ
เทียบกับ `/v1/analysis/{id}` ที่มี `response_model` ครบ — **ความไม่สม่ำเสมอที่ควรปรับให้ตรงกัน**

---

## ส่วนที่ 11: บรรทัด 401–453 — รายการเซสชัน

```python
401 @app.get("/v1/sessions", tags=["Sessions"])
402 def list_sessions(user_id: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
404     if current_user.role_id == "role_patient":
405         if user_id and user_id != current_user.user_id:
406             raise HTTPException(403, "Access denied to this user's sessions")
407         sessions = db.query(EcgSession).filter(EcgSession.user_id == current_user.user_id).order_by(EcgSession.start_time.desc()).all()
408     else:
409         permissions = db.query(AccessPermission).filter(AccessPermission.viewer_user_id == current_user.user_id).all()
410         allowed_ids = [p.owner_user_id for p in permissions]
411         if user_id:
412             if user_id not in allowed_ids:
413                 raise HTTPException(403, "Access denied to this user's sessions")
414             sessions = db.query(EcgSession).filter(EcgSession.user_id == user_id).order_by(...).all()
415         else:
416             sessions = db.query(EcgSession).filter(EcgSession.user_id.in_(allowed_ids)).order_by(...).all()
```

ตรรกะการอนุญาตเหมือนส่วนที่ 10 เป๊ะ ๆ — **โค้ดซ้ำ 3 ที่แล้ว** (บรรทัด 386–396, 404–416 และแนวคิดเดียวกันใน `/v1/patients`)

> 💬 **จุดปรับปรุงที่ควรเตรียมตอบ:** ควรแยกเป็นฟังก์ชันเดียว เช่น
> ```python
> def resolve_allowed_user_ids(db, current_user, requested_user_id) -> list[str]:
>     ...   # ตรรกะเดียว ใช้ร่วมกันทุก endpoint
> ```
> ตามหลัก **DRY (Don't Repeat Yourself)** — โค้ดตรวจสิทธิ์ที่ซ้ำหลายที่อันตราย เพราะถ้าแก้บั๊กที่หนึ่งแล้วลืมอีกสองที่ = ช่องโหว่

### 11.1 บรรทัด 418–424: จัดการข้อมูลเก่าที่รูปแบบเพี้ยน ★

```python
418     from schemas.common_schema import SessionStatus, PredictionLabel, coerce_enum
419     res = []
420     for s in sessions:
421         # Normalize status so legacy enum-repr rows don't leak "SessionStatus.X".
422         s_status = coerce_enum(SessionStatus, s.status)
423         status_value = s_status.value if s_status else s.status
424         is_completed = s_status == SessionStatus.COMPLETED
```

**ปัญหาที่กำลังแก้:**

`SessionStatus` เป็น **Enum** (ชนิดข้อมูลที่มีค่าได้จำกัดตามที่กำหนดไว้):
```python
class SessionStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUSED = "refused"
```

โค้ดรุ่นเก่าเคยบันทึกลง DB ผิดรูปแบบ:
```python
session.status = str(SessionStatus.COMPLETED)   # ❌ ได้ "SessionStatus.COMPLETED"
session.status = SessionStatus.COMPLETED.value  # ✅ ได้ "completed"
```

ผลคือในฐานข้อมูลมีทั้ง `"completed"` และ `"SessionStatus.COMPLETED"` ปนกัน
ถ้าไม่จัดการ **Dashboard จะแสดงคำว่า "SessionStatus.COMPLETED" ให้หมอเห็น** ซึ่งดูไม่เป็นมืออาชีพอย่างมาก

**`coerce_enum` แก้ยังไง** (จาก `common_schema.py`):
```python
def coerce_enum(enum_cls, raw, default=None):
    if raw is None: return default
    if isinstance(raw, enum_cls): return raw          # เป็น enum อยู่แล้ว
    text = str(raw)
    if "." in text:
        text = text.rsplit(".", 1)[-1]                # ตัด "SessionStatus." ทิ้ง เหลือ "COMPLETED"
    try:
        return enum_cls(text)                         # ลองแปลงตรง ๆ
    except ValueError:
        for member in enum_cls:                       # ลองเทียบแบบไม่สนตัวพิมพ์
            if member.value.lower() == text.lower() or member.name.lower() == text.lower():
                return member
    return default
```

3 ชั้นการกู้: ตัด prefix → แปลงตรง ๆ → เทียบแบบไม่สนตัวพิมพ์ใหญ่เล็ก

> 💬 **ศัพท์ที่ควรใช้ตอนอธิบาย:** นี่คือ **backward compatibility** (ความเข้ากันได้ย้อนหลัง) — ระบบเวอร์ชันใหม่ยังอ่านข้อมูลที่เวอร์ชันเก่าเขียนไว้ได้ โดยไม่ต้องล้างฐานข้อมูลทิ้ง
> ในระบบที่มีข้อมูลผู้ป่วยจริงอยู่แล้ว การล้าง DB ไม่ใช่ทางเลือก จึงต้องเขียนโค้ดให้ทนกับข้อมูลเก่า

**บรรทัด 423:** `s_status.value if s_status else s.status` — ถ้าแปลงไม่ได้เลย ให้ส่งค่าดิบไปแทนการพัง (**graceful degradation** = เสื่อมลงอย่างนุ่มนวล ไม่ล่มทั้งระบบ)

### 11.2 บรรทัด 425–452: ประกอบข้อมูลแต่ละแถว

```python
425         ai_confidence = None
426         if is_completed and s.session_result:
427             ai_confidence = s.session_result.final_confidence
428         attention_alert = db.query(Alert).filter(
429             Alert.session_id == s.session_id,
430             Alert.alert_type == "high_risk_attention",
431             Alert.status == "open",
432         ).first()
433
434         res.append({
435             "session_id": s.session_id,
...
438             "start_time": s.start_time.isoformat() if s.start_time else None,
...
446             "ai_label": (
447                 coerce_enum(PredictionLabel, s.session_result.final_label, PredictionLabel.UNKNOWN).value
448                 if is_completed and s.session_result else None
449             ),
450             "ai_confidence": ai_confidence,
451             "requires_attention": attention_alert is not None,
452         })
453     return {"sessions": res}
```

**บรรทัด 438: `.isoformat()`**
แปลง `datetime` เป็นข้อความมาตรฐาน **ISO 8601**: `2026-08-16T10:30:45`
เป็นรูปแบบที่ JavaScript อ่านได้ด้วย `new Date(...)` ทันที และเรียงลำดับตามตัวอักษรแล้วได้ลำดับเวลาที่ถูกต้องพอดี
`if s.start_time else None` — ป้องกัน `AttributeError` เมื่อค่าเป็น `None`

**บรรทัด 446–449: ค่า fallback ที่ออกแบบมาดี**
```python
coerce_enum(PredictionLabel, s.session_result.final_label, PredictionLabel.UNKNOWN)
                                                            └── ถ้าแปลงไม่ได้ ให้เป็น "Unknown"
```
**เลือก `UNKNOWN` ไม่ใช่ `NORMAL`** — สำคัญมากในบริบทการแพทย์!
ถ้าเดาไม่ออกแล้วบอกว่า "ปกติ" = อาจทำให้หมอมองข้ามเคสอันตราย
บอกว่า "ไม่ทราบ" = หมอรู้ว่าต้องไปดูเอง
> นี่คือหลักการเดียวกับ safety gate ที่ให้สถานะ `REFUSED` — **ระบบนี้ออกแบบให้ "ไม่รู้" ดีกว่า "เดาแล้วผิด" อย่างสม่ำเสมอทุกจุด**

**บรรทัด 453: `return {"sessions": res}`**
ห่อลิสต์ไว้ใน object แทนการคืนลิสต์เปล่า ๆ

**ทำไมต้องห่อ?** 2 เหตุผล:
1. **ขยายได้ในอนาคต** — เพิ่ม `{"sessions": [...], "total": 100, "page": 1}` ได้โดยไม่ทำให้ client เดิมพัง
2. **ความปลอดภัย** — มีช่องโหว่เก่าของ JSON array ที่อยู่ระดับบนสุด (JSON hijacking) การห่อด้วย object เป็นแนวปฏิบัติที่ปลอดภัยกว่า

**⚠️ อีกหนึ่ง N+1** — บรรทัด 428 query alert ทีละเซสชันในลูป

**⚠️ ไม่มี pagination (การแบ่งหน้า)** — ถ้าผู้ป่วยมี 10,000 เซสชัน จะคืนทั้งหมดในครั้งเดียว
วิธีแก้มาตรฐาน: เพิ่ม `limit` และ `offset`
```python
def list_sessions(limit: int = 50, offset: int = 0, ...):
    sessions = db.query(EcgSession)...offset(offset).limit(limit).all()
```
> 💬 เตรียมตอบไว้ได้ ถ้าถูกถามว่า "ถ้ามีข้อมูลเยอะ ๆ ระบบจะเป็นยังไง"

---

## ส่วนที่ 12: บรรทัด 456–470 — สถานะประมวลผล + การแจ้งเตือน

### 12.1 บรรทัด 456–463: เช็กสถานะ

```python
456 @app.get("/v1/sessions/{session_id}/status", response_model=ProcessingStatusSchema, tags=["Sessions"])
457 def get_processing_status(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
458     """Poll-safe lifecycle endpoint; available before an analysis result exists."""
459     if not PermissionService.can_view_session(db, current_user, session_id):
460         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this session")
461     session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
462     from services.processing_status_service import ProcessingStatusService
463     return ProcessingStatusService.serialize(session)
```

**บรรทัด 456: Path Parameter**
`{session_id}` ใน URL + `session_id: str` ในฟังก์ชัน = FastAPI ดึงค่าจาก URL ให้อัตโนมัติ
```
GET /v1/sessions/abc-123/status   →   session_id = "abc-123"
```

**บรรทัด 458: "Poll-safe" หมายความว่าอะไร**
**Polling** = การถามซ้ำ ๆ เป็นระยะ ("เสร็จยัง? เสร็จยัง?")
แอปมือถือเรียก endpoint นี้ทุก 2–3 วินาทีหลังอัปโหลด เพื่อรอผล
"Poll-safe" = ออกแบบมาให้เรียกถี่ ๆ ได้ — เบา, ไม่เปลี่ยนแปลงข้อมูล, และ **ตอบได้แม้ผลวิเคราะห์ยังไม่มี**

> 💬 **ทางเลือกอื่นที่ควรรู้:** ถ้าไม่ใช้ polling ก็ใช้ **WebSocket** (เปิดช่องสื่อสารค้างไว้ให้เซิร์ฟเวอร์ push ได้) หรือ **Server-Sent Events** ซึ่งประหยัดกว่า แต่ซับซ้อนกว่ามาก
> polling เหมาะกับ scope นี้เพราะงานเสร็จภายในไม่กี่วินาที

**บรรทัด 459: ★ เปลี่ยนมาใช้ `PermissionService` แล้ว**
ต่างจาก endpoint ก่อนหน้าที่เขียนตรรกะสิทธิ์ในตัวเอง — **ตรงนี้ถูกต้องตามสถาปัตยกรรมมากกว่า** เพราะย้ายไปอยู่ชั้น service

```python
# services/permission_service.py
def can_view_session(db, requester, session_id) -> bool:
    ...ตรวจว่าเป็นเจ้าของ หรือมี permission...
```

Endpoint ที่ใช้แพตเทิร์นนี้: บรรทัด 459, 482, 498, 530 — **4 ตัวหลังของไฟล์**
สะท้อนว่าโค้ดค่อย ๆ ถูกปรับปรุงไปในทางที่ดีขึ้นตามเวลา (endpoint ที่เขียนทีหลังสะอาดกว่า)

**⚠️ บั๊กที่ควรรู้ในบรรทัด 461:**
```python
session = db.query(EcgSession).filter(...).first()   # อาจได้ None
return ProcessingStatusService.serialize(session)     # แล้วส่ง None เข้าไป
```
ไม่มีการเช็ก `if not session: raise HTTPException(404)`
ในทางปฏิบัติ `can_view_session` น่าจะคืน `False` อยู่แล้วถ้าไม่มีเซสชัน (ทำให้ได้ 403 แทน 404) แต่การพึ่งพาผลข้างเคียงแบบนี้เปราะบาง — **ควรเช็กให้ชัดเจน**

**สิ่งที่ `ProcessingStatusSchema` คืนมา:**
```python
session_id, status, message, status_updated_at,
processing_started_at, processing_finished_at,
terminal: bool      # จบแล้วหรือยัง (completed/failed/refused = จบ)
retryable: bool     # ลองใหม่ได้ไหม
stalled: bool       # ค้างนานผิดปกติไหม ★
```
3 ฟิลด์ท้ายเป็น **ข้อมูลที่คำนวณให้แล้ว** ไม่ใช่ค่าดิบจาก DB
→ ฝั่งแอปไม่ต้องรู้ว่าสถานะไหนถือว่าจบ แค่เช็ก `terminal` ก็พอ
**นี่คือการออกแบบ API ที่ดี: ย้ายตรรกะไปไว้ที่เซิร์ฟเวอร์ เพื่อให้ client ทุกตัว (แอป + เว็บ) ตัดสินใจตรงกันเสมอ**

### 12.2 บรรทัด 466–470: รายการแจ้งเตือน

```python
466 @app.get("/v1/alerts", response_model=AlertListSchema, tags=["Alerts"])
467 def list_attention_alerts(open_only: bool = True, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
468     """Returns only alerts belonging to the patient or explicitly shared patients."""
469     from services.alert_service import AlertService
470     return AlertListSchema(alerts=AlertService.list_visible(db, current_user, open_only=open_only))
```

**endpoint ที่สะอาดที่สุดในกลุ่มที่ซับซ้อน** — ตรรกะสิทธิ์ทั้งหมดอยู่ใน `AlertService.list_visible()`

**บรรทัด 467: `open_only: bool = True`**
- เป็น query parameter ชนิด boolean
- **ค่าเริ่มต้นคือ `True`** = ถ้าไม่ระบุ จะเห็นเฉพาะที่ยังไม่จัดการ ซึ่งเป็นสิ่งที่หมอต้องการ 99% ของเวลา
- FastAPI แปลง `?open_only=false`, `?open_only=0`, `?open_only=False` เป็น `False` ให้อัตโนมัติ

> 💬 **หลักการออกแบบ API: ค่าเริ่มต้นควรเป็นสิ่งที่ผู้ใช้ต้องการบ่อยที่สุด** ("sensible defaults")

---

## ส่วนที่ 13: บรรทัด 473–521 — สัญญาณดิบ + ผลระดับ beat

### 13.1 บรรทัด 473–491: ดึงสัญญาณไปวาดกราฟ

```python
473 @app.get("/v1/sessions/{session_id}/signal", tags=["Sessions"])
474 def get_session_signal(
475     session_id: str,
476     start_sample: Optional[int] = None,
477     end_sample: Optional[int] = None,
478     db: Session = Depends(get_db),
479     current_user: User = Depends(get_current_user)
480 ):
481     """Returns downsampled or high-resolution sliced ECG signal with R-peak markers."""
482     if not PermissionService.can_view_session(db, current_user, session_id):
483         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this session data")
484
485     from services.signal_service import SignalService
486     return SignalService.get_signal_for_session(
487         db=db, session_id=session_id, start_sample=start_sample, end_sample=end_sample
488     )
```

**บรรทัด 476–477: พารามิเตอร์ที่แก้ปัญหาจริง**

ปัญหา: ECG 5 นาที ที่ 100 Hz = 30,000 จุดข้อมูล → ส่งทั้งหมดเป็น JSON = ไฟล์ใหญ่มากและเบราว์เซอร์วาดไม่ไหว

วิธีแก้ 2 โหมด:

| โหมด | พารามิเตอร์ | ทำอะไร | ใช้ตอน |
|---|---|---|---|
| **ภาพรวม** | ไม่ส่ง | **Downsample** = ลดจำนวนจุด (เช่นเหลือ 1 ใน 10) | ดูภาพรวมทั้งเซสชัน |
| **ซูม** | `start_sample`, `end_sample` | ตัดเฉพาะช่วงที่ขอ ความละเอียดเต็ม | หมอซูมดูจุดผิดปกติ |

> **Downsampling** = การลดจำนวนจุดข้อมูล ตาคนดูจอความละเอียด 1920 พิกเซล มองไม่ออกอยู่ดีว่ามี 30,000 จุดหรือ 2,000 จุด แต่ขนาดข้อมูลต่างกัน 15 เท่า

**ทำไมใช้ "sample index" ไม่ใช้ "เวลาเป็นวินาที"?**
เพราะ sample index เป็นจำนวนเต็มที่ตรงกับตำแหน่งในอาเรย์เป๊ะ ๆ ไม่มีปัญหาการปัดเศษของทศนิยม
และ R-peak ก็เก็บเป็น index เหมือนกัน → **จับคู่กันได้แม่นยำ ไม่มีคลาดเคลื่อน**

### 13.2 บรรทัด 495–521: ผลวิเคราะห์ระดับ beat

```python
495 @app.get("/v1/sessions/{session_id}/beats", tags=["Sessions"])
496 def get_session_beats(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
497     """Returns beat-level morphology analysis for a session."""
498     if not PermissionService.can_view_session(db, current_user, session_id):
499         raise HTTPException(status_code=403, detail="Access denied to this session data")
500
501     from database.models import EcgBeat, BeatAnalysis, EcgWindow
502     windows = db.query(EcgWindow).filter(EcgWindow.session_id == session_id).all()
503     window_ids = [w.window_id for w in windows]
504
505     beats_data = []
506     for beat in db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).order_by(EcgBeat.beat_start).all():
507         ba = db.query(BeatAnalysis).filter(BeatAnalysis.beat_id == beat.beat_id).first()
508         beats_data.append({
509             "beat_id": beat.beat_id,
...
515             "p_abnormality": ba.p_abnormality if ba else None,
516             "qrs_abnormality": ba.qrs_abnormality if ba else None,
517             "t_abnormality": ba.t_abnormality if ba else None,
518             "beat_label": ba.beat_label if ba else None,
519             "beat_confidence": ba.beat_confidence if ba else None,
520         })
521     return {"session_id": session_id, "beats": beats_data}
```

**บรรทัด 502–506: ไล่ตามลำดับชั้นของข้อมูล**

```
EcgSession  (การวัด 1 ครั้ง)
    └── EcgWindow  (หน้าต่าง 10 วินาที)     ← บรรทัด 502
            └── EcgBeat  (การเต้น 1 ครั้ง)   ← บรรทัด 506
                    └── BeatAnalysis  (ผล AI ของ beat นั้น)  ← บรรทัด 507
```

`EcgBeat` ผูกกับ `window_id` ไม่ใช่ `session_id` โดยตรง จึงต้องดึง window ก่อนแล้วค่อยใช้ `.in_(window_ids)`

**บรรทัด 506: `.order_by(EcgBeat.beat_start)`** — เรียงตามเวลา สำคัญมากสำหรับการวาดกราฟ ไม่งั้นเส้นจะกระโดดไปมา

**บรรทัด 515–519: แพตเทิร์น `X if ba else None`**
`BeatAnalysis` อาจไม่มี (ถ้า AI ยังวิเคราะห์ไม่เสร็จ หรือ beat นั้นคุณภาพต่ำเกินไป)
การเขียนแบบนี้ทำให้คืน `null` ไปให้หน้าจอ **แทนที่จะพังทั้ง endpoint** เพราะ beat เดียวไม่มีผล

**⚠️ N+1 อีกครั้งในบรรทัด 507** — สาหัสที่สุดในไฟล์นี้
ECG 5 นาที ที่หัวใจเต้น 70 ครั้ง/นาที ≈ **350 beats** → 350 queries ต่อ 1 คำขอ

**วิธีแก้:**
```python
beats = db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).order_by(EcgBeat.beat_start).all()
analyses = db.query(BeatAnalysis).filter(BeatAnalysis.beat_id.in_([b.beat_id for b in beats])).all()
analysis_map = {a.beat_id: a for a in analyses}     # สร้าง dictionary สำหรับค้นหาเร็ว
for beat in beats:
    ba = analysis_map.get(beat.beat_id)             # ค้นจากหน่วยความจำ ไม่ต้องแตะ DB
```
**เหลือ 3 queries คงที่ ไม่ว่าจะมีกี่ beat**

> 💬 **นี่คือจุดที่ดีที่สุดในการแสดงว่าเราเข้าใจโค้ดของตัวเองจริง ๆ**
> ถ้ากรรมการถาม "มีอะไรที่รู้ว่ายังไม่ดีบ้าง" → ยกจุดนี้ พร้อมบอกวิธีแก้และประเมินผลกระทบ (350 queries → 3)
> การรู้ข้อจำกัดของงานตัวเอง มีน้ำหนักมากกว่าการบอกว่าทุกอย่างสมบูรณ์แบบ

---

## ส่วนที่ 14: บรรทัด 524–535 — ผลวิเคราะห์ AI ฉบับเต็ม

```python
524 @app.get("/v1/analysis/{session_id}", response_model=AIAnalysisResponse, tags=["Analysis"])
525 def get_session_analysis(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
526     """
527     Retrieves the clinical AI reasoning results for a specific session.
528     Provides hierarchical probability outputs and reasoning explanation.
529     """
530     if not PermissionService.can_view_session(db, current_user, session_id):
531         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this analysis data")
532
533     return AnalysisService.get_analysis_by_session_id(
534         db=db, session_id=session_id, viewer_role=current_user.role_id
535     )
```

**Endpoint ปลายทางของทั้งระบบ** — เป็นจุดที่ผลลัพธ์ของงานทั้งหมดถูกส่งออกไป

### ★ บรรทัด 534: `viewer_role=current_user.role_id` — พารามิเตอร์ที่ฉลาดที่สุดในไฟล์

Endpoint อื่นส่งแค่ `db` กับ `session_id` แต่ตัวนี้ส่ง **บทบาทของผู้ดู** เข้าไปด้วย

**ทำไม?** เพราะ **คนละบทบาทควรเห็นข้อมูลคนละแบบ**

| ผู้ดู | ควรเห็น | เหตุผล |
|---|---|---|
| **หมอ** | ทุกอย่าง — ความน่าจะเป็นดิบ, ค่า calibration, ผลของแต่ละโมเดลก่อนรวม, เวอร์ชัน contract | หมอมีความรู้พอจะตีความและตรวจสอบ AI ได้ |
| **ผู้ป่วย / ผู้ดูแล** | สรุปเรียบง่าย | ตัวเลขดิบอาจทำให้ตกใจหรือตีความผิด เช่นเห็น "AF 0.35" แล้วคิดว่าเป็นโรคทั้งที่ยังไม่ถึงเกณฑ์ |

> 💬 **ประเด็นนี้ตอบได้ดีมากในเชิงจริยธรรมการแพทย์:**
> *"ระบบนี้ออกแบบให้ระดับรายละเอียดของข้อมูลสอดคล้องกับความสามารถในการตีความของผู้ดู — หมอเห็นข้อมูลเชิงลึกครบเพื่อตรวจสอบ AI ได้ ส่วนผู้ป่วยเห็นสรุปที่เข้าใจง่าย เพื่อลดความเสี่ยงจากการตีความผิดโดยไม่มีผู้เชี่ยวชาญกำกับครับ"*

**นี่คือการนำหลัก Explainable AI มาใช้จริง** — ไม่ใช่แค่ "อธิบายได้" แต่ "อธิบายให้เหมาะกับคนฟัง"

### สรุปโครงสร้าง endpoint สุดท้าย

```
3 บรรทัดจริง ๆ:
  ① ตรวจสิทธิ์      →  PermissionService
  ② เรียก service   →  AnalysisService
  ③ คืนค่า           →  FastAPI กรองตาม response_model
```
งานหนักทั้งหมด (ประกอบข้อมูล 3 ระดับ, สร้างคำอธิบาย, ตรวจ safety gate) อยู่ใน `analysis_service.py` 24 KB
**นี่คือรูปแบบที่ควรเป็นของทุก endpoint** — และเป็นเป้าหมายที่ endpoint อื่น ๆ ควรถูกปรับให้เป็นแบบนี้

---

## ส่วนที่ 15: แพตเทิร์นที่ใช้ซ้ำ — สรุปเพื่อเขียนใหม่เอง

ถ้าจำ 6 แพตเทิร์นนี้ได้ จะเขียน `main.py` ใหม่เองได้ทั้งไฟล์

### แพตเทิร์นที่ 1: โครง endpoint มาตรฐาน

```python
@app.<method>("<path>", response_model=<Schema>, status_code=<code>, tags=["<กลุ่ม>"])
def <ชื่อฟังก์ชัน>(
    <path_param>: str,                              # จาก URL
    <query_param>: Optional[str] = None,            # จาก ?key=value
    <body>: <PydanticSchema>,                       # จาก JSON body (POST)
    db: Session = Depends(get_db),                  # ฐานข้อมูล
    current_user: User = Depends(get_current_user), # ผู้ใช้ที่ล็อกอิน
):
    """คำอธิบายที่จะไปโผล่ในหน้า /docs"""
    # ① ตรวจสิทธิ์
    # ② เรียก service
    # ③ คืนค่า
```

### แพตเทิร์นที่ 2: ตรวจสิทธิ์ — 3 แบบที่ใช้ในไฟล์นี้

```python
# แบบ A: กรองด้วยตัวตนจาก token (ปลอดภัยที่สุด — ไม่ต้องเช็กอะไรเพิ่ม)
perms = db.query(X).filter(X.owner_user_id == current_user.user_id).all()

# แบบ B: สร้าง allow-list แล้วค่อยกรองให้แคบลง (ใช้เมื่อผู้ใช้ระบุ id มา)
allowed_ids = [...จากสิทธิ์จริงใน DB...]
if requested_id and requested_id not in allowed_ids:
    raise HTTPException(403, "Access denied")

# แบบ C: มอบให้ service ตัดสิน (สะอาดที่สุด — ควรใช้แบบนี้ทั้งหมด)
if not PermissionService.can_view_session(db, current_user, session_id):
    raise HTTPException(403, "Access denied")
```

### แพตเทิร์นที่ 3: เขียนโค้ดให้ทนต่อข้อมูลไม่ครบ

```python
value = obj.field if obj else None                    # object อาจเป็น None
time_str = dt.isoformat() if dt else None             # datetime อาจเป็น None
name = user.full_name or user.email                   # ถ้าไม่มีชื่อ ใช้อีเมลแทน
status = coerce_enum(Enum, raw, Enum.UNKNOWN)         # ข้อมูลเก่ารูปแบบเพี้ยน
flag = query.first() is not None                      # แปลงผลเป็น boolean สะอาด ๆ
```

### แพตเทิร์นที่ 4: จัดการข้อผิดพลาด

```python
try:
    result = Service.do_work(...)
    return result
except ValueError as e:              # ลูกค้าผิด
    logger.error(f"... {session_id}: {e}")
    raise HTTPException(400, detail=str(e))          # บอกละเอียดได้
except Exception as e:               # เราผิด (ต้องอยู่ล่างสุดเสมอ)
    logger.error(f"... {session_id}: {e}")
    raise HTTPException(500, detail="ข้อความกว้าง ๆ")  # ห้ามบอกรายละเอียด
```

### แพตเทิร์นที่ 5: ทำให้ idempotent

```python
existing = db.query(X).filter(...).first()
if existing:
    return BaseResponse(status="success", message="already done")   # ไม่ใช่ error
db.add(X(...))
db.commit()
```

### แพตเทิร์นที่ 6: ลำดับการประกาศ route

```python
@app.get("/v1/sessions/stats")              # ① static ก่อน
@app.get("/v1/sessions/{session_id}/status") # ② dynamic ทีหลัง
```

### ✅ เช็กลิสต์ก่อนเขียน endpoint ใหม่

```
□ เลือก method ถูกไหม (GET = อ่าน, POST = เขียน)
□ มี Depends(get_current_user) หรือยัง (ยกเว้น health/register/login)
□ ตรวจสิทธิ์แล้วหรือยัง (ไม่ใช่แค่ตรวจว่าล็อกอิน — ต้องตรวจว่ามีสิทธิ์กับข้อมูลชิ้นนั้น)
□ ตัวตนมาจาก token ไม่ใช่จากพารามิเตอร์ที่ client ส่งมา
□ มี response_model กรองฟิลด์อ่อนไหวออกหรือยัง
□ status_code ถูกไหม (สร้างของใหม่ = 201)
□ ถ้าเป็น static path ประกาศก่อน dynamic path หรือยัง
□ ตรรกะจริงอยู่ใน service ไม่ใช่ใน main.py
□ error 500 ไม่รั่วรายละเอียดภายในออกไป
□ log มี session_id / user_id ให้ตามรอยได้
```

---

## ส่วนที่ 16: จุดที่ควรรู้ว่ายังไม่สมบูรณ์

**เตรียมไว้ตอบคำถาม "มีอะไรที่จะปรับปรุงต่อ"** — การรู้ข้อจำกัดของงานตัวเองแสดงถึงความเข้าใจที่ลึกกว่าการบอกว่าทุกอย่างดีหมด

| # | จุด | บรรทัด | ผลกระทบ | วิธีแก้ |
|---|---|---|---|---|
| 1 | **N+1 query** — beats | 507 | 350 queries/คำขอ | ดึงทีเดียวแล้วทำ dictionary map → เหลือ 3 |
| 2 | **N+1 query** — patients | 311, 326 | 2×N queries | `joinedload` + `.count()` |
| 3 | **N+1 query** — sessions | 428 | N queries | ดึง alert ทีเดียวด้วย `.in_()` |
| 4 | **N+1 query** — permissions | 206 | N queries | `joinedload` |
| 5 | **ไม่มี pagination** | 401, 495 | ข้อมูลเยอะ = ตอบช้า/หน่วยความจำเต็ม | เพิ่ม `limit` / `offset` |
| 6 | **โค้ดตรวจสิทธิ์ซ้ำ 3 ที่** | 386–396, 404–416 | แก้บั๊กที่เดียวแล้วลืมที่อื่น | รวมเป็นฟังก์ชันเดียว |
| 7 | **ไม่เช็ก session เป็น None** | 461 | อาจเกิด error ไม่ชัดเจน | เพิ่ม `if not session: raise 404` |
| 8 | **`on_event` deprecated** | 64 | จะใช้ไม่ได้ในเวอร์ชันอนาคต | เปลี่ยนเป็น lifespan |
| 9 | **import กระจัดกระจาย** | 32, 196, 288 | อ่านยาก ผิด PEP 8 | รวมไว้บนสุด (ยกเว้นตัวที่กัน circular import โดยตั้งใจ) |
| 10 | **`RoleChecker` ไม่ถูกใช้** | 16 | โค้ดตาย | ลบทิ้ง หรือเอามาใช้จริง |
| 11 | **revoke ไม่ idempotent** | 277–281 | ไม่สม่ำเสมอกับ grant | คืน success เมื่อไม่มีอะไรให้ลบ |
| 12 | **`stats` ไม่มี response_model** | 380 | เอกสารไม่ครบ ไม่กรองฟิลด์ | เพิ่ม schema |
| 13 | **ลบสิทธิ์แบบ hard delete** | 283 | ไม่เหลือประวัติการเข้าถึง | เปลี่ยนเป็น soft delete (`revoked_at`) |
| 14 | **UUID ตัดเหลือ 8 ตัว** | 248 | โอกาสชนกันที่ ~65k แถว | ใช้ UUID เต็ม + unique constraint |
| 15 | **BackgroundTasks หายเมื่อรีสตาร์ต** | 353 | งานค้างไม่ถูกรันต่อ | ใช้ task queue จริง (Celery/RQ) |

### 💬 วิธีตอบให้ดูดี

> *"ครับ ผมทราบข้อจำกัดหลัก 3 กลุ่มครับ*
>
> *กลุ่มแรกคือ **ประสิทธิภาพ** — มีปัญหา N+1 query อยู่หลายจุด โดยจุดที่หนักที่สุดคือ endpoint ดึงข้อมูลระดับ beat ที่ยิง query เท่าจำนวน beat ประมาณ 350 ครั้งต่อคำขอ วิธีแก้คือดึงข้อมูลมาครั้งเดียวแล้วทำ mapping ในหน่วยความจำ จะเหลือ 3 queries คงที่ครับ ที่ scale ปัจจุบันยังไม่กระทบการใช้งาน แต่เป็นสิ่งแรกที่ควรแก้ถ้าขยายระบบ*
>
> *กลุ่มที่สองคือ **ความสม่ำเสมอของโค้ด** — ตรรกะตรวจสิทธิ์ถูกเขียนซ้ำใน 3 endpoint ควรรวมเป็นฟังก์ชันเดียว จะเห็นได้ว่า endpoint ที่เขียนทีหลังใช้ `PermissionService` แล้ว ซึ่งเป็นทิศทางที่ถูกต้อง เหลือแค่ปรับตัวเก่าให้ตามครับ*
>
> *กลุ่มที่สามคือ **ความทนทาน** — BackgroundTasks รันใน process เดียวกับเซิร์ฟเวอร์ ถ้ารีสตาร์ตกลางคันงานจะหาย ระบบมีฟิลด์ `stalled` ไว้ตรวจจับกรณีนี้แล้ว แต่ทางที่ดีกว่าคือย้ายไปใช้ task queue อย่าง Celery ที่เก็บคิวไว้นอก process และลองใหม่อัตโนมัติได้ครับ*
>
> *ส่วนด้านความปลอดภัยผมค่อนข้างมั่นใจครับ — ตัวตนมาจาก token เสมอ ไม่เชื่อค่าจาก client, มี response_model กรองฟิลด์อ่อนไหว, error 500 ไม่รั่วข้อมูลภายใน และข้อมูล seed ถูกล็อกไม่ให้ขึ้น production ครับ"*

---

## ภาคผนวก: ตารางสรุป endpoint ทั้ง 16 ตัว

| # | Method | Path | ต้องล็อกอิน | ตรวจสิทธิ์แบบ | เรียก service | บรรทัด |
|---|---|---|---|---|---|---|
| 1 | GET | `/` | ❌ | — | — | 174 |
| 2 | POST | `/v1/auth/register` | ❌ | — | AuthService | 181 |
| 3 | POST | `/v1/auth/login` | ❌ | — | AuthService | 185 |
| 4 | GET | `/v1/auth/me` | ✅ | (token เอง) | — | 189 |
| 5 | GET | `/v1/permissions` | ✅ | A (จาก token) | — | 199 |
| 6 | POST | `/v1/permissions/grant` | ✅ | A | — | 219 |
| 7 | POST | `/v1/permissions/revoke` | ✅ | A | — | 257 |
| 8 | GET | `/v1/patients` | ✅ | A + role | — | 291 |
| 9 | POST | `/v1/sessions` | ✅ | เขียนทับ user_id | UploadService | 352 |
| 10 | GET | `/v1/sessions/stats` | ✅ | B (allow-list) | StatsService | 380 |
| 11 | GET | `/v1/sessions` | ✅ | B | — | 401 |
| 12 | GET | `/v1/sessions/{id}/status` | ✅ | **C** (Service) | ProcessingStatusService | 456 |
| 13 | GET | `/v1/alerts` | ✅ | **C** (ใน service) | AlertService | 466 |
| 14 | GET | `/v1/sessions/{id}/signal` | ✅ | **C** | SignalService | 473 |
| 15 | GET | `/v1/sessions/{id}/beats` | ✅ | **C** | — | 495 |
| 16 | GET | `/v1/analysis/{id}` | ✅ | **C** | AnalysisService | 524 |

**อ่านตารางนี้แล้วเห็นอะไร:**
- 13 จาก 16 ตัวต้องล็อกอิน — 3 ตัวที่ไม่ต้องคือ health, register, login ซึ่งถูกต้องตามเหตุผล
- **แบบ C (มอบให้ service ตัดสิน) กระจุกอยู่ที่ endpoint ท้าย ๆ ไฟล์** = โค้ดที่เขียนทีหลังสะอาดกว่า สะท้อนการเรียนรู้ระหว่างการพัฒนา
- 5 endpoint ยัง query DB ตรงใน `main.py` = จุดที่ควรย้ายไปชั้น service ต่อไป
