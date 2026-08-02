# AI Integration Round 5 — Notebook 17 Safety Gate Alignment

สถานะ: **PASS (local only, ยังไม่ได้ deploy/migrate GCP)**

## วัตถุประสงค์

ทำให้ Backend ใช้ deterministic safety contract เดียวกับ Notebook 17 และแยก
AI uncertainty ออกจากเหตุผล REFUSED อย่างชัดเจน

## Refusal contract

ระบบมี refusal gates เพียง 4 ตัว:

| Gate | Metric | ผ่านเมื่อ |
|---|---|---:|
| Flatline | `std(stored_raw_signal)` | `>= 0.05` |
| Mobile SQI | session quality ratio | `>= 0.60` |
| Beat count | detected beats ทั้ง session | `>= 3` |
| Morphology stability | ค่าเฉลี่ยทุก window | `>= 0.35` |

ค่าที่เท่ากับ threshold ต้องผ่าน ต่ำกว่า threshold จึง fail

Canonical failed-gate order:

```text
[flatline, mobile_sqi, beats_count, stability]
```

เมื่อ fail หลาย gate ระบบบันทึกและแสดงเหตุผลครบทุกตัว ไม่หยุดที่ gate แรก

## AI uncertainty contract

```text
used_as_refusal_gate = false
warning if uncertainty > 0.90
```

ตัวอย่าง uncertainty `0.95` เมื่อ deterministic gates ผ่าน:

```text
decision = PASSED
failed_gates = []
warnings = ["High model uncertainty — interpret with caution"]
```

Threshold `0.90` เป็น threshold เดิมของ Backend ที่ถูกเปลี่ยนจาก refusal เป็น warning
ไม่ได้อ้างว่าเป็น threshold ที่ Notebook 17 fit หรือ validate

## Provenance

- Gate version: `phase2g-notebook17-v1.0.0`
- Source notebook: `17_clinical_safety_gate_validation.ipynb`
- Source validation manifest SHA256:
  `939b790c45ba21fd4d63e005fa946eccccce51bfa7031ca9bccbf9a2e8fac72c`
- Backend safety artifact SHA256:
  `bed0bf0423d5f98fd129609de051814efcf2f6bc9c68efe088110212f602566c`
- Scope: component-level engineering verification with simulated signals
- `not_clinical_validation = true`

## Notebook 17 engineering results

```text
Flatline detection:       120/120 = 100.0%
Severe-noise rejection:   236/250 = 94.4%
False rejection (clean):    0/250 = 0.0%
```

ผลเหล่านี้เป็น simulated-signal functional verification เท่านั้น ไม่ใช่ clinical
validation และรอบนี้ไม่ได้แก้/rerun Notebook เพื่อสร้างผลวิจัยใหม่

## Raw amplitude scale audit

ตรวจเส้นทางข้อมูลจริงแล้วพบว่า:

```text
Movesense native int sample
→ Android ECGBridge ส่งค่าเดิม
→ Flutter เก็บ List<int>
→ upload แปลงชนิดเป็น double แต่ไม่ scale amplitude
→ Backend บันทึก float32 ค่าเดิม
```

คำอธิบาย upload schema เดิมระบุว่า ECG เป็น mV ซึ่งไม่ตรง implementation จึงแก้เป็น
raw native device samples และระบุว่าไม่รับประกันหน่วย mV

Notebook 17 สร้างสัญญาณจำลอง amplitude ประมาณ `1` แบบ unitless แต่ production รับ
Movesense native integer values ดังนั้น:

- Backend ใช้ `std(raw) < 0.05` ให้ตรง contract ตามที่ออกแบบ
- ยังไม่กล่าวอ้างว่า Flatline 120/120 ถ่ายทอดมาใช้กับ Movesense ได้
- `threshold_transfer_to_movesense_scale_validated = false` ถูกบังคับใน artifact/test
- ห้ามปรับ threshold จาก fixture หรือเดา conversion เองในรอบนี้

การ validate device amplitude scale ด้วย hardware recordings เป็นงานแยกก่อน production claim

## Structured audit persistence

เพิ่ม nullable columns ใน `session_results`:

```text
safety_gate_version
safety_decision
safety_failed_gates_json
safety_warnings_json
safety_audit_json
```

Audit JSON เก็บ:

- gate version และ artifact SHA256
- threshold/comparator/observed/status ของทุก gate
- failed gates ครบทุกตัว
- uncertainty indicator และ warnings
- scope และ `not_clinical_validation`
- raw amplitude applicability limitation

API เพิ่ม fields แบบ additive โดย field เดิมไม่เปลี่ยน:

```text
summary.warnings
pipeline_status.safety_gate_version
pipeline_status.failed_safety_gates
pipeline_status.safety_warnings
```

App/Dashboard รุ่นเดิมที่ไม่อ่าน fields ใหม่ยังทำงานได้ และ warning ถูกเพิ่มใน
`reasoning_message` ด้วยเพื่อให้ client เดิมมองเห็นได้

## Database migration safety

เพิ่ม migration:

```text
migrations/20260802_add_safety_gate_audit.sql
```

ใช้ `ADD COLUMN IF NOT EXISTS` และทุก field เป็น nullable จึงรันซ้ำได้และไม่แก้ข้อมูล
session เก่า

**Deployment dependency:** หลัง backup/verify DB ต้องรันทั้ง migration รอบ 4 และรอบ 5
ก่อนสลับ API container ไปใช้ source ปัจจุบัน รอบนี้ยังไม่ได้รัน migration บน GCP

## Regression comparison: Round 4 → Round 5

Artifact/checksum ใหม่เพียงรายการเดียว:

```text
safety_gate = bed0bf04...2566c
```

Model outputs, probabilities, labels, preprocessing, morphology, checkpoints และ
calibration artifacts เหมือน Round 4 ทุกค่า

Fixture results:

| Fixture | Decision | Failed gates |
|---|---|---|
| AF research | PASSED | `[]` |
| PAC research | PASSED | `[]` |
| PVC research | PASSED | `[]` |
| Normal research | PASSED | `[]` |
| Synthetic clean | PASSED | `[]` |
| Synthetic flatline | REFUSED | `[flatline]` |
| Synthetic insufficient beats | REFUSED | `[beats_count]` |
| Synthetic low SQI | REFUSED | `[mobile_sqi]` |
| Synthetic severe noise | REFUSED | `[mobile_sqi]` |

## Fail-fast cases tested

- wrong gate version
- artifact กล่าวอ้าง clinical validation
- uncertainty ถูกตั้งเป็น refusal gate
- comparator ไม่ใช่ `>=`
- threshold ขาด/ติดลบ/ไม่ finite
- Movesense transfer ถูกกล่าวอ้างว่า validated โดยไม่มีหลักฐาน
- raw signal ว่าง/NaN/Infinity
- observation NaN/Infinity หรือ beat count ติดลบ

## Verification

- Unit/integration/regression tests: **54/54 ผ่าน**
- Python compile: **ผ่าน**
- Exact threshold boundary tests: **PASS**
- Multi-gate failure reporting: **PASS**
- High uncertainty warning without refusal: **PASS**
- DB/API audit contract: **PASS**
- Fixtures: **9/9 ผ่าน pipeline**
- Round 5 output SHA256:
  `424CBAEF55CF0E76DFA32ABF95731F2D0975E79CAF3F71DE86CD682DC351D650`
- รันซ้ำได้ hash เดิม: **Deterministic PASS**

## Files changed/added in Round 5

```text
smartheart_hybrid_engine_v1/safety/safety_gate.json
services/safety_gate_service.py
services/inference_service.py
services/analysis_service.py
schemas/upload_schema.py
schemas/analysis_schema.py
database/models.py
schema.sql
migrations/20260802_add_safety_gate_audit.sql
scripts/run_ai_baseline.py
tests/test_safety_gate_contract.py
tests/test_ai_round5_notebook17_safety.py
tests/baselines/ai_round5_notebook17_safety_gate.json
tests/baselines/ai_round5_notebook17_safety_gate.md
```

## Acceptance criteria

- [x] มี deterministic refusal gates 4 ตัวตรง Notebook 17
- [x] Threshold และ comparator ใน audit ตรงเงื่อนไขจริง
- [x] ค่าเท่ากับ threshold ผ่าน
- [x] Uncertainty ไม่ทำให้ REFUSED และสร้าง warning เมื่อสูง
- [x] Refusal reasons ระบุ failed gates ครบทุกตัว
- [x] เก็บ gate version/config hash/structured audit ทุก session
- [x] API fields เดิมไม่เปลี่ยน
- [x] ระบุว่าเป็น engineering verification ไม่ใช่ clinical validation
- [x] ไม่ fit/optimize threshold ใหม่จาก test data
- [x] ระบุ Movesense amplitude-scale limitation อย่าง machine-readable
- [x] Model/calibration outputs ไม่เปลี่ยนจาก Round 4
- [x] ยังไม่แตะ GCP

## Rollback

คืน safety config/code path รุ่นก่อนโดยไม่แก้ session เก่า Nullable audit columns สามารถคงไว้
เพื่อรักษาประวัติและไม่ควร drop เพราะอาจลบ audit data หลัง deploy
