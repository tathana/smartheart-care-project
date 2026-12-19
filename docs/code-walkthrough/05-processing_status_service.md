# `processing_status_service.py` — คู่มืออธิบายโค้ดแบบประกบบรรทัด

> ไฟล์: `smart-heart-backend/services/processing_status_service.py` (61 บรรทัด)
> ผู้รับผิดชอบ: คนที่ 3 — ผลวิเคราะห์และ application services
> เอกสารนี้ทำไว้เพื่อเตรียมตอบคำถามกรรมการ อ่านประกบกับไฟล์โค้ดจริง

---

## 1. ภาพรวม: ไฟล์นี้ทำอะไร

`ProcessingStatusService` คือ **เจ้าของวงจรชีวิตของงานประมวลผล ECG ที่ผู้ใช้มองเห็น**

```python
class ProcessingStatusService:
    """Owns the externally visible lifecycle of an ECG processing job."""
```

คำว่า **"externally visible"** สำคัญ — ไฟล์นี้ไม่ได้จัดการสถานะภายในของ pipeline แต่จัดการ **สิ่งที่ผู้ใช้เห็นบนหน้าจอ** ว่า "กำลังอัปโหลด / กำลังวิเคราะห์ / เสร็จแล้ว / ปฏิเสธ / ล้มเหลว"

**ปัญหาที่ไฟล์นี้แก้:** แอปมือถือต้องรู้ว่าผลวิเคราะห์เสร็จหรือยัง แต่จะให้ไป poll `/v1/analysis/{id}` ไม่ได้ เพราะ endpoint นั้นคืน **404 เมื่อยังไม่มีผล** (`analysis_service.py:110-115`) ซึ่งแยกไม่ออกว่า "ยังไม่เสร็จ" หรือ "ไม่มี session นี้" จึงต้องมี endpoint สถานะแยกที่ตอบได้ตั้งแต่วินาทีแรกที่อัปโหลด

**ตำแหน่งในระบบ:**

```
[แอปมือถือ] --อัปโหลด--> main.py --> transition(session, UPLOADED)
                                             |
                        inference_service --> transition(session, PROCESSING)
                                             |
                        วิเคราะห์เสร็จ    --> transition(session, COMPLETED / REFUSED / FAILED)

[แอปมือถือ] --GET /v1/sessions/{id}/status ทุก N วินาที--> main.py:456
                                             |
                              PermissionService.can_view_session()   ← ด่านสิทธิ์
                                             |
                              ProcessingStatusService.serialize()    ← ไฟล์นี้
```

---

## 2. อธิบายทีละบล็อก

### 2.1 บรรทัด 12–19 — นิยามสถานะและข้อความประจำสถานะ

```python
DEFAULT_MESSAGES = {
    SessionStatus.UPLOADED:   "ECG uploaded; analysis is queued.",
    SessionStatus.PROCESSING: "AI analysis is in progress.",
    SessionStatus.COMPLETED:  "Analysis completed.",
    SessionStatus.REFUSED:    "AI result unavailable because the signal did not pass the safety gate.",
    SessionStatus.FAILED:     "Analysis could not be completed. Please retry or contact support.",
}
TERMINAL = {SessionStatus.COMPLETED, SessionStatus.REFUSED, SessionStatus.FAILED}
```

**วิเคราะห์ถ้อยคำ — จุดที่กรรมการด้านการออกแบบประสบการณ์ผู้ใช้จะสนใจ:**

| สถานะ | ข้อความ | เจตนา |
|---|---|---|
| `REFUSED` | *"AI result unavailable because the signal did not pass the safety gate"* | **บอกเหตุผล** ไม่ใช่แค่ "ล้มเหลว" — ผู้ใช้รู้ว่าต้องแก้ที่การวางอุปกรณ์ |
| `FAILED` | *"Analysis could not be completed. Please retry or contact support."* | **ไม่บอกรายละเอียดทางเทคนิค** ป้องกันการรั่วไหลของข้อมูลภายในระบบ |

ความแตกต่างนี้ตรงกับ `failed_policy` ในไฟล์สัญญาที่เขียนว่า *"Return a non-sensitive failure message and permit retry"*

**สำคัญ: `REFUSED` กับ `FAILED` เป็นคนละสถานะโดยเจตนา**

| | `REFUSED` | `FAILED` |
|---|---|---|
| ความหมาย | ระบบทำงานถูกต้อง แต่ **สัญญาณไม่ดีพอ** | ระบบเองมีปัญหา (บั๊ก, ทรัพยากรไม่พอ) |
| ใครผิด | สภาพการวัด | ระบบ |
| ผู้ใช้ทำอะไรได้ | ปรับการวางอิเล็กโทรด แล้ววัดใหม่ | ลองใหม่ หรือติดต่อฝ่ายสนับสนุน |

การรวมสองอย่างนี้เป็น "ล้มเหลว" อย่างเดียวจะทำให้ผู้ใช้ไม่รู้ว่าต้องแก้ที่ตัวเองหรือรอระบบ

### 2.2 บรรทัด 21–33 — `transition()`: การเปลี่ยนสถานะ

```python
@classmethod
def transition(cls, session: EcgSession, target: SessionStatus, message: Optional[str] = None) -> None:
    now = datetime.now(timezone.utc)
    session.status = target.value
    session.status_message = message or cls.DEFAULT_MESSAGES[target]
    session.status_updated_at = now
    if target == SessionStatus.PROCESSING:
        session.processing_started_at = now
        session.processing_finished_at = None
    elif target in cls.TERMINAL:
        session.processing_finished_at = now
```

**จุดที่ 1 — `session.status = target.value` ไม่ใช่ `target`**

บรรทัด 26 เขียน `.value` (สตริง `"processing"`) ไม่ใช่ตัว enum นี่คือการแก้ปัญหาที่ต้นทางของบั๊ก enum-repr ที่กล่าวถึงใน `02-stats_service.md` — ถ้าเขียนตัว enum ลงคอลัมน์ `String` ตรง ๆ SQLAlchemy จะแปลงด้วย `str()` ได้เป็น `"SessionStatus.PROCESSING"` ซึ่งผิด **ตั้งแต่แก้จุดนี้ ข้อมูลใหม่ทั้งหมดจึงถูกต้อง เหลือแค่ข้อมูลเก่าที่ต้องรองรับตอนอ่าน**

**จุดที่ 2 — `datetime.now(timezone.utc)` มี timezone กำกับ**

ใช้เวลาที่มี timezone (aware datetime) ไม่ใช่ `datetime.utcnow()` ที่ไม่มี timezone (naive) การเปรียบเทียบเวลา aware กับ naive จะโยน `TypeError` ทันที ซึ่งเป็นบั๊กที่พบบ่อยมาก โค้ดนี้เลือกทางที่ถูก

**จุดที่ 3 — `processing_finished_at = None` เมื่อกลับเข้า PROCESSING**

บรรทัด 31 — ถ้า session ถูกวิเคราะห์ใหม่ ต้องล้างเวลาสิ้นสุดของรอบก่อนออก ไม่งั้นจะเหลือค่าเวลาเก่าค้างอยู่ทำให้ระยะเวลาประมวลผลคำนวณผิด (เวลาจบอยู่ก่อนเวลาเริ่ม)

**จุดที่ 4 — คืน `None` และไม่ commit**

เมธอดนี้แค่แก้ค่าใน object ORM ไม่ได้ `db.commit()` เอง ผู้เรียกเป็นคนควบคุมขอบเขต transaction — ทำให้การเปลี่ยนสถานะเป็นส่วนหนึ่งของ transaction เดียวกับการเขียนผลวิเคราะห์ได้ ถ้าอย่างใดอย่างหนึ่งล้ม จะย้อนกลับพร้อมกันทั้งหมด **ไม่มีทางเกิดกรณี "สถานะบอกเสร็จแล้วแต่ไม่มีผล"**

### 2.3 บรรทัด 35–50 — `serialize()`: แปลงสถานะเป็นผลลัพธ์ API

```python
@classmethod
def serialize(cls, session: EcgSession) -> ProcessingStatusSchema:
    # Tolerate legacy rows that stored the status as an enum repr.
    status = coerce_enum(SessionStatus, session.status, SessionStatus.FAILED)
```

บรรทัด 38 — เรียก `coerce_enum()` จาก `schemas/common_schema.py:25` ซึ่งเป็นฟังก์ชันกลางที่จัดการข้อมูลเก่าอย่างเป็นระบบ:

```python
def coerce_enum(enum_cls, raw, default=None):
    if raw is None: return default
    if isinstance(raw, enum_cls): return raw
    text = str(raw)
    if "." in text:
        text = text.rsplit(".", 1)[-1]      # ตัด "SessionStatus." ออก
    try:
        return enum_cls(text)
    except ValueError:
        for member in enum_cls:              # ลองเทียบแบบไม่สนตัวพิมพ์
            if member.value.lower() == text.lower() or member.name.lower() == text.lower():
                return member
    return default
```

ลำดับการพยายาม 4 ขั้น: เป็น enum อยู่แล้ว → ตัด prefix → แปลงตรง ๆ → เทียบแบบไม่สนตัวพิมพ์ → ถ้าไม่ได้เลยคืนค่าตั้งต้น

**ค่าตั้งต้นคือ `SessionStatus.FAILED`** — เป็นการเลือกแบบ fail-safe: ถ้าอ่านสถานะไม่ออก ให้บอกว่าล้มเหลว (ซึ่งผู้ใช้ลองใหม่ได้) ดีกว่าบอกว่าเสร็จแล้ว (ซึ่งจะทำให้ผู้ใช้รอผลที่ไม่มีอยู่จริง)

```python
from services.alert_service import AlertService
contract, _ = AlertService.load_contract()
stale_after = timedelta(seconds=contract["processing_stale_after_seconds"])
```

บรรทัด 40–42 — **เกณฑ์ "งานค้าง" มาจากไฟล์สัญญา ไม่ได้ hardcode** ค่าปัจจุบันคือ 900 วินาที (15 นาที) ตามที่ประกาศใน `alert_processing_contract.json` และผ่านการตรวจว่าเป็นจำนวนเต็มบวกแล้วที่ `alert_service.py:39-40`

การ import ภายในฟังก์ชัน (ไม่ใช่บนหัวไฟล์) เป็นการหลีกเลี่ยง circular import

```python
updated_at = session.status_updated_at
if updated_at is not None and updated_at.tzinfo is None:
    updated_at = updated_at.replace(tzinfo=timezone.utc)
```

บรรทัด 44–45 — **การจัดการ timezone ของข้อมูลเก่า** แถวที่บันทึกก่อนที่ระบบจะใช้ aware datetime อาจมี `tzinfo` เป็น `None` ถ้าเอาไปลบกับ `now` ที่เป็น aware จะโยน `TypeError` ทันที โค้ดจึงเติม UTC ให้ก่อน (สมมติว่าค่าเก่าเป็น UTC ซึ่งถูกต้องเพราะระบบใช้ UTC มาตลอด)

```python
stalled = (
    status == SessionStatus.PROCESSING
    and updated_at is not None
    and now - updated_at > stale_after
)
```

บรรทัด 46–50 — **ธง "งานค้าง"** ต้องครบ 3 เงื่อนไข: กำลังประมวลผลอยู่ + มีเวลาบันทึกไว้ + เกินเกณฑ์เวลาแล้ว

จุดประสงค์: ถ้า worker ตายกลางทาง session จะค้างที่ `processing` ตลอดกาลและแอปจะ poll ไม่รู้จบ ธงนี้ทำให้หน้าจอบอกผู้ใช้ได้ว่า "งานนี้น่าจะมีปัญหา ลองใหม่ได้" โดยที่ไม่ต้องมี process แยกคอยกวาดล้าง

**สังเกตว่าธงนี้คำนวณ ณ เวลาที่อ่าน (read time) ไม่ได้เขียนลงฐานข้อมูล** — เป็นการออกแบบที่ดี เพราะไม่ต้องมี background job และไม่มีปัญหาข้อมูลไม่ตรงกัน

### 2.4 บรรทัด 51–61 — โครงสร้างผลลัพธ์

```python
return ProcessingStatusSchema(
    session_id=session.session_id,
    status=status,
    message=session.status_message or cls.DEFAULT_MESSAGES[status],
    status_updated_at=session.status_updated_at,
    processing_started_at=session.processing_started_at,
    processing_finished_at=session.processing_finished_at,
    terminal=status in cls.TERMINAL,
    retryable=status in {SessionStatus.REFUSED, SessionStatus.FAILED},
    stalled=stalled,
)
```

**สามฟิลด์สุดท้ายคือหัวใจของสัญญานี้** เพราะบอก **สิ่งที่ client ต้องทำต่อ** โดยที่ client ไม่ต้องรู้กติกาภายใน:

| ฟิลด์ | ความหมายสำหรับ client |
|---|---|
| `terminal` | `true` = หยุด poll ได้แล้ว จบแล้วไม่ว่าผลจะเป็นอย่างไร |
| `retryable` | `true` = แสดงปุ่ม "ลองใหม่" ให้ผู้ใช้ |
| `stalled` | `true` = แม้ยังไม่จบ แต่น่าจะมีปัญหา ควรเตือนผู้ใช้ |

**นี่คือหลักการออกแบบ API ที่ดี** — แทนที่จะให้ client เขียนโค้ดว่า `if status == "completed" or status == "refused" or status == "failed": stop_polling()` ซึ่งจะพังเมื่อเพิ่มสถานะใหม่ในอนาคต เซิร์ฟเวอร์บอกมาตรง ๆ ว่า `terminal: true`

ตารางความหมายรวม:

| สถานะ | terminal | retryable | หน้าจอควรแสดง |
|---|---|---|---|
| `uploaded` | false | false | หมุนรอ |
| `processing` | false | false | หมุนรอ (+ เตือนถ้า `stalled`) |
| `completed` | **true** | false | ไปหน้าผลวิเคราะห์ |
| `refused` | **true** | **true** | อธิบายว่าสัญญาณไม่ดี + ปุ่มวัดใหม่ |
| `failed` | **true** | **true** | ขออภัย + ปุ่มลองใหม่ |

---

## 3. สรุปสัญญา Input / Output

| เมธอด | Input | Output | หมายเหตุ |
|---|---|---|---|
| `transition(session, target, message=None)` | ORM object, enum, ข้อความ | `None` | แก้ค่าใน object เท่านั้น ผู้เรียก commit เอง |
| `serialize(session)` | ORM object | `ProcessingStatusSchema` | ทนต่อข้อมูลเก่าทุกรูปแบบ ไม่โยน exception |

---

## 4. ข้อจำกัดที่รู้ตัว และแนวทางพัฒนาต่อ (Future Work)

> ระบบเวอร์ชันปัจจุบันทำงานได้ตามที่ออกแบบไว้ หัวข้อนี้เตรียมไว้ตอบคำถาม "รู้ข้อจำกัดของงานตัวเองไหม"

| # | ข้อจำกัด | บรรทัด | เหตุผลที่ยอมรับได้ในเวอร์ชันนี้ | ทิศทางในอนาคต |
|---|---|---|---|---|
| 1 | `transition()` ไม่ตรวจว่าการเปลี่ยนสถานะถูกต้องตามลำดับ (เช่น `completed` → `processing` ทำได้) | 21–33 | มีผู้เรียกเพียงที่เดียวคือ `inference_service` ซึ่งเรียกตามลำดับที่ถูกต้อง | ใช้ลำดับ `processing_states` จากไฟล์สัญญา (ที่ `alert_service.py:37` ตรวจไว้แล้ว) มาบังคับการเปลี่ยนสถานะจริง |
| 2 | `serialize()` เรียก `AlertService.load_contract()` ทุกครั้ง ซึ่งอ่านไฟล์ + คำนวณ SHA-256 ใหม่ และ endpoint นี้ถูก poll บ่อย | 41 | ไฟล์เล็กมากและอยู่ใน page cache ของ OS | แคชตาม mtime แบบเดียวกับ `SafetyGateService.load_config()` |
| 3 | สถานะที่อ่านไม่ออกถูกตีเป็น `FAILED` ทั้งหมด | 38 | เป็นการเลือก fail-safe โดยเจตนา | เพิ่มสถานะ `unknown` แยกออกมา เพื่อไม่ให้ปนกับความล้มเหลวจริง |
| 4 | ธง `stalled` คำนวณตอนอ่าน ไม่มีใครไปแก้สถานะที่ค้างจริง ๆ | 46–50 | ไม่ต้องมี background job และไม่มีปัญหาข้อมูลไม่ตรงกัน | เพิ่มงานกวาดล้างที่ย้าย session ค้างไปเป็น `failed` อัตโนมัติ |

---

## 5. คำถามกรรมการที่น่าจะโดน + แนวคำตอบ

**Q1. ทำไมต้องแยก `REFUSED` กับ `FAILED` ใช้คำว่าล้มเหลวอย่างเดียวไม่ได้หรือ?**
ไม่ได้ เพราะสองอย่างนี้ต้องการการกระทำจากผู้ใช้คนละแบบ `REFUSED` แปลว่า **ระบบทำงานถูกต้องแต่สัญญาณไม่ดีพอ** ผู้ใช้ต้องไปปรับการวางอิเล็กโทรดแล้ววัดใหม่ ส่วน `FAILED` แปลว่า **ระบบเองมีปัญหา** ผู้ใช้ทำอะไรไม่ได้นอกจากลองใหม่หรือติดต่อฝ่ายสนับสนุน ถ้ารวมเป็นอย่างเดียวผู้ใช้จะไม่รู้ว่าต้องแก้ที่ตัวเองหรือรอระบบ นอกจากนี้ข้อความของสองสถานะยังต่างกันโดยเจตนา — `REFUSED` บอกเหตุผลชัดเจน ส่วน `FAILED` จงใจไม่บอกรายละเอียดทางเทคนิคเพื่อไม่ให้ข้อมูลภายในระบบรั่วไหล

**Q2. ทำไมแอปต้อง poll endpoint แยก ทำไมไม่ poll หน้าผลวิเคราะห์เลย?**
เพราะ `/v1/analysis/{id}` คืน **404 เมื่อยังไม่มีผล** ซึ่งแอปแยกไม่ออกว่าหมายถึง "ยังประมวลผลไม่เสร็จ" หรือ "ไม่มี session นี้ในระบบ" endpoint สถานะออกแบบมาให้ตอบได้ตั้งแต่วินาทีที่อัปโหลดเสร็จ (docstring ใน `main.py:458` เขียนว่า *"available before an analysis result exists"*) และยังบอกด้วยว่าควรหยุด poll เมื่อไหร่ผ่านฟิลด์ `terminal` ทำให้แอปไม่ต้องเดา

**Q3. ถ้าเซิร์ฟเวอร์ที่ประมวลผลตายกลางทาง session จะค้างตลอดไปไหม?**
สถานะในฐานข้อมูลจะค้างที่ `processing` จริง แต่ระบบตรวจจับได้ผ่านธง `stalled` (บรรทัด 46–50) ซึ่งคำนวณจากเวลาที่อัปเดตล่าสุดเทียบกับเกณฑ์ 900 วินาทีที่กำหนดในไฟล์สัญญา แอปจึงแสดงให้ผู้ใช้เห็นได้ว่างานน่าจะมีปัญหาและเสนอให้ลองใหม่ **ข้อจำกัดที่ยอมรับ:** ปัจจุบันเป็นการคำนวณตอนอ่านเท่านั้น ยังไม่มีงานเบื้องหลังไปแก้สถานะจริงในฐานข้อมูล ซึ่งเป็นงานในอนาคตข้อที่ 4

**Q4. เกิดกรณีที่สถานะบอกว่าเสร็จแล้วแต่หาผลไม่เจอได้ไหม?**
ไม่ได้ เพราะ `transition()` ไม่ commit เอง (บรรทัด 21–33 แค่แก้ค่าใน ORM object) ผู้เรียกจึงเปลี่ยนสถานะเป็น `completed` และเขียน `SessionResult` ภายใน transaction เดียวกัน ถ้าอย่างใดอย่างหนึ่งล้มเหลว ฐานข้อมูลจะย้อนกลับทั้งคู่พร้อมกัน การออกแบบให้บริการนี้ไม่ควบคุม transaction เองคือสิ่งที่ทำให้ข้อรับประกันนี้เป็นไปได้

**Q5. ทำไมเกณฑ์ 15 นาทีถึงอยู่ในไฟล์ JSON ไม่ใส่ในโค้ด?**
เพื่อให้ค่าที่มีผลต่อพฤติกรรมที่ผู้ใช้เห็นถูกประกาศไว้ในที่เดียวและตรวจสอบได้ ค่านี้อยู่ในไฟล์สัญญาเดียวกับเกณฑ์การแจ้งเตือน และถูกตรวจสอบว่าเป็นจำนวนเต็มบวกทุกครั้งที่โหลด (`alert_service.py:39-40`) ไฟล์นั้นทั้งไฟล์ยังถูก hash ด้วย SHA-256 เพื่อการตรวจสอบย้อนหลัง ทำให้พิสูจน์ได้ว่าตอนที่เกิดเหตุการณ์หนึ่ง ๆ ระบบใช้เกณฑ์เท่าไหร่

**Q6. ทำไมต้องเติม timezone ให้เวลาที่อ่านมาจากฐานข้อมูล?**
เพราะ Python เปรียบเทียบ datetime ที่มี timezone กับที่ไม่มี timezone ไม่ได้ จะโยน `TypeError` ทันที แถวข้อมูลที่บันทึกไว้ก่อนที่ระบบจะใช้ aware datetime อาจไม่มี timezone กำกับ บรรทัด 44–45 จึงเติม UTC ให้ก่อนนำไปคำนวณ (สมมติได้ว่าเป็น UTC เพราะระบบใช้ UTC มาตลอด) ถ้าไม่ทำ endpoint นี้จะพังทันทีที่เจอข้อมูลเก่า ซึ่งเป็นบั๊กที่พบบ่อยมากในระบบที่ทำงานข้ามเขตเวลา

---

*เอกสารก่อนหน้า: `04-gemini_service.md` · เอกสารต่อไป: `06-auth_service.md`*
