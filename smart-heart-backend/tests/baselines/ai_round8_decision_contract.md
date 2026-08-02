# AI Integration Round 8 — Decision Contract

สถานะ: **PASS (local only, ยังไม่ได้ deploy/migrate GCP)**

## ข้อสรุปที่เลือก

SmartHeart Prototype ใช้:

```text
Single Primary Label
+ Final calibrated probability indicators 4 classes
+ Separate 4-part Safety Gate
+ No secondary probability threshold
+ No full multi-label decision
```

ชื่อ contract:

```text
single_primary_argmax_with_probability_indicators
```

ห้ามอธิบายผลว่า `Full Multi-label Decision` และห้ามใช้ probability เป็น clinical alert โดยไม่มี threshold provenance

## เหตุผล

โมเดลฝึกแบบ independent sigmoid จึงให้ Normal/AF/PVC/PAC สูงพร้อมกันได้และผลรวมไม่จำเป็นต้องเป็น 100%
แต่ Backend/Database/App ปัจจุบันออกแบบผลหลักหนึ่งค่า การใช้ argmax จึงเหมาะกับ Prototype และไม่ต้องสร้าง per-class
clinical operating thresholds ที่ยังไม่มี validation รองรับ

ค่า `0.5` ใน Notebook 14–15 ยังคงเป็น experimental evaluation boundary เท่านั้น รอบ 8 ไม่ใช้ค่า `0.5`
หรือเลขอื่นสร้าง secondary alert

## Source of truth

- Artifact: `smartheart_hybrid_engine_v1/decision/decision_contract.json`
- Version: `smartheart-decision-v1.0.0`
- SHA256: `d60deb3fa849f1e0da96758abdc6218413fa2d57e7df58f3ec62088946942cb2`
- Class order: `[Normal, AF, PVC, PAC]`
- Probability source: `session_mean_post_fusion_calibrated_probabilities`
- Tie-break: class order ข้างต้น
- Secondary thresholds: `null`
- Secondary alerts: disabled
- Multi-label decision: disabled

Contract loader ตรวจ artifact และ fail-closed เมื่อพบ version/order/source/rule ผิด, เปิด multi-label,
เพิ่ม threshold โดยไม่มีหลักฐาน หรือทำให้ REFUSED แสดง primary label แก่ผู้ใช้

## PASSED decision

```text
Final calibrated probabilities ของทุก window
→ ค่าเฉลี่ยแยก class ทั้ง session
→ deterministic argmax
→ Primary label หนึ่งค่า
```

ตัวอย่าง:

```text
Normal 0.82
AF     0.71
PVC    0.08
PAC    0.15

Primary label = Normal
Secondary alerts = []
```

ข้อความ UI ต้องใช้แนวทาง “ผลหลักตามคะแนนโมเดลสูงสุด” ไม่ใช่ “ยืนยันว่าปกติ” และค่าทั้งสี่คือ model scores
ไม่ใช่โอกาสเป็นโรคโดยตรง

กรณีคะแนนเท่ากันใช้ class order เป็น deterministic tie-break:

```text
Normal = AF = PVC = PAC
→ Normal
```

นี่เป็นกฎทางวิศวกรรมเพื่อ reproducibility ไม่ใช่ clinical preference

## REFUSED decision

Safety Gate มีเพียง 4 refusal gates:

1. raw flatline
2. mobile SQI
3. beat count
4. morphology stability

Uncertainty เป็น warning/indicator ไม่ใช่ gate ที่ 5

เมื่อ gate ใด gate หนึ่งไม่ผ่าน:

```text
status = refused
result_valid = false
stored primary label = Unknown
stored risk level = Unknown
display_primary_label = null
secondary_alerts = []
```

Backend อาจคำนวณและเก็บ model outputs เพื่อ audit แต่ห้ามเสนอเป็นผลที่ใช้ได้

## Role-based visibility

| Safety | Patient | Caregiver | Doctor |
|---|---|---|---|
| PASSED | Primary + probabilities + ECG | Primary + probabilities + ECG | Primary + probabilities + ECG |
| REFUSED | ECG + safety reason | ECG + safety reason | ECG + safety reason + invalid AI audit |

สำหรับ REFUSED:

- Patient/Caregiver API ส่ง `probabilities=null`, `window_details=[]`, `late_fusion=null`
- Doctor API ส่ง probabilities/window details เพื่อ technical audit
- ทุก role ที่มี permission ยังคงเรียก signal endpoint และดู raw ECG graph ได้
- Doctor ยังได้รับ `display_primary_label=null`; การเห็น probabilities ไม่ได้ทำให้ผลกลับมา valid
- Export ผล AI ปกติถูกซ่อนใน Dashboard เมื่อ REFUSED

การควบคุมสิทธิ์ทำที่ Backend จาก authenticated role ไม่ได้เชื่อ local-storage role ของ Dashboard เป็นตัวตัดสินข้อมูล

## Multi-window consistency fix

ก่อน Round 8 API แสดง probabilities ของ window แรก แต่ `SessionResult.final_label` เลือกจากค่าเฉลี่ยทุก window
ทำให้ session หลาย window อาจแสดง probability ไม่ตรงกับ Primary label

รอบนี้ API คำนวณค่าเฉลี่ย raw/calibrated probabilities ของทุก `AiAnalysis` row ตามลำดับ class เดียวกับ inference
จึงทำให้:

```text
probabilities ที่แสดง
และ
probabilities ที่ใช้เลือก Primary label
```

เป็น source ระดับ session แบบเดียวกัน

## API contract แบบ additive

เพิ่ม `decision`:

```json
{
  "contract_version": "smartheart-decision-v1.0.0",
  "artifact_sha256": "d60deb3f...942cb2",
  "decision_mode": "single_primary_argmax_with_probability_indicators",
  "probability_source": "session_mean_post_fusion_calibrated_probabilities",
  "result_valid": true,
  "display_primary_label": "Normal",
  "secondary_alerts": [],
  "secondary_probability_thresholds_enabled": false,
  "multi_label_decision_enabled": false,
  "probabilities_visibility": "authorized_viewers",
  "raw_ecg_available_to_authorized_viewers": true
}
```

เพิ่มใน `summary`:

```text
result_valid
display_primary_label
```

Field เดิม `prediction_label` และ `risk_level` ยังคงอยู่เพื่อ backward compatibility สำหรับ REFUSED ใช้ `Unknown`
เหมือน flow เดิม ส่วน `probabilities` เปลี่ยนเป็น nullable เพื่อไม่ส่ง invalid outputs ให้ Patient/Caregiver

Flutter parser รองรับ decision/result-valid/display label และรองรับ `probabilities=null` ด้วย empty maps

## Database audit

เพิ่ม nullable columns ใน `session_results`:

```text
decision_contract_version
decision_mode
decision_artifact_sha256
secondary_alerts_json
```

Migration:

```text
migrations/20260802_add_decision_contract_audit.sql
```

ทุก column ใช้ `ADD COLUMN IF NOT EXISTS` จึงรันซ้ำได้และไม่แก้ข้อมูลเก่า Analysis API ยอมรับ row เก่าที่ fields
ทั้งหมดเป็น null แต่ถ้ามี audit บางส่วนแล้วไม่ตรง active artifact จะ fail แทนการใช้ contract ผสมกัน

## Dashboard/App alignment

Dashboard:

- แก้ Safety Gate จาก 5 เป็น 4 รายการ
- อ่าน `failed_safety_gates` แบบ structured แทนเดาจากข้อความ
- ตัด uncertainty refusal gate และข้อความ threshold `<0.65` ที่ผิดออก
- REFUSED ไม่แสดง diagnosis/risk/confidence
- Raw ECG viewer แสดงเสมอ
- Doctor เปิด advanced invalid model audit ได้เมื่อ API ส่ง probabilities
- Caregiver ไม่เห็น coaching panel ของ invalid result

App:

- อ่าน `result_valid` และ `display_primary_label`
- REFUSED แสดง `AI Result Unavailable` และขอวัดใหม่
- เปลี่ยนคำ `Confidence` เป็น `Primary model score`
- ไม่แสดง risk badge เป็นข้อสรุปเมื่อ REFUSED

## Machine-readable regression report

- File: `tests/baselines/ai_round8_decision_contract.json`
- Generator: `scripts/run_ai_round8_decision.py`
- SHA256: `EA8C2AA2FF88ADFCDC47F7D5D77DC4104EB22A2586C7209985D397D454991891`
- `gcp_touched=false`

Report freeze decision examples, role matrix, API fields, database audit fields และ hashes ของ AI artifacts รอบก่อนหน้า

## Tests

Decision unit tests ครอบคลุม:

- argmax จาก calibrated session probabilities
- deterministic tie-break ทุกคู่สำคัญ
- REFUSED suppress display primary
- probabilities ต้อง exact keys, finite และอยู่ใน `[0,1]`
- ไม่รับ safety state นอก PASSED/REFUSED
- config ที่เพิ่ม threshold/multi-label/secondary alert fail
- config ที่เปิด REFUSED result ให้ผู้ใช้ fail
- API/DB/migration additive fields

Role/API integration tests ครอบคลุม:

- Patient REFUSED ไม่ได้รับ probabilities/window AI/late fusion
- Caregiver REFUSED ใช้ visibility เดียวกับ Patient
- Doctor REFUSED เห็น session-average probabilities เพื่อ audit แต่ไม่มี display primary
- Raw ECG graph endpoint ยังเข้าถึงได้ครบทั้งสาม role ที่มี permission
- Multi-window probability average ตรง source ที่ใช้ตัดสิน

## Files changed/added in Round 8

```text
smartheart_hybrid_engine_v1/decision/decision_contract.json
smartheart_hybrid_engine_v1/README.md
services/decision_service.py
services/inference_service.py
services/analysis_service.py
schemas/analysis_schema.py
database/models.py
schema.sql
migrations/20260802_add_decision_contract_audit.sql
main.py
scripts/run_ai_round8_decision.py
tests/e2e_contract_harness.py
tests/test_ai_round6_e2e_contract.py
tests/test_ai_round8_decision_contract.py
tests/test_ai_round8_api_visibility.py
tests/test_ai_round8_regression_report.py
tests/baselines/ai_round8_decision_contract.json
tests/baselines/ai_round8_decision_contract.md
SmartHeart-Care-App/lib/features/ecg/data/models/ai_analysis_response.dart
SmartHeart-Care-App/lib/features/ecg/presentation/screens/result_screen.dart
smartheart-dashboard/src/components/SafetyAuditView.jsx
smartheart-dashboard/src/pages/SessionDetail.jsx
AI_ALIGNMENT_REMEDIATION_PLAN.md
```

## Acceptance criteria

- [x] Single primary label มาจาก session-mean post-fusion calibrated probabilities
- [x] Class order และ tie-break `[Normal, AF, PVC, PAC]` ถูก freeze
- [x] ไม่มี secondary probability thresholds หรือ alerts
- [x] ไม่เปิด full multi-label decision
- [x] Safety PASSED แสดง primary + probability indicators
- [x] Safety REFUSED ไม่แสดง primary/risk/confidence เป็นผลที่ valid
- [x] Doctor audit invalid outputs ได้โดยยังเห็นว่า `result_valid=false`
- [x] Patient/Caregiver ไม่ได้รับ invalid probabilities
- [x] Raw ECG graph ยังคงเปิดแก่ผู้มีสิทธิ์ทุก role
- [x] Dashboard แสดง Safety Gate 4 ส่วนตรง Backend
- [x] DB เก็บ decision version/mode/artifact hash
- [x] Model/checkpoint/calibration/preprocessing/safety artifacts ไม่เปลี่ยน
- [x] ไม่ fit threshold, ไม่ retrain model และไม่อ้าง clinical validation
- [x] ไม่แตะ GCP หรือ production database/container

## Verification

- Round 8 decision/API/report/consumer tests: **19/19 ผ่าน**
- Round 5–8 focused regression suite: **30/30 ผ่าน**
- Full backend test suite (Round 0–8): **94/94 ผ่าน**
- Python compile: **PASS**
- Dashboard production build: **PASS**
- Flutter/Dart analysis ของ 2 ไฟล์ที่แก้: **No issues found**
- Machine-readable report rerun SHA256: **deterministic PASS**
- GCP/production touched: **false**

หมายเหตุ: `dart analyze` รายงาน `No issues found` ก่อน process จบด้วย telemetry file access error ของ environment
(`AppData/Roaming/.dart-tool`) ซึ่งไม่ใช่ source-code error ส่วน Dashboard project-wide lint ยังมี errors เดิม 25 รายการ
ในไฟล์หลายส่วน แต่ production build ผ่านและ consumer regression ของ Round 8 ผ่าน

## Deployment dependency

รอบ 8 เพิ่ม migration ใหม่ ก่อน deploy source นี้ต้อง backup/verify production DB และรัน migration ตามลำดับ:

```text
20260802_add_fusion_calibration_audit.sql
20260802_add_safety_gate_audit.sql
20260802_add_decision_contract_audit.sql
```

จากนั้นจึงสลับ API container ห้าม deploy code ก่อน schema พร้อม รอบนี้ยังไม่ได้รัน migration บน GCP
