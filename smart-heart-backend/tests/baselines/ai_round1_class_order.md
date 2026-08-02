# AI Integration Round 1 — PVC/PAC Class Order

สถานะ: **PASS (local only, ยังไม่ได้ deploy ไป GCP)**

## ขอบเขต

แก้เฉพาะการตีความลำดับคลาสของ Rhythm และ Fusion ให้ตรงกับ experiment contract:

```text
[Normal, AF, PVC, PAC]
```

รอบนี้ไม่ได้เปลี่ยน checkpoint, calibration, preprocessing, threshold, morphology,
ฐานข้อมูล หรือ API field names

## จุดที่แก้

1. เพิ่ม `smartheart_hybrid_engine_v1/class_contract.py` เป็นแหล่งอ้างอิงกลางสำหรับ:
   - model class keys
   - display labels
   - 4-D rhythm feature prefix
   - การแปลง positional vector เป็น named probabilities และแปลงกลับ
2. `InferenceService` ใช้ contract กลางใน Rhythm output, calibration, Fusion input,
   Fusion output และ entropy vector
3. `ModelLoaderService` ใช้ contract เดียวกันทั้งผล predict, fallback และ log
4. ตรวจ `feature_schema.json` แบบ fail-fast ตอน load model และก่อน inference
5. จัด declaration order ของ enum/Pydantic schema ให้สอดคล้องกัน โดยไม่เปลี่ยนชื่อ API field
6. แก้ utility scripts (`replay_session.py`, `visualize_session.py`) ไม่ให้สร้าง array คนละลำดับ

ไม่แก้ลำดับ physical columns ในฐานข้อมูล เพราะคอลัมน์เป็น named fields และการ migrate
เพื่อสลับตำแหน่ง declaration ไม่มีประโยชน์ต่อ correctness แต่เพิ่มความเสี่ยง production

## Regression evidence

- Frozen Round 0 SHA256:
  `B44819D618326671EBF7C2ACABC586B3C1E19096E44B9F7139E7FBD60B54082B`
- Round 1 output SHA256:
  `5750BEDB2E5DDD4EF3E1630ABF9FDC79657BB9F0A025B8BFC4661CFAD754594B`
- Artifact checksum map เท่ากันทุกค่า: **PASS**
- Fixtures เดิมครบ 9 รายการ: **PASS**
- Normal/AF probabilities เท่า baseline ทุก fixture: **PASS**
- ค่าเดิมที่ถูกเก็บใต้ PAC ย้ายไป PVC และค่าเดิมที่ถูกเก็บใต้ PVC ย้ายไป PAC: **PASS**
- 20-D Fusion input prefix เป็น `[normal, af, pvc, pac]`: **PASS**

Primary label ของ fixture อาจยังไม่ตรง clinical label ในรอบนี้ เพราะยังใช้ Fusion checkpoint
เดิมก่อน Round 2 ตัวอย่าง AF fixture ยังออก PAC นี่เป็น known pre-fix Fusion behavior
ไม่ใช่เหตุให้ tune model หรือ threshold ใน Round 1

## คำสั่งตรวจสอบ

รันจาก `smart-heart-backend`:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python -m compileall -q services schemas smartheart_hybrid_engine_v1 scripts
python scripts\run_ai_baseline.py --research-root "D:\Capstone Project\SmartHeart_Probabilistic_AI" --output tests\baselines\ai_round1_class_order.json
```

ผลล่าสุด: unit/regression tests **14/14 ผ่าน** และ compile **ผ่าน**

## Acceptance criteria

- [x] มี class-order contract กลางเพียงจุดเดียว
- [x] Rhythm index 2 = PVC และ index 3 = PAC
- [x] Calibration ไม่สลับ semantic positions
- [x] Fusion input/output ใช้ `[Normal, AF, PVC, PAC]`
- [x] Feature schema ตรง contract และมี fail-fast validation
- [x] External API field names ไม่เปลี่ยน
- [x] ไม่เปลี่ยน model/config artifacts
- [x] App และ Dashboard ใช้ named fields จึงไม่ต้องแก้
- [x] ไม่แตะ GCP และ production database

## Rollback boundary

ย้อนเฉพาะ source/test files ของ Round 1 ได้โดยไม่แตะ model artifacts, database หรือข้อมูลผู้ใช้
