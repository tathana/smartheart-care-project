# `alert_service.py` — คู่มืออธิบายโค้ดแบบประกบบรรทัด

> ไฟล์: `smart-heart-backend/services/alert_service.py` (106 บรรทัด)
> ผู้รับผิดชอบ: คนที่ 3 — ผลวิเคราะห์และ application services
> เอกสารนี้ทำไว้เพื่อเตรียมตอบคำถามกรรมการ อ่านประกบกับไฟล์โค้ดจริง

---

## 1. ภาพรวม: ไฟล์นี้ทำอะไร

`AlertService` คือ **ตัวสร้างการแจ้งเตือนให้ผู้ป่วยและแพทย์รับทราบ** เมื่อผลตรวจที่ผ่านการรับรองแล้วถูกจัดเป็นความเสี่ยงสูง

docstring บรรทัด 14 นิยามขอบเขตไว้อย่างระมัดระวังมาก:

```python
class AlertService:
    """Creates non-diagnostic, in-app attention records from validated risk output."""
```

แยกคำสำคัญ 3 คำ:
- **non-diagnostic** — ไม่ใช่การวินิจฉัย เป็นแค่การขอให้มาดู
- **in-app** — แจ้งในแอปเท่านั้น ไม่ส่ง SMS ไม่โทรฉุกเฉิน ไม่รับประกันว่าผู้ใช้จะเห็น
- **validated risk output** — สร้างจากผลที่ผ่านด่านความปลอดภัยแล้วเท่านั้น

การเลือกคำระดับนี้สำคัญมากในบริบททางการแพทย์ **ถ้ากรรมการถามว่าระบบนี้เป็นเครื่องมือแพทย์หรือไม่ ไฟล์นี้คือหลักฐานว่าทีมออกแบบโดยตระหนักถึงขอบเขต**

**ตำแหน่งในระบบ:**

```
inference_service.py  --เมื่อวิเคราะห์เสร็จ--> AlertService.reconcile_for_session()
                                                        |
                                            เช็ค 3 เงื่อนไข → สร้างแถวใน alerts (ถ้าเข้าเกณฑ์)
                                                        |
[แอป/Dashboard] --GET /v1/alerts--> AlertService.list_visible()   ← กรองตามสิทธิ์
[Dashboard]     --GET /v1/analysis/{id}--> analysis_service.py:292  ← แนบ alert ที่เปิดอยู่ไปกับผล
```

---

## 2. หลักการออกแบบที่อยู่เบื้องหลัง: Contract-driven

จุดเด่นของไฟล์นี้คือ **เงื่อนไขการแจ้งเตือนไม่ได้ hardcode ในโค้ด แต่อยู่ในไฟล์สัญญา (contract) แยกต่างหาก และโค้ดตรวจสอบว่าไฟล์นั้นยังตรงตามที่ตกลงไว้**

ไฟล์: `smartheart_hybrid_engine_v1/operational/alert_processing_contract.json`

```json
{
  "contract_version": "smartheart-alert-processing-v1.0.0",
  "processing_states": ["uploaded", "processing", "completed", "refused", "failed"],
  "terminal_states": ["completed", "refused", "failed"],
  "retryable_terminal_states": ["refused", "failed"],
  "processing_stale_after_seconds": 900,
  "alert_type": "high_risk_attention",
  "trigger": {
    "session_status": "completed",
    "safety_decision": "PASSED",
    "risk_level": "High"
  },
  "idempotency_key": "{session_id}:high_risk_attention:v1",
  "delivery": "in_app_polling",
  "audience": ["patient", "authorized_doctor", "authorized_caregiver"],
  "prohibited_claims": ["diagnosis", "emergency_dispatch", "guaranteed_notification"],
  "refused_policy": "Explain that the AI result is unavailable and keep raw ECG visible to authorized viewers; do not create a high-risk attention alert.",
  "failed_policy": "Return a non-sensitive failure message and permit retry; do not create a high-risk attention alert."
}
```

**สังเกตฟิลด์ `prohibited_claims`** — เป็นการประกาศเป็นลายลักษณ์อักษรว่าระบบนี้ **ไม่วินิจฉัย ไม่เรียกรถพยาบาล และไม่รับประกันว่าการแจ้งเตือนจะถึงผู้รับ** ฟิลด์นี้ไม่ได้ถูกโค้ดอ่านไปใช้ตัดสินใจ แต่เป็นเอกสารประกอบ artifact ที่ถูก hash ไปด้วย จึงเปลี่ยนแปลงย้อนหลังไม่ได้โดยไม่ถูกจับได้

---

## 3. อธิบายทีละบล็อก

### 3.1 บรรทัด 15–18 — ค่าคงที่ประจำคลาส

```python
ALERT_TYPE = "high_risk_attention"
SOURCE = "clinical_safety_gate"
CONTRACT_PATH = Path(__file__).resolve().parents[1] / "smartheart_hybrid_engine_v1" / "operational" / "alert_processing_contract.json"
```

**`Path(__file__).resolve().parents[1]`** คือเทคนิคหา path แบบอ้างอิงตำแหน่งไฟล์ตัวเอง:
- `__file__` = ที่อยู่ของ `alert_service.py`
- `.resolve()` = แปลงเป็น absolute path
- `.parents[1]` = ขึ้นไป 2 ชั้น (จาก `services/alert_service.py` → `services/` → root ของ backend)

> จุดนี้ทำได้ดีกว่า `analysis_service.py:412` ที่ใช้ relative path ตรง ๆ เพราะ **ไม่ขึ้นกับ working directory ที่รันโปรแกรม** ไม่ว่าจะรันจากที่ไหนก็หาไฟล์เจอเสมอ ถ้ากรรมการถามเรื่องความทนทานของการอ้างอิงไฟล์ นี่คือตัวอย่างที่ถูกต้อง

### 3.2 บรรทัด 20–41 — `load_contract()`: อ่านและตรวจสอบสัญญา

```python
@classmethod
def load_contract(cls):
    raw = cls.CONTRACT_PATH.read_bytes()
    contract = json.loads(raw.decode("utf-8"))
    required = {
        "contract_version": "smartheart-alert-processing-v1.0.0",
        "alert_type": cls.ALERT_TYPE,
        "trigger": {
            "session_status": "completed",
            "safety_decision": "PASSED",
            "risk_level": "High",
        },
        "delivery": "in_app_polling",
    }
    for field, expected in required.items():
        if contract.get(field) != expected:
            raise ValueError(f"Invalid alert processing contract field: {field}")
```

**นี่คือ "การตรวจสอบสองทาง" ที่เป็นหัวใจของไฟล์นี้:**

โค้ดไม่ได้แค่ *อ่าน* ค่าจากไฟล์มาใช้ แต่ **ประกาศค่าที่คาดหวังไว้ในโค้ด แล้วเทียบว่าไฟล์ตรงกันไหม** ถ้าใครไปแก้ไฟล์ JSON ให้แจ้งเตือนตอน `safety_decision == "REFUSED"` ระบบจะ **ไม่ทำงานตามไฟล์ แต่จะโยน `ValueError` ทันที**

เหตุผลเชิงความปลอดภัย: เกณฑ์การแจ้งเตือนความเสี่ยงสูงเป็นเรื่องที่กระทบผู้ป่วยโดยตรง จึงไม่ควรเปลี่ยนได้ด้วยการแก้ไฟล์ config อย่างเดียว ต้องแก้ทั้งโค้ดและไฟล์พร้อมกัน ซึ่งจะปรากฏใน code review และ git history

```python
if contract.get("processing_states") != ["uploaded", "processing", "completed", "refused", "failed"]:
    raise ValueError("Invalid processing state order in alert processing contract")
if not isinstance(contract.get("processing_stale_after_seconds"), int) or contract["processing_stale_after_seconds"] <= 0:
    raise ValueError("processing_stale_after_seconds must be a positive integer")
return contract, hashlib.sha256(raw).hexdigest()
```

บรรทัด 37–41 — ตรวจ **ลำดับ** ของสถานะ (ไม่ใช่แค่ว่ามีครบ) และตรวจว่าเวลาหมดอายุเป็นจำนวนเต็มบวก

บรรทัดสุดท้ายคืน **SHA-256 ของไฟล์ดิบ** ซึ่งจะถูกบันทึกลงในทุกแถว alert เป็นหลักฐานว่า alert นี้เกิดจากกติกาชุดไหน — หลักการเดียวกับ `decision_artifact_sha256` ใน `analysis_service.py`

> **หมายเหตุ:** สังเกตว่า hash คำนวณจาก `raw` ที่เป็น **bytes ก่อน decode** ซึ่งถูกต้อง เพราะถ้า hash จากสตริงหลัง parse JSON แล้ว การจัดรูปแบบไฟล์ (เว้นวรรค ลำดับคีย์) จะเปลี่ยน hash โดยที่เนื้อหาเหมือนเดิม การ hash bytes ดิบทำให้ได้ลายนิ้วมือของ **ไฟล์จริง** ไม่ใช่ของโครงสร้างข้อมูล

### 3.3 บรรทัด 43–45 — `alert_key()`: กุญแจกันการแจ้งเตือนซ้ำ

```python
@classmethod
def alert_key(cls, session_id: str) -> str:
    return f"{session_id}:{cls.ALERT_TYPE}:v1"
```

รูปแบบตรงกับฟิลด์ `idempotency_key` ในไฟล์สัญญาเป๊ะ ๆ: `"{session_id}:high_risk_attention:v1"`

ตัว `:v1` ต่อท้ายเป็นการเผื่ออนาคต — ถ้าวันหนึ่งเปลี่ยนเกณฑ์การแจ้งเตือนแล้วต้องการให้ session เดิมถูกประเมินใหม่ ก็เปลี่ยนเป็น `:v2` แล้ว alert ชุดใหม่จะไม่ชนกับชุดเก่า

คอลัมน์ `alert_key` มี **unique constraint** ในฐานข้อมูล (`database/models.py:103`):

```python
__table_args__ = (UniqueConstraint('alert_key', name='uq_alerts_alert_key'),)
```

**นี่คือจุดสำคัญ:** ความเป็น idempotent ไม่ได้พึ่งแค่โค้ด แต่บังคับที่ระดับฐานข้อมูล ถ้าโค้ดพลาด ฐานข้อมูลจะปฏิเสธเอง

### 3.4 บรรทัด 47–58 — `reconcile_for_session()`: เงื่อนไข 3 ข้อ

```python
@classmethod
def reconcile_for_session(cls, db: Session, session: EcgSession) -> Optional[Alert]:
    result = session.session_result
    raw_status = getattr(session.status, "value", session.status)
    eligible = (
        str(raw_status).lower() == "completed"
        and result is not None
        and result.safety_decision == "PASSED"
        and result.risk_level == "High"
    )
    if not eligible:
        return None
```

**เงื่อนไขต้องครบทั้ง 3 ข้อ (ตรงกับ `trigger` ในไฟล์สัญญา):**

| เงื่อนไข | ความหมาย | ถ้าขาดข้อนี้แล้วยังแจ้งเตือน จะเกิดอะไร |
|---|---|---|
| `status == "completed"` | ประมวลผลเสร็จสมบูรณ์ | แจ้งเตือนบนผลที่ยังคำนวณไม่เสร็จ |
| `safety_decision == "PASSED"` | ผ่านด่านความปลอดภัยทั้ง 4 | **แจ้งเตือน "เสี่ยงสูง" จากสัญญาณขยะ → ผู้ป่วยตกใจโดยไม่จำเป็น** |
| `risk_level == "High"` | ระดับความเสี่ยงสูง | แจ้งเตือนทุก session จนผู้ใช้เพิกเฉย (alert fatigue) |

เงื่อนไขข้อกลางคือหัวใจ — สอดคล้องกับ `refused_policy` ในไฟล์สัญญาที่ระบุว่า *"อธิบายว่าผลไม่พร้อมใช้งาน... ห้ามสร้างการแจ้งเตือนความเสี่ยงสูง"*

**`getattr(session.status, "value", session.status)`** (บรรทัด 50) — เทคนิคจัดการกรณีที่ `status` อาจเป็นตัว enum หรือเป็นสตริงก็ได้ ถ้าเป็น enum จะได้ `.value` ถ้าเป็นสตริงธรรมดา (ไม่มี attribute `value`) จะได้ตัวมันเอง เป็นการเขียนที่กระชับกว่าการ `isinstance()`

### 3.5 บรรทัด 60–66 — ตรวจว่ามีอยู่แล้วหรือยัง

```python
contract, artifact_sha256 = cls.load_contract()

key = cls.alert_key(session.session_id)
existing = db.query(Alert).filter(Alert.alert_key == key).first()
if existing:
    return existing
```

ชื่อเมธอด **`reconcile`** (ไม่ใช่ `create`) สื่อเจตนาว่าเป็นการ "ทำให้สอดคล้อง" — เรียกกี่ครั้งก็ได้ ผลลัพธ์เหมือนเดิม ไม่เกิด alert ซ้ำ

สำคัญเพราะ `inference_service` อาจถูกเรียกซ้ำได้ (retry, วิเคราะห์ใหม่) และผู้ป่วยไม่ควรได้รับการแจ้งเตือนเรื่องเดียวกันสิบครั้ง

### 3.6 บรรทัด 67–80 — สร้างแถว Alert

```python
alert = Alert(
    alert_id=f"alert_{uuid.uuid4().hex}",
    alert_key=key,
    user_id=session.user_id,
    session_id=session.session_id,
    alert_type=cls.ALERT_TYPE,
    severity="attention",
    title="ECG session requires attention",
    message="A valid ECG assessment was categorized as high risk. Please have an authorized clinician review the ECG and assessment.",
    status="open",
    source=cls.SOURCE,
    contract_version=contract["contract_version"],
    contract_artifact_sha256=artifact_sha256,
)
```

**วิเคราะห์ถ้อยคำ — ส่วนนี้กรรมการด้านจริยธรรม/ความปลอดภัยผู้ป่วยจะสนใจมาก:**

| ฟิลด์ | ค่า | ทำไมเลือกคำนี้ |
|---|---|---|
| `severity` | `"attention"` | ไม่ใช่ `"critical"` / `"emergency"` — ไม่สั่งให้ตื่นตระหนก |
| `title` | *"requires attention"* | ไม่ใช่ *"abnormality detected"* — ขอให้มาดู ไม่ได้ประกาศผล |
| `message` | *"categorized as high risk"* | ใช้คำว่า **จัดกลุ่ม** ไม่ใช่ **วินิจฉัย** |
| `message` | *"Please have an authorized clinician review"* | โยนการตัดสินใจกลับไปที่มนุษย์ผู้มีใบอนุญาตเสมอ |
| `message` | *"A valid ECG assessment"* | ย้ำว่าผ่านการรับรองคุณภาพแล้ว จึงต่างจากผลที่ถูกปฏิเสธ |

`contract_version` และ `contract_artifact_sha256` ถูกบันทึกติดไปกับ alert ทุกแถว → ตรวจสอบย้อนหลังได้ว่า alert นี้เกิดจากกติกาชุดไหน (auditability)

### 3.7 บรรทัด 81–90 — จัดการการแข่งขันของสองผู้เขียนพร้อมกัน (Race Condition)

```python
# Insert inside a savepoint so a concurrent writer racing on the unique
# alert_key rolls back only this insert, not the surrounding inference
# transaction. On conflict, return the alert the other writer created.
try:
    with db.begin_nested():
        db.add(alert)
        db.flush()
except IntegrityError:
    return db.query(Alert).filter(Alert.alert_key == key).first()
return alert
```

**นี่เป็นส่วนที่ลึกที่สุดของไฟล์ ควรเตรียมอธิบายให้ดี**

ปัญหา: การเช็คที่บรรทัด 63 (`existing = ...`) กับการเขียนที่บรรทัด 86 (`db.add`) ไม่ได้เกิดขึ้นพร้อมกันเป็นหน่วยเดียว (ไม่ atomic) ถ้ามีสอง process วิเคราะห์ session เดียวกันพร้อมกัน:

```
Process A: เช็คแล้ว ไม่มี alert  ──┐
Process B: เช็คแล้ว ไม่มี alert  ──┤ ทั้งคู่เห็นว่าไม่มี
Process A: INSERT สำเร็จ         ──┤
Process B: INSERT → ชน unique constraint → IntegrityError
```

ถ้าปล่อยให้ `IntegrityError` หลุดออกไป **transaction ทั้งก้อนของ Process B จะถูก rollback** ซึ่งหมายถึงผลวิเคราะห์ AI ทั้งหมดที่เพิ่งคำนวณเสร็จหายไปด้วย เพียงเพราะแจ้งเตือนซ้ำ — ไม่คุ้มค่าเลย

**ทางแก้: `db.begin_nested()` = SAVEPOINT ของ SQL**

savepoint คือ "จุดบันทึกย่อย" ภายใน transaction ใหญ่ ถ้าคำสั่งใน savepoint ล้มเหลว จะย้อนกลับมาที่จุดบันทึกนั้น **โดยที่งานก่อนหน้าใน transaction ใหญ่ยังอยู่ครบ**

```
BEGIN                          ← transaction ใหญ่ (ผลวิเคราะห์ AI ทั้งหมด)
  ... เขียน SessionResult ...
  ... เขียน AiAnalysis 30 แถว ...
  SAVEPOINT sp1                ← db.begin_nested()
    INSERT INTO alerts ...     ← ชน unique constraint
  ROLLBACK TO SAVEPOINT sp1    ← ย้อนแค่ตรงนี้
  ... งานข้างบนยังอยู่ครบ ...
COMMIT
```

จากนั้นบรรทัด 89 ไป query เอา alert ที่ผู้เขียนอีกรายสร้างสำเร็จมาคืนแทน → ผู้เรียกได้ผลลัพธ์ที่ถูกต้องเหมือนกัน ไม่รู้ด้วยซ้ำว่าเกิดการแข่งขันขึ้น

**สรุปหลักการที่ควรพูด:** ระบบใช้ทั้งสองชั้น — เช็คก่อนเขียนเพื่อประสิทธิภาพ (กรณีปกติไม่ต้องพึ่ง exception) และ unique constraint + savepoint เป็นตาข่ายนิรภัยสำหรับกรณีแข่งขัน การพึ่งการเช็คอย่างเดียวคือ **TOCTOU bug** (Time-of-check to time-of-use) ที่พบบ่อยในระบบที่ทำงานพร้อมกันหลาย process

### 3.8 บรรทัด 92–99 — `visible_patient_ids()`: ขอบเขตการมองเห็น

```python
@staticmethod
def visible_patient_ids(db: Session, viewer: User) -> Iterable[str]:
    if viewer.role_id == "role_patient":
        return [viewer.user_id]
    permissions = db.query(AccessPermission).filter(
        AccessPermission.viewer_user_id == viewer.user_id
    ).all()
    return [permission.owner_user_id for permission in permissions]
```

- **ผู้ป่วย** → เห็นเฉพาะการแจ้งเตือนของตัวเอง (ลิสต์ที่มีสมาชิกตัวเดียว)
- **คนอื่นทั้งหมด** (แพทย์/ผู้ดูแล) → เห็นเฉพาะผู้ป่วยที่ **ให้สิทธิ์ไว้ในตาราง `access_permissions`**

สังเกตทิศทางของความสัมพันธ์: `viewer_user_id` คือผู้ดู `owner_user_id` คือเจ้าของข้อมูล — **ผู้ป่วยเป็นเจ้าของและเป็นผู้อนุญาต** ไม่ใช่แพทย์เป็นผู้ขอสิทธิ์เข้าถึงเอง ซึ่งสอดคล้องกับหลัก consent ของ PDPA

การใช้ `else` แบบครอบคลุม (ไม่ได้เช็คว่าเป็น `role_doctor` หรือ `role_caregiver` โดยเฉพาะ) หมายความว่า **บทบาทใหม่ใด ๆ ที่เพิ่มเข้ามาในอนาคตจะเริ่มต้นที่สิทธิ์ต่ำสุดโดยอัตโนมัติ** (เห็นเฉพาะที่ได้รับอนุญาต) ซึ่งเป็นพฤติกรรมที่ปลอดภัยกว่าการเขียนแยกทีละบทบาท

### 3.9 บรรทัด 101–106 — `list_visible()`: ดึงรายการแจ้งเตือน

```python
@classmethod
def list_visible(cls, db: Session, viewer: User, open_only: bool = False):
    query = db.query(Alert).filter(Alert.user_id.in_(cls.visible_patient_ids(db, viewer)))
    if open_only:
        query = query.filter(Alert.status == "open")
    return query.order_by(Alert.alert_time.desc()).all()
```

- กรองตามสิทธิ์เสมอ (ไม่มีทางเรียกโดยไม่กรอง — ต่างจาก `stats_service` ที่มีค่าตั้งต้นเป็น `None`)
- `open_only` เลือกได้ว่าจะเอาเฉพาะที่ยังไม่รับทราบ
- เรียงจากใหม่ไปเก่า

**กรณีลิสต์ว่าง:** ถ้าแพทย์ยังไม่มีใครให้สิทธิ์ `visible_patient_ids` คืน `[]` → `IN ()` → ไม่ได้ alert ใครเลย เป็น fail-closed ที่ถูกต้อง

---

## 4. วงจรชีวิตของ Alert หนึ่งใบ

```
1. ผู้ป่วยบันทึก ECG
        ↓
2. inference_service วิเคราะห์ → ผ่านด่านความปลอดภัย + ความเสี่ยงสูง
        ↓
3. reconcile_for_session() → สร้างแถวใน alerts (status = "open")
   พร้อมบันทึก contract_version + sha256 ไว้เป็นหลักฐาน
        ↓
4. แอป/Dashboard poll ผ่าน GET /v1/alerts → list_visible()
   (delivery = "in_app_polling" ตามสัญญา — ไม่มี push, ไม่มี SMS)
        ↓
5. analysis_service.py:292 แนบ alert ที่ยัง open ไปกับผลวิเคราะห์ด้วย
        ↓
6. แพทย์กดรับทราบ → status เปลี่ยนเป็น acknowledged
   (บันทึก acknowledged_at + acknowledged_by_user_id — models.py:117-118)
```

---

## 5. สรุปสัญญา Input / Output

| เมธอด | Input | Output | หมายเหตุ |
|---|---|---|---|
| `load_contract()` | – | `(dict, sha256)` | โยน `ValueError` ถ้าสัญญาไม่ตรงที่คาดหวัง |
| `alert_key(session_id)` | `str` | `str` | ตรงกับ `idempotency_key` ในสัญญา |
| `reconcile_for_session(db, session)` | ORM session | `Alert \| None` | idempotent, ปลอดภัยเมื่อเรียกพร้อมกัน |
| `visible_patient_ids(db, viewer)` | `User` | `list[str]` | fail-closed เมื่อไม่มีสิทธิ์ |
| `list_visible(db, viewer, open_only)` | `User`, `bool` | `list[Alert]` | เรียงใหม่→เก่า |

---

## 6. ข้อจำกัดที่รู้ตัว และแนวทางพัฒนาต่อ (Future Work)

> ระบบเวอร์ชันปัจจุบันทำงานได้ตามที่ออกแบบไว้ หัวข้อนี้เตรียมไว้ตอบคำถาม "รู้ข้อจำกัดของงานตัวเองไหม"

| # | ข้อจำกัด | บรรทัด | เหตุผลที่ยอมรับได้ในเวอร์ชันนี้ | ทิศทางในอนาคต |
|---|---|---|---|---|
| 1 | ไม่มีเส้นทาง "ลดระดับ" — ถ้าวิเคราะห์ session ใหม่แล้วความเสี่ยงลดลง alert เดิมยังเปิดค้าง | 63–66 | ระบบยังไม่มีฟีเจอร์วิเคราะห์ซ้ำบน session เดิม | เพิ่มการปิด alert อัตโนมัติเมื่อเงื่อนไขไม่เข้าเกณฑ์แล้ว |
| 2 | `load_contract()` อ่านไฟล์ + คำนวณ SHA-256 ใหม่ทุกครั้งที่ถูกเรียก และถูกเรียกจาก `processing_status_service.serialize()` ซึ่งแอป poll บ่อย | 22, 41 | ไฟล์เล็กมาก อยู่ใน page cache ของ OS อยู่แล้ว | แคชผลตาม mtime แบบเดียวกับ `SafetyGateService.load_config()` ที่ใช้ `_load_config_cached` |
| 3 | `visible_patient_ids()` คืนลิสต์เต็มมาใส่ `IN (...)` | 96–99 | จำนวนผู้ป่วยต่อแพทย์ในระดับงานวิจัยยังน้อย | เปลี่ยนเป็น subquery เมื่อจำนวนผู้ป่วยต่อแพทย์สูงขึ้น |
| 4 | ระบบส่งแบบ polling เท่านั้น ไม่รับประกันความทันท่วงที | สัญญา `delivery` | **เป็นข้อจำกัดโดยเจตนา** ประกาศไว้ใน `prohibited_claims` ว่าไม่รับประกันการแจ้งเตือน | ถ้าจะทำ push ต้องทบทวนสถานะทางกฎหมายของอุปกรณ์ใหม่ทั้งหมด |

---

## 7. คำถามกรรมการที่น่าจะโดน + แนวคำตอบ

**Q1. ถ้าสัญญาณไม่ดี แล้ว AI ทายว่าเสี่ยงสูง ระบบจะแจ้งเตือนไหม?**
ไม่แจ้ง เงื่อนไขบรรทัด 51–56 บังคับให้ `safety_decision == "PASSED"` ก่อนเสมอ ถ้าสัญญาณไม่ผ่านด่านความปลอดภัย session จะถูกจัดเป็น REFUSED และไม่มี alert เกิดขึ้นเลย ตรงกับนโยบาย `refused_policy` ในไฟล์สัญญาที่เขียนไว้ชัดว่าห้ามสร้าง alert ความเสี่ยงสูงจากผลที่ถูกปฏิเสธ เหตุผลคือการทำให้ผู้ป่วยตกใจจากสัญญาณขยะเป็นอันตรายเชิงจิตใจโดยไม่มีประโยชน์ทางคลินิก

**Q2. ระบบนี้แจ้งเตือนแบบไหน ส่ง SMS หรือโทรหาโรงพยาบาลไหม?**
แจ้งในแอปเท่านั้นผ่านการ poll (`delivery: "in_app_polling"`) และไฟล์สัญญาประกาศไว้ในฟิลด์ `prohibited_claims` ว่าระบบ **ไม่อ้างว่าเป็นการวินิจฉัย ไม่เรียกหน่วยฉุกเฉิน และไม่รับประกันว่าการแจ้งเตือนจะถึงผู้รับ** เป็นการจำกัดขอบเขตโดยเจตนา เพราะการรับประกันการส่งถึงจะทำให้ระบบเข้าข่ายอุปกรณ์การแพทย์ที่ต้องผ่านการรับรอง

**Q3. ถ้าวิเคราะห์ session เดิมซ้ำ ผู้ป่วยจะได้แจ้งเตือนซ้ำไหม?**
ไม่ ระบบใช้ idempotency key รูปแบบ `{session_id}:high_risk_attention:v1` ซึ่งมี unique constraint ที่ระดับฐานข้อมูล เรียก `reconcile_for_session()` กี่ครั้งก็ได้ ครั้งแรกสร้างใหม่ ครั้งต่อ ๆ ไปคืนใบเดิม การป้องกันอยู่ทั้งในโค้ด (เช็คก่อนเขียน) และในฐานข้อมูล (constraint) จึงไม่พึ่งความถูกต้องของโค้ดเพียงอย่างเดียว

**Q4. ถ้ามีสอง process วิเคราะห์พร้อมกันจะเกิดอะไรขึ้น?**
คนหนึ่งเขียนสำเร็จ อีกคนจะชน unique constraint และได้ `IntegrityError` โค้ดครอบ INSERT ไว้ใน savepoint (`db.begin_nested()`) ทำให้การ rollback กระทบเฉพาะคำสั่ง INSERT นั้น **ไม่ล้ม transaction ใหญ่ที่บรรจุผลวิเคราะห์ AI ทั้งหมด** จากนั้นโค้ดจะไป query เอาใบที่อีกฝ่ายสร้างมาคืนแทน ผู้เรียกได้ผลลัพธ์ถูกต้องเหมือนกันโดยไม่รู้ว่าเกิดการแข่งขัน — ถ้าไม่ทำแบบนี้ ผลวิเคราะห์ทั้งชุดจะหายไปเพียงเพราะแจ้งเตือนซ้ำ

**Q5. ทำไมต้องมีไฟล์สัญญาแยก ในเมื่อเขียนเงื่อนไขในโค้ดก็ได้?**
มีสองเหตุผล หนึ่งคือ **auditability** — ไฟล์ถูก hash ด้วย SHA-256 แล้วบันทึกติดไปกับ alert ทุกใบ ทำให้ตรวจสอบย้อนหลังได้ว่า alert ใบนี้เกิดจากกติกาชุดไหน สองคือ **เป็นเอกสารที่อ่านได้โดยผู้ที่ไม่ใช่โปรแกรมเมอร์** — แพทย์หรือผู้ตรวจสอบสามารถอ่านไฟล์ JSON เพื่อดูเงื่อนไขการแจ้งเตือน นโยบายกรณีถูกปฏิเสธ กลุ่มผู้รับ และข้อห้าม โดยไม่ต้องอ่านโค้ด Python

**Q6. ถ้ามีคนแอบแก้ไฟล์สัญญาเพื่อให้ระบบแจ้งเตือนบ่อยขึ้นล่ะ?**
ทำไม่ได้โดยลำพัง `load_contract()` บรรทัด 24–36 ประกาศค่าที่คาดหวังไว้ **ในโค้ด** แล้วเทียบกับไฟล์ ถ้าไม่ตรงจะโยน `ValueError` ทันทีและระบบจะไม่สร้าง alert เลย การเปลี่ยนเกณฑ์จึงต้องแก้ทั้งโค้ดและไฟล์พร้อมกัน ซึ่งจะปรากฏใน git history และผ่านการ review นอกจากนี้ hash ที่เปลี่ยนไปยังทำให้ alert ใหม่แยกออกจาก alert เก่าได้ชัดเจน

**Q7. ทำไมข้อความแจ้งเตือนไม่บอกไปเลยว่าเป็นโรคอะไร?**
เพราะระบบนี้ไม่ใช่เครื่องมือวินิจฉัย ข้อความใช้คำว่า *"categorized as high risk"* (จัดกลุ่มเป็นความเสี่ยงสูง) ไม่ใช่ *"diagnosed with"* และปิดท้ายด้วยการส่งต่อไปที่ *"authorized clinician"* เสมอ ระดับความรุนแรงตั้งเป็น `"attention"` ไม่ใช่ `"critical"` การเลือกถ้อยคำระดับนี้เป็นความตั้งใจ เพราะการแจ้งชื่อโรคให้ผู้ป่วยโดยตรงจากผลของโมเดลที่ยังไม่ผ่านการรับรองทางคลินิก เป็นทั้งความเสี่ยงทางจริยธรรมและทางกฎหมาย

**Q8. ใครเห็นการแจ้งเตือนของผู้ป่วยได้บ้าง?**
ผู้ป่วยเจ้าของข้อมูลเห็นของตัวเองเสมอ ส่วนแพทย์และผู้ดูแลเห็นเฉพาะผู้ป่วยที่ **ให้สิทธิ์ไว้เอง** ผ่านตาราง `access_permissions` (บรรทัด 96–99) ทิศทางของสิทธิ์คือผู้ป่วยเป็นผู้อนุญาต ไม่ใช่แพทย์เป็นผู้ขอเข้าถึงเอง ซึ่งตรงกับหลักการขอความยินยอมของ PDPA และตรงกับฟิลด์ `audience` ในไฟล์สัญญาที่ระบุว่าเป็น `patient`, `authorized_doctor`, `authorized_caregiver` — คำว่า authorized เป็นส่วนหนึ่งของนิยาม

---

*เอกสารก่อนหน้า: `02-stats_service.md` · ชุดถัดไป (ไฟล์ที่ 4–8): `gemini_service.py`, `processing_status_service.py`, `auth_service.py`, `security.py`, `permission_service.py`*
