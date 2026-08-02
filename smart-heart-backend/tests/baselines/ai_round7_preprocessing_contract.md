# AI Integration Round 7 — Align Preprocessing Contract

สถานะ: **PASS (local only, ยังไม่ได้ deploy/migrate GCP)**

## เป้าหมาย

สร้าง preprocessing source of truth เพียงชุดเดียวสำหรับ Backend โดยทำให้ลำดับการทำงานตรงกับภาพออกแบบมากที่สุด
และแก้จุดเสี่ยงของ implementation เดิม ได้แก่ normalization ทั้ง session, การทิ้งเศษท้าย และ contract ที่กระจายซ้ำในหลาย service
โดยไม่แก้/retrain Model AI และไม่ใช้ regression labels เพื่อปรับ parameter

## สิ่งที่ตรวจพบก่อนแก้

มี preprocessing สามคำอธิบายที่ไม่ตรงกันทั้งหมด:

| แหล่ง | กระบวนการ |
|---|---|
| ภาพ AI Integration | Bandpass 0.5–40 → Resample 100 Hz → Z-score ต่อ 10 วินาที |
| Training `src/data/ecg_dataset.py` | Slice 10 วินาที → linear interpolation → pad/crop → Z-score ต่อ window |
| Backend เดิม | sanitize NaN → polyphase resample → first-order bandpass → clip → Z-score ทั้ง session → split |

ข้อเท็จจริงสำคัญคือ training `ECGDataset` ไม่ได้เรียก bandpass filter แม้ notebook/config บางชุดอธิบาย filter ไว้
ดังนั้นรอบนี้ไม่กล่าวอ้างว่า Backend เหมือน training ทุก operation และไม่เปลี่ยน model weights เพื่อสร้างคำอ้างใหม่

## Contract ที่ freeze

Version: `smartheart-preprocessing-v1.0.0`

```text
Stored raw ECG (ไม่แก้ต้นฉบับ)
→ sanitize NaN / +Infinity / -Infinity
→ scipy.signal.resample_poly เป็น 100 Hz
→ first-order Butterworth bandpass 0.5–40 Hz + filtfilt หนึ่งครั้ง
→ split non-overlapping 10-second windows
→ เก็บ partial final window และเติม 0 ทางขวาให้ครบ 1,000 จุด
→ clip mean ± 5 std แยกต่อ window
→ Z-score แยกต่อ window ด้วย epsilon 1e-8
→ cast float32
→ validate finite shape (1000,)
→ model tensor shape (1, 1, 1000)
```

Artifact:

- Path: `smartheart_hybrid_engine_v1/preprocessing/preprocessing_config.json`
- SHA256: `7d4748a61da52bd7303033fa2b263c58f096e9962c0ac8e16bd0d2ce9c71504f`
- Scope: production engineering input contract; not a clinical performance claim

## เหตุผลของแต่ละกฎ

### Non-finite sanitation

- Interpolate จาก finite samples ข้างเคียงและใช้ edge fill ที่หัว/ท้าย
- หากทุก sample ไม่ finite ให้เป็น zero signal หนึ่ง window เพื่อให้ pipeline deterministic
- สร้าง array ใหม่ จึงไม่ mutate raw array ของผู้เรียก
- Raw ที่จัดเก็บและ safety raw-signal audit ยังคงเป็นคนละหน้าที่กับ model preprocessing

### Polyphase resampling

คงวิธีเดิมของ Backend เพื่อลดการเปลี่ยน distribution โดยไม่จำเป็น ไม่เปลี่ยนเป็น linear interpolation ตาม training
เพราะจะเป็น parameter/process change เพิ่มอีกชุดซึ่งไม่มีการ retrain รองรับ รอบนี้บันทึกความแตกต่างไว้อย่างตรงไปตรงมา

### Bandpass

- 0.5–40 Hz
- Butterworth order 1
- zero-phase `filtfilt`
- เรียกหนึ่งครั้งก่อน split
- สัญญาณสั้นกว่าความยาวขั้นต่ำของ `filtfilt` ใช้ edge padding ชั่วคราวแล้ว trim กลับ

คง order 1 จาก Backend เดิม ไม่เปลี่ยนเป็น order 3 จาก notebook preprocessing รุ่นอื่น เพราะเป้าหมายรอบนี้ไม่ใช่การ tune filter

### Windowing และ padding

- Target 100 Hz × 10 วินาที = 1,000 samples
- overlap = 0
- ใช้จำนวน window แบบ ceiling
- session ยาว 1,001 samples ต้องได้ 2 windows ไม่ใช่ทิ้ง sample สุดท้าย
- partial window เติมศูนย์ด้านขวา “ก่อน” clip/Z-score
- input ว่างให้ผลหนึ่ง zero window เพื่อไม่ให้เกิด shape ว่าง

### Per-window clipping และ normalization

Implementation เดิม normalize ทั้ง session ก่อน split ซึ่งทำให้ window ที่ baseline/amplitude ต่างกันไม่ได้ mean≈0/std≈1 ราย window
รอบนี้ clip และ Z-score แยกหลัง split อย่างชัดเจน ค่า zero-variance ให้ zero window

Model loader บังคับ:

```text
numpy dtype = float32
shape = (1000,)
finite = true
abs(mean) <= 1e-5
std ≈ 1 within 1e-5 หรือ std = 0 สำหรับ constant/empty window
tensor = torch.float32 shape (1,1,1000)
```

## Single source of truth และ fail-closed

`PreprocessService.load_contract()` อ่านและ validate JSON พร้อม SHA256 ส่วน `ModelLoaderService` ดึง contract จาก service เดียวกัน
แทน hard-code sampling/window/normalization ซ้ำอีกชุด

ระบบ fail ก่อน inference เมื่อพบกรณีต่อไปนี้:

- version ผิด
- pipeline order ถูกสลับ
- filter ถูกกำหนดให้รันมากกว่าหนึ่งครั้ง
- normalization scope กลับเป็น session
- ปิดการเก็บ partial final window
- sampling/window dimensions ไม่ใช่ 100 Hz × 10 วินาที
- dtype/shape/tensor contract ผิด
- model input มี NaN/Infinity หรือไม่ได้ normalized

`InferenceService._create_windows()` รับเฉพาะ output float32 ที่มีความยาวหาร 1,000 ลงตัว และทำเพียง slicing/time mapping
ไม่ pad, resample, filter หรือ normalize ซ้ำ

## Intermediate engineering fixture

Regression fixture สำหรับ audit มี 2,751 samples ที่ 125 Hz พร้อม baseline/scale ต่างกันและ non-finite 4 จุด:

```text
Input samples:          2751
Resampled samples:      2201
Output windows:            3
Output samples:         3000
Last valid samples:      201
Last padded samples:     799
Non-finite replaced:       4
Bandpass applications:     1
```

ทุก window:

- shape `(1000,)`
- dtype `float32`
- finite ทั้งหมด
- mean ใกล้ 0
- std ใกล้ 1 หรือ 0 สำหรับ zero-variance

ค่าดังกล่าวเป็น functional regression statistics ไม่ใช่ clinical/model performance metrics

## Round 6 → Round 7 E2E comparison

ใช้ actual FastAPI upload/background inference/DB/analysis/signal/beats suite เดิมซ้ำกับ fixture 10 วินาที

ผล invariant ที่เหมือนเดิม:

- upload/analysis/signal/beats HTTP contract
- DB counts และ raw checksum
- 12 beats และ morphology ครบทุก beat
- Fusion 4-D + 16-D
- final label `Normal`
- calibrated final probabilities
- risk `Low`
- safety `PASSED`, failed gates `[]`
- consumer fields ของ App/Dashboard
- model/checkpoint/calibration/safety/consumer artifact hashes ทุกไฟล์

Probability delta:

| ค่า | Round 6 | Round 7 | Absolute delta |
|---|---:|---:|---:|
| Raw Normal | 0.97474778 | 0.97474778 | 0 |
| Raw AF | 0.01204490 | 0.01204490 | 0 |
| Raw PVC | 0.06811488 | 0.06811490 | 0.00000002 |
| Raw PAC | 0.08574688 | 0.08574686 | 0.00000002 |
| Final Normal | 0.99893873 | 0.99893873 | 0 |
| Final AF | 0.00115037 | 0.00115037 | 0 |
| Final PVC | 0.01033191 | 0.01033191 | 0 |
| Final PAC | 0.02569539 | 0.02569539 | 0 |

Maximum absolute delta = `2e-8` เกิดจากการบังคับ preprocessed numpy output เป็น float32 ไม่ใช่การเปลี่ยน model
และต่ำกว่า compatibility tolerance `1e-6`

## Machine-readable report

- File: `tests/baselines/ai_round7_preprocessing_contract.json`
- SHA256: `EF1A97C7B0D39E38E0BABAA1D11653BA46966850CBE8BF877DD8F355F8177FF3`
- Generator: `scripts/run_ai_round7_preprocessing.py`
- Generator rerun comparison: deterministic

Round 6 baseline เดิมไม่ได้ถูก overwrite แต่ปรับ compatibility test ให้ยอมรับ float delta ไม่เกิน `1e-6` ขณะที่ Round 7
มี exact frozen report ของตัวเอง การเปลี่ยน contract ในอนาคตจึงยังถูกตรวจพบ

## Tests

### Preprocessing contract tests

- contract/config hash และ ModelLoader ใช้ source เดียวกัน
- independent normalization ของ multi-window ที่ offset/scale ต่างกัน
- partial final window ไม่ถูกทิ้ง
- NaN/±Infinity interpolation โดยไม่ mutate input
- empty/all-non-finite ได้ safe zero window
- filter เรียกครั้งเดียว
- window service ไม่ preprocess/pad ซ้ำ
- strict float32/finite/shape/normalization tensor validation
- malformed/reordered config fail-closed
- invalid source rate และ signal dimensions fail

### Regression report tests

- config SHA256 ถูก freeze
- audit statistics ตรง baseline
- Round 6 invariants และ artifacts ไม่เปลี่ยน
- maximum probability delta อยู่ใน tolerance
- E2E reproducible
- generator สร้าง report เดิมซ้ำได้
- ยืนยัน `gcp_touched=false` และ `test_labels_used_for_tuning=false`

## Files changed/added in Round 7

```text
smartheart_hybrid_engine_v1/preprocessing/preprocessing_config.json
smartheart_hybrid_engine_v1/README.md
services/preprocess_service.py
services/inference_service.py
services/model_loader_service.py
scripts/run_ai_round7_preprocessing.py
tests/test_ai_round6_e2e_contract.py
tests/test_ai_round7_preprocessing_contract.py
tests/test_ai_round7_regression_report.py
tests/baselines/ai_round7_preprocessing_contract.json
tests/baselines/ai_round7_preprocessing_contract.md
AI_ALIGNMENT_REMEDIATION_PLAN.md
```

## Acceptance criteria

- [x] มี preprocessing version และ source of truth เพียงชุดเดียว
- [x] ลำดับ stage ถูก freeze และ fail เมื่อสลับ
- [x] Resample/filter ทำครั้งเดียว
- [x] Split ก่อน clip/Z-score และ normalize ต่อ window
- [x] Partial final window ไม่ถูกทิ้ง
- [x] ทุก window เป็น finite float32 shape 1,000
- [x] Model tensor เป็น float32 shape `(1,1,1000)`
- [x] Model/checkpoint/calibration/safety artifacts ไม่เปลี่ยน
- [x] App/API contract ไม่เปลี่ยน
- [x] Round 6 E2E regression ถูกเรียกซ้ำและ diff ถูกบันทึก
- [x] ไม่ retrain/tune จาก test labels และไม่อ้าง clinical validation
- [x] ไม่แตะ GCP หรือ production database/container

## Verification

- Round 7 preprocessing contract tests: **10/10 ผ่าน**
- Round 7 regression report tests: **5/5 ผ่าน**
- Round 6 compatibility + Round 7 focused tests: **21/21 ผ่าน**
- Full backend test suite (Round 0–7): **75/75 ผ่าน**
- Python compile: **PASS**
- Machine-readable report rerun SHA256: **deterministic PASS**
- GCP/production touched: **false**

## ข้อจำกัดและงานภายหลัง

- Production preprocessing intentionally ไม่เหมือน training `ECGDataset` ทุก operation; ความต่างถูกบันทึก ไม่ได้ปกปิด
- Round นี้ไม่ประเมินว่าการเพิ่ม/ลด filter จะเพิ่ม clinical performance
- Empty/all-non-finite preprocessing ถูกทำให้ deterministic แต่ safety gate ยังมีหน้าที่ refusal ตาม raw signal จริง
- Debug artifact behavior เดิมยังคงอยู่ใน runtime; test patch การเขียนไฟล์ออกเพื่อไม่ทำ workspace สกปรก
- Deployment ภายหลังต้องรัน smoke test กับ PostgreSQL/container และ Movesense recording จริงตาม runbook

## Deployment status

**ยังไม่ deploy** และไม่มี migration ใหม่ในรอบ 7 การ deploy ภายหลังยังต้องทำ backup/verify และรัน migration รอบ 4–5
ก่อนสลับ API container
