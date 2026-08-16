# ชีวิตของสัญญาณ ECG หนึ่งเส้น — เรื่องเล่าอัลกอริทึมของ `services/`

> เอกสารนี้เล่า **"เกิดอะไรขึ้นบ้าง"** ตั้งแต่ผู้ป่วยกดปุ่มวัด จนหมอเห็นผลบนหน้าจอ
> เล่าแบบ **ซูมเข้าทีละระดับ** — ภาพรวม → ฉาก → ขั้นตอน → บรรทัดโค้ด
> อ่านจบแล้วต้องเล่าอัลกอริทึมทั้งเส้นได้โดยไม่ต้องเปิดโค้ด
>
> **เอกสารพี่น้อง:** [README.md](README.md) (โครงสร้างโฟลเดอร์) · [MAIN_PY_EXPLAINED.md](MAIN_PY_EXPLAINED.md) (main.py ทีละบรรทัด) · [SERVICES_EXPLAINED.md](SERVICES_EXPLAINED.md) (services รายไฟล์)

---

## สารบัญ

**ระดับที่ 1 — ภาพรวม**
- [บทนำ: ตัวละครและฉาก](#บทนำ-ตัวละครและฉาก)
- [ซูมระดับ 1: เรื่องย่อ 30 วินาที](#ซูมระดับ-1-เรื่องย่อ-30-วินาที)
- [ซูมระดับ 2: 10 ฉาก](#ซูมระดับ-2-10-ฉาก)

**ระดับที่ 2 — เล่าทีละฉาก**
- [ฉากที่ 1: สัญญาณมาถึงประตูหน้า](#ฉากที่-1-สัญญาณมาถึงประตูหน้า)
- [ฉากที่ 2: ตอบกลับแล้วเริ่มงานลับหลัง](#ฉากที่-2-ตอบกลับแล้วเริ่มงานลับหลัง)
- [ฉากที่ 3: ปลุกสมองขึ้นมา](#ฉากที่-3-ปลุกสมองขึ้นมา)
- [ฉากที่ 4: ล้างสัญญาณ 8 ขั้น](#ฉากที่-4-ล้างสัญญาณ-8-ขั้น)
- [ฉากที่ 5: หั่นเป็นหน้าต่าง](#ฉากที่-5-หั่นเป็นหน้าต่าง)
- [ฉากที่ 6: ★ ในหนึ่งหน้าต่างเกิดอะไรขึ้น](#ฉากที่-6--ในหนึ่งหน้าต่างเกิดอะไรขึ้น)
- [ฉากที่ 7: รวมผลทั้งเซสชัน](#ฉากที่-7-รวมผลทั้งเซสชัน)
- [ฉากที่ 8: ★★ ด่านความปลอดภัย](#ฉากที่-8--ด่านความปลอดภัย)
- [ฉากที่ 9: คำตัดสินและการบันทึก](#ฉากที่-9-คำตัดสินและการบันทึก)
- [ฉากที่ 10: หมอเปิดดู](#ฉากที่-10-หมอเปิดดู)

**ระดับที่ 3 — สรุปเชิงอัลกอริทึม**
- [อัลกอริทึมทั้งเส้นแบบ pseudo-code](#อัลกอริทึมทั้งเส้นแบบ-pseudo-code)
- [จุดตัดสินใจทั้งหมด 12 จุด](#จุดตัดสินใจทั้งหมด-12-จุด)
- [ข้อมูลที่ถูกสร้างตลอดเส้นทาง](#ข้อมูลที่ถูกสร้างตลอดเส้นทาง)
- [ทุกทางที่เรื่องจบได้](#ทุกทางที่เรื่องจบได้)
- [ซ้อมเล่าเรื่องใน 3 นาที](#ซ้อมเล่าเรื่องใน-3-นาที)

---

## บทนำ: ตัวละครและฉาก

### ตัวเลขที่จะใช้เล่าทั้งเรื่อง

เพื่อให้จับต้องได้ เราจะตามสัญญาณ **หนึ่งเส้นจริง ๆ** ที่มีสเปกดังนี้:

| รายการ | ค่า |
|---|---|
| ผู้ป่วยวัดนาน | **5 นาที** |
| อุปกรณ์ | Movesense Medical |
| อัตราสุ่มของอุปกรณ์ | **125 Hz** (วัด 125 จุดต่อวินาที) |
| จำนวนจุดข้อมูลดิบ | 5 × 60 × 125 = **37,500 จุด** |
| ขนาดไฟล์ | 37,500 × 4 ไบต์ = **150 KB** |
| หัวใจเต้นเฉลี่ย | ~70 ครั้ง/นาที → ประมาณ **350 ครั้ง** |

**หลังผ่านการเตรียมข้อมูล ตัวเลขจะเปลี่ยนเป็น:**

| รายการ | ค่า |
|---|---|
| อัตราสุ่มหลังปรับ | **100 Hz** (โมเดลเทรนมาที่ค่านี้) |
| จำนวนจุดหลังปรับ | 5 × 60 × 100 = **30,000 จุด** |
| ขนาดหน้าต่าง | **1,000 จุด = 10 วินาที** |
| จำนวนหน้าต่าง | 30,000 ÷ 1,000 = **30 หน้าต่าง** |

> 💡 **จำเลข 3 ตัวนี้ให้ได้: 125 → 100 Hz, หน้าต่างละ 1,000 จุด, ได้ 30 หน้าต่าง** — จะใช้ตลอดทั้งเรื่อง

### ตัวละคร 18 ตัว

```
🚪 ประตูและยาม          security · permission_service · auth_service
📦 คนขนของ              upload_service · storage_service · processing_status_service
🎬 ผู้กำกับ               inference_service                          ← ตัวเอกของเรื่อง
🧹 คนทำความสะอาด       preprocess_service
🔍 นักสืบ                beat_detection_service · morphology_service
🧠 ผู้ดูแลสมอง            model_loader_service
🛡️ ผู้พิพากษา            safety_gate_service · decision_service
📢 คนส่งข่าว             alert_service
📊 นักเล่าเรื่อง           analysis_service · signal_service · stats_service · gemini_service
```

---

## ซูมระดับ 1: เรื่องย่อ 30 วินาที

เรื่องทั้งหมดแบ่งเป็น **3 องก์**

```
╔══════════════════════════════════════════════════════════════╗
║  องก์ที่ 1 — รับของ (ใช้เวลาไม่ถึง 1 วินาที)                     ║
║  แอปส่งสัญญาณมา → ตรวจบัตร → เขียนไฟล์ → จดลงสมุด → ตอบกลับ  ║
║  ★ ผู้ใช้ไม่ต้องรอ AI                                          ║
╚══════════════════════════════════════════════════════════════╝
                            ↓
╔══════════════════════════════════════════════════════════════╗
║  องก์ที่ 2 — วิเคราะห์ลับหลัง (ใช้เวลาไม่กี่วินาที)                 ║
║  ล้างสัญญาณ → หั่น 30 ชิ้น → วิเคราะห์ทีละชิ้น →                ║
║  รวมผล → ★ ผ่านด่านความปลอดภัย → ตัดสิน → บันทึก               ║
╚══════════════════════════════════════════════════════════════╝
                            ↓
╔══════════════════════════════════════════════════════════════╗
║  องก์ที่ 3 — เล่าให้ฟัง (ตอนหมอกดเปิด)                          ║
║  ตรวจสิทธิ์ → ประกอบผล 3 ระดับ → ★ กรองตามว่าใครดู → ส่งออก    ║
╚══════════════════════════════════════════════════════════════╝
```

**ประโยคเดียวที่สรุปทั้งเรื่อง:**

> *"รับไว้ก่อนแล้วค่อยวิเคราะห์ลับหลัง วิเคราะห์เสร็จต้องผ่านด่านความปลอดภัยก่อนถึงจะให้ผล และเวลาส่งผลออกไปก็ยังกรองตามว่าใครเป็นคนดู"*

---

## ซูมระดับ 2: 10 ฉาก

```
องก์ 1 ┌─ ฉาก 1  สัญญาณมาถึงประตูหน้า          upload_service + storage_service
       └─ ฉาก 2  ตอบกลับแล้วเริ่มงานลับหลัง      BackgroundTask

องก์ 2 ┌─ ฉาก 3  ปลุกสมองขึ้นมา                model_loader + morphology_service
       ├─ ฉาก 4  ล้างสัญญาณ 8 ขั้น              preprocess_service
       ├─ ฉาก 5  หั่นเป็น 30 หน้าต่าง            inference_service._create_windows
       ├─ ฉาก 6  ★ วิเคราะห์ทีละหน้าต่าง (×30)   beat + morphology + rhythm + fusion
       ├─ ฉาก 7  รวมผลทั้งเซสชัน                inference_service._save_analysis
       ├─ ฉาก 8  ★★ ด่านความปลอดภัย            safety_gate_service
       └─ ฉาก 9  คำตัดสิน + บันทึก + แจ้งเตือน    decision_service + alert_service

องก์ 3 └─ ฉาก 10 หมอเปิดดู                     analysis_service + signal_service
```

**สังเกต:** ฉากที่ 6 ทำซ้ำ **30 รอบ** — เป็นฉากที่กินเวลามากที่สุดของทั้งเรื่อง

---

# ระดับที่ 2 — เล่าทีละฉาก

## ฉากที่ 1: สัญญาณมาถึงประตูหน้า

**ตัวละคร:** `security` → `upload_service` → `storage_service`

### เกิดอะไรขึ้นตามลำดับ

```
① แอปยิง POST /v1/sessions พร้อม JSON ก้อนใหญ่
     { session_id, user_id, device_id, start_time, end_time,
       source_sampling_rate: 125, mobile_sqi_score: 0.82,
       ecg_data: [0.12, 0.15, ... 37,500 ตัว], health_note: {...} }

② [security.get_current_user]  ตรวจ JWT → ไม่ผ่าน = 401 จบเรื่อง

③ [Pydantic]  ตรวจฟอร์มอัตโนมัติ
     • session_id ต้องเป็น [A-Za-z0-9_-] เท่านั้น  ← กัน path traversal
     • mobile_sqi_score ต้องอยู่ 0.0–1.0
     ไม่ผ่าน = 422 จบเรื่อง

④ [main.py]  ★ เขียนทับ user_id ด้วยค่าจาก token เสมอ
     → ปลอมเป็นคนอื่นไม่ได้

⑤ [upload_service.process_upload]  เริ่มงานจริง
```

### ภายใน `upload_service` — 5 ขั้น

**ขั้นที่ 0 — เคยมาแล้วหรือยัง**

```python
existing = db.query(EcgSession).filter(EcgSession.session_id == request.session_id).first()
if existing:
    return SessionUploadResponse(status="success", message="Session already exists. Synced.")
```

> **ทำไมสำคัญ:** แอปมือถือส่งตอนสัญญาณไม่ดี → ส่งถึงแล้วแต่ไม่ได้รับคำตอบ → แอปลองใหม่
> ถ้าไม่มีด่านนี้ = ข้อมูลซ้ำ + AI รันซ้ำ
> คำศัพท์: **idempotent** = ทำกี่รอบก็ได้ผลเดิม

**ขั้นที่ 1 — เขียนไฟล์ก่อน**

```python
storage_uri, checksum = StorageService.save_ecg_signal(session_id, ecg_data, 125)
```

ภายใน `storage_service` ทำ 6 อย่าง:
```
1. แปลงเป็น float32               37,500 ตัว × 4 ไบต์ = 150 KB
2. ตรวจว่าไม่ว่าง ไม่มี NaN ไม่มี Inf
3. ★ ตรวจ path ไม่หลุดออกนอก STORAGE_ROOT   ← ด่านที่สอง กัน path traversal
4. คำนวณ SHA-256 ของเนื้อไฟล์
5. เขียน storage/2026/08/16/abc-123.bin
6. เขียน storage/2026/08/16/abc-123.meta.json  ← ไฟล์อธิบายตัวเอง
```

**ขั้นที่ 2 — จดลงสมุด 3 เล่ม**

```python
db.add(new_session)      # ecg_sessions        สถานะ = "uploaded"
db.add(raw_reference)    # ecg_raw_references  ที่อยู่ไฟล์ + checksum
db.add(health_note)      # health_notes        อาการที่ผู้ป่วยกรอก (ถ้ามี)
db.commit()              # ★ commit ครั้งเดียว = ทำทั้งหมดหรือไม่ทำเลย
```

**ขั้นที่ 3 — ถ้าจดไม่สำเร็จ ต้องเก็บกวาด**

```python
except Exception as e:
    db.rollback()                                 # ยกเลิกสมุด
    StorageService.delete_ecg_signal(storage_uri) # ★ ลบไฟล์ที่เพิ่งเขียนด้วย
    raise ValueError(...)
```

### ★ คำถามสำคัญของฉากนี้: ทำไมเขียนไฟล์ก่อน ไม่จดสมุดก่อน

```
ถ้าจดสมุดก่อน แล้วเขียนไฟล์พัง        ถ้าเขียนไฟล์ก่อน แล้วจดสมุดพัง
────────────────────────────────      ────────────────────────────────
สมุดมีบรรทัดชี้ไปไฟล์ที่ไม่มีอยู่          มีไฟล์กำพร้าบนดิสก์
→ AI พังตอนไปหาไฟล์                    → ลบทิ้งได้เลย
→ ต้องไล่หาและลบบรรทัดเสีย               → ไม่มีใครเดือดร้อน
     ❌ กู้ยาก                              ✅ กู้ง่าย
```

> **หลักการ:** ให้ความเสียหายตกอยู่กับฝั่งที่กู้คืนง่ายกว่า
> คำศัพท์: **compensating transaction** — `db.rollback()` ย้อนได้แค่ฐานข้อมูล ไม่ย้อนไฟล์ให้ ต้องลบเอง

---

## ฉากที่ 2: ตอบกลับแล้วเริ่มงานลับหลัง

### จุดที่เรื่องแยกเป็น 2 เส้น

```python
background_tasks.add_task(run_background_inference, request.session_id)

return SessionUploadResponse(status="success", session_id=...)
```

```
                 ┌──────────────────────────────────────┐
                 │  เส้นที่ 1 — ตอบผู้ใช้ (จบใน <1 วินาที) │
    ┌────────────┤  { "status": "success" }              │
    │            │  แอปแสดง "อัปโหลดสำเร็จ กำลังวิเคราะห์"  │
 อัปโหลด          └──────────────────────────────────────┘
    │            ┌──────────────────────────────────────┐
    └────────────┤  เส้นที่ 2 — AI ทำงาน (หลายวินาที)      │
                 │  รันหลังจากคำตอบถูกส่งออกไปแล้ว          │
                 └──────────────────────────────────────┘
```

**ถ้าไม่แยก 2 เส้น** ผู้ใช้ต้องกดค้างรอ AI = แอปดูเหมือนค้าง

### ★ รายละเอียดที่คนมักพลาด

```python
def run_background_inference(session_id: str):
    from database.session import SessionLocal
    bg_db = SessionLocal()              # ★ เปิดการเชื่อมต่อ DB ใหม่
    try:
        InferenceService.process_session(bg_db, session_id)
    finally:
        bg_db.close()
```

**ทำไมต้องเปิดใหม่?** เพราะ `db` ที่ endpoint ใช้มาจาก `Depends(get_db)` ซึ่งถูก **ปิดทันทีที่คำตอบถูกส่งออกไป**
งานเบื้องหลังรันหลังจากนั้น → ถ้าใช้ตัวเดิมจะเจอ error ว่า session ถูกปิดแล้ว

> 💬 นี่เป็นบั๊กที่หาสาเหตุยากมาก ("ทำไมโค้ดเดียวกันรันใน endpoint ได้ แต่รันใน background ไม่ได้")

### ระหว่างนั้นแอปทำอะไร

```
แอปยิง GET /v1/sessions/{id}/status ทุก 2–3 วินาที  (เรียกว่า polling)
  → { status: "uploaded",   terminal: false }
  → { status: "processing", terminal: false }
  → { status: "completed",  terminal: true  }  ← หยุดถาม
```

`ProcessingStatusService.serialize()` คำนวณ 3 ธงให้แอปพร้อม: `terminal`, `retryable`, `stalled`
→ แอปไม่ต้องรู้ว่าสถานะไหนแปลว่าจบ แค่ดู `terminal` ก็พอ

---

## ฉากที่ 3: ปลุกสมองขึ้นมา

```python
ProcessingStatusService.transition(session_record, SessionStatus.PROCESSING)
db.commit()

loader = ModelLoaderService.get_instance()
if not loader.is_loaded:
    loader.load_model("...cnn_lstm/config.yaml", "...cnn_lstm/weights.pt")

morph_srv = MorphologyService.get_instance()
if not morph_srv.is_loaded:
    morph_srv.load_model()
```

### เกิดขึ้นครั้งเดียวในชีวิตของเซิร์ฟเวอร์

```
เคสแรกหลังเซิร์ฟเวอร์เปิด:  is_loaded = False  →  โหลด 3.5 MB  →  ★ 4 วินาที
เคสที่ 2, 3, ..., 1000:      is_loaded = True   →  ข้าม          →  0 วินาที
```

### ★ ตอนโหลด ตรวจ 4 ระดับ ไม่ใช่แค่เปิดไฟล์

```
① ตรวจ provenance ก่อนโหลด
   validate_fusion_feature_schema()      ← ลำดับฟีเจอร์ 20 ตัวถูกต้องไหม
   validate_fusion_checkpoint_manifest() ← ไฟล์นี้มาจากการทดลองไหน hash ตรงไหม

   ▸ ทำไม: ไฟล์ weights โหลดสำเร็จได้แม้ผู้เรียกเข้าใจ "ลำดับคลาสผิด"
     เช่นคิดว่าช่องที่ 3 คือ PAC ทั้งที่จริงเป็น PVC
     → โมเดลทำงานปกติ ไม่มี error แต่ ★ ผลวินิจฉัยสลับกันหมด
     → เป็นบั๊กที่อันตรายที่สุด เพราะเงียบสนิท

② strict=True
   load_state_dict(state_dict, strict=True)
   ▸ ชื่อและรูปร่างของทุกชั้นต้องตรงเป๊ะ
     ถ้าใช้ strict=False แล้วมีชั้นไม่ตรง → PyTorch ข้ามเงียบ ๆ → ชั้นนั้นใช้ค่าสุ่ม

③ .eval()
   ▸ ปิด Dropout (ไม่งั้นรัน 2 ครั้งได้คนละคำตอบ)
   ▸ หยุด BatchNorm อัปเดตค่าสถิติ (ไม่งั้นเคสหนึ่งไปเปลี่ยนโมเดลที่อีกเคสใช้)

④ ตรวจ calibration provenance
   ▸ ไฟล์ calibration ตรงกับ checkpoint ที่โหลดจริงไหม
   ▸ ตรวจตอนโหลด ไม่รอถึงตอนใช้ → deployment ที่ผิดพังก่อนรับงานจริง
```

> 💬 **ประโยคสรุปฉากนี้:** *"การโหลดโมเดลในระบบนี้ไม่ใช่แค่เปิดไฟล์ครับ แต่ตรวจตั้งแต่ที่มาของไฟล์ ความหมายของแต่ละช่องผลลัพธ์ โครงสร้างที่ต้องตรงเป๊ะ ไปจนถึงว่าไฟล์ calibration ตรงกับ weights หรือเปล่า — ถ้าอะไรไม่ตรงจะพังตั้งแต่ตอนโหลด ไม่ปล่อยให้ไปพังตอนวิเคราะห์เคสจริงครับ"*

---

## ฉากที่ 4: ล้างสัญญาณ 8 ขั้น

**ตัวละคร:** `preprocess_service`

```python
raw = StorageService.load_ecg_signal(raw_ref.file_path)       # 37,500 จุด @125Hz
processed, audit = PreprocessService.process_with_audit(raw, 125, session_id)
```

### ก่อนล้าง — ตรวจใบอนุญาตก่อน

```python
config, artifact_hash = PreprocessService.load_contract()
```
อ่านไฟล์ `preprocessing_config.json` แล้ว **ตรวจประมาณ 20 ข้อ** เช่น:
```python
if config.get("pipeline_order") != EXPECTED_PIPELINE_ORDER:
    raise ValueError("Preprocessing pipeline order does not match the frozen contract")
if target_fs != 100 or window_seconds != 10 or window_samples != 1000:
    raise ValueError("Preprocessing sampling/window contract must remain 100 Hz x 10 s = 1000")
if bandpass.get("phase") != "zero_phase_filtfilt":
    raise ValueError("Bandpass must use zero-phase filtfilt")
```

> **★ ทำไมต้องล็อกลำดับ 8 ขั้น** — คำตอบสำคัญที่สุดของฉากนี้
> โมเดลถูกเทรนด้วยข้อมูลที่ผ่าน 8 ขั้นนี้ **ตามลำดับนี้เป๊ะ ๆ**
> ถ้าตอนใช้งานจริงสลับลำดับ เช่นกรองความถี่หลัง normalize แทนที่จะก่อน
> → ข้อมูลที่ป้อนเข้าโมเดลมีลักษณะทางสถิติต่างจากตอนเทรน → **ผลเพี้ยนโดยไม่มีอะไรฟ้อง**
> คำศัพท์: **train/serve skew** — สาเหตุอันดับต้น ๆ ที่โมเดลดีในแล็บแต่แย่ในสนามจริง

### 8 ขั้น พร้อมตัวเลขจริง

```
เริ่ม:  37,500 จุด @ 125 Hz  (สัญญาณดิบจากอุปกรณ์)
  │
  ├─① sanitize_non_finite ──────────────────────────────────
  │   หาค่า NaN/Inf แล้วเติมด้วย linear interpolation จากค่าข้างเคียง
  │   ▸ ถ้าเสียหมดทั้งเส้น → คืนอาเรย์ศูนย์ → ★ ตกด่าน flatline ทีหลัง
  │   ยังคง 37,500 จุด
  │
  ├─② polyphase_resample ─────────────────────────────────── ★ จุดเปลี่ยนสำคัญ
  │   125 Hz → 100 Hz    (gcd(125,100)=25 → อัตราส่วน 4:5)
  │   ▸ ทำไม: อุปกรณ์วัด 125 แต่โมเดลเทรนที่ 100
  │   ▸ ทำไมไม่ตัดจุดทิ้งเฉย ๆ: จะเกิด aliasing — ความถี่สูงถูกตีความ
  │     ผิดเป็นความถี่ต่ำ (เหมือนล้อรถในหนังที่ดูเหมือนหมุนถอยหลัง)
  │   37,500 → 30,000 จุด
  │
  ├─③ bandpass_filter_once ────────────────────────────────
  │   ผ่านเฉพาะ 0.5–40 Hz ด้วย filtfilt
  │   ▸ ตัดต่ำกว่า 0.5 Hz = baseline wander (เส้นฐานเลื่อนจากการหายใจ)
  │   ▸ ตัดสูงกว่า 40 Hz  = สัญญาณรบกวนจากกล้ามเนื้อ + ไฟฟ้า 50/60 Hz
  │   ▸ ★ ใช้ filtfilt (กรองไป-กลับ) ไม่ใช่ lfilter (กรองทางเดียว)
  │     เพราะ lfilter ทำให้สัญญาณเลื่อนเวลา → ตำแหน่ง R-peak เพี้ยน
  │     filtfilt = zero-phase ไม่มีการเลื่อน
  │   ▸ "once" ในชื่อขั้นตอน = ★ ห้ามกรองซ้ำ (กรอง 2 รอบ = ตัดความถี่เกินจริง)
  │   30,000 จุด (เท่าเดิม)
  │
  ├─④⑤ split + right_zero_pad ───────────────────────────
  │   หั่นเป็นก้อนละ 1,000 จุด → ได้ 30 ก้อนพอดี
  │   ▸ ถ้าก้อนสุดท้ายไม่เต็ม → เติมศูนย์ทางขวา
  │   ▸ จดไว้ใน audit ว่าเติมไปกี่จุด
  │
  ├─ ทำ ⑥⑦ แยกทีละก้อน ────────────────────────────────────
  │   │
  │   ├─⑥ clip_outliers_per_window
  │   │   ตัดค่าที่ห่างค่าเฉลี่ยเกิน 5×std
  │   │   ▸ ค่าสุดโต่งมักเป็นสายหลุด/ขยับแรง ไม่ใช่สัญญาณหัวใจ
  │   │
  │   └─⑦ zscore_per_window
  │       (x - mean) / (std + epsilon)  →  mean≈0, std≈1
  │       ▸ ทำไม: แอมพลิจูดต่างกันมากตามคน/ตำแหน่งอิเล็กโทรด/ความชื้นผิว
  │         ถ้าไม่ทำ โมเดลจะเรียน "ความแรง" แทน "รูปแบบ"
  │       ▸ ★ กรณีพิเศษ: ถ้า window แบนเกือบสนิท → std ออกมา 0.9999
  │         ซึ่งไม่ผ่าน tensor contract → เดิมทำให้ทั้งเซสชัน FAILED
  │         แก้เป็น: คืนศูนย์ทั้งก้อน → ผ่าน contract → ★ ตกด่าน flatline แทน
  │
  └─⑧ cast_float32 ────────────────────────────────────────
      ต่อ 30 ก้อนกลับเป็นเส้นเดียว = 30,000 จุด float32

ผลลัพธ์: 30,000 จุด @ 100 Hz + audit dict ที่บันทึกทุกอย่างที่ทำ
```

### สิ่งที่ audit บันทึกไว้

```python
{
  "contract_version": "smartheart-preprocessing-v1.0.0",
  "artifact_sha256": "...",            # ★ ลายนิ้วมือของไฟล์ contract
  "source_sampling_rate_hz": 125,
  "target_sampling_rate_hz": 100,
  "input_samples": 37500,
  "non_finite_replaced": 0,            # ซ่อมค่าเสียกี่จุด
  "window_count": 30,
  "windows": [                          # ★ ทุก window มีรายละเอียดของตัวเอง
    {"index": 0, "padded_samples": 0, "clipped_samples": 3,
     "output_mean": 0.0, "output_std": 1.0, ...},
    ... อีก 29 ก้อน
  ]
}
```

> ตอบได้ระดับ *"หน้าต่างที่ 17 มีการตัดค่าสุดโต่ง 3 จุด และไม่มีการเติมศูนย์"*

---

## ฉากที่ 5: หั่นเป็นหน้าต่าง

```python
windows = InferenceService._create_windows(preprocessed_signal, session_record)
```

### ตรวจก่อนหั่น — ไม่เชื่อว่าขั้นก่อนทำถูก

```python
if not isinstance(signal, np.ndarray) or signal.dtype != np.float32:
    raise ValueError("Window creation requires preprocessed float32 numpy data")
if signal.size == 0 or signal.size % window_size != 0:
    raise ValueError("Preprocessing output must contain complete 1000-sample windows")
if not np.isfinite(signal).all():
    raise ValueError("Preprocessing output must be finite")
```

> 💬 **แนวคิดที่โผล่ซ้ำทั้งระบบ:** *ทุกขั้นตรวจของที่รับมาจากขั้นก่อนเสมอ ไม่เชื่อกันแบบตาบอด*
> ในซอฟต์แวร์ทางการแพทย์เรียกว่า **defensive programming** — เพราะบั๊กที่เงียบอันตรายกว่าบั๊กที่พัง

### แต่ละหน้าต่างได้เวลาจริงติดตัว

```python
windows.append({
    "signal": chunk,
    "start_time": session.start_time + timedelta(seconds=i * 10),
    "end_time":   session.start_time + timedelta(seconds=(i + 1) * 10)
})
```

```
หน้าต่าง #1   10:00:00 – 10:00:10
หน้าต่าง #2   10:00:10 – 10:00:20
...
หน้าต่าง #30  10:04:50 – 10:05:00
```

> **ทำไมต้องมีเวลาจริง** เพราะหมอต้องคลิกดูได้ว่า *"ความผิดปกติเกิดตอนนาทีที่ 3 วินาทีที่ 20"*
> และ `signal_service` ใช้เวลานี้คำนวณตำแหน่ง marker บนกราฟให้ตรง

---

## ฉากที่ 6: ★ ในหนึ่งหน้าต่างเกิดอะไรขึ้น

**ฉากที่สำคัญที่สุด — ทำซ้ำ 30 รอบ**

### ภาพรวมของหนึ่งรอบ

```
    หน้าต่าง 1,000 จุด (10 วินาที)
              │
    ┌─────────┴──────────┐
    │                    │
    ▼                    ▼
[6.1 หา R-peak]    [6.3 CNN-LSTM]
    │ 12 ตำแหน่ง       │ "จังหวะเป็นยังไง"
    ▼                  │
[6.2 Morphology]       │
    │ 12 beat × 3 ค่า   │
    ▼                  ▼
 16 ฟีเจอร์         4 ความน่าจะเป็น
    │                  │
    │           [6.4 Calibration]
    │                  │ ปรับให้สมจริง
    └────────┬─────────┘
             ▼
      [6.5 Late Fusion]  20 ค่า → MLP → 4 ค่า
             │
      [6.6 Calibration รอบสอง]
             │
             ▼
    ผลของหน้าต่างนี้ 1 ชุด
```

---

### 6.1 หา R-peak — `beat_detection_service`

```python
refractory_distance = int(0.4 * 100)                        # 40 จุด
adaptive_height = np.mean(signal) + 0.5 * np.std(signal)
peaks, _ = find_peaks(signal, height=adaptive_height, distance=refractory_distance)
```

**R-peak** = ยอดแหลมสูงสุดของแต่ละการเต้น (ส่วน R ใน P-QRS-T) — เป็นหมุดบอกว่า *"หัวใจเต้นตรงนี้"*

**พารามิเตอร์ทั้งสองมีที่มาทางสรีรวิทยา ไม่ได้เดา:**

| ตัว | ค่า | เหตุผล |
|---|---|---|
| `distance` | 0.4 วินาที = 40 จุด | **refractory period** — ช่วงพักที่หัวใจเต้นซ้ำไม่ได้ทางสรีรวิทยา (สอดคล้อง HR สูงสุด ~150) |
| `height` | `mean + 0.5×std` | **adaptive** — ปรับตามสัญญาณแต่ละคน ถ้าใช้ค่าตายตัว คนสัญญาณอ่อนจะหาไม่เจอเลย |

**ถ้าหาไม่เจอเลย → ถอยไปใช้เกณฑ์หลวมกว่า:**
```python
if len(peaks) == 0:
    peaks, _ = find_peaks(signal, distance=refractory_distance)   # ตัดเงื่อนไขความสูงออก
```
ถ้ายังไม่เจออีก → beats = 0 → **ตกด่าน beats_count ในฉากที่ 8**

### ★ การกรอง RR — จุดที่เคยเป็นบั๊กและถูกแก้แล้ว

```python
for i in range(1, len(peaks)):
    rr_sec = (peaks[i] - valid_peaks[-1]) / 100.0
    if rr_sec < 0.3:
        pass                            # ทิ้ง — น่าจะนับซ้ำจากยอดเดียวกัน
    else:
        valid_peaks.append(int(peaks[i]))   # ★ เก็บ และใช้เป็นจุดอ้างอิงใหม่
```

**บั๊กเดิม:** โค้ดรุ่นก่อนปฏิเสธ RR ที่ **ยาวเกินไป** ด้วย

```
เจอช่วงหยุดเต้นจริง (pause)
  → ปฏิเสธ beat ถัดไปเพราะ RR ยาว
  → ★ จุดอ้างอิงไม่ขยับ ค้างอยู่ที่เดิม
  → beat ถัดไปยิ่งวัดจากจุดเก่า RR ยิ่งยาว
  → ★★ ถูกปฏิเสธต่อเนื่องเป็นลูกโซ่ทั้งหมด
```

**การแก้:** ปฏิเสธเฉพาะ RR **สั้นกว่า refractory** ซึ่งเป็นการนับซ้ำทางเทคนิค
ส่วน RR ยาว = **การหยุดเต้นจริง ซึ่งเป็นข้อมูลทางคลินิกที่หมอต้องเห็น** — เก็บไว้และเลื่อนจุดอ้างอิงตาม

> 💬 **เล่าเป็นเรื่องได้ดีมากตอนสอบ:**
> *"ตอนแรกเราปฏิเสธ beat ที่ระยะห่างผิดปกติทั้งสองทางครับ แต่พบว่าถ้าผู้ป่วยมีช่วงหยุดเต้นจริง ระบบจะปฏิเสธ beat ที่เหลือทั้งหมดเป็นลูกโซ่ เพราะจุดอ้างอิงไม่ขยับ*
>
> *เราจึงแก้ให้ปฏิเสธเฉพาะกรณีที่สั้นกว่า refractory period ซึ่งเป็นการนับซ้ำทางเทคนิค ส่วนระยะที่ยาวถือเป็นข้อมูลทางคลินิกจริง เพราะการหยุดเต้นเป็นสิ่งที่หมอต้องเห็น ไม่ใช่สิ่งที่ควรกรองทิ้งครับ"*

**ผลของขั้นนี้:** ได้ตำแหน่งประมาณ **12 จุด** ต่อหน้าต่าง (70 ครั้ง/นาที × 10 วินาที ≈ 12)

---

### 6.2 วิเคราะห์รูปร่างทีละ beat — `morphology_service`

**ตัดแต่ละ beat ออกมา 300 จุด**

```python
pre_r = 100      # 1 วินาทีก่อน R
post_r = 200     # 2 วินาทีหลัง R
```

```
        P      QRS      T
        ∿       ╱╲      ∿
    ────┴───────┤R├─────┴────
        ←─100──→│←──200──→
        └────── 300 จุด ──────┘
```

**ทำไมไม่สมมาตร (100 ก่อน / 200 หลัง)?** เพราะ T wave อยู่หลัง R และกินเวลานานกว่าช่วงก่อนหน้า
หน้าต่างนี้ครอบคลุมครบทั้งวงจร: **P** (ห้องบนบีบ) → **QRS** (ห้องล่างบีบ) → **T** (ห้องล่างคลาย)

**เข้าโมเดลทีเดียวทั้ง 12 beat**

```python
batch_tensor = torch.tensor(np.array(beat_tensors)).unsqueeze(1)   # (12, 1, 300)
with torch.no_grad():
    logits = self.model(batch_tensor)                              # (12, 3)
    probs = torch.sigmoid(logits).cpu().numpy()
```

> **batch** = ทำหลายตัวพร้อมกัน — เร็วกว่าวนทีละ beat มาก เพราะ overhead ต่อการเรียกโมเดลมีต้นทุน

**★ ใช้ sigmoid ไม่ใช่ softmax**

| | softmax | **sigmoid** ← ที่ใช้ |
|---|---|---|
| ผลรวม | = 1.0 เสมอ | แต่ละตัวอิสระ |
| ความหมาย | "เป็น A **หรือ** B" | "เป็น A **และ/หรือ** B" |

**เหตุผลทางคลินิก:** beat หนึ่งผิดปกติได้หลายส่วนพร้อมกัน — P ผิด **และ** T ผิด ไม่ได้แยกกัน
ถ้าใช้ softmax จะบังคับให้ผลรวมเป็น 1 ซึ่งไม่ตรงความจริงทางสรีรวิทยา

**สรุป 12 beat → ตัวเลขไม่กี่ตัว**

```python
p_abn_max     = np.max(p_probs)                          # ★ ใช้ max
t_abn_max     = np.max(t_probs)                          # ★ ใช้ max
qrs_abn_ratio = np.sum(qrs_probs > 0.95) / len(rpeaks)   # ★ ใช้ ratio
stability     = 1.0 - np.std(qrs_probs)                  # ความสม่ำเสมอ
```

**★ ทำไม P/T ใช้ max แต่ QRS ใช้ ratio — คำถามที่ตอบได้จะดูรู้ลึก**

| | วิธี | เหตุผลทางคลินิก |
|---|---|---|
| P, T | `max` | ผิดปกติแม้**จุดเดียว**ก็มีความหมาย ไม่ควรถูกเฉลี่ยจนหายไป |
| QRS | `ratio` | สิ่งที่สำคัญคือ **"เกิดบ่อยแค่ไหน"** — PVC 1 ครั้งใน 100 beats ต่างจาก 30 ครั้งใน 100 beats อย่างมีนัยสำคัญ |

**`stability`** จะถูกส่งต่อไปเป็นอินพุตของ **ด่านความปลอดภัยตัวที่ 4** ในฉากที่ 8

---

### 6.3 CNN-LSTM ดูจังหวะ — `model_loader_service`

```python
logits = loader.predict_logits(window_signal)     # ได้ 4 ตัวเลข
probs = 1.0 / (1.0 + np.exp(-logits))             # sigmoid
```

**ก่อนป้อนเข้าโมเดล ตรวจ 5 อย่าง** — `verify_contract_and_prepare_tensor()`

```python
if window_signal.shape != (1000,):              raise ValueError("Shape mismatch")
if window_signal.dtype != np.float32:           raise ValueError("Dtype mismatch")
if not np.isfinite(window_signal).all():        raise ValueError("must be finite")
if abs(np.mean(window_signal)) > 1e-5:          raise ValueError("Z-score mean mismatch")   # ★
if not np.isclose(np.std(window_signal), 1.0):  raise ValueError("Z-score std mismatch")    # ★
```

**★ สองข้อสุดท้ายคือการตรวจว่า preprocessing ทำงานถูกจริง ไม่ใช่แค่เชื่อว่าทำแล้ว**

> 💬 *"ระบบไม่ได้เชื่อว่าขั้น preprocessing ทำถูก แต่ตรวจซ้ำที่ปากทางเข้าโมเดลว่าข้อมูลมีคุณสมบัติทางสถิติตรงกับที่โมเดลถูกเทรนมาจริงหรือไม่ครับ ถ้ามีคนแก้ pipeline แล้วลืม normalize ระบบจะจับได้ทันที แทนที่จะให้ผลผิดออกไปเงียบ ๆ"*

**ทำไม CNN-LSTM ถึงเหมาะกับ "จังหวะ"**

| ส่วน | ชื่อเต็ม | เก่งอะไร |
|---|---|---|
| CNN | Convolutional Neural Network | จับ**รูปแบบเฉพาะที่** ในสัญญาณ (เช่นรูปทรงของ QRS) |
| LSTM | Long Short-Term Memory | จับ**ลำดับเวลา** — จำได้ว่าเมื่อกี้เกิดอะไร เหมาะกับจังหวะการเต้น |

**AF (หัวใจห้องบนเต้นพลิ้ว)** เห็นได้จากภาพรวมของ RR interval ที่ไม่เป็นจังหวะ — ต้องดูทั้งเส้น ไม่ใช่ทีละ beat

---

### 6.4 Calibration รอบแรก — ปรับความมั่นใจให้สมจริง

```python
temperatures, artifact = load_rhythm_temperatures(calibration_path, weights_path)
scaled_logits, probs_cal = calibrate_rhythm_logits(rhythm["logits"], temperatures)
```

**ปัญหาที่แก้:** โมเดลดิบมัก **มั่นใจเกินจริง**

```
โมเดลบอก: "มั่นใจ 99%"
ความจริง:  ถูกจริงแค่ 80%
           └── ถ้าหมอเชื่อ 99% แล้วตัดสินใจ = อันตราย
```

**Temperature scaling** = หารค่า logits ด้วยตัวเลขหนึ่ง (temperature) ก่อนแปลงเป็นความน่าจะเป็น

```
T > 1  →  ความน่าจะเป็นถูกดึงให้เข้าใกล้กัน  →  ★ ลดความมั่นใจเกินจริง
T = 1  →  ไม่เปลี่ยน
T < 1  →  เพิ่มความมั่นใจ
```

**ค่า T ไม่ได้ตั้งเอง** แต่หาจากข้อมูล validation ตอนเทรน แล้วเก็บไว้ในไฟล์ `calibration.json`

> 💬 **ทำไมสำคัญมากในงานการแพทย์:** *"ถ้าระบบบอกความมั่นใจ 90% หมอต้องเชื่อได้จริงว่าในเคสแบบนี้ 100 เคส จะถูกประมาณ 90 เคสครับ ไม่ใช่ตัวเลขที่โมเดลพูดลอย ๆ — calibration คือขั้นตอนที่ทำให้ตัวเลขความมั่นใจมีความหมายจริงครับ"*

---

### 6.5 Late Fusion — รวมสองมุมมอง ★

```python
rhythm_features = ordered_probability_vector(rhythm_probs_cal, suffix="_cal")   # 4 ตัว
morph_feature_vector = aggregator.get_ordered_feature_vector(aggregated_dict)   # 16 ตัว
fusion_input = np.concatenate([rhythm_features, morph_feature_vector])          # 20 ตัว

input_tensor = torch.tensor(fusion_input, dtype=torch.float32)
with torch.no_grad():
    fusion_logits = loader.fusion_model(input_tensor)      # 20 → 64 → 4
```

```
   CNN-LSTM (จังหวะ)          Morphology (รูปร่าง)
   [normal, af, pvc, pac]      [16 ฟีเจอร์สรุปจาก 12 beat]
        4 ค่า                        16 ค่า
          └──────────┬───────────────┘
                     ▼  ต่อกันเป็นเวกเตอร์ 20 ค่า
              ┌──────────────┐
              │  FusionMLP   │   20 → 64 → 4
              └──────┬───────┘
                     ▼
            [normal, af, pvc, pac]
```

**★ ทำไมสองโมเดลถึงเสริมกัน — ไม่ใช่ทำงานซ้ำซ้อน**

| โรค | ลักษณะ | โมเดลที่จับได้ |
|---|---|---|
| **AF** | ห้องบนเต้นพลิ้ว จังหวะไม่สม่ำเสมอ | **CNN-LSTM** (ดูภาพรวมจังหวะ) |
| **PVC** | เต้นก่อนกำหนดจากห้องล่าง QRS กว้างผิดปกติ | **Morphology** (ดูรูปร่างทีละ beat) |
| **PAC** | เต้นก่อนกำหนดจากห้องบน P wave ผิดรูป | **Morphology** |

**Late fusion vs Early fusion**

```
Early fusion:  ข้อมูลดิบทั้งหมด → โมเดลเดียว → คำตอบ
Late fusion:   ข้อมูล → โมเดล A → คำตอบ A ─┐
                     → โมเดล B → คำตอบ B ─┴→ รวม → คำตอบสุดท้าย   ← ที่ใช้
```

**ข้อดีของ late fusion 3 ข้อ:**
1. **เทรนแยกกันได้** — ปรับปรุงโมเดลหนึ่งโดยไม่ต้องเทรนใหม่ทั้งหมด
2. **ดีบักแยกกันได้** — รู้ว่าตัวไหนทำนายผิด
3. **★ อธิบายได้ว่าโมเดลไหนมีอิทธิพลมากกว่า** → ฟิลด์ `rhythm_contribution` / `morphology_contribution` ที่ Dashboard แสดง — **ตรงกับเป้าหมาย Explainable AI ของโปรเจกต์**

---

### 6.6 Calibration รอบสอง + สรุปหน้าต่าง

```python
fusion_logits_cal, fusion_probs = calibrate_fusion_logits(fusion_logits_array, fusion_temperatures)
final_calibrated_probs = probability_dict(fusion_probs, suffix="_cal")
```

**ทำไมต้อง calibrate 2 รอบ?** เพราะ FusionMLP เป็นโมเดลอีกตัว ก็มีอาการมั่นใจเกินจริงเป็นของตัวเอง
การ calibrate rhythm มาแล้วไม่ได้แปลว่าผลของ fusion จะ calibrate ตามอัตโนมัติ

### จบหนึ่งรอบ — เก็บไว้ในตะกร้า

```python
window_analyses.append({
    "window_start": ..., "window_end": ...,
    "raw_probs": rhythm_analysis_dict["probs"],        # ก่อน calibrate
    "calibrated_probs": final_calibrated_probs,        # ★ หลัง fusion + calibrate
    "fusion_logits": ..., "fusion_probs_raw": ...,
    "fusion_calibration_artifact_sha256": ...,         # ★ ลายนิ้วมือ
    "consistency_score": consistency_score,
    "morphology_features": morphology_features
})
```

**→ กลับไปทำหน้าต่างถัดไป จนครบ 30 รอบ**

---

## ฉากที่ 7: รวมผลทั้งเซสชัน

**เข้าสู่ `_save_analysis()`** — ฟังก์ชันเดียวยาวกว่า 250 บรรทัด แบ่งเป็น 2 ช่วง

### ช่วงที่ 1 — บันทึกรายละเอียดทีละหน้าต่าง (วน 30 รอบ)

```
สำหรับแต่ละหน้าต่าง สร้าง 4 + 2N แถวในฐานข้อมูล:

  ① EcgWindow                    ขอบเขตเวลาของหน้าต่าง
  ② AiAnalysis                   ★ ความน่าจะเป็นทั้งก่อน/หลัง calibrate
                                   + fusion logits + sha256 + entropy
  ③ WindowMorphologyFeature      p_abn_max, stability, qrs_ratio, beat_count
  ④ RrFeature                    hr_avg, rr_mean, rr_std, rmssd, cv_rr
  ⑤ EcgBeat        × 12 แถว      ตำแหน่ง R-peak + ช่วงเวลาของแต่ละ beat
  ⑥ BeatAnalysis   × 12 แถว      p/qrs/t abnormality + label + confidence
```

**ป้ายของแต่ละหน้าต่าง:**
```python
top_w = max(w_probs, key=w_probs.get)
if   top_w == "af_cal":  w_label = AF;  w_risk = HIGH
elif top_w == "pac_cal": w_label = PAC; w_risk = MODERATE
elif top_w == "pvc_cal": w_label = PVC; w_risk = MODERATE
else:                    w_label = NORMAL; w_risk = LOW
```

**ป้ายของแต่ละ beat:**
```python
is_abnormal = (p_abn > 0.80) or (qrs_abn > 0.95) or (t_abn > 0.95)
beat_label = "Abnormal" if is_abnormal else "Normal"
```
> **เกณฑ์ไม่เท่ากัน** — P ใช้ 0.80 แต่ QRS/T ใช้ 0.95 เพราะความผิดปกติของ P wave ตรวจจับยากกว่าและมีค่าความน่าจะเป็นต่ำกว่าโดยธรรมชาติ

**ตัวชี้วัด HRV ที่คำนวณต่อหน้าต่าง:**
```python
rr_intervals = np.diff(beats) / 100.0        # แปลงจำนวนจุด → วินาที
hr_avg = 60.0 / np.mean(rr_intervals)        # อัตราการเต้น
rmssd  = np.sqrt(np.mean(np.diff(rr_intervals) ** 2))    # ★ ดัชนี HRV มาตรฐาน
cv_rr  = rr_std / rr_mean                    # ความแปรปรวนสัมพัทธ์
```
> **RMSSD** (Root Mean Square of Successive Differences) = ดัชนีมาตรฐานทางคลินิกสำหรับวัดความแปรปรวนของอัตราการเต้นหัวใจ (HRV) ใช้ประเมินการทำงานของระบบประสาทอัตโนมัติ

### ช่วงที่ 2 — สรุปรวมทั้งเซสชัน

```python
# ① รวมจำนวน beat ทั้งหมด
all_beats_count = sum(len(wa["morphology_features"]["beats_indices"]) for wa in window_analyses)
# 30 หน้าต่าง × ~12 = ~350 beats

# ② เฉลี่ยความน่าจะเป็นข้ามหน้าต่าง
avg_probs = {
    "normal": np.mean([wa["calibrated_probs"]["normal_cal"] for wa in window_analyses]),
    "af":     np.mean([...]), "pvc": np.mean([...]), "pac": np.mean([...])
}

# ③ คำนวณความไม่แน่นอนด้วย entropy
norm_probs = probs_array / sum_probs
entropy = -np.sum(norm_probs * np.log(norm_probs + 1e-9))
uncertainty = float(entropy / np.log(4))        # ทำให้อยู่ในช่วง 0–1

# ④ เฉลี่ยความสม่ำเสมอ
avg_stability = np.mean([wa["morphology_features"]["morphology_stability"] for wa in window_analyses])
```

**Entropy เห็นภาพ:**
```
มั่นใจมาก:  [0.97, 0.01, 0.01, 0.01]  →  uncertainty ≈ 0.06
ไม่มั่นใจ:   [0.25, 0.25, 0.25, 0.25]  →  uncertainty = 1.00  (สูงสุด)
```
> `/ np.log(4)` = หารด้วยค่าสูงสุดของ 4 คลาส เพื่อให้ผลอยู่ 0–1 เสมอ
> `+ 1e-9` = กัน `log(0)` ซึ่งเป็นลบอนันต์

**ตอนนี้มีของครบ 4 อย่างสำหรับฉากถัดไป:**
```
raw_signal        ← สัญญาณดิบทั้งเส้น
mobile_sqi        ← ค่าที่แอปประเมินมาตอนอัปโหลด
all_beats_count   ← ~350
avg_stability     ← ~0.72
(+ uncertainty    ← ~0.15 สำหรับใช้เป็นคำเตือน)
```

---

## ฉากที่ 8: ★★ ด่านความปลอดภัย

**ฉากที่สำคัญที่สุดในเชิงจริยธรรมการแพทย์**

```python
safety_audit = SafetyGateService.evaluate(
    raw_signal=raw_signal,
    mobile_sqi=reliability_score,
    beats_count=all_beats_count,
    stability=avg_stability,
    uncertainty=uncertainty,
)
```

### 4 ด่าน ทั้งหมดใช้กติกาเดียวกัน (`>=`)

| ด่าน | วัดอะไร | เกณฑ์จริง | ตกแล้วแปลว่า |
|---|---|---|---|
| `flatline` | `np.std(raw_signal)` | ≥ **0.05** | สายหลุด เซ็นเซอร์ไม่ติดผิว |
| `mobile_sqi` | ค่าจากแอป | ≥ **0.6** | มือถือประเมินแล้วว่าคุณภาพต่ำ |
| `beats_count` | จำนวน beat ทั้งหมด | ≥ **3** | หา beat ไม่เจอพอ |
| `stability` | ค่าเฉลี่ย morphology_stability | ≥ **0.35** | ขยับตัวมาก สัญญาณไม่สม่ำเสมอ |

> เลขทั้ง 4 ตัวนี้อยู่ในไฟล์ [safety_gate.json](smartheart_hybrid_engine_v1/safety/safety_gate.json) ไม่ได้ฝังในโค้ด

**ทำไมทุกด่านต้องใช้ `>=` เหมือนกัน?** เพื่อลดโอกาสเขียนกลับด้านโดยไม่ตั้งใจ — และโค้ดยังบังคับตรวจ:
```python
if any(comparators.get(name) != REQUIRED_COMPARATOR for name in GATE_NAMES):
    raise ValueError("All four safety gates must use pass-if-greater-than-or-equal semantics")
```

### ★★ uncertainty อยู่ตรงไหน — จุดขายของงาน

```python
if config.get("ai_uncertainty", {}).get("used_as_refusal_gate") is not False:
    raise ValueError("AI uncertainty must not be configured as a refusal gate")
```

```
                        ┌─────────────────────────────────────┐
   flatline    ────────▶│                                     │
   mobile_sqi  ────────▶│   4 ด่านตัดสิน  PASSED / REFUSED     │
   beats_count ────────▶│                                     │
   stability   ────────▶│                                     │
                        └─────────────────────────────────────┘

   uncertainty ────────▶  ⚠️ แค่คำเตือน ★ ไม่มีอำนาจปฏิเสธ
                          "High model uncertainty — interpret with caution"
```

> 💬 **ประโยคที่ควรท่องให้ได้:**
> *"เราแยกชัดเจนระหว่าง 'คุณภาพของสัญญาณ' กับ 'ความมั่นใจของโมเดล' ครับ*
>
> *ด่านปฏิเสธทั้งสี่วัดคุณภาพสัญญาณ ซึ่งตรวจสอบได้ทางกายภาพ — สายหลุดก็คือสายหลุด ไม่ต้องตีความ*
>
> *ส่วนความไม่แน่นอนของโมเดลยังไม่ได้ผ่านการตรวจสอบทางคลินิกว่าเชื่อถือได้แค่ไหน ถ้าเอามาใช้เป็นเกณฑ์ปฏิเสธ เท่ากับเรากำลังเคลมว่าโมเดล 'รู้ตัวว่าไม่รู้' ซึ่งเรายังพิสูจน์ไม่ได้ครับ*
>
> *เราจึงเก็บไว้เป็นข้อมูลประกอบให้หมอเห็น แต่ไม่ให้มันตัดสินใจแทน — และล็อกกฎนี้ไว้ในไฟล์ contract พร้อมโค้ดที่ตรวจทุกครั้งที่โหลด เพื่อไม่ให้ใครเปลี่ยนโดยไม่ตั้งใจครับ"*

### สิ่งที่คืนกลับมา — คำตอบพร้อมหลักฐาน

```python
{
  "decision": "REFUSED",
  "gate_version": "phase2g-notebook17-v1.0.0",
  "artifact_sha256": "bed0bf04...",              # ★ ลายนิ้วมือของไฟล์กติกา
  "failed_gates": ["mobile_sqi"],
  "gates": {
    "flatline":    {"threshold": 0.05, "observed": 0.42, "status": "PASSED"},
    "mobile_sqi":  {"threshold": 0.6,  "observed": 0.31, "status": "FAILED"},   # ★
    "beats_count": {"threshold": 3,    "observed": 350,  "status": "PASSED"},
    "stability":   {"threshold": 0.35, "observed": 0.72, "status": "PASSED"}
  },
  "warnings": [],
  "not_clinical_validation": true                 # ★ ประกาศขอบเขตตัวเอง
}
```

**Dashboard จึงแสดงให้หมอเห็นได้ว่า:** *"เคสนี้ถูกปฏิเสธเพราะค่า SQI = 0.31 ต่ำกว่าเกณฑ์ 0.60"*
ไม่ใช่แค่คำว่า "ปฏิเสธ" — **นี่คือ Explainable AI ในระดับปฏิบัติจริง**

### ถ้าไม่มีค่า SQI จะทำยังไง

```python
"mobile_sqi": float(mobile_sqi) if mobile_sqi is not None else 0.0,
```

| ทางเลือก | ผลลัพธ์ |
|---|---|
| โยน error | สถานะ `FAILED` → ผู้ใช้เห็น "ระบบขัดข้อง" ทั้งที่จริงคือข้อมูลไม่ครบ |
| ใส่ 1.0 (เต็ม) | ❌ **อันตราย** — ผ่านด่านทั้งที่ไม่มีข้อมูลยืนยัน |
| **ใส่ 0.0** ← ที่เลือก | สถานะ `REFUSED` → "สัญญาณไม่ผ่านเกณฑ์ กรุณาวัดใหม่" ✅ |

> คอมเมนต์ในโค้ดเรียกว่า **"clean REFUSED"** — ล้มเหลวในทางที่ถูกต้องและสื่อสารได้

---

## ฉากที่ 9: คำตัดสินและการบันทึก

### 9.1 `decision_service` ตัดสิน

```python
decision_audit = DecisionService.decide(avg_probs, safety_audit["decision"])
```

```python
primary_key = max(PROBABILITY_KEYS, key=lambda k: probabilities[k])    # argmax
calculated_primary = CLASS_ORDER[PROBABILITY_KEYS.index(primary_key)]
valid = safety_decision == "PASSED"
```

> **argmax** = เลือกตัวที่มีค่าสูงสุด
> **class-order tie-break** = ถ้าเท่ากันเป๊ะ เลือกตามลำดับ `[Normal, AF, PVC, PAC]`
> → ทำให้ผลลัพธ์ **deterministic** รันกี่ครั้งก็ได้ผลเดิม จำเป็นสำหรับการทดสอบและตรวจสอบย้อนหลัง

### 9.2 เรื่องแยกเป็น 2 ทาง

```
                    safety_decision
                    ╱            ╲
              REFUSED            PASSED
                 │                  │
                 ▼                  ▼
```

**ทางที่ 1 — ถูกปฏิเสธ**

```python
# ① เก็บเคสไว้สอนโมเดลรุ่นถัดไป
shutil.copy(raw_ref.file_path, "storage/failure_cases/{session_id}.bin")
with open("storage/failure_cases/{session_id}.reason.txt", "w") as f:
    f.write(f"Reason: {refuse_reason}\nUncertainty: {uncertainty:.4f}\n"
            f"Beats Count: {all_beats_count}\nStability: {avg_stability:.4f}\n")

# ② ผลที่บันทึก
final_label     = PredictionLabel("Unknown")     # ★ ไม่ใช่ป้ายที่คำนวณได้
risk_level      = RiskLevel.UNKNOWN
confidence_val  = 0.0
recommendation  = "Signal quality too poor for reliable analysis. Please check sensor
                   placement, dampen the strap with water, and re-record."
```

> **★ สังเกต:** ป้ายที่คำนวณได้ยังถูกเก็บใน `decision_audit["calculated_primary_label"]` เพื่อให้หมอตรวจสอบได้
> แต่สิ่งที่ **"บันทึกเป็นผลทางการ"** คือ `"Unknown"`
> → **แยกชัดระหว่าง "โมเดลคำนวณได้อะไร" กับ "ระบบยอมรับว่าเป็นผลอะไร"**

> **★ และคำแนะนำเป็นสิ่งที่ทำได้จริง** — บอกให้จัดสายรัด ชุบน้ำ วัดใหม่ ไม่ใช่แค่ "เกิดข้อผิดพลาด"

**ทางที่ 2 — ผ่าน**

```python
top_class = decision_audit["display_primary_label"].lower()
confidence_val = float(avg_probs[top_class])

if   confidence_val >= 0.90: conf_category = "Very High"
elif confidence_val >= 0.75: conf_category = "High"
elif confidence_val >= 0.60: conf_category = "Moderate"
elif confidence_val >= 0.50: conf_category = "Low"
else:                        conf_category = "Uncertain"
```

**แล้วแมปเป็นผลทางคลินิก:**

| ป้าย | ความเสี่ยง | คำแนะนำ |
|---|---|---|
| **Normal** | LOW | "จังหวะปกติ ตรวจสุขภาพตามปกติต่อไป" |
| **AF** | **HIGH** | **"เร่งด่วน: พบจังหวะผิดปกติแบบ AF ควรพบแพทย์โรคหัวใจทันที"** |
| **PAC** | MODERATE | "พบ PAC หลีกเลี่ยงคาเฟอีน สังเกตอาการซ้ำ" |
| **PVC** | MODERATE | "พบ PVC ปรึกษาแพทย์หากมีอาการใจสั่น" |

**คำนวณอัตราการเต้นเฉลี่ยทั้งเซสชัน:**
```python
for beats_in_win in all_hr_values:
    if len(beats_in_win) >= 2:
        rrs = np.diff(beats_in_win) / 100.0
        all_rr_secs.extend(rrs.tolist())
computed_hr = round(60.0 / np.mean(all_rr_secs), 1)
```

### 9.3 บันทึกผลสรุป

```python
session_result = SessionResult(
    final_label=final_label,
    final_confidence=confidence_val,
    consistency_score=1.0 - uncertainty,               # ★ คำนวณจริงจาก entropy
    uncertainty_score=uncertainty,
    recommendation=recommendation,
    risk_level=risk_level,
    report_summary=summary,
    safety_gate_version=safety_audit["gate_version"],        # ┐
    safety_decision=safety_audit["decision"],                 # │
    safety_failed_gates_json=json.dumps(...),                 # │ ★ audit
    safety_audit_json=json.dumps(safety_audit, sort_keys=True),│   ครบชุด
    decision_contract_version=decision_audit["contract_version"],
    decision_mode=decision_audit["decision_mode"],
    decision_artifact_sha256=decision_audit["artifact_sha256"],  # ┘
)
```

**★ สังเกตว่าเก็บ audit ของทั้ง safety gate และ decision contract ครบ** — รวมถึง SHA-256 ของทั้งสองไฟล์
→ อีก 6 เดือนยังพิสูจน์ได้ว่าเคสนี้ตัดสินด้วยกติกาเวอร์ชันไหน

**อัปเดตแถวหลักด้วย:**
```python
if   confidence_val >= 0.90 and avg_stability >= 0.80: computed_quality = "Excellent"
elif confidence_val >= 0.75 and avg_stability >= 0.60: computed_quality = "Good"
elif confidence_val >= 0.60:                           computed_quality = "Fair"
else:                                                  computed_quality = "Poor"

session_row.avg_heart_rate = computed_hr
session_row.signal_quality = computed_quality
```

### 9.4 เปลี่ยนสถานะ + แจ้งเตือน

```python
target_status = SessionStatus.REFUSED if is_refused else SessionStatus.COMPLETED
ProcessingStatusService.transition(session_record, target_status)

if not is_refused:
    AlertService.reconcile_for_session(db, session_record)   # ★ เฉพาะที่ผ่านเท่านั้น

db.commit()     # ★ commit ครั้งเดียวตอนท้ายสุด
```

**เงื่อนไขการแจ้งเตือน — ต้องครบ 4 ข้อ**

```python
eligible = (
    str(raw_status).lower() == "completed"
    and result is not None
    and result.safety_decision == "PASSED"      # ★ ข้อนี้สำคัญที่สุด
    and result.risk_level == "High"
)
```

> **★ เซสชันที่ถูก REFUSED จะไม่สร้าง alert เด็ดขาด**
> เหตุผล: ถ้าสัญญาณคุณภาพต่ำจนเชื่อถือไม่ได้ แล้ว AI บังเอิญให้ค่า AF สูง → แจ้งเตือน = **ปลุกหมอด้วยข้อมูลขยะ**
> เกิดบ่อย ๆ จะเป็น **alert fatigue** — หมอเริ่มเพิกเฉยการแจ้งเตือนทั้งหมด รวมถึงเคสจริง
> **เป็นปัญหาที่มีการศึกษาจริงและเคยทำให้เกิดอันตรายต่อผู้ป่วยมาแล้ว**

**สร้าง alert ใน savepoint กันการชนกัน**
```python
try:
    with db.begin_nested():          # ★ savepoint
        db.add(alert)
        db.flush()
except IntegrityError:
    return db.query(Alert).filter(Alert.alert_key == key).first()
```

> **ถ้าไม่มี savepoint:** สองกระบวนการชนกันที่ unique key → **transaction ทั้งก้อนพัง** → ผลวิเคราะห์ที่ทำมาเป็นนาทีถูก rollback ทิ้ง **เพราะแค่แจ้งเตือนซ้ำ**
> **มี savepoint:** rollback แค่ INSERT ตัวเดียว งานใหญ่รอด

### 9.5 ถ้าพังกลางทาง

```python
except Exception as e:
    db.rollback()
    logger.error(f"[Inference] Pipeline FAILED for session {session_id}: {e}")
    ProcessingStatusService.transition(session_record, SessionStatus.FAILED)
    db.commit()
```
**ไม่ว่าพังตรงไหนของทั้ง 9 ฉาก → สถานะ `FAILED` เสมอ** ไม่มีทางค้างอยู่ที่ `processing` ตลอดกาลจากสาเหตุนี้
(ยกเว้นกรณีเซิร์ฟเวอร์ถูกฆ่ากลางคัน ซึ่งมีธง `stalled` คอยตรวจจับ)

---

## ฉากที่ 10: หมอเปิดดู

**เวลาผ่านไป — หมอนั่งอยู่หน้า Dashboard**

```
GET /v1/analysis/{session_id}
```

### 10.1 ตรวจสิทธิ์ก่อน

```python
if not PermissionService.can_view_session(db, current_user, session_id):
    raise HTTPException(403, "Access denied to this analysis data")
```

```python
def can_view_session(db, requester, session_id):
    session = db.query(EcgSession).filter(...).first()
    if not session:
        return False                                    # ★ ไม่มีเซสชัน = ไม่ให้ดู
    return can_view_patient_data(db, requester, session.user_id)

def can_view_patient_data(db, requester, patient_id):
    if requester.user_id == patient_id:
        return True                                     # เจ้าของเอง
    permission = db.query(AccessPermission).filter(
        AccessPermission.owner_user_id == patient_id,
        AccessPermission.viewer_user_id == requester.user_id
    ).first()
    return permission is not None                       # ผู้ป่วยต้องกด grant ให้ก่อน
```

> **หมอไม่ได้เห็นข้อมูลผู้ป่วยทุกคนอัตโนมัติ** — ต้องมีแถวใน `access_permissions` ที่ผู้ป่วยเป็นคนสร้างเท่านั้น

### 10.2 ประกอบผล 3 ระดับ

```
        EcgSession               ← ระดับเซสชัน: ป้าย, ความเสี่ยง, คำแนะนำ
            │
            ├── SessionResult    ← สรุป + audit ทั้งหมด
            │
            └── EcgWindow ×30    ← ระดับหน้าต่าง: ป้ายของแต่ละ 10 วินาที
                    │
                    ├── AiAnalysis            ← ความน่าจะเป็น + fusion
                    ├── RrFeature             ← HR, RMSSD ของหน้าต่างนั้น
                    ├── WindowMorphologyFeature
                    └── EcgBeat ×12           ← ระดับ beat
                            └── BeatAnalysis  ← P/QRS/T ของ beat นั้น
```

> **★ ทำไมต้องเก็บ 3 ระดับ** เพราะหมอต้อง **เจาะลงไปดูได้**
> *"เซสชันนี้บอก AF → เกิดที่หน้าต่างไหน → beat ไหนผิดปกติ → คลื่นส่วนไหนของ beat นั้น"*
> นี่คือความหมายของคำว่า **hierarchical explainability** ในโปรเจกต์นี้

### 10.3 ★ สร้าง safety gate ย้อนหลัง (ถ้าข้อมูลเก่าไม่มีบันทึก)

**ปัญหาที่เกิดจริง:**
```
เซสชันเก่าที่บันทึกก่อนมีระบบ audit → ฟิลด์ failed_gates เป็นลิสต์ว่าง
Dashboard เห็นลิสต์ว่าง → ตีความว่า "ไม่มีด่านไหนตก = ผ่านหมด 4 ด่าน"
   ↓
★ แสดงผลขัดแย้งกันเอง:  "REFUSED"  แต่  "ทุกด่านผ่าน"
```

**วิธีแก้ — คำนวณย้อนหลังจากข้อมูลที่ยังเก็บอยู่:**

```python
# mobile_sqi — ยังอยู่บนแถว session
if session.reliability_score is not None:
    evaluated.append("mobile_sqi")
    if float(session.reliability_score) < float(thresholds["mobile_sqi_min"]):
        failed.append("mobile_sqi")

# beats_count — นับจากตาราง ecg_beats ได้
beats_count = db.query(func.count(EcgBeat.beat_id)).filter(...).scalar() or 0

# stability — เฉลี่ยจาก window_morphology_features ได้
stability = db.query(func.avg(WindowMorphologyFeature.morphology_stability)).filter(...).scalar()
```

**★ และซื่อสัตย์เรื่อง flatline:**
> *"`flatline` is never reconstructed: it needs the raw waveform, which this read path deliberately does not load."*

ด่าน flatline ต้องใช้สัญญาณดิบ ซึ่งเส้นทางอ่านผลนี้**จงใจไม่โหลด** (จะช้าเกินไป)
→ **ไม่เดา แต่บอกตรง ๆ ว่าประเมินไม่ได้**

**ผลลัพธ์บอกที่มาของข้อมูลด้วย:**

| `safety_gates_source` | ความหมาย |
|---|---|
| `recorded` | มีบันทึกตอนประมวลผลจริง — เชื่อถือได้เต็มที่ |
| `derived` | สร้างย้อนหลังจากข้อมูลที่เหลืออยู่ — เชื่อได้บางส่วน |
| `unavailable` | ไม่มีข้อมูลพอจะประเมิน — **ไม่รู้** |

> 💬 *"ระบบไม่เดาแทนข้อมูลที่ไม่มีครับ ถ้าเซสชันเก่าไม่ได้บันทึกว่าด่านไหนตก ระบบจะคำนวณย้อนหลังเฉพาะด่านที่ยังมีข้อมูล และบอกชัดเจนว่าค่าที่แสดงมาจากบันทึกจริงหรือคำนวณย้อนหลัง ส่วนด่านที่ประเมินไม่ได้ก็บอกว่าประเมินไม่ได้ ไม่ใช่บอกว่าผ่านครับ*
>
> *เพราะการแสดง 'ผ่าน' ทั้งที่จริง ๆ คือ 'ไม่รู้' เป็นการให้ข้อมูลผิดกับหมอ ซึ่งอันตรายกว่าการบอกว่าไม่รู้ครับ"*

### 10.4 ★ ตรวจว่ากติกาไม่ถูกเปลี่ยนหลังบันทึก

```python
decision = DecisionService.decide(session_calibrated_probabilities, safety_decision)

if any(stored_decision_fields) and stored_decision_fields != (
    decision["contract_version"], decision["decision_mode"], decision["artifact_sha256"],
):
    raise HTTPException(500, detail="Stored decision contract audit does not match the active artifact")
```

```
ตอนประมวลผล (1 ส.ค.)   บันทึก sha256 = bed0bf04...
มีคนแก้ contract (10 ส.ค.) sha256 ปัจจุบัน = 4e2433ac...
ตอนหมอเปิดดู (20 ส.ค.)  เทียบแล้วไม่ตรง → ★ ปฏิเสธที่จะแสดงผล
```

> *"ระบบเลือกที่จะไม่แสดงผลเลย ดีกว่าแสดงผลที่อาจไม่ตรงกับกติกาที่ใช้ตัดสินจริงตอนนั้นครับ"*

### 10.5 ★ กรองตามว่าใครดู

```python
doctor_audit = viewer_role == "role_doctor"
expose_probabilities = decision["result_valid"] or doctor_audit
```

| ผลถูกต้อง? | ผู้ดู | เห็นตัวเลข? |
|---|---|---|
| ✅ PASSED | ผู้ป่วย | ✅ |
| ✅ PASSED | หมอ | ✅ |
| ❌ REFUSED | **ผู้ป่วย** | **❌** |
| ❌ REFUSED | **หมอ** | **✅ (เพื่อตรวจสอบ)** |

ธงนี้คุม 4 ส่วนของคำตอบ:
```python
probabilities   = probabilities_obj if expose_probabilities else None
beat_morphology = BeatMorphologySchema(...) if expose_probabilities else None
window_details  = window_details if expose_probabilities else []
late_fusion     = LateFusionSchema(...) if expose_probabilities else None
```

**แต่สิ่งที่ยังให้ดูได้เสมอ:** สัญญาณ ECG ดิบ (ผ่าน `/v1/sessions/{id}/signal`)

> **เหตุผล:** AI ปฏิเสธ **ไม่ได้แปลว่าข้อมูลไร้ค่า** — หมออาจดูสัญญาณเองแล้วเห็นบางอย่างได้
> การซ่อนสัญญาณดิบเป็นการปิดกั้นข้อมูลทางการแพทย์โดยไม่จำเป็น
>
> 💬 *"AI ถอยออกมา แต่ไม่ขวางหมอครับ"*

### 10.6 หมอกดดูกราฟ

```
GET /v1/sessions/{id}/signal
```

**2 โหมด:**
```
ไม่ส่งพารามิเตอร์  →  ลดเหลือ 3,000 จุด กระจายทั่วทั้งเซสชัน (ภาพรวม)
ส่ง start/end     →  ตัดช่วงนั้น ความละเอียดเต็ม (ซูมดู)
```

**★ ปัญหาที่แก้ — marker ลอยข้างยอดคลื่น**

```
ตรวจจับ R-peak  →  ทำที่ 100 Hz บนสัญญาณที่ "ผ่านการกรองแล้ว"
วาดกราฟ         →  ใช้สัญญาณ "ดิบ" ที่ 125 Hz
                    └── คนละอัตราสุ่ม + คนละเวอร์ชันของสัญญาณ
```

QRS กว้างแค่ ~3 จุดที่ 125 Hz → พลาดไป 1 จุด marker ดูเหมือน **ลอยอยู่บนขาขึ้น** ไม่ใช่บนยอด

```python
R_PEAK_SNAP_RADIUS = 2      # ~16 ms ที่ 125 Hz

baseline = float(np.mean(signal[idx-25 : idx+26]))
return lo + int(np.argmax(np.abs(signal[lo:hi] - baseline)))
```

**4 รายละเอียดที่คิดมาแล้ว:**
```
① radius = 2 → 16 ms  ≪  RR ต่ำสุด 300 ms  →  ★ เป็นไปไม่ได้ที่จะข้ามไป beat อื่น
② ใช้ abs(signal - baseline) ไม่ใช่ max  →  รองรับ QRS หัวกลับ (inverted lead)
③ snap ในพิกัดดิบก่อนลดจุด  →  ±2 จุดดิบ = 16 ms
                                 (ถ้า snap หลังลดจุด ±2 จุด = 120 ms ข้าม beat ได้)
④ ★ Display-only — ไม่แตะค่า r_peak_index ที่โมเดลใช้จริงในฐานข้อมูล
```

> 💬 *"การปรับนี้เกิดเฉพาะตอนแสดงผลครับ ค่าที่โมเดลใช้จริงในฐานข้อมูลไม่ถูกแตะเลย — เราแยกเรื่องการนำเสนอออกจากข้อมูลจริงอย่างชัดเจนครับ"*

**— จบเรื่อง —**

---

# ระดับที่ 3 — สรุปเชิงอัลกอริทึม

## อัลกอริทึมทั้งเส้นแบบ pseudo-code

```
════════ องก์ที่ 1: รับของ ════════

FUNCTION upload(request, token):
    user ← verify_jwt(token)                          ▸ ไม่ผ่าน → 401
    validate_schema(request)                          ▸ ไม่ผ่าน → 422
    request.user_id ← user.user_id                    ▸ ★ เขียนทับเสมอ

    IF session_exists(request.session_id):
        RETURN success("already synced")              ▸ ★ idempotent

    (uri, checksum) ← write_file(request.ecg_data)    ▸ ★ ไฟล์ก่อน
    TRY:
        insert ecg_sessions(status="uploaded")
        insert ecg_raw_references(uri, checksum)
        insert health_notes IF provided
        COMMIT                                        ▸ ★ ครั้งเดียว
    CATCH:
        ROLLBACK; delete_file(uri)                    ▸ ★ เก็บกวาดไฟล์ด้วย
        RETURN error

    queue_background(analyze, session_id)
    RETURN success                                    ▸ ★ ไม่รอ AI


════════ องก์ที่ 2: วิเคราะห์ ════════

FUNCTION analyze(session_id):
    set_status(PROCESSING)
    TRY:
        ── เตรียม ──────────────────────────────────
        IF NOT models_loaded:                         ▸ ★ Singleton
            load_and_verify_models()                  ▸   provenance + strict + eval

        raw ← read_file(session_id)                   ▸ 37,500 จุด @125Hz
        clean ← preprocess(raw, 125)                  ▸ 8 ขั้นล็อกลำดับ → 30,000 @100Hz
        windows ← split(clean, 1000)                  ▸ 30 หน้าต่าง

        ── วิเคราะห์ทีละหน้าต่าง ──────────────────────
        results ← []
        FOR EACH w IN windows:                        ▸ 30 รอบ
            beats ← detect_rpeaks(w)                      ▸ ~12 ตำแหน่ง
            morph ← analyze_beat_shapes(w, beats)         ▸ 12×3 → 16 ฟีเจอร์
            rhythm ← cnn_lstm(w)                          ▸ ★ ตรวจ tensor contract ก่อน
            rhythm_cal ← calibrate(rhythm)                ▸ temperature scaling
            fused ← fusion_mlp(rhythm_cal[4] + morph[16]) ▸ 20 → 64 → 4
            fused_cal ← calibrate(fused)                  ▸ calibrate รอบสอง
            results.append({...})

        ── รวมผล ────────────────────────────────────
        FOR EACH r IN results:                        ▸ บันทึกทีละหน้าต่าง
            insert EcgWindow, AiAnalysis,
                   WindowMorphologyFeature, RrFeature
            insert EcgBeat ×N, BeatAnalysis ×N

        total_beats ← Σ beats
        avg_probs ← mean(results.calibrated_probs)
        uncertainty ← entropy(avg_probs) / log(4)
        avg_stability ← mean(results.stability)

        ── ★★ ด่านความปลอดภัย ─────────────────────
        gate ← evaluate_4_gates(
                   std(raw), mobile_sqi, total_beats, avg_stability)
                                                      ▸ uncertainty = warning เท่านั้น

        decision ← argmax(avg_probs) WITH gate.result

        IF gate.decision == REFUSED:
            save_failure_case(raw, reason)            ▸ เก็บไว้สอนโมเดลต่อ
            label ← "Unknown"; risk ← UNKNOWN; conf ← 0.0
        ELSE:
            label, risk, recommendation ← map(decision.primary)
            conf ← avg_probs[decision.primary]
            hr ← 60 / mean(all_rr_intervals)

        insert SessionResult(label, risk, conf, ★ audit ครบชุด)
        update ecg_sessions(avg_heart_rate, signal_quality)

        set_status(REFUSED IF refused ELSE COMPLETED)
        IF NOT refused AND risk == HIGH:
            create_alert IN SAVEPOINT                 ▸ ★ กันชนกัน
        COMMIT

    CATCH any:
        ROLLBACK; set_status(FAILED)                  ▸ ★ ไม่ค้างที่ processing


════════ องก์ที่ 3: เล่าให้ฟัง ════════

FUNCTION get_analysis(session_id, viewer):
    IF NOT can_view_session(viewer, session_id):
        RETURN 403

    session ← fetch(session_id)                       ▸ ไม่มี → 404
    result ← fetch_session_result(session_id)         ▸ ไม่มี → 404 "ยังไม่พร้อม"
    windows ← fetch_windows_with_beats(session_id)

    IF refused AND no_recorded_gates:                 ▸ ★ ข้อมูลเก่า
        gates ← reconstruct_from_stored_inputs()      ▸   flatline ประเมินไม่ได้ → บอกตรง ๆ
        source ← "derived"

    decision ← re_run_decision(result.probs)
    IF decision.sha256 ≠ result.stored_sha256:        ▸ ★ contract เปลี่ยนหลังบันทึก
        RETURN 500

    expose ← decision.valid OR viewer.is_doctor       ▸ ★ กรองตามบทบาท

    RETURN {
        summary, decision_audit, pipeline_status,     ▸ เห็นเสมอ
        probabilities:   expose ? {...} : null,       ▸ กรอง
        window_details:  expose ? [...] : [],
        beat_morphology: expose ? {...} : null,
        late_fusion:     expose ? {...} : null,
    }
```

---

## จุดตัดสินใจทั้งหมด 12 จุด

```
 #  ตรงไหน                      ถ้าไม่ผ่าน              ใครตัดสิน
───────────────────────────────────────────────────────────────────────────
 1  ตรวจ JWT                    401                    security
 2  ตรวจฟอร์ม (schema)          422                    Pydantic
 3  เซสชันซ้ำ?                   ★ success (idempotent) upload_service
 4  เขียนไฟล์ได้ไหม              500 + rollback         storage_service
 5  path หลุดออกนอกเขต?         ValueError             storage_service ★
 6  บันทึก DB ได้ไหม             400 + ลบไฟล์           upload_service
 7  โหลดโมเดล/contract ได้ไหม   FAILED                 model_loader ★ fail-closed
 8  tensor ตรง contract ไหม     FAILED                 model_loader ★
 9  ★★ 4 ด่านความปลอดภัย        REFUSED (ไม่ใช่ FAILED) safety_gate ★★
10  ความเสี่ยง = High?            สร้าง alert            alert_service
11  ตรวจสิทธิ์ตอนอ่าน             403                    permission_service ★
12  contract ตรงกับที่บันทึก?      500                    analysis_service ★
```

**★ จุดที่ 9 ต่างจากทุกจุด** — จุดอื่นคือ "ระบบทำไม่ได้" แต่จุดนี้คือ **"ระบบทำได้ แต่เลือกที่จะไม่ให้ผล"**

---

## ข้อมูลที่ถูกสร้างตลอดเส้นทาง

**สำหรับ ECG 5 นาที หนึ่งเส้น:**

| เมื่อไหร่ | ตาราง | จำนวนแถว |
|---|---|---|
| อัปโหลด | `ecg_sessions` | 1 |
| | `ecg_raw_references` | 1 |
| | `health_notes` | 0–1 |
| ต่อหน้าต่าง (×30) | `ecg_windows` | 30 |
| | `ai_analysis` | 30 |
| | `window_morphology_features` | 30 |
| | `rr_features` | 30 |
| ต่อ beat (×~350) | `ecg_beats` | ~350 |
| | `beat_analysis` | ~350 |
| สรุป | `session_results` | 1 |
| ถ้าเสี่ยงสูง | `alerts` | 0–1 |
| | **รวม** | **~825 แถว** |

**ไฟล์ที่เกิดขึ้น:**
```
storage/2026/08/16/abc-123.bin            150 KB   สัญญาณดิบ
storage/2026/08/16/abc-123.meta.json      < 1 KB   ข้อมูลกำกับ
artifacts/debug/abc-123_preprocessed.npy  120 KB   สัญญาณหลังล้าง
artifacts/debug/abc-123_rpeaks.npy        เล็ก      ตำแหน่ง R-peak
artifacts/debug/abc-123_rr_intervals.npy  เล็ก      ระยะห่างการเต้น
artifacts/debug/abc-123_morphology_probs.npy       ความน่าจะเป็นต่อ beat

[ถ้าถูกปฏิเสธ]
storage/failure_cases/abc-123.bin         150 KB   สำเนาไว้สอนโมเดลต่อ
storage/failure_cases/abc-123.reason.txt  เล็ก      เหตุผลที่ถูกปฏิเสธ
```

> 💡 **ทำไมเก็บ debug artifacts** — ใช้ตรวจสอบว่าแต่ละขั้นทำงานถูกต้อง โดยเปิดดูด้วย numpy ได้โดยตรง
> ตอนดีบักปัญหาสัญญาณ นี่คือหลักฐานว่าปัญหาเกิดที่ขั้นไหน

---

## ทุกทางที่เรื่องจบได้

```
                      ┌─────────────────┐
                      │   uploaded      │  ← จุดเริ่ม
                      └────────┬────────┘
                               ▼
                      ┌─────────────────┐
                      │   processing    │
                      └────────┬────────┘
                    ┌──────────┼──────────┐
                    ▼          ▼          ▼
              ┌──────────┐┌─────────┐┌────────┐
              │completed ││ refused ││ failed │
              └──────────┘└─────────┘└────────┘
                   ✅          ⚠️          ❌
```

| สถานะ | แปลว่า | ผู้ใช้เห็น | ควรทำอะไรต่อ |
|---|---|---|---|
| `completed` | สำเร็จ | ผลวิเคราะห์ครบ | — |
| `refused` | **ระบบทำงานปกติ แต่ตั้งใจไม่ให้ผล** | เหตุผลที่ปฏิเสธ + วิธีแก้ | **วัดใหม่ให้ดีขึ้น** |
| `failed` | **ระบบพัง** | "เกิดข้อผิดพลาด" | ลองใหม่ / ติดต่อทีมงาน |
| *(ค้างที่ processing)* | เซิร์ฟเวอร์ถูกฆ่ากลางคัน | ธง `stalled = true` | กดลองใหม่ |

> **★ การแยก `refused` ออกจาก `failed` คือการออกแบบเชิงคลินิก ไม่ใช่แค่เชิงเทคนิค**
> ผู้ใช้ต้องรู้ว่า "ต้องวัดใหม่" ต่างจาก "ระบบมีปัญหา"

---

## ซ้อมเล่าเรื่องใน 3 นาที

**ถ้ากรรมการถามว่า "อธิบายการทำงานของ backend ให้ฟังหน่อย" ให้เล่าตามนี้:**

> *"ระบบทำงานเป็น 3 องก์ครับ*
>
> ***องก์แรก — รับของ*** *แอปส่งสัญญาณ ECG มา ระบบตรวจ JWT แล้วเขียนทับ user_id ด้วยค่าจาก token เสมอเพื่อกันการปลอมเป็นคนอื่น จากนั้นเขียนไฟล์ลงดิสก์ก่อน ค่อยบันทึกฐานข้อมูล — เรียงลำดับแบบนี้เพราะถ้าฐานข้อมูลพัง เรามีไฟล์กำพร้าที่ลบทิ้งได้ ดีกว่ามีแถวที่ชี้ไปไฟล์ที่ไม่มีอยู่ แล้วตอบกลับผู้ใช้ทันทีโดยไม่รอ AI ครับ*
>
> ***องก์สอง — วิเคราะห์ลับหลัง*** *ทำความสะอาดสัญญาณ 8 ขั้นตามลำดับที่ล็อกไว้ในไฟล์ contract เพราะโมเดลถูกเทรนด้วยลำดับนี้ ถ้าสลับจะเกิด train/serve skew*
>
> *แล้วหั่นเป็นหน้าต่างละ 10 วินาที ได้ 30 หน้าต่าง แต่ละหน้าต่างจะหา R-peak ก่อน แล้ววิเคราะห์ 2 ทางขนานกัน — CNN-LSTM ดูจังหวะเพื่อจับ AF ส่วน ResNet1D ดูรูปร่างทีละ beat เพื่อจับ PVC กับ PAC จากนั้นเอาผลทั้งสองมารวมกันด้วย Late Fusion เป็นเวกเตอร์ 20 ค่าเข้า MLP*
>
> *ระหว่างทางมีการ calibrate ความน่าจะเป็น 2 รอบ เพราะโมเดลดิบมักมั่นใจเกินจริง ซึ่งอันตรายในงานการแพทย์ที่หมอต้องเชื่อตัวเลขความมั่นใจได้*
>
> ***จุดที่ผมคิดว่าสำคัญที่สุดคือด่านความปลอดภัยครับ*** *— หลังรวมผลทุกหน้าต่างแล้ว ระบบยังไม่ให้ผลทันที ต้องผ่าน 4 ด่านก่อน คือตรวจสัญญาณแบน ค่า SQI จากมือถือ จำนวน beat และความสม่ำเสมอ ถ้าด่านไหนตกจะได้สถานะ REFUSED ซึ่งต่างจาก FAILED — REFUSED แปลว่าระบบทำงานปกติแต่ตั้งใจไม่ให้ผลเพราะสัญญาณเชื่อถือไม่ได้ครับ*
>
> *และที่สำคัญคือความไม่แน่นอนของโมเดล เราไม่ได้ใช้เป็นเกณฑ์ปฏิเสธ เพราะยังพิสูจน์ทางคลินิกไม่ได้ว่าเชื่อถือได้แค่ไหน เราใช้เป็นแค่คำเตือน และล็อกกฎนี้ไว้ในไฟล์ contract พร้อมโค้ดที่ตรวจทุกครั้งที่โหลดครับ*
>
> ***องก์สาม — เล่าให้หมอฟัง*** *ตอนหมอเปิดดู ระบบตรวจสิทธิ์ก่อนว่าผู้ป่วยคนนั้นกด grant ให้หรือยัง แล้วประกอบผล 3 ระดับ คือระดับเซสชัน หน้าต่าง และ beat เพื่อให้หมอเจาะลงไปดูได้ว่าความผิดปกติเกิดตรงไหน*
>
> *และมีการกรองข้อมูลตามบทบาทด้วยครับ — ถ้าเซสชันถูกปฏิเสธ ผู้ป่วยจะไม่เห็นตัวเลขความน่าจะเป็น เพราะอาจตีความผิดแล้ววิตกโดยไม่มีมูล แต่หมอเห็นได้เพื่อตรวจสอบระบบ ส่วนสัญญาณ ECG ดิบยังดูได้ทั้งคู่ เพราะ AI ปฏิเสธไม่ได้แปลว่าข้อมูลไร้ค่าครับ*
>
> *ทุกจุดที่มีการตัดสินใจสำคัญ ค่าเกณฑ์จะอยู่ในไฟล์ JSON แยกจากโค้ด และระบบจะบันทึก SHA-256 ของไฟล์นั้นไว้กับทุกเคส ทำให้ย้อนไปพิสูจน์ได้ว่าเคสไหนตัดสินด้วยกติกาเวอร์ชันอะไรครับ"*

---

## 10 ประโยคที่ควรจำให้ได้

1. **รับก่อน วิเคราะห์ทีหลัง** — ผู้ใช้ไม่ต้องรอ AI
2. **เขียนไฟล์ก่อน จด DB ทีหลัง** — ให้ความเสียหายตกที่ฝั่งที่กู้ง่ายกว่า
3. **125 Hz → 100 Hz, หน้าต่างละ 1,000 จุด, ได้ 30 หน้าต่าง**
4. **8 ขั้นล็อกลำดับ** — กัน train/serve skew
5. **CNN-LSTM ดูจังหวะ (AF) / Morphology ดูรูปร่าง (PVC, PAC)** แล้วรวมด้วย Late Fusion
6. **Calibrate 2 รอบ** — เพราะโมเดลดิบมั่นใจเกินจริง
7. **4 ด่านวัดคุณภาพสัญญาณ / uncertainty เป็นแค่คำเตือน**
8. **REFUSED = ตั้งใจไม่ให้ผล / FAILED = ระบบพัง**
9. **บันทึก SHA-256 ของ contract ไว้กับทุกเคส** — พิสูจน์ย้อนหลังได้
10. **กรองข้อมูลตามบทบาทผู้ดู** — แต่ไม่ปิดกั้นสัญญาณดิบจากหมอ
