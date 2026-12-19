# `stats_service.py` — คู่มืออธิบายโค้ดแบบประกบบรรทัด

> ไฟล์: `smart-heart-backend/services/stats_service.py` (58 บรรทัด)
> ผู้รับผิดชอบ: คนที่ 3 — ผลวิเคราะห์และ application services
> เอกสารนี้ทำไว้เพื่อเตรียมตอบคำถามกรรมการ อ่านประกบกับไฟล์โค้ดจริง

---

## 1. ภาพรวม: ไฟล์นี้ทำอะไร

`StatsService` คือ **ตัวสรุปสถิติภาพรวมของหน้า Dashboard** — ตัวเลข 4 กล่องด้านบนของหน้าจอ (จำนวน session ทั้งหมด / ปกติ / ผิดปกติ / ถูกปฏิเสธ) บวกกับอัตราการเต้นหัวใจเฉลี่ยและกราฟแนวโน้ม

```python
class StatsService:
    """Aggregates statistics across all sessions for the dashboard overview."""
```

เป็นไฟล์ที่สั้นที่สุดในชุดที่รับผิดชอบ แต่ **มีประเด็นเรื่องขอบเขตสิทธิ์ (authorization scoping) ที่กรรมการมักถาม** เพราะเป็น endpoint เดียวที่รวมข้อมูลของผู้ป่วยหลายคนเข้าด้วยกัน

**ตำแหน่งในระบบ:**

```
[Dashboard] --GET /v1/sessions/stats--> main.py:380
                                            |
                              คำนวณ allowed_ids จากตาราง access_permissions   ← ด่านสิทธิ์อยู่ตรงนี้
                                            |
                              StatsService.get_dashboard_stats(db, allowed_user_ids)  ← ไฟล์นี้
```

---

## 2. ด่านสิทธิ์อยู่ที่ `main.py` ไม่ได้อยู่ในไฟล์นี้

จุดนี้ต้องเข้าใจให้ชัดก่อน เพราะเป็นคำถามยอดฮิต — โค้ดใน `main.py:380-398`:

```python
@app.get("/v1/sessions/stats", tags=["Sessions"])
def get_session_stats(user_id: Optional[str] = None, db: Session = Depends(get_db),
                      current_user: User = Depends(get_current_user)):
    """Aggregate statistics for the clinical dashboard overview."""
    from services.stats_service import StatsService

    # Check permissions
    if current_user.role_id == "role_patient":
        allowed_ids = [current_user.user_id]
        if user_id and user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="Access denied to this user's stats")
    else:
        permissions = db.query(AccessPermission).filter(
            AccessPermission.viewer_user_id == current_user.user_id).all()
        allowed_ids = [p.owner_user_id for p in permissions]
        if user_id:
            if user_id not in allowed_ids:
                raise HTTPException(status_code=403, detail="Access denied to this user's stats")
            allowed_ids = [user_id]

    return StatsService.get_dashboard_stats(db, allowed_user_ids=allowed_ids)
```

สรุปตรรกะสิทธิ์:

| ผู้เรียก | ส่ง `user_id` มาด้วย | ผลลัพธ์ |
|---|---|---|
| ผู้ป่วย | ไม่ส่ง | เห็นสถิติของตัวเองเท่านั้น |
| ผู้ป่วย | ส่งเป็น id ตัวเอง | เห็นของตัวเอง |
| ผู้ป่วย | ส่งเป็น id คนอื่น | **403** |
| แพทย์/ผู้ดูแล | ไม่ส่ง | เห็นสถิติรวมของผู้ป่วยทุกคนที่ได้รับสิทธิ์ |
| แพทย์/ผู้ดูแล | ส่ง id ที่ได้รับสิทธิ์ | เห็นเฉพาะคนนั้น (บรรทัด 396 บีบ `allowed_ids` ให้เหลือคนเดียว) |
| แพทย์/ผู้ดูแล | ส่ง id ที่ไม่ได้รับสิทธิ์ | **403** |

**ข้อสังเกตด้านความปลอดภัยที่ควรพูดถึงเอง:** แพทย์ที่ยังไม่มีใครให้สิทธิ์เลยจะได้ `allowed_ids = []` ซึ่งทำให้ query เป็น `IN ()` → ไม่ได้ข้อมูลใครเลย นี่คือพฤติกรรมที่ถูกต้อง (**fail-closed**) ไม่ใช่ได้ทั้งหมด

---

## 3. อธิบายทีละบล็อก

### 3.1 บรรทัด 11–16 — การกรองตามสิทธิ์

```python
@staticmethod
def get_dashboard_stats(db: Session, allowed_user_ids: list = None) -> dict:
    query = db.query(EcgSession)
    if allowed_user_ids is not None:
        query = query.filter(EcgSession.user_id.in_(allowed_user_ids))
    sessions = query.all()
```

**ประเด็นสำคัญ:** ค่าตั้งต้นของ `allowed_user_ids` คือ `None` ซึ่งแปลว่า **ไม่กรองเลย** = ดึง session ของทุกคนในระบบ

การออกแบบให้ค่าตั้งต้นเป็น "เห็นทั้งหมด" เป็นรูปแบบที่ต้องระวัง (ปกติควรตั้งต้นที่สิทธิ์ต่ำสุด) แต่ในเวอร์ชันนี้ปลอดภัยเพราะ **`main.py:398` ส่ง `allowed_user_ids` มาเสมอ** และเป็นผู้เรียกเพียงรายเดียวในระบบ

> การเช็คว่า `is not None` แทนที่จะเช็คว่า truthy เป็นรายละเอียดที่สำคัญ — ถ้าเขียน `if allowed_user_ids:` แทน ลิสต์ว่าง `[]` (กรณีแพทย์ที่ยังไม่มีสิทธิ์ใคร) จะถูกตีความว่า "ไม่กรอง" แล้วเห็นข้อมูลทุกคน ซึ่งเป็นช่องโหว่ร้ายแรง โค้ดปัจจุบันเขียนถูกแล้ว **จุดนี้ควรชูให้กรรมการเห็นว่าตั้งใจ**

### 3.2 บรรทัด 18–19 — นับ session ทั้งหมดและที่ถูกปฏิเสธ

```python
total = len(sessions)
refused = sum(1 for s in sessions if str(s.status).lower() in ("refused", "sessionstatus.refused"))
```

การเช็คสองค่า `"refused"` และ `"sessionstatus.refused"` คือการรองรับ **แถวข้อมูลยุคเก่า** ที่เคยบันทึก enum เป็น repr string แทนที่จะเป็น value

ที่มาของปัญหา: SQLAlchemy column เป็น `String(50)` ไม่ใช่ `Enum` ดังนั้นถ้าโค้ดเขียน `session.status = SessionStatus.REFUSED` (ตัว enum) แทนที่จะเป็น `SessionStatus.REFUSED.value` (สตริง) Python จะแปลงเป็นสตริงด้วย `str()` ซึ่งได้ `"SessionStatus.REFUSED"` โค้ดปัจจุบันแก้ที่ต้นทางแล้ว (`processing_status_service.py:26` เขียน `target.value`) แต่ข้อมูลเก่ายังอยู่ในฐานข้อมูล จึงต้องรองรับทั้งสองแบบตอนอ่าน

### 3.3 บรรทัด 21–33 — นับปกติ / ผิดปกติ

```python
normal = 0
abnormal = 0

completed_sessions = [s for s in sessions if str(s.status).lower() in ("completed", "sessionstatus.completed")]
for s in completed_sessions:
    if s.session_result:
        label = str(s.session_result.final_label).lower()
        if label in ("af", "pac", "pvc", "predictionlabel.af", "predictionlabel.pac", "predictionlabel.pvc"):
            abnormal += 1
        else:
            normal += 1
    else:
        normal += 1
```

ตรรกะการนับ:
1. คัดเฉพาะ session ที่สถานะ `completed` — **session ที่ถูกปฏิเสธหรือล้มเหลวไม่ถูกนำมานับเป็นปกติหรือผิดปกติ** ซึ่งถูกต้อง เพราะไม่มีผลที่เชื่อถือได้
2. ถ้าป้ายผลเป็น AF / PAC / PVC → นับเป็นผิดปกติ
3. นอกนั้นนับเป็นปกติ

**ความสัมพันธ์ของตัวเลขทั้ง 4:**

```
total ≥ normal + abnormal + refused
```

ไม่เท่ากันเป๊ะ เพราะ session ที่สถานะเป็น `uploaded`, `processing`, หรือ `failed` ถูกนับใน `total` แต่ไม่อยู่ในสามกลุ่มหลัง **ถ้ากรรมการทักว่าตัวเลขบวกกันไม่ครบ นี่คือคำอธิบาย** และเป็นพฤติกรรมที่ถูกต้อง ไม่ควรยัด session ที่ยังประมวลผลไม่เสร็จเข้ากลุ่มใดกลุ่มหนึ่ง

> **ข้อจำกัดที่รู้ตัว:** บรรทัด 32–33 — session ที่ `completed` แต่ไม่มีแถว `session_result` ถูกนับเป็น "ปกติ" และบรรทัด 30 — ป้ายผล `Unknown` หรือ `None` ก็ตกไปกลุ่ม "ปกติ" เช่นกัน (เพราะ `str(None).lower()` = `"none"` ซึ่งไม่อยู่ในลิสต์ผิดปกติ) ในทางปฏิบัติสถานะ `completed` จะมี `session_result` เสมอเพราะถูกเขียนใน transaction เดียวกัน แต่ในเชิงหลักการควรแยกเป็นกลุ่ม "ไม่ทราบ" มากกว่าจะเหมารวมเป็นปกติ

### 3.4 บรรทัด 35–37 — อัตราการเต้นหัวใจเฉลี่ย

```python
hr_values = [s.avg_heart_rate for s in sessions if s.avg_heart_rate is not None]
avg_hr = round(sum(hr_values) / len(hr_values), 1) if hr_values else None
```

เฉลี่ย HR ข้ามทุก session ที่มีค่า สังเกตว่าคืน `None` ถ้าไม่มีข้อมูลเลย **ไม่ใช่ 0** ซึ่งสำคัญเพราะ HR = 0 มีความหมายทางคลินิก (หัวใจหยุดเต้น) ส่วน `None` แปลว่า "ไม่มีข้อมูล" — การแยกสองอย่างนี้ออกจากกันเป็นหลักการที่ควรชูให้กรรมการเห็น

ค่านี้เฉลี่ยจาก session ทุกสถานะ รวมทั้งที่ถูกปฏิเสธด้วย เพราะ HR คำนวณจากการตรวจจับบีตซึ่งเกิดขึ้นก่อนด่านความปลอดภัย

### 3.5 บรรทัด 39–49 — กราฟแนวโน้ม HR

```python
recent = sorted([s for s in sessions if s.avg_heart_rate], key=lambda x: x.start_time)[-10:]
hr_trend = [
    {
        "session_id": s.session_id,
        "time": s.start_time.isoformat(),
        "heart_rate": round(s.avg_heart_rate, 1),
        "status": str(s.status)
    }
    for s in recent
]
```

เรียงตามเวลาเริ่มบันทึกแล้วเอา 10 รายการล่าสุด `[-10:]` ปลอดภัยแม้มีน้อยกว่า 10 รายการ (Python slice ไม่ error)

`start_time` เป็นคอลัมน์ `nullable=False` (`database/models.py:67`) จึงเรียงได้โดยไม่ต้องกัน `None`

> **ข้อจำกัดที่รู้ตัว — จุดนี้กรรมการอาจจับได้ถ้าดูหน้าจอละเอียด:**
> เมื่อแพทย์เปิดหน้า dashboard รวม (ไม่ระบุ `user_id`) `allowed_ids` จะมีผู้ป่วยหลายคน ทำให้ `hr_trend` **เอา HR ของผู้ป่วยหลายคนมาต่อกันเป็นเส้นเดียว** ซึ่งในเชิงคลินิกตีความไม่ได้ (แนวโน้ม HR มีความหมายเมื่อเป็นของคนคนเดียว)
> ในทางปฏิบัติหน้าจอที่ใช้กราฟนี้คือหน้าโปรไฟล์ผู้ป่วยรายคน ซึ่งส่ง `user_id` มาด้วยเสมอ จึงไม่เกิดปัญหา
> ทิศทางในอนาคต: เพิ่ม `user_id` ลงในแต่ละจุดของ `hr_trend` แล้วให้ frontend แยกเส้นตามผู้ป่วย หรือซ่อนกราฟเมื่ออยู่ในโหมดรวม

### 3.6 บรรทัด 51–58 — โครงสร้างผลลัพธ์

```python
return {
    "total_sessions": total,
    "normal_count": normal,
    "abnormal_count": abnormal,
    "refused_count": refused,
    "avg_heart_rate": avg_hr,
    "hr_trend": hr_trend,
}
```

สังเกตว่า endpoint นี้คืน `dict` ธรรมดา **ไม่มี `response_model` เป็น Pydantic schema** ต่างจาก `/v1/analysis/{id}` ที่บังคับสัญญาด้วย `AIAnalysisResponse` เหตุผลคือเป็นข้อมูลสรุปเชิงตัวเลขที่ไม่มีข้อมูลอ่อนไหวเชิงผลวินิจฉัย จึงไม่ต้องมีชั้นตรวจสอบสัญญาที่เข้มเท่า

---

## 4. สรุปสัญญา Input / Output

**Input**

| พารามิเตอร์ | ชนิด | หมายเหตุ |
|---|---|---|
| `db` | `Session` | SQLAlchemy session |
| `allowed_user_ids` | `list \| None` | รายการ user_id ที่ผู้เรียกมีสิทธิ์เห็น — `None` = ไม่กรอง |

**Output:** `dict` 6 คีย์ตามตารางด้านบน

**ไม่โยน exception ใด ๆ** — ทุกกรณีขอบคืนค่าที่ตีความได้ (ลิสต์ว่าง → `avg_hr = None`, `hr_trend = []`)

---

## 5. ข้อจำกัดที่รู้ตัว และแนวทางพัฒนาต่อ (Future Work)

> ระบบเวอร์ชันปัจจุบันทำงานได้ตามที่ออกแบบไว้ หัวข้อนี้เตรียมไว้ตอบคำถาม "รู้ข้อจำกัดของงานตัวเองไหม"

| # | ข้อจำกัด | บรรทัด | เหตุผลที่ยอมรับได้ในเวอร์ชันนี้ | ทิศทางในอนาคต |
|---|---|---|---|---|
| 1 | ดึงทุกแถวมานับใน Python แทนที่จะใช้ SQL `COUNT`/`GROUP BY` | 13–33 | จำนวน session ในระดับงานวิจัยยังน้อย ตอบสนองเร็วพอ | เปลี่ยนเป็น aggregate query เดียวเมื่อขยายขนาด |
| 2 | `hr_trend` รวม HR หลายผู้ป่วยเป็นเส้นเดียวในโหมดรวม | 40–49 | หน้าจอที่ใช้กราฟนี้ส่ง `user_id` เสมอ | เพิ่ม `user_id` ลงแต่ละจุดแล้วแยกเส้น |
| 3 | `completed` ที่ไม่มี `session_result` และป้ายผล `Unknown` ถูกนับเป็นปกติ | 30–33 | pipeline เขียน result ใน transaction เดียวกับสถานะเสมอ | เพิ่มกลุ่ม `unknown_count` แยกออกมา |
| 4 | ค่าตั้งต้น `allowed_user_ids=None` = ไม่กรอง | 12 | มีผู้เรียกรายเดียวและส่งค่ามาเสมอ | เปลี่ยนเป็นพารามิเตอร์บังคับ ตามหลัก secure-by-default |
| 5 | ต้องรองรับสตริง enum-repr ทั้งสองแบบ | 19, 24, 28 | เป็นภาระจากข้อมูลเก่า ไม่ใช่บั๊กของโค้ดปัจจุบัน | migration ล้างข้อมูลเก่าครั้งเดียว แล้วใช้ `coerce_enum()` แบบเดียวกับไฟล์อื่น |

---

## 6. คำถามกรรมการที่น่าจะโดน + แนวคำตอบ

**Q1. ตัวเลข 4 กล่องบน dashboard บวกกันแล้วไม่เท่ากับจำนวนทั้งหมด เพราะอะไร?**
เพราะ `total_sessions` นับทุกสถานะ ส่วนอีกสามตัวนับเฉพาะสถานะปลายทางที่ตีความได้ — session ที่กำลังอัปโหลด กำลังประมวลผล หรือประมวลผลล้มเหลว จะไม่ถูกจัดเข้ากลุ่มปกติ/ผิดปกติ/ถูกปฏิเสธ เป็นการออกแบบโดยตั้งใจ เพราะการยัด session ที่ยังไม่มีผลเข้ากลุ่มใดกลุ่มหนึ่งจะทำให้สถิติบิดเบือน

**Q2. แพทย์คนหนึ่งเห็นสถิติของผู้ป่วยคนอื่นที่ไม่ได้ให้สิทธิ์ได้ไหม?**
ไม่ได้ ขอบเขตถูกจำกัดที่ `main.py:391-396` โดยดึงรายการ `owner_user_id` จากตาราง `access_permissions` ที่ผู้ป่วยเป็นคนอนุญาตเอง ถ้าพยายามระบุ `user_id` ที่ไม่อยู่ในรายการจะได้ 403 และถ้าแพทย์ยังไม่มีใครให้สิทธิ์เลย รายการจะว่าง ทำให้ query ไม่คืนข้อมูลใครเลย ซึ่งเป็นพฤติกรรม fail-closed

**Q3. ทำไมต้องเช็คสถานะเป็นสองรูปแบบ (`"refused"` กับ `"sessionstatus.refused"`)?**
เพราะคอลัมน์สถานะเก็บเป็น `String` และโค้ดรุ่นแรกเคยเขียนตัว enum ลงไปตรง ๆ ทำให้ได้สตริง `"SessionStatus.REFUSED"` โค้ดปัจจุบันแก้ที่ต้นทางแล้ว แต่ข้อมูลที่บันทึกไว้ก่อนหน้ายังอยู่ในฐานข้อมูล จึงต้องรองรับทั้งสองแบบตอนอ่าน เพื่อไม่ให้สถิติย้อนหลังผิด — ไฟล์อื่นในระบบใช้ฟังก์ชันกลาง `coerce_enum()` (`schemas/common_schema.py:25`) จัดการเรื่องเดียวกันนี้

**Q4. session ที่ถูกปฏิเสธ ทำไมไม่นับเป็น "ผิดปกติ"?**
เพราะ "ถูกปฏิเสธ" ไม่ได้แปลว่าหัวใจผิดปกติ แต่แปลว่า **สัญญาณไม่ดีพอจะสรุปอะไรได้** เช่น สายหลุด ขยับตัวมาก การนับรวมเข้ากลุ่มผิดปกติจะทำให้ผู้ป่วยและแพทย์เข้าใจผิดว่าตรวจพบความผิดปกติทางหัวใจ ระบบจึงแยกเป็นกลุ่มที่สี่ต่างหาก และหน้าจอแสดงด้วยสีที่เป็นกลาง ไม่ใช่สีเตือน

**Q5. ค่า HR เฉลี่ยรวม session ที่ถูกปฏิเสธด้วยหรือไม่?**
รวม เพราะ HR คำนวณจากการตรวจจับบีต (beat detection) ซึ่งเป็นขั้นตอนที่เกิดก่อนด่านความปลอดภัยของโมเดล และ HR เป็นค่าวัดทางสรีรวิทยาพื้นฐาน ไม่ใช่ผลการอนุมานของ AI จึงยังมีความหมายแม้สัญญาณจะไม่ผ่านเกณฑ์สำหรับการจำแนกจังหวะ

**Q6. ถ้ามีผู้ป่วยเป็นหมื่นคน ฟังก์ชันนี้จะช้าไหม?**
จะช้า เพราะปัจจุบันดึงทุกแถวเข้าหน่วยความจำแล้วนับด้วย Python (บรรทัด 16) ในระดับงานวิจัยที่มีข้อมูลไม่มากยังตอบสนองเร็วพอและได้ความชัดเจนของโค้ดมาแลก ทางแก้ที่วางไว้คือเขียนเป็น aggregate query เดียวด้วย `COUNT` + `GROUP BY` บนสถานะ ซึ่งจะย้ายภาระการนับไปที่ฐานข้อมูลและไม่ต้องโหลดแถวขึ้นมาเลย

---

*เอกสารก่อนหน้า: `01-analysis_service.md` · เอกสารต่อไป: `03-alert_service.md`*
