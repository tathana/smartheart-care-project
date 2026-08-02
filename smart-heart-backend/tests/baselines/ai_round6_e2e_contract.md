# AI Integration Round 6 — End-to-End AI Contract Regression

สถานะ: **PASS (local only, ยังไม่ได้ deploy หรือ migrate GCP)**

## วัตถุประสงค์

รอบนี้ freeze integration contract หลังจบรอบ 1–5 เพื่อพิสูจน์ว่า class order, corrected Fusion checkpoint,
rhythm calibration, post-fusion calibration, morphology และ safety gate ทำงานร่วมกันได้จริงตั้งแต่ HTTP upload
จนถึงข้อมูลที่ App/Dashboard อ่าน โดยไม่เปลี่ยน Model AI และไม่ใช้ระบบ production เป็นที่ทดสอบ

ชุดทดสอบนี้เป็น baseline ก่อนรอบ 7 (preprocessing) หลังแก้ preprocessing ต้องรันชุดเดียวกันซ้ำเพื่อแยกให้ชัดว่า
ผลที่เปลี่ยนเกิดจาก preprocessing ไม่ใช่ artifact หรือ contract รอบก่อนหน้า

## ขอบเขตการรัน

```text
Synthetic raw ECG 10 วินาที @ 125 Hz
→ POST /v1/sessions
→ temporary binary storage
→ background inference จริง
→ preprocessing / R-peak detection
→ rhythm model + per-class calibration
→ morphology model ต่อ beat + 16-D aggregation
→ corrected 20-D Fusion + post-fusion calibration
→ Notebook 17 safety gate
→ SQLite database ชั่วคราว
→ GET analysis / signal / beats
→ App/Dashboard consumer-field validation
```

- ใช้ FastAPI route, service, model และ schema จริง
- ใช้ SQLite แบบ in-memory และ temporary storage จึงไม่แก้ local `dev.db`
- ปิด Gemini/external service เพื่อให้ผล deterministic และไม่ส่งข้อมูลออกภายนอก
- patch เฉพาะ storage/session factory และ debug artifact ใน test harness
- ไม่เชื่อมต่อ PostgreSQL production, ไม่เรียก GCP และไม่เปลี่ยน container ที่ deploy อยู่

## Fixture

ใช้สัญญาณ ECG จำลองแบบ deterministic จำนวน `1,250` samples ที่ `125 Hz` เป็นเวลา 10 วินาที:

- heart rate เป้าหมายประมาณ 72 bpm
- มี P/QRS/T-like morphology
- มี noise จาก random generator seed `20260802`
- mobile SQI = `0.95`
- raw SHA256 หลังจัดเก็บ = `a6d86022a863379a52458b61ae82952fa48f64ca1f92324bdce8871ac4f36a17`

อัปโหลด payload เดิม 2 ครั้งโดยเปลี่ยนเพียง `session_id` เพื่อทดสอบ reproducibility

## Artifact chain ที่ถูก freeze

| Artifact | SHA256 |
|---|---|
| Rhythm checkpoint | `9b8205335481e79e5ae3e2a15244276f9a75b261dc5f14a3d9d00da6e26d131e` |
| Rhythm per-class calibration | `576189057e790dea12412913c63ab37908fdc642da88290ebb8f4a7e70a62aac` |
| Morphology checkpoint | `5f0256ef0877cbeea5fa8238347aa0a00be40447499caa6dcf10b21544ff8b81` |
| Morphology thresholds | `39a382b1c3937ea730d858264f9ff3d0c669f5629d9b96abe1f395995fa8f913` |
| Corrected Fusion checkpoint | `1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811` |
| Fusion manifest | `c95e637db19d2a8f2d83de15be2d242479d9153e2ef0ea21a1977d5e722ca040` |
| Fusion 20-D feature schema | `40afe1d362d9d007a1dfedc4ac305fbf0e2073bfb4c82a310e7e740d405908a0` |
| Post-fusion calibration | `06ad8c5aba677b20dcf35617fa15a7c6d55b5b652ed3dce22177d9d665017513` |
| Notebook 17 safety gate | `bed0bf0423d5f98fd129609de051814efcf2f6bc9c68efe088110212f602566c` |
| App/Dashboard API consumer contract | `036cd2a72d63a98c75ddbe4722f2e11eba3eef8826ce6f1f608296bb44d4d1e1` |

Test จะ fail ทันทีถ้าไฟล์ใดถูกแก้โดยไม่ได้ตั้งใจ แม้ API output ยังดูเหมือนเดิม

## HTTP และ consumer contract

| ขั้นตอน | ผล |
|---|---:|
| `POST /v1/sessions` | `201` |
| `GET /v1/analysis/{session_id}` | `200` |
| `GET /v1/sessions/{session_id}/signal` | `200` |
| `GET /v1/sessions/{session_id}/beats` | `200` |
| Required App/Dashboard JSON paths | `PASS` |

ไฟล์ `tests/contracts/api_consumer_contract.json` ระบุ required dotted paths แยกตาม endpoint เช่น
summary, raw/calibrated probabilities, pipeline status, window details, late-fusion features, signal metadata และ
per-beat morphology ถ้าลบ/เปลี่ยนชื่อ field ที่ client ใช้ test จะ fail ก่อน deploy

Contract นี้ตรวจ field presence และ shape ที่สำคัญ ไม่ได้อ้างว่าทดสอบ UI rendering ทุกหน้าจอ

## Database persistence contract

หลังจบหนึ่ง session ต้องมีข้อมูลครบดังนี้:

| รายการ | จำนวน/ผล |
|---|---:|
| Raw reference | 1 |
| ECG window | 1 |
| AI analysis | 1 |
| 16-D morphology feature row | 1 |
| ECG beats | 12 |
| Beat analysis rows | 12 |
| Session result | 1 |
| Fusion audit fields | complete |
| Safety audit fields | complete |
| Session status | `completed` |

Fusion audit ต้องมี raw logits, raw probabilities, calibration method และ calibration artifact SHA256
ส่วน safety audit ต้องมี gate version, decision, failed gates, warnings และ structured audit JSON

## AI output contract ของ fixture

```text
Detected beats:        12
Rhythm features:       4-D
Morphology features:  16-D
Fusion input:          20-D
Primary label:         Normal
Risk level:            Low
Safety decision:       PASSED
Failed gates:          []
Safety warnings:       []
```

Final calibrated probabilities ใน model class order `[Normal, AF, PVC, PAC]`:

```text
Normal  0.99893873
AF      0.00115037
PVC     0.01033191
PAC     0.02569539
```

ทุก probability ต้อง finite และอยู่ในช่วง `[0,1]` และ uncertainty ยังคงเป็น indicator เท่านั้น ไม่ใช่ refusal gate

## Reproducibility rule

CPU inference สองครั้งพบ numerical jitter ที่ระดับต่ำกว่า `1e-8` หนึ่งค่า จึงกำหนด contract precision ที่ทศนิยม
8 ตำแหน่ง แทนการบังคับ bit-for-bit equality ของ floating-point ภายในโมเดล

```text
runs = 2
float_decimal_places = 8
identical_within_contract_precision = true
```

รายงาน JSON ที่ normalize แล้วเป็น byte-deterministic: รัน generator ซ้ำได้ SHA256 เดิม
`2264D2725DE244B6943F130349D0AC2656411238531ABBA023195D55AC0A4506`

## ไฟล์ที่เพิ่ม/แก้ในรอบ 6

```text
tests/contracts/api_consumer_contract.json
tests/e2e_contract_harness.py
tests/test_ai_round6_e2e_contract.py
scripts/run_ai_e2e_contract.py
tests/baselines/ai_round6_e2e_contract.json
tests/baselines/ai_round6_e2e_contract.md
AI_ALIGNMENT_REMEDIATION_PLAN.md
```

## วิธีรัน

จาก `smart-heart-backend`:

```powershell
python scripts\run_ai_e2e_contract.py
python -m pytest tests\test_ai_round6_e2e_contract.py -q
python -m pytest tests -q
```

ไฟล์ generator สร้าง machine-readable report ที่ `tests/baselines/ai_round6_e2e_contract.json`
ส่วน regression test จะรันระบบใหม่แล้วเปรียบเทียบทั้ง document กับ baseline ที่ freeze ไว้

## Acceptance criteria

- [x] HTTP upload ผ่าน actual route และเรียก background inference สำเร็จ
- [x] Raw storage, windows, beats, morphology, Fusion และ session result ถูกบันทึกครบ
- [x] Class order และ late-fusion dimensions เป็น 4-D + 16-D = 20-D
- [x] Corrected checkpoint และ calibration artifacts ทุกชั้นมี hash ตรงที่ freeze
- [x] Final probabilities finite และอยู่ใน `[0,1]`
- [x] Safety gate ให้ผลและ audit ครบตาม Round 5
- [x] Analysis/signal/beats API ส่ง required fields ที่ App/Dashboard ใช้
- [x] Input เดิมสองรอบให้ผลตรงกันที่ contract precision 8 ตำแหน่ง
- [x] มี machine-readable deterministic regression report
- [x] ไม่แตะ GCP, production database หรือ deployed containers

## Verification

- Round 6 E2E regression tests: **6/6 ผ่าน**
- Full backend test suite (Round 0–6): **60/60 ผ่าน**
- Python compile ของไฟล์ Round 6: **PASS**
- Machine-readable report rerun SHA256: **deterministic PASS**
- GCP/production touched: **false**

## ข้อจำกัดที่ยังคงอยู่

- Fixture นี้เป็น engineering regression fixture ไม่ใช่ clinical validation
- ยังไม่ได้ยืนยัน Notebook 17 flatline threshold กับ scale จริงของ Movesense
- ใช้ SQLite ชั่วคราวในการทดสอบ flow; PostgreSQL migration/deployment validation เป็นขั้นตอนภายหลัง
- Gemini ถูกปิดเพื่อความ deterministic จึงไม่ครอบคลุม external explanation service
- Round 7 ยังอาจเปลี่ยนค่าผลลัพธ์เพราะ preprocessing contract; ต้อง regenerate baseline อย่างมีเหตุผลและตรวจ diff ไม่ใช่ overwrite ทิ้งทันที

## Deployment status

**ยังไม่ deploy** และรอบนี้ไม่มี migration ใหม่ การ deploy ภายหลังยังต้อง backup/verify ก่อน แล้วรัน migration จากรอบ 4 และ 5
ก่อนสลับ API container ตาม runbook ที่จะจัดทำในรอบ deployment
