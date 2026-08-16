# สรุปการปรับระบบ SmartHeart Care ให้ตรงกับกระบวนการ AI

เอกสารฉบับนี้สรุปงานที่ดำเนินการตั้งแต่รอบ 0–10 สำหรับโครงการ SmartHeart Care ครอบคลุม Backend, Flutter App, Dashboard, AI artifacts, Database และการเตรียม Deployment

วันที่สรุป: 2 สิงหาคม 2026

Branch: `codex/ai-alignment`

Local release candidate commit: `186a0497c12fc969db8f4c14087700501ca111df`
สถานะรวม: **ระบบที่แก้ผ่านการตรวจสอบในเครื่องแล้ว แต่ยังไม่ได้ deploy ขึ้น Production GCP**

---

## 1. สรุปแบบเข้าใจง่าย

ก่อนเริ่มแก้ ระบบ Backend สามารถวิเคราะห์ ECG ได้อยู่แล้ว แต่รายละเอียดบางส่วนยังไม่ตรงกับกระบวนการที่ทดลองใน Research Notebooks และภาพ AI Integration เช่น ลำดับ PVC/PAC, checkpoint ที่ใช้, calibration, Safety Gate, preprocessing และความหมายของผลลัพธ์

งานที่ทำจึงไม่ใช่การกลับไปฝึก Model AI ใหม่ แต่เป็นการทำให้ระบบที่นำ Model ไปใช้งานจริงทำงานตาม contract เดียวกับงานทดลองมากที่สุด โดยแก้หลัก ๆ ดังนี้:

1. ทำสำเนาผลเดิมไว้เป็น baseline เพื่อเปรียบเทียบก่อนและหลังแก้
2. แก้ลำดับคลาส PVC/PAC ไม่ให้สลับกัน
3. เปลี่ยนไปใช้ Corrected Fusion checkpoint
4. ใช้ calibration แยกรายคลาสจาก Notebook 14
5. ใช้ post-fusion calibration จาก Notebook 15
6. ทำ Safety Gate ให้ตรงกับ Notebook 17
7. ทดสอบกระบวนการตั้งแต่รับ ECG จน API ส่งผลกลับ
8. ตรึง preprocessing ให้มีเส้นทางเดียวและตรวจสอบย้อนกลับได้
9. กำหนดผลหลักเป็น single-label พร้อม probability indicators
10. เพิ่ม processing status และ in-app attention alert
11. เตรียม release manifest, migrations, backup, smoke test และ rollback runbook

ผลที่ได้คือระบบ Local มีความหมายของ AI result ตรงกันมากขึ้นระหว่าง Backend, App, Dashboard และเอกสาร แต่ Production บน GCP ยังใช้ระบบเดิมจนกว่าจะผ่านขั้นตอน deploy รอบ 10

---

## 2. ขอบเขตที่ตกลงกัน

### สิ่งที่ทำ

- แก้ Backend ให้ตรงกับกระบวนการ AI ที่ทดลองไว้
- ใช้ Model artifacts ที่มีอยู่แล้ว
- ทำ class order, calibration, safety และ preprocessing ให้เป็น versioned contracts
- ทำ regression tests เพื่อป้องกันการแก้แล้วผลย้อนกลับไปผิดแบบเดิม
- ปรับ API, Flutter App และ Dashboard ให้เข้าใจผลลัพธ์แบบเดียวกัน
- เพิ่ม Database audit fields และ migration แบบ additive
- เตรียมขั้นตอน deployment ที่สามารถ rollback ได้

### สิ่งที่ไม่ได้ทำ

- ไม่ retrain Rhythm Model
- ไม่ retrain Morphology Model
- ไม่สร้าง fusion dataset ใหม่
- ไม่กลับไปแก้ morphology aggregation ใน Research Notebooks
- ไม่ใช้ test data เพื่อปรับ threshold ใหม่
- ไม่อ้างว่า prototype ผ่าน clinical validation
- ไม่ deploy หรือ migrate Production GCP ระหว่างรอบ 0–9

---

## 3. ภาพรวมกระบวนการ AI หลังปรับ

```text
Raw ECG + Session Metadata
        ↓
Preprocessing Contract
NaN handling → Resample 100 Hz → Bandpass 0.5–40 Hz
→ แบ่ง 10 วินาที → Clip outlier → Z-score ต่อ window
        ↓
 ┌──────────────────────────┬──────────────────────────┐
 │ Rhythm Pipeline          │ Morphology Pipeline      │
 │ CNN-LSTM                 │ R-peak + per-beat model  │
 │ 4 logits                 │ P/QRS/T probabilities    │
 │ per-class calibration    │ aggregate เป็น 16-D      │
 └────────────┬─────────────┴────────────┬─────────────┘
              ↓                          ↓
             Fusion input 20-D = Rhythm 4-D + Morphology 16-D
                                ↓
                    Corrected Fusion checkpoint
                                ↓
                     Post-fusion calibration
                                ↓
              Session-average calibrated probabilities
                                ↓
              Primary label + Probability Indicators
                                ↓
                       Clinical Safety Gate
                                ↓
                 PASSED / REFUSED + Risk + Audit
                                ↓
                Database → App → Doctor/Caregiver Dashboard
```

ลำดับคลาสที่ใช้ตลอดระบบคือ:

```text
[Normal, AF, PVC, PAC]
```

---

## 4. รายละเอียดงานแต่ละรอบ

## รอบที่ 0 — Freeze Baseline และ Regression Fixtures

### ทำไมต้องทำ

ก่อนเปลี่ยนระบบต้องเก็บผลเดิมไว้ มิฉะนั้นเมื่อผลเปลี่ยนจะไม่ทราบว่าเปลี่ยนเพราะ class mapping, checkpoint, calibration หรือ preprocessing

### สิ่งที่ทำ

- ตรึง baseline ที่ commit เดิม `81018e9`
- สร้าง fixed fixtures สำหรับ Normal, AF, PVC, PAC และ safety cases
- เก็บ intermediate outputs เช่น rhythm logits, calibrated probabilities, morphology features, fusion input, fusion logits และ safety decision
- เก็บ environment และ checksums
- ตรวจว่า fixtures ไม่มีข้อมูลระบุตัวบุคคล
- ตรวจ reproducibility และ NaN/Infinity

### ผลลัพธ์

- มี baseline แบบ JSON และ Markdown สำหรับเปรียบเทียบรอบต่อไป
- มี regression harness ที่สามารถรันซ้ำได้
- ไม่มีการเปลี่ยน Model behavior ในรอบนี้

---

## รอบที่ 1 — แก้ Class Order PVC/PAC

### ปัญหาเดิม

งานทดลองใช้ `[Normal, AF, PVC, PAC]` แต่บางจุดใน Backend แปลเป็น `[Normal, AF, PAC, PVC]` ทำให้ตำแหน่ง PVC และ PAC มีโอกาสสลับกัน

### สิ่งที่แก้

- สร้าง class-order contract กลาง
- บังคับ Rhythm output, Fusion input และ Fusion output ใช้ลำดับเดียวกัน
- ตรวจให้ตรงกับ `feature_schema.json`
- เพิ่ม unit tests ที่แยกค่าของ PVC/PAC ชัดเจน

### อธิบายง่าย ๆ

เหมือน Model ส่งคำตอบมาเป็นช่องที่ 1–4 หาก Backend อ่านช่องที่ 3 ว่า PAC ทั้งที่ Model หมายถึง PVC ผลที่แสดงจะผิดประเภท แม้ตัวเลขจาก Model จะถูกต้อง รอบนี้แก้ให้ทั้งระบบอ่านตำแหน่งเดียวกัน

### สถานะ

**PASS ใน Local** และมี regression report

---

## รอบที่ 2 — Corrected Fusion Checkpoint

### ปัญหาเดิม

Backend ใช้ Fusion checkpoint รุ่นก่อน corrected hold-out protocol จึงไม่ควรนำ metric จาก Notebook 14 มาอ้างกับ checkpoint เดิม

### สิ่งที่แก้

- เปลี่ยนเป็น `best_fusion_cnn_lstm_corrected.pt`
- ตรวจ source/destination checksum
- ตรึง expected SHA-256:

```text
1FB51A70C17F2182E209043095F6981298BD949911F9737EEFA32F4373C1A811
```

- ใช้ `load_state_dict(..., strict=True)`
- ตรวจ output shape 4 classes และ finite values
- เพิ่ม checkpoint provenance manifest

### อธิบายง่าย ๆ

Backend เปลี่ยนมาใช้ “ไฟล์สมองส่วนรวมผล” ตัวเดียวกับที่ใช้สรุปผลการทดลอง corrected version ทำให้ไฟล์ที่ deploy และผลที่เขียนในเล่มอ้างถึงสิ่งเดียวกัน

### สถานะ

**PASS ใน Local**

---

## รอบที่ 3 — Per-class Rhythm Calibration

### ปัญหาเดิม

Backend ใช้ temperature ค่าเดียว `1.084839` แต่ Notebook 14 ใช้คนละค่าต่อคลาส

### ค่าที่ใช้

```text
Normal: 0.6905071139
AF:     0.7867396474
PVC:    0.8228640556
PAC:    0.8521382213
```

### สิ่งที่แก้

- สร้าง calibration artifact ที่ระบุ method, fit split, class order และ source checkpoint
- ตรวจว่ามี 4 ค่า ทุกค่ามากกว่า 0 และเป็น finite
- คำนวณ `sigmoid(logit / temperature[class])`
- เพิ่ม fail-fast validation และ reference tests

### อธิบายง่าย ๆ

แต่ละคลาสมีระดับความมั่นใจไม่เท่ากัน Calibration เปรียบเหมือนปรับมาตรวัดของแต่ละคลาสให้เหมาะกับพฤติกรรมของมัน แทนการใช้ปุ่มปรับค่าเดียวกับทุกคลาส

### สถานะ

**PASS ใน Local**

---

## รอบที่ 4 — Post-fusion Calibration

### ปัญหาเดิม

Backend ใช้ `sigmoid(fusion_logits)` โดยตรง แต่ Notebook 15 calibration หลัง Fusion อีกหนึ่งครั้ง

### ค่าที่ใช้

```text
Normal: 1.2175499201
AF:     1.3190358877
PVC:    1.3979216814
PAC:    1.7816432714
```

### สิ่งที่แก้

- เพิ่ม `fusion_calibration.json`
- ตรวจว่า artifact ผูกกับ Corrected Fusion checkpoint
- เก็บ raw Fusion logits, raw probabilities และ calibrated probabilities เพื่อ audit
- เพิ่ม audit columns ใน `ai_analysis`
- เพิ่ม migration แบบ additive และ idempotent
- หาก artifact ผิด ให้ fail ชัดเจนแทน fallback เงียบ ๆ

### ข้อควรอธิบาย

Calibration ทำให้ probability สอดคล้องกับข้อมูล validation มากขึ้น แต่ไม่ได้แปลว่า F1 ต้องสูงขึ้น และไม่ควรอ้างว่า calibration ทำให้ Model วินิจฉัยดีขึ้นโดยอัตโนมัติ

### สถานะ

**PASS ใน Local / ยังไม่ migrate GCP**

---

## รอบที่ 5 — Clinical Safety Gate ตาม Notebook 17

### ปัญหาเดิม

Backend เคยใช้ uncertainty สูงเป็นเหตุ REFUSED แต่ Notebook 17 กำหนดเพียง 4 deterministic gates และให้ uncertainty เป็น warning

### Safety Gate ที่ใช้

```text
1. Flatline: raw signal standard deviation ต้องไม่น้อยกว่า 0.05
2. Mobile SQI: ต้องไม่น้อยกว่า 0.60
3. Beat count: ต้องมีอย่างน้อย 3 beats
4. Morphology stability: ต้องไม่น้อยกว่า 0.35
```

### สิ่งที่แก้

- สร้าง `safety_gate.json`
- ใช้เพียง 4 gates เป็นสาเหตุ REFUSED
- เปลี่ยน uncertainty เป็น warning
- เก็บ failed gates, warnings, contract version และ structured audit
- เพิ่ม migration สำหรับ audit fields
- ทดสอบให้กฎ Backend ตรงกับ Notebook 17

### อธิบายง่าย ๆ

Safety Gate ไม่ได้ตัดสินว่าผู้ป่วยปลอดภัยหรือไม่ แต่ตรวจว่า “สัญญาณและผลวิเคราะห์ดีพอที่จะยอมรับเป็นผล AI หรือไม่” หากไม่ผ่าน ระบบปฏิเสธผล AI แต่ยังให้ผู้มีสิทธิ์ดูกราฟ ECG ต้นฉบับได้

### ข้อจำกัด

ค่า flatline `0.05` ยังต้องยืนยันกับหน่วยและ amplitude scale จริงของ Movesense ผล simulated validation ไม่ใช่ clinical validation

### สถานะ

**PASS ใน Local / ยังไม่ migrate GCP**

---

## รอบที่ 6 — End-to-End AI Contract Regression

### สิ่งที่ทดสอบ

- Upload ECG ผ่าน FastAPI จริง
- Background inference
- Rhythm + Morphology + Fusion
- Calibration ทั้งสองระดับ
- Safety decision
- การบันทึก Database
- Analysis, signal และ beats endpoints
- API consumer contract
- Permission cases
- ทำซ้ำและเปรียบเทียบผลภายใน tolerance

### อธิบายง่าย ๆ

รอบนี้ไม่ได้ทดสอบเฉพาะฟังก์ชันย่อย แต่จำลองเส้นทางที่ผู้ใช้ส่ง ECG จน App/Dashboard อ่านผล เพื่อยืนยันว่าชิ้นส่วนที่แก้แยกกันสามารถทำงานร่วมกันได้

### ผลลัพธ์

- ไม่มี class mismatch
- ไม่มี NaN/Infinity
- ผลทำซ้ำตรงกันภายใน numerical tolerance
- มี machine-readable regression report

### สถานะ

**PASS ใน Local**

---

## รอบที่ 7 — Preprocessing Contract

### ปัญหาเดิม

Backend ทำ Z-score ทั้ง session ก่อนแบ่ง window ซึ่งไม่ตรงกับภาพออกแบบที่ระบุ normalization ต่อ 10 วินาที และ partial window อาจถูกทิ้ง

### Contract ที่ตรึง

```text
NaN/Infinity handling
→ Polyphase resampling เป็น 100 Hz
→ Bandpass 0.5–40 Hz แบบ zero-phase หนึ่งครั้ง
→ แบ่ง non-overlapping window ละ 10 วินาที
→ Partial window เติมศูนย์ทางขวา
→ Clip mean ± 5 SD ต่อ window
→ Z-score ต่อ window
→ float32 shape (1000,)
→ model tensor shape (1, 1, 1000)
```

### สิ่งที่แก้

- สร้าง `smartheart-preprocessing-v1.0.0`
- ใช้ preprocessing path เดียว
- ตรวจ finite, dtype และ shape ทุก window
- เก็บ partial final window
- ป้องกัน filter/resample/normalize ซ้ำ
- รัน E2E regression ซ้ำหลังเปลี่ยน preprocessing

### ข้อควรอธิบาย

Contract นี้เป็น production engineering contract ที่ทำให้ตรงกับภาพออกแบบมากที่สุด ไม่ควรกล่าวว่าเหมือน training dataset ทุกขั้น เพราะ training code ไม่ได้เรียก bandpass filter จริง

### สถานะ

**PASS ใน Local**

---

## รอบที่ 8 — Decision Contract

### ข้อสรุป

เลือกแบบ:

```text
single_primary_argmax_with_probability_indicators
```

กฎคือ:

```text
Primary label = class ที่มี session-average calibrated score สูงสุด
Indicators = scores ของ Normal, AF, PVC และ PAC
```

### สิ่งที่แก้

- ใช้ค่าเฉลี่ย post-fusion calibrated probabilities ทุก valid window
- ตรึง tie-break order `[Normal, AF, PVC, PAC]`
- ไม่มี secondary probability threshold
- ไม่มี secondary probability alert
- ไม่เรียกผลว่า full multi-label decision
- เพิ่ม `decision_contract.json` รุ่น `smartheart-decision-v1.0.0`
- เพิ่ม API decision metadata และ Database audit fields
- ปรับ App/Dashboard ให้แสดงความหมายเดียวกัน

### ความหมายของ probability

ค่าทั้ง 4 มาจาก independent sigmoid จึงไม่จำเป็นต้องรวมกันเป็น 100% และไม่ได้หมายความว่าทุกคลาสที่เกิน `0.5` เป็นโรคหรือเป็นคำเตือน

### เมื่อ Safety Gate ผ่าน

- ผล valid
- แสดง primary label
- แสดง probability indicators แก่ผู้มีสิทธิ์

### เมื่อ Safety Gate ไม่ผ่าน

- ผล invalid
- ไม่แสดง primary label
- บันทึกผลหลักและ risk เป็น `Unknown`
- Patient/Caregiver ไม่เห็น invalid probabilities
- Doctor เปิดดู model outputs เพื่อ audit ได้
- ทุก role ที่มีสิทธิ์ยังดู raw ECG ได้

### สถานะ

**PASS ใน Local / ยังไม่ migrate GCP**

---

## รอบที่ 9 — Alerts และ Processing Status

### Processing lifecycle

```text
uploaded → processing → completed
                      → refused
                      → failed
```

แยก field ดังนี้:

- `status` คือสถานะการประมวลผล
- `ai_label` คือผลหลักของ AI
- `requires_attention` คือมี open alert หรือไม่

เพิ่ม status message, updated/start/finish timestamps, terminal, retryable และ `stalled` หาก processing ไม่ update เกิน 15 นาที

### Alert trigger

สร้าง `high_risk_attention` เมื่อครบทุกข้อ:

```text
session.status == completed
AND safety_decision == PASSED
AND risk_level == High
```

### สิ่งที่ไม่สร้าง Alert

- REFUSED
- FAILED
- Moderate/Low risk
- probability เกิน `0.5`
- retained doctor-audit probability

### สิ่งที่แก้

- เพิ่ม status endpoint `/v1/sessions/{session_id}/status`
- เพิ่ม alerts endpoint `/v1/alerts`
- เพิ่ม idempotency key เพื่อไม่ให้ retry สร้าง alert ซ้ำ
- บังคับ ownership/AccessPermission
- App polling status endpoint ก่อนเรียก analysis
- App และ Dashboard แสดง review notice
- ระบุชัดว่าไม่ใช่ diagnosis หรือ emergency notification
- เพิ่ม migration สำหรับ session status และ alerts

### อธิบายง่าย ๆ

Alert นี้เป็นเพียงป้าย “ควรกลับมาตรวจดู session นี้” ในระบบ ไม่ใช่การแจ้งเหตุฉุกเฉิน และไม่ได้รับประกันว่าจะส่ง notification ถึงโทรศัพท์

### สถานะ

**PASS ใน Local / ยังไม่ migrate GCP**

---

## รอบที่ 10 — Controlled Production Deployment

### สิ่งที่เตรียมแล้ว

- เปลี่ยน production Compose ให้ไม่เก็บ password ตรง ๆ
- บังคับ exact TimescaleDB/Nginx/API image references
- ปิด LLM explanation เป็น default
- สร้าง release manifest generator
- สร้าง server preflight script
- สร้าง backup + checksum script
- สร้าง ordered migration script
- สร้าง automated smoke script
- เขียน production/rollback runbook
- สร้าง Local release commits
- สร้าง final release manifest

### Release candidate ปัจจุบัน

```text
Release ID:       smartheart-186a0497c12f
Release commit:   186a0497c12fc969db8f4c14087700501ca111df
Previous commit:  81018e9a46d093d976b212e9c6e133ff7a335f21
Manifest SHA256:  9b6d999c13584c3fe51894e4993f176c6c3d43df1734911fba2d4f4347bb6545
```

### สิ่งที่ยังไม่ได้ทำ

- ยังไม่ push release branch ไป GitHub
- ยังไม่ได้ checkout release commit บน GCP
- ยังไม่ได้สร้าง backup รอบก่อน deploy
- ยังไม่ได้รัน migrations บน Production
- ยังไม่ได้ build/switch API และ Nginx
- ยังไม่ได้รัน authenticated production smoke tests

### เหตุผลที่หยุดตรงนี้

- การ push ไป GitHub ต้องได้รับการยืนยันปลายทางโดยตรง
- เครื่อง local ไม่มี `gcloud` CLI
- Production deployment ต้องเริ่มจากการตรวจ server แบบ read-only และ backup ใหม่ก่อน

### สถานะ

**LOCAL RELEASE CANDIDATE READY / PRODUCTION NOT STARTED**

---

## 5. การแก้แต่ละส่วนของระบบ

## Backend

- เพิ่ม class, calibration, preprocessing, safety, decision และ alert contracts
- ตรวจ model/checkpoint/artifact แบบ fail-fast
- เก็บ audit metadata ใน Database/API
- แยก processing status ออกจาก AI label
- เพิ่ม status/alert endpoints
- ปรับ inference flow ให้ใช้ corrected artifacts
- เพิ่ม regression harness และ automated tests

## Flutter App

- อ่าน decision metadata และ result validity
- ไม่แสดง invalid AI result เมื่อ REFUSED
- ยังคงแสดง raw ECG ตามสิทธิ์
- แสดง probability indicators ตาม contract
- polling processing-status endpoint
- จบ flow ถูกต้องเมื่อ completed/refused/failed
- แจ้งเมื่อ processing stalled
- แสดง in-app attention notice โดยไม่อ้าง diagnosis

## Doctor/Caregiver Dashboard

- แสดง Safety Gate 4 ส่วน
- แยก processing status กับ AI label
- แสดง `Requires attention`
- Doctor เปิด advanced audit ของ REFUSED result ได้
- Patient/Caregiver visibility เป็นไปตาม contract
- ยังคงแสดง raw ECG เมื่อ AI result ถูกปฏิเสธ

## Database

เตรียม migration 4 ไฟล์:

1. `20260802_add_fusion_calibration_audit.sql`
2. `20260802_add_safety_gate_audit.sql`
3. `20260802_add_decision_contract_audit.sql`
4. `20260802_add_alert_processing_contract.sql`

ทั้งหมดเป็น additive/idempotent แต่ยังต้อง backup ก่อนรันบน Production

---

## 6. ผลการตรวจสอบล่าสุด

```text
Round 9 focused tests:       9/9 PASS
Full Backend suite:        103/103 PASS
Python compile/import:       PASS
Dashboard production build: PASS
Flutter analyze:             No issues found
Docker Compose config:       PASS
Bash deployment syntax:      PASS
Git diff whitespace check:   PASS
```

Warnings ที่ยังมีแต่ไม่ทำให้ test fail:

- Pydantic protected namespace warning สำหรับ `model_version`
- FastAPI `on_event` deprecation warning
- `datetime.utcnow()` deprecation warning ใน storage service
- Dashboard bundle size warning มากกว่า 500 kB

สิ่งเหล่านี้ควรจัดเป็น technical debt หลัง deployment ไม่ควรแทรกใน release นี้หากไม่จำเป็น

---

## 7. หลักฐานและเอกสารสำคัญ

- แผนหลัก: `AI_ALIGNMENT_REMEDIATION_PLAN.md`
- รายงานแต่ละรอบ: `smart-heart-backend/tests/baselines/ai_round*.md`
- Regression data: `smart-heart-backend/tests/baselines/*.json`
- AI fixtures: `smart-heart-backend/tests/fixtures/ai/`
- Automated tests: `smart-heart-backend/tests/`
- Deployment runbook: `smart-heart-backend/deployment/PRODUCTION_RUNBOOK.md`
- Release manifest: `smart-heart-backend/release-manifests/smartheart-186a0497c12f.json`
- Production environment example: `smart-heart-backend/production.env.example`

---

## 8. ข้อจำกัดที่ต้องกล่าวอย่างตรงไปตรงมา

1. ระบบเป็น engineering/research prototype ไม่ใช่อุปกรณ์การแพทย์ที่รับรองแล้ว
2. Probability indicators ไม่ใช่ diagnosis probabilities ที่ยืนยันทางคลินิก
3. Safety thresholds มาจาก experiment/engineering contract ไม่ใช่มาตรฐานฉุกเฉินสากล
4. Notebook 17 simulated-signal verification ไม่ใช่ clinical validation
5. Flatline threshold ต้องยืนยัน amplitude unit ของ Movesense
6. In-app alert ไม่ใช่ push notification หรือ emergency dispatch
7. ระบบยังไม่ได้ validate กับ Production PostgreSQL หลัง migration
8. Local tests ใช้ test environment; Production smoke test ยังจำเป็น
9. Release branch ยังไม่ได้ push และ GCP ยังไม่เปลี่ยน

---

## 9. สิ่งที่ต้องทำต่อ ตามลำดับ

## ระยะที่ 1 — อนุมัติและ Push Release

1. ตรวจ commit และ manifest อีกครั้ง
2. อนุมัติให้ push commit นี้:

   ```text
   186a0497c12fc969db8f4c14087700501ca111df
   ```

3. Push branch `codex/ai-alignment` ไป:

   ```text
   https://github.com/tathana/smartheart-care-project.git
   ```

4. ห้าม force push

## ระยะที่ 2 — Read-only Production Preflight

1. เข้า GCP SSH
2. ตรวจ current commit, branch และ dirty status
3. ตรวจ current image refs และ container health
4. ตรวจพื้นที่ disk
5. ตรวจ `.env` โดยไม่แสดง secrets
6. ตรวจว่า release commit fetch ได้

หากข้อใดผิด ให้หยุดก่อนเปลี่ยนระบบ

## ระยะที่ 3 — Fresh Backup

1. Dump PostgreSQL แบบ custom format
2. สำรอง compose, Nginx, environment, current commit และ container inspect
3. สร้าง SHA-256 checksums
4. รัน checksum verification
5. ดาวน์โหลด/คัดลอก backup ออกจาก VM
6. ยืนยันขนาดไฟล์และ hash ฝั่งเครื่องภายนอก

## ระยะที่ 4 — Build Release โดยยังไม่สลับระบบ

1. Checkout exact release SHA
2. Build Dashboard
3. Build API image ด้วย release tag
4. ตรวจ artifact checksums กับ manifest
5. ตรวจ strict model/calibration/contract load

## ระยะที่ 5 — Database Migration

รัน migration ตามลำดับ 1–4 เท่านั้น โดยใช้ `ON_ERROR_STOP=1` จากนั้นตรวจ columns/indexes ที่เพิ่ม

หาก migration ล้มเหลว ให้หยุด ห้ามสลับ API

## ระยะที่ 6 — Controlled Service Switch

1. เปลี่ยน API image เป็น release image
2. `up -d --no-deps api`
3. รอ API healthy
4. สลับ/reload Nginx เฉพาะเมื่อจำเป็น
5. ห้าม recreate DB
6. ห้ามใช้ `down -v`

## ระยะที่ 7 — Smoke Test

ทดสอบอย่างน้อย:

- Containers healthy
- Patient/Doctor/Caregiver login
- Existing session อ่านได้
- Upload ECG fixture ใหม่
- processing lifecycle
- Normal/PAC/PVC/REFUSED cases
- signal/beats/analysis/status/alerts endpoints
- valid High-risk สร้าง alert ครั้งเดียว
- REFUSED ไม่สร้าง alert และยังดู raw ECG ได้
- permission allow/deny
- ไม่มี NaN/Infinity หรือ strict-load errors

## ระยะที่ 8 — Completion หรือ Rollback

หากทุกอย่างผ่าน:

- บันทึก release SHA, previous SHA, images, backup path/hash, migration output และ smoke result
- เปลี่ยน manifest status เป็น deployed
- monitor logs/error rate ต่อ

หากไม่ผ่าน:

- หยุด test uploads
- เก็บ logs/inspect
- คืน previous immutable API image/commit
- restart เฉพาะ API/Nginx
- ทดสอบ existing sessions อีกครั้ง
- ไม่ restore Database เว้นแต่ยืนยัน data/schema corruption และได้รับอนุญาต

---

## 10. งานหลัง Production เสถียร

งานเหล่านี้ไม่ควรแทรกก่อน deployment รอบปัจจุบัน:

1. แก้ FastAPI lifespan deprecation
2. แก้ Pydantic `model_version` warning
3. เปลี่ยน `datetime.utcnow()` เป็น timezone-aware UTC
4. ลด Dashboard bundle ด้วย code splitting
5. เพิ่ม alert acknowledgement UI/API หากต้องการใช้งานจริง
6. พิจารณา push notification แยกจาก in-app alert
7. เพิ่ม monitoring/metrics และ stale-processing recovery worker
8. ยืนยัน Movesense amplitude scale กับ flatline threshold
9. ทำ clinical validation หากต้องการกล่าวอ้างด้านการแพทย์
10. อัปเดตภาพ AI Integration ให้ใช้คำว่า `Primary Label & Class Probability Indicators`

---

## 11. สรุปสุดท้าย

งานปรับ AI alignment รอบ 0–9 เสร็จและผ่านการทดสอบใน Local แล้ว ระบบใช้ corrected class order, checkpoint, calibration, preprocessing, Safety Gate, decision และ alert contracts ที่ตรวจสอบย้อนกลับได้ App และ Dashboard ถูกปรับให้ตีความผลตรงกับ Backend

รอบ 10 เตรียม release candidate และ deployment safeguards เสร็จแล้ว แต่ Production GCP ยังไม่ถูกเปลี่ยน ขั้นตอนต่อไปไม่ใช่การแก้ AI เพิ่ม แต่เป็นการอนุมัติ push, ตรวจ server, backup, migrate, deploy และ smoke test ตาม runbook อย่างเคร่งครัด

ดังนั้นสถานะที่ถูกต้องคือ:

```text
AI/Backend alignment:       เสร็จใน Local
App/Dashboard integration:  เสร็จใน Local
Regression verification:    ผ่าน
Release candidate:          พร้อม
GitHub push:                ยังไม่ทำ
GCP migration/deployment:   ยังไม่ทำ
Production validation:      ยังไม่ทำ
```
