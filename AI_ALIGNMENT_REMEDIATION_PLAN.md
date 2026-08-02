# SmartHeart AI Alignment Remediation Plan

## 1. วัตถุประสงค์

เอกสารนี้เป็นแผนปรับระบบ AI ของ SmartHeart Care ให้ implementation ใน Backend สอดคล้องกับ:

1. การทดลองใน `SmartHeart_Probabilistic_AI/notebooks/02_phase2_hybrid`
2. ผล corrected hold-out evaluation จาก Notebook 14
3. Post-fusion calibration จาก Notebook 15
4. Clinical Safety Gate validation จาก Notebook 17
5. แผนภาพ `AI Integration.png`
6. ข้อความและผลการทดลองที่นำไปใช้ในรายงาน Capstone Project

แนวทางหลักคือแก้ทีละรอบ แต่ละรอบต้องทดสอบและบันทึกหลักฐานให้เสร็จก่อนเริ่มรอบถัดไป ห้ามเปลี่ยน model, calibration, preprocessing และ safety rule พร้อมกันใน commit เดียว เพราะจะไม่สามารถระบุได้ว่าการเปลี่ยนแปลงใดทำให้ผลลัพธ์เปลี่ยน

> ขอบเขตปัจจุบันเป็น Capstone prototype และ engineering validation ไม่ใช่ clinical validation หรือ medical-device certification

### 1.1 ขอบเขตที่ล็อกล่าสุด

แผนนี้ยึดหลักว่า **ไม่กลับไปพัฒนาโมเดล AI ใหม่** แต่จะนำ final artifacts ที่ได้จากงานทดลองมาเชื่อมเข้ากับ Backend ให้ถูกต้องตาม contract

คำว่า "ไม่แก้โมเดล AI" ในเอกสารนี้หมายถึง:

- ไม่สร้าง training/fusion dataset ใหม่
- ไม่ retrain Rhythm, Morphology หรือ Fusion model
- ไม่เลือก checkpoint, threshold หรือ hyperparameter ใหม่จาก test set
- ไม่ fit calibration temperature ใหม่
- ไม่แก้ research notebooks เพื่อสร้างผลการทดลองชุดใหม่
- ไม่ทำ research model evaluation ใหม่เพื่อหาค่า F1/Recall/AUROC ชุดใหม่

แต่ยังรวมงานต่อไปนี้ไว้ในขอบเขต เพราะเป็น **การ deploy artifacts ที่สร้างเสร็จแล้ว** ไม่ใช่การฝึกโมเดลใหม่:

- เปลี่ยน Backend ไปใช้ Corrected Fusion checkpoint จาก Notebook 14
- ใช้ per-class Rhythm calibration artifact จาก Notebook 14
- ใช้ Post-fusion calibration artifact จาก Notebook 15
- แก้ class order, tensor contract, feature order และ preprocessing integration ใน Backend
- ทำ Backend integration/functional regression ด้วย fixtures ที่ freeze ไว้

### 1.2 แยก Model Evaluation ออกจาก Integration Regression

งานสองประเภทนี้ห้ามเรียกรวมกัน:

```text
Research model evaluation
= วัด F1, Recall, Precision, AUROC บน validation/test dataset

Backend integration regression
= ตรวจ class order, shape, feature order, calibration formula,
   deterministic behavior, safety rules, persistence และ API contract
```

แผนนี้จะทำเฉพาะ Backend integration regression โดยใช้ metrics จาก Notebook 14–15 เป็นหลักฐานของ artifacts เดิม ไม่คำนวณ metric ใหม่เพื่อเลือกโมเดล

---

## 2. สถานะอ้างอิงก่อนเริ่มแก้

### 2.1 Production baseline

- Production branch: `feature/updates`
- Production commit: `81018e9a46d093d976b212e9c6e133ff7a335f21`
- Production containers:
  - `smartheart_nginx`
  - `smartheart_api_prod`
  - `smartheart_db_prod`
- Backup ถูกสร้างและดาวน์โหลดออกจาก GCP แล้ว:
  - `smartheart-before-fix-20260801.dump`
  - `runtime-data-before-fix-20260801.tar.gz`
  - `config-before-fix-20260801.tar.gz`

### 2.2 Model artifacts ที่ตรวจพบ

#### Rhythm CNN-LSTM

Checkpoint ใน Backend ตรงกับงานทดลอง:

```text
SHA-256: 9B8205335481E79E5AE3E2A15244276F9A75B261DC5F14A3D9D00DA6E26D131E
Class order: Normal, AF, PVC, PAC
```

#### Fusion model ที่ Backend ใช้อยู่

```text
SHA-256: E20896064F83090D3C346E6697653D36801C77622CD528593DF3DD91417C7609
Source: best_fusion_cnn_lstm.pt รุ่นก่อน corrected hold-out protocol
```

#### Corrected Fusion model จาก Notebook 14

```text
SHA-256: 1FB51A70C17F2182E209043095F6981298BD949911F9737EEFA32F4373C1A811
Source: experiments/phase2d_corrected/checkpoints/best_fusion_cnn_lstm_corrected.pt
```

### 2.3 Corrected evaluation metrics

จาก `experiments/phase2d_corrected/metrics/final_test_metrics.json`:

```text
Fusion Macro F1:        0.8688379017
Fusion Macro Precision: 0.9277162229
Fusion Macro Recall:    0.8216477388
Fusion Macro AUROC:     0.9724890652
```

Known limitation ที่ต้องระบุในรายงาน:

```text
Train rhythm meta-features are in-sample; they are not out-of-fold predictions.
```

### 2.4 Known limitation ของ research morphology lineage

ระหว่างการสำรวจพบว่า morphology aggregation ของ AF2017 ใน corrected fusion dataset บาง window มี `num_beats` สูงถึงประมาณ 104–142 beats ต่อ 10 วินาที ซึ่งมีความเป็นไปได้ว่า beat ordinal ถูกนำไปเทียบกับ ECG sample index

ตามขอบเขตล่าสุด เราจะ:

- ไม่แก้ morphology CSV หรือ research notebook
- ไม่สร้าง Fusion dataset ใหม่
- ไม่ retrain Corrected Fusion model
- บันทึกประเด็นนี้เป็น known limitation ของ research artifact lineage
- ไม่ใช้ precomputed morphology CSV เพื่อยืนยัน live Backend morphology behavior
- ทดสอบ Backend ด้วย raw ECG ซึ่ง Backend จะทำ R-peak detection และ morphology inference ใหม่ใน runtime

ข้อจำกัดนี้ต้องไม่ถูกอธิบายว่าได้รับการแก้แล้ว และผลจาก Notebook ต้องยังถูกเรียกว่า engineering/research evaluation ไม่ใช่ clinical validation

---

## 3. กฎความปลอดภัยในการพัฒนา

1. ห้ามแก้ source code โดยตรงบน GCP
2. ห้าม deploy จาก working tree ที่มีไฟล์แก้ไขค้างอยู่
3. ใช้ branch แยกจาก production commit
4. หนึ่งรอบควรมีหนึ่งประเด็นหลักและหนึ่งหรือหลาย commit ที่ rollback ได้
5. ห้ามแทนที่ model checkpoint โดยไม่บันทึก SHA-256 ก่อนและหลัง
6. ห้ามเปลี่ยน API response schema ในรอบแก้ AI contract โดยไม่เพิ่ม compatibility layer
7. ห้ามใช้ test set เพื่อเลือก checkpoint, threshold หรือ hyperparameter ใหม่
8. ทุก probability ต้องตรวจว่า finite และอยู่ในช่วง `[0, 1]`
9. ทุก model ต้องอยู่ใน `eval()` และ inference ต้องอยู่ใน `torch.no_grad()` หรือ `torch.inference_mode()`
10. ห้าม deploy รอบถัดไปจนกว่ารอบปัจจุบันผ่าน acceptance criteria
11. ห้ามใช้ `docker-compose down -v` บน production เพราะจะลบ database volume
12. หาก smoke test หลัง deploy ไม่ผ่าน ให้ rollback source/image ก่อนวิเคราะห์ต่อ

### Branch strategy

สร้าง branch หลักสำหรับงานนี้จาก production baseline:

```bash
git switch feature/updates
git switch -c codex/ai-alignment
```

แนะนำ tag จุดก่อน deploy:

```text
ai-baseline-81018e9
ai-alignment-rc1
```

ยังไม่ต้องสร้าง tag หรือ push จนกว่าจะตรวจ branch และสิทธิ์ repository เรียบร้อย

---

## 4. ลำดับรอบการแก้

| รอบ | หัวข้อ | ความเสี่ยง | กระทบผล AI | ต้อง deploy ทันทีหรือไม่ |
|---|---|---:|---:|---:|
| 0 | Freeze baseline และสร้าง regression fixtures | ต่ำ | ไม่กระทบ | ไม่ |
| 1 | แก้ class order PVC/PAC | สูง | สูง | ไม่ |
| 2 | ใช้ Corrected Fusion checkpoint | สูง | สูง | ไม่ |
| 3 | ใช้ per-class Rhythm calibration | กลาง | กลาง | ไม่ |
| 4 | เพิ่ม Post-fusion calibration | กลาง | กลาง | ไม่ |
| 5 | ทำ Safety Gate ให้ตรง Notebook 17 | สูง | สูงต่อ refusal | ไม่ |
| 6 | End-to-end AI contract regression | ต่ำ | ตรวจสอบทั้งหมด | ไม่ |
| 7 | จัด preprocessing contract | สูง | สูง | ไม่ |
| 8 | กำหนด single-label/multi-label contract | กลาง | กลาง | ไม่ |
| 9 | เชื่อม Alerts และ processing status | กลาง | ไม่เปลี่ยนโมเดล | ภายหลัง |
| 10 | Staging, controlled production deployment และ rollback drill | สูง | ตามรุ่น | ใช่ |

---

# รอบที่ 0 — Freeze Baseline และสร้าง Regression Fixtures

## เป้าหมาย

เก็บผลจากระบบเดิมก่อนแก้ เพื่อใช้เปรียบเทียบว่าผลเปลี่ยนเพราะอะไร และป้องกันการแก้แล้วไม่สามารถย้อนวิเคราะห์ได้

## ยังไม่แก้อะไรในรอบนี้

- ไม่เปลี่ยน checkpoint
- ไม่เปลี่ยน class mapping
- ไม่เปลี่ยน calibration
- ไม่เปลี่ยน preprocessing
- ไม่เปลี่ยน safety gate

## งานที่ต้องทำ

1. เลือก ECG fixtures ที่คงที่อย่างน้อย:
   - Normal
   - AF
   - PVC
   - PAC
   - Flatline
   - Severe noise
   - Low mobile SQI
   - Insufficient beat count
2. ใช้ raw ECG จาก corrected test split สำหรับ Normal/AF/PVC/PAC และใช้ synthetic fixed-seed signals สำหรับ safety cases
3. ห้ามใช้ precomputed morphology CSV เป็น expected live-Backend morphology output เพราะ Backend จะตรวจ R-peaks และรัน Morphology model ใหม่จาก raw ECG
4. เก็บ input signal, sampling rate, source lineage และ metadata ที่ไม่ระบุตัวบุคคล
5. รันระบบ baseline และเก็บ:
   - Rhythm logits
   - Rhythm probabilities ก่อน calibration
   - Rhythm probabilities หลัง calibration
   - Morphology per-beat probabilities
   - 16-D morphology feature vector
   - 20-D fusion input vector
   - Fusion logits
   - Final probabilities
   - Primary label
   - Confidence
   - Uncertainty
   - Safety decision และ refusal reason
6. บันทึก model/config checksums
7. บันทึก environment versions เช่น Python, PyTorch, NumPy และ SciPy

## Artifact ที่ควรสร้าง

```text
tests/fixtures/ai/
tests/baselines/ai_baseline_81018e9.json
tests/baselines/checksums_81018e9.json
```

## Acceptance criteria

- Fixture เดิมรันซ้ำสองครั้งแล้วได้ผลเท่ากันภายใน numerical tolerance
- ไม่มี NaN/Infinity
- เก็บ intermediate outputs ครบ
- Fixture ไม่มีชื่อ อีเมล เบอร์โทร หรือ production patient/session identifier
- Research fixture ระบุ source record/window และ split ที่ตรวจสอบย้อนกลับได้
- ยังไม่มี source/model behavior เปลี่ยน

## จุดหยุด

หาก baseline รันซ้ำแล้วไม่ deterministic ให้หยุดและหาสาเหตุก่อนเริ่มรอบ 1

---

# รอบที่ 1 — แก้ Class Order PVC/PAC

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — implementation และ regression tests เสร็จแล้ว; ยังไม่ deploy ไป GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round1_class_order.md`

## ปัญหา

Experiment contract กำหนด class order:

```text
[Normal, AF, PVC, PAC]
```

แต่ Backend แปล rhythm output เป็น:

```text
[Normal, AF, PAC, PVC]
```

ทำให้ fusion input ตำแหน่งที่ 3 และ 4 มีโอกาสสลับกัน

## เป้าหมาย

สร้าง class-order contract กลางเพียงจุดเดียว และใช้ร่วมกันตลอด pipeline

## ไฟล์ที่เกี่ยวข้อง

```text
smart-heart-backend/services/inference_service.py
smart-heart-backend/services/model_loader_service.py
smart-heart-backend/smartheart_hybrid_engine_v1/fusion/feature_schema.json
```

## วิธีแก้

1. ประกาศ class order กลาง:

   ```python
   CLASS_ORDER = ("normal", "af", "pvc", "pac")
   ```

2. แปลง rhythm logits ตามลำดับนี้เท่านั้น
3. สร้าง rhythm feature vector ด้วยลำดับเดียวกัน
4. แปลง fusion output ด้วยลำดับเดียวกัน
5. เพิ่ม assertion:

   ```text
   class order ใน code == feature_schema.output_classes
   ```

6. เพิ่ม unit test โดยใช้ logits ที่แยกค่าได้ชัด เช่น:

   ```text
   [0.1, 0.2, 0.3, 0.4]
   ```

   และตรวจว่า `PVC=0.3`, `PAC=0.4`

## สิ่งที่ห้ามทำในรอบนี้

- ห้ามเปลี่ยน Fusion checkpoint
- ห้ามเปลี่ยน temperature
- ห้ามเปลี่ยน preprocessing
- ห้ามเปลี่ยน threshold

## Acceptance criteria

- Unit test class order ผ่าน
- 20-D vector มีลำดับตรงกับ `feature_schema.json`
- Normal และ AF ไม่เปลี่ยนจาก baseline เพราะการ remap
- PVC/PAC ถูกจัดตำแหน่งถูกต้อง
- API schema ภายนอกไม่เปลี่ยน

## Rollback

ย้อนเฉพาะ commit class-order fix โดยไม่แตะ model artifacts

---

# รอบที่ 2 — เปลี่ยนเป็น Corrected Fusion Checkpoint

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — corrected checkpoint, provenance validation และ regression tests เสร็จแล้ว; ยังไม่ deploy ไป GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round2_corrected_fusion.md`

## ปัญหา

Backend ใช้ Fusion checkpoint รุ่นก่อน corrected hold-out protocol จึงไม่สามารถอ้าง metric จาก Notebook 14 ได้โดยตรง

## เป้าหมาย

ใช้ checkpoint ที่ตรงกับ corrected evaluation และตรวจ provenance ด้วย checksum

## Source artifact

```text
D:/Capstone Project/SmartHeart_Probabilistic_AI/
experiments/phase2d_corrected/checkpoints/best_fusion_cnn_lstm_corrected.pt
```

Expected SHA-256:

```text
1FB51A70C17F2182E209043095F6981298BD949911F9737EEFA32F4373C1A811
```

## Destination artifact

```text
smart-heart-backend/smartheart_hybrid_engine_v1/fusion/fusion_weights.pt
```

## วิธีแก้

1. ตรวจ checksum ต้นทาง
2. สำรองชื่อ/hash ของ checkpoint เดิมใน release manifest โดยไม่เก็บไฟล์ซ้ำใน Git หากไม่จำเป็น
3. แทนที่ destination ด้วย corrected checkpoint
4. ตรวจ checksum หลังคัดลอก
5. รัน strict load test:

   ```python
   model.load_state_dict(state_dict, strict=True)
   ```

6. รัน fixtures จากรอบ 0
7. บันทึกผลต่างของ Fusion logits/probabilities

## Acceptance criteria

- Checksum destination ตรง `1FB51...`
- `strict=True` ผ่าน
- Output shape เท่ากับ 4
- ไม่มี NaN/Infinity
- Fixture ทุกประเภทประมวลผลจบ
- รายงานระบุว่า metric `0.86884` ผูกกับ checkpoint hash นี้

## จุดหยุด

หาก strict load ไม่ผ่าน ห้ามใช้ `strict=False` เพื่อข้ามปัญหา ต้องตรวจ architecture ก่อน

## Rollback

คืน checkpoint hash `E208...` และ rollback commit ของรอบนี้

---

# รอบที่ 3 — Per-class Rhythm Calibration

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — per-class artifact, provenance/fail-fast validation และ regression tests เสร็จแล้ว; ยังไม่ deploy ไป GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round3_per_class_rhythm_calibration.md`

## ปัญหา

Backend ใช้ scalar temperature รุ่นเก่า:

```text
T = 1.084839
```

Corrected Notebook 14 ใช้ per-class temperatures:

```text
Normal: 0.6905071139
AF:     0.7867396474
PVC:    0.8228640556
PAC:    0.8521382213
```

## เป้าหมาย

ให้ rhythm probabilities ที่ส่งเข้า Fusion ตรงกับ corrected experiment

## วิธีแก้

1. เปลี่ยน calibration artifact ให้มี:
   - method
   - fit split
   - class order
   - temperatures ราย class
   - source checkpoint checksum
2. Validate:
   - มีครบ 4 ค่า
   - ทุกค่า finite
   - ทุกค่ามากกว่า 0
   - class order ตรง contract
3. คำนวณ:

   ```text
   calibrated_logits[c] = logits[c] / temperature[c]
   probabilities[c] = sigmoid(calibrated_logits[c])
   ```

4. เพิ่ม unit test เปรียบเทียบกับค่าที่คำนวณใน Notebook
5. รัน regression fixtures

## Acceptance criteria

- Backend probability ตรงกับ reference calculation ภายใน tolerance เช่น `1e-6`
- ลำดับ PVC/PAC ไม่สลับ
- Artifact ระบุว่า temperature fit จาก validation เท่านั้น
- ไม่เปลี่ยน Fusion checkpoint ในรอบนี้

## Rollback

คืน scalar calibration artifact และ code path เดิม

---

# รอบที่ 4 — Post-fusion Calibration

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — Notebook 15 artifact, fail-fast/startup validation, audit persistence และ regression tests เสร็จแล้ว; ยังไม่ deploy/migrate GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round4_post_fusion_calibration.md`

## ปัญหา

Notebook 15 ใช้ per-class temperature หลัง Fusion แต่ Backend ใช้ `sigmoid(fusion_logits)` ทันที

## Temperature values

```text
Normal: 1.2175499201
AF:     1.3190358877
PVC:    1.3979216814
PAC:    1.7816432714
```

## เป้าหมาย

ให้ final probabilities ตรงกับ Notebook 15

## วิธีแก้

1. นำ artifact จาก:

   ```text
   experiments/phase2e_post_fusion_calibration/calibration/fusion_temperature.json
   ```

2. บรรจุใน deployment package
3. ตรวจว่า `source_fusion_checkpoint` hash ตรง corrected Fusion checkpoint
4. คำนวณ:

   ```text
   final_probability[c] = sigmoid(fusion_logits[c] / fusion_temperature[c])
   ```

5. เก็บทั้ง raw Fusion logits และ calibrated final probabilities เพื่อ audit
6. เพิ่ม fallback ที่ fail closed: หาก artifact ผิดรูปแบบ ให้ inference ล้มเหลวอย่างชัดเจน แทนการใช้ค่าที่ไม่ทราบที่มาเงียบ ๆ

## Reference metrics

จาก Notebook 15:

```text
Test ECE mean before: 0.0249789095
Test ECE mean after:  0.0142900499
Test Brier mean before: 0.0341399682
Test Brier mean after:  0.0318041707
```

## Acceptance criteria

- Reference fixture probability ตรง Notebook ภายใน tolerance
- Probability ทุกค่าอยู่ใน `[0,1]`
- Calibration artifact checksum ถูกบันทึก
- Dashboard/API ยังคงได้รับ field เดิม
- F1 ที่ threshold 0.5 ไม่ควรถูกอ้างว่าเพิ่มจาก calibration เพราะ Notebook แสดงว่า F1 คงเดิม

## Rollback

ปิด post-fusion calibration และคืน code path ที่ใช้ sigmoid โดยตรง

---

# รอบที่ 5 — Align Clinical Safety Gate กับ Notebook 17

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — 4-gate contract, uncertainty warning, structured audit, scale limitation และ regression tests เสร็จแล้ว; ยังไม่ deploy/migrate GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round5_notebook17_safety_gate.md`

## ปัญหา

Notebook 17 ตรวจ 4 deterministic gates และระบุว่า AI uncertainty ไม่ใช่ refusal gate แต่ Backend ใช้ uncertainty สูงกว่า `0.90` เป็นเหตุผล REFUSED อีกทั้ง audit text ระบุ threshold `<0.65` ซึ่งไม่ตรงกับเงื่อนไขจริง

## Safety contract จาก Notebook 17

```text
Flatline std minimum:      0.05
Mobile SQI minimum:        0.60
Minimum beat count:        3
Morphology stability min:  0.35
AI uncertainty refusal:    false
```

## ผล engineering validation

```text
Flatline detection:       120/120 = 100.0%
Severe-noise rejection:   236/250 = 94.4%
False rejection (clean):    0/250 = 0.0%
```

ต้องอธิบายว่าผลข้างต้นมาจาก simulated-signal functional verification ไม่ใช่ clinical validation

## วิธีแก้ที่แนะนำ

1. สร้าง safety configuration artifact แยกจาก source code
2. ใช้ 4 deterministic gates เป็นเหตุผล REFUSED
3. เก็บ uncertainty เป็น indicator/warning เท่านั้น
4. แสดงข้อความ เช่น:

   ```text
   High model uncertainty — interpret with caution
   ```

5. ทำ audit threshold และเงื่อนไขจริงให้ตรงกัน
6. ระบุ gate version ในผลทุก session
7. รัน equivalent Backend automated tests ที่ใช้ thresholds เดียวกับ Notebook 17 หลังเปลี่ยนกฎ โดยไม่แก้หรือ rerun research notebook เพื่อสร้างผลวิจัยใหม่

## สิ่งที่ต้องทบทวนเพิ่มเติม

Threshold flatline ใช้ `std(raw_signal) < 0.05` ซึ่งขึ้นกับหน่วยของ raw signal ต้องยืนยันว่า input จาก Movesense ใช้ scale เดียวกับที่ validation จำลอง หาก scale ไม่ตรง ต้องกำหนดหน่วยหรือปรับ threshold ก่อนอ้างผล

## Acceptance criteria

- 4 deterministic gates ให้ผลตรง Notebook 17
- Uncertainty สูงไม่ทำให้ REFUSED แต่สร้าง warning
- Audit threshold ตรงกับ condition จริง
- Refusal reason ระบุ gate ที่ล้มเหลวทุกตัว
- ไม่ใช้คำว่า clinical validation
- ไม่ fit หรือ optimize safety threshold ใหม่จาก test data

## Rollback

คืน safety rule รุ่นก่อนผ่าน config version โดยไม่แก้ข้อมูล session เก่า

---

# รอบที่ 6 — End-to-End AI Contract Regression

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — ทดสอบ actual FastAPI routes และ AI pipeline ตั้งแต่ upload ถึง analysis/signal/beats API, ตรวจ DB/audit/consumer contract และทำซ้ำ 2 รอบได้ผลตรงกันที่ทศนิยม 8 ตำแหน่งแล้ว; ยังไม่ deploy/migrate GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round6_e2e_contract.md`

## เป้าหมาย

ยืนยันว่ารอบ 1–5 ทำงานร่วมกันครบก่อนพิจารณา preprocessing

รอบนี้เป็น integration checkpoint ครั้งที่หนึ่ง หลังจบรอบ 7 ต้องรัน test suite ชุดเดียวกันซ้ำเพื่อแยกผลของ preprocessing ออกจาก class/checkpoint/calibration/safety changes

## Contract ที่ต้องตรวจ

```text
Input raw ECG
→ Rhythm logits [N, AF, PVC, PAC]
→ Per-class rhythm calibration
→ Morphology per-beat [P, QRS, T]
→ 16-D morphology features
→ 20-D fusion vector
→ Corrected Fusion logits [N, AF, PVC, PAC]
→ Post-fusion calibration
→ Final probabilities
→ Primary label / indicators
→ Deterministic safety decision
→ Stored session result
→ API response
```

## Tests

1. Unit tests:
   - class order
   - calibration formula
   - feature order
   - probability bounds
   - safety rules
2. Model loading tests:
   - checkpoint checksum
   - strict load
   - eval mode
3. Integration tests:
   - upload fixture
   - background inference
   - query analysis
   - query signal/beats
4. Regression report:
   - before/after probabilities
   - before/after label
   - before/after refusal
   - model/config hashes

## Acceptance criteria

- Fixture ทุกตัวผ่านตั้งแต่ input ถึง API
- ไม่มี class-order mismatch
- ไม่มี NaN/Infinity
- API schema ไม่ทำให้ App/Dashboard รุ่นเดิมพัง
- ผล reproducible ภายใน tolerance
- มี machine-readable regression report

---

# รอบที่ 7 — Align Preprocessing Contract

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — freeze `smartheart-preprocessing-v1.0.0`, เปลี่ยนเป็น per-window normalization, เก็บ partial final window, บังคับ float32/finite/tensor contract และรัน Round 6 E2E comparison ซ้ำแล้ว; model/calibration/API artifacts ไม่เปลี่ยนและยังไม่ deploy GCP รายละเอียดอยู่ที่ `smart-heart-backend/tests/baselines/ai_round7_preprocessing_contract.md`

## สถานะปัจจุบัน

### ภาพ AI Integration

```text
Bandpass 0.5–40 → Resample 100 Hz → Z-score per 10s window
```

### Training `ECGDataset`

```text
Slice 10s → linear interpolation → Z-score per window
```

แม้ config ระบุ bandpass `[0.5,45.0]` แต่ dataset code ไม่ได้เรียก filter จริง

### Backend

```text
NaN handling → polyphase resample → 0.5–40 filter
→ outlier clipping → Z-score ทั้ง session → split 10s
```

## เป้าหมาย

Freeze preprocessing contract สำหรับ Backend ให้ตรงกับ input contract ที่ออกแบบไว้มากที่สุด โดยไม่แก้ training dataset, ไม่ retrain model และไม่สร้าง research metrics ใหม่

## Contract ที่เสนอสำหรับ production

```text
NaN handling
→ Resample to 100 Hz with polyphase
→ Bandpass 0.5–40 Hz
→ Split into 10-second windows
→ Outlier handling ตามกฎที่ freeze
→ Z-score per window
→ Tensor shape (1, 1, 1000)
```

## เหตุผลที่ต้องทำเป็นรอบหลัง

การเปลี่ยน preprocessing เปลี่ยน distribution ของ model input และอาจเปลี่ยนผลทุก fixture จึงห้ามรวมกับ class-order/checkpoint/calibration fixes

## ขั้นตอน

1. สร้าง Backend preprocessing spec พร้อม version
2. Freeze ลำดับการทำงาน, sampling rate, filter range, window size, padding, clipping และ normalization rule
3. ทำ preprocessing ต่อ 10-second window ตาม contract ที่ตกลง โดยคง model weights เดิม
4. เก็บ before/after intermediate statistics และ probabilities ของ regression fixtures
5. ตรวจว่า signal ทุก window มี shape 1,000 จุด, finite values และ dtype ที่ถูกต้อง
6. ตรวจว่า preprocessing ไม่ถูกเรียกซ้ำระหว่าง service layers
7. อัปเดตแผนภาพและคำอธิบาย Backend ให้ตรงกับ implementation จริง
8. ไม่ใช้ผล regression เพื่อ optimize preprocessing parameters จาก test labels

## Acceptance criteria

- Backend preprocessing มี version และ contract เพียงชุดเดียว
- ค่า mean/std, length, dtype และ finite check ของทุก window ผ่าน contract
- ไม่มี filter/resample/normalization ซ้ำ
- Model/checkpoint/calibration artifacts ไม่เปลี่ยนในรอบนี้
- Regression report ระบุผลต่างจาก baseline โดยไม่เรียกว่า model performance evaluation
- App/API contract ไม่เปลี่ยน

## จุดหยุด

หาก regression fixtures เปลี่ยน label/refusal จำนวนมาก, เกิด NaN/Infinity หรือ output ไม่สมเหตุสมผล ให้หยุดและ rollback preprocessing รอบนี้ ห้ามแก้ด้วยการ retrain หรือ tune จาก test set ภายใต้แผนปัจจุบัน

---

# รอบที่ 8 — Decision Contract: Single-label หรือ Multi-label

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — เลือกและ implement แบบ `single_primary_argmax_with_probability_indicators` ครบใน Backend, App และ Dashboard แล้ว โดยยัง **ไม่ deploy และยังไม่ migrate บน GCP** รายละเอียดหลักฐานอยู่ที่ `smart-heart-backend/tests/baselines/ai_round8_decision_contract.md`

## 8.1 ข้อสรุปที่ใช้จริง

ระบบ prototype ใช้ผลตัดสินหลักแบบ **single-label** และแสดง probability ทั้ง 4 classes เป็นข้อมูลประกอบ:

```text
Primary label = argmax(session mean post-fusion calibrated probabilities)
Probability indicators = Normal, AF, PVC, PAC
Class order / tie-break order = [Normal, AF, PVC, PAC]
```

- ผลหลักมีเพียง 1 class: `Normal`, `AF`, `PVC` หรือ `PAC`
- probability ทั้ง 4 ค่าไม่ใช่ predicted labels เพิ่มเติม และไม่ใช่คำเตือนทางคลินิก
- ไม่มี secondary probability threshold
- ไม่มี secondary probability alert
- ไม่มี multi-label decision ใน production contract
- threshold `0.5` ที่อยู่ใน research notebook คงไว้เฉพาะการทดลอง/ประเมินโมเดล ไม่ถูกนำมาใช้เป็น clinical หรือ product alert threshold
- ถ้าค่าสูงสุดเท่ากัน ให้ตัดสินตาม class order ที่ตรึงไว้ เพื่อให้ผลทำซ้ำได้

ชื่อที่ควรใช้ในเอกสารและภาพระบบคือ:

```text
Primary Label & Class Probability Indicators
```

ไม่ควรเรียกขั้นผลลัพธ์สุดท้ายว่า `Multi-label Decision`

## 8.2 Probability source ที่เป็น authoritative

ทุก consumer ต้องใช้แหล่งเดียวกัน:

```text
session_mean_post_fusion_calibrated_probabilities
```

กล่าวคือ นำ post-fusion calibrated probability ของทุกหน้าต่างที่ valid มาเฉลี่ยระดับ session แล้วจึงหา primary label ห้ามใช้ probability ของหน้าต่างแรกหรือ output คนละ stage มาตัดสิน/แสดงแทน

## 8.3 ความสัมพันธ์กับ Clinical Safety Gate

Safety Gate มี 4 ส่วนตามรอบที่ 5:

1. Flatline gate
2. Mobile SQI gate
3. Beats-count gate
4. Stability gate

Uncertainty/entropy เป็นคำเตือนประกอบ ไม่ใช่ gate ลำดับที่ 5

### เมื่อ Safety Gate ผ่าน (`PASSED`)

- `result_valid = true`
- แสดง `display_primary_label`
- แสดง probability ทั้ง 4 classes แก่ผู้ใช้ที่มีสิทธิ์
- แสดงกราฟ raw ECG ตามสิทธิ์เดิม

### เมื่อ Safety Gate ไม่ผ่าน (`REFUSED`)

- `result_valid = false`
- `display_primary_label = null`
- ค่า `final_label` และ `risk_level` ที่บันทึกเป็น `Unknown`
- ห้ามแสดงผล AI ที่ไม่ valid เสมือนเป็นผลวินิจฉัย
- ผู้ป่วย/ผู้ดูแล: ไม่เห็น probabilities, window AI details หรือ late-fusion audit
- แพทย์: ดู probabilities และรายละเอียด AI เพื่อ audit ได้ แต่ยังต้องเห็นชัดว่า result invalid และไม่มี display primary label
- ผู้ใช้ที่มีสิทธิ์ทุก role ยังดูกราฟ raw ECG ได้ เพราะการปฏิเสธผล AI ไม่ได้หมายถึงซ่อนสัญญาณต้นฉบับ

## 8.4 Contract artifact และ API

Decision contract ถูกตรึงไว้ที่:

```text
smart-heart-backend/smartheart_hybrid_engine_v1/decision/decision_contract.json
version: smartheart-decision-v1.0.0
sha256: d60deb3fa849f1e0da96758abdc6218413fa2d57e7df58f3ec62088946942cb2
```

API ส่ง decision metadata อย่างน้อยดังนี้:

- `contract_version`
- `artifact_sha256`
- `decision_mode`
- `probability_source`
- `result_valid`
- `display_primary_label`
- `secondary_alerts`
- `secondary_probability_thresholds_enabled`
- `multi_label_decision_enabled`
- `probabilities_visibility`
- `raw_ecg_available_to_authorized_viewers`

`summary` ต้องมี `result_valid` และ `display_primary_label`; ส่วน `probabilities` ต้อง nullable เพื่อรองรับการปกปิดตาม role เมื่อผลถูก REFUSED

## 8.5 Database audit และ migration

เพิ่ม nullable audit fields โดยไม่เปลี่ยนความหมายเดิมของ `SessionResult.final_label`:

- `decision_contract_version`
- `decision_mode`
- `decision_artifact_sha256`
- `secondary_alerts_json`

Migration อยู่ที่:

```text
smart-heart-backend/migrations/20260802_add_decision_contract_audit.sql
```

ก่อน deploy ให้สำรองและตรวจสอบฐานข้อมูล แล้วรัน migration ตามลำดับนี้ก่อนเปิด API container รุ่นใหม่:

1. `20260802_add_fusion_calibration_audit.sql`
2. `20260802_add_safety_gate_audit.sql`
3. `20260802_add_decision_contract_audit.sql`

## 8.6 ส่วนที่แก้แล้ว

- Backend: decision service/artifact, inference result, analysis response, schemas, persistence และ session-average probability source
- App: อ่าน decision contract และแสดง `AI Result Unavailable` เมื่อ REFUSED โดยยังแสดง raw ECG
- Dashboard: แสดง Safety Gate 4 ส่วน, เคารพ role visibility และให้แพทย์ดู advanced audit ได้
- Regression fixtures/tests: ครอบคลุม PASSED/REFUSED, role visibility, no-threshold/no-secondary-alert และ consistency ของ primary label กับ session probability

## 8.7 ผลตรวจสอบล่าสุด

- Round 8 tests: **19/19 PASS**
- Focused Round 5–8 tests: **30/30 PASS**
- Full backend suite: **94/94 PASS**
- Python compile: **PASS**
- Dashboard production build: **PASS**
- Dart analysis: รายงาน `No issues found`; process code ได้รับผลจากข้อจำกัดการเขียน telemetry นอก workspace ไม่ใช่ source-code error
- Round 8 report SHA-256: `EA8C2AA2FF88ADFCDC47F7D5D77DC4104EB22A2586C7209985D397D454991891`

## 8.8 Acceptance criteria — สำเร็จแล้วใน local

- [x] Primary label มาจากค่าเฉลี่ย post-fusion calibrated probabilities ทั้ง session
- [x] ตรึง class/tie-break order เป็น `[Normal, AF, PVC, PAC]`
- [x] probability ทั้ง 4 แสดงเป็น indicators ไม่ใช่ secondary labels
- [x] ไม่มี threshold หรือ secondary alert ที่ไม่มีหลักฐานรองรับ
- [x] REFUSED ไม่แสดงผล AI ที่ไม่ valid แต่ยังดู raw ECG ได้ตามสิทธิ์
- [x] แพทย์เข้าถึงข้อมูล AI audit ได้โดยไม่เปลี่ยนผล REFUSED ให้เป็น valid
- [x] API และ Database เก็บ decision contract version/hash สำหรับ traceability
- [x] App, Dashboard และ Backend ใช้ความหมายเดียวกัน
- [ ] รัน migrations และ smoke test บน GCP — ทำในรอบ deploy หลังได้รับอนุญาตเท่านั้น

---

# รอบที่ 9 — Alerts และ Processing Status

> สถานะปัจจุบัน: **PASS (Local, 2026-08-02)** — implement processing lifecycle และ in-app attention alert ครบใน Backend, App และ Dashboard แล้ว โดยยัง **ไม่ deploy และยังไม่ migrate บน GCP** หลักฐานอยู่ที่ `smart-heart-backend/tests/baselines/ai_round9_alert_processing_status.md`

## 9.1 ขอบเขตและคำจำกัดความ

รอบนี้เพิ่ม **operational prototype alert** เพื่อชวนผู้มีสิทธิ์กลับมาตรวจ ECG session ที่มีผล valid และ risk สูง ไม่ใช่ secondary probability alert ของรอบ 8 และไม่ใช่:

- การวินิจฉัยโรค
- ระบบฉุกเฉินหรือการเรียกรถพยาบาล
- push notification ที่รับประกันการส่งถึงผู้ใช้
- alert ที่สร้างจาก probability threshold เช่น `0.5`

ระบบใช้ polling เดิม จึงเรียกว่า `in_app_polling` และข้อความทุก consumer ต้องมีความหมายว่า `Requires attention / ควรให้ผู้มีสิทธิ์ตรวจสอบเพิ่มเติม`

## 9.2 Versioned contract

Contract ถูกตรึงไว้ที่:

```text
smart-heart-backend/smartheart_hybrid_engine_v1/operational/alert_processing_contract.json
version: smartheart-alert-processing-v1.0.0
sha256: a185490c12602510fbdbdb37046fb609524e2d2e2b446c153164b983a6acfd80
```

Backend strict-load contract และบันทึก version/hash ลง Alert เพื่อ traceability หาก semantics สำคัญถูกเปลี่ยนโดยไม่เพิ่ม version การตรวจสอบต้อง fail

## 9.3 Processing status contract

สถานะ authoritative อยู่ที่ `EcgSession.status` และต้องไม่ถูกทับด้วย AI label:

```text
uploaded → processing → completed
                      → refused
                      → failed
```

ความหมาย:

- `uploaded`: เก็บ ECG สำเร็จและเข้าคิวแล้ว
- `processing`: AI pipeline กำลังทำงาน
- `completed`: pipeline จบและ Safety Gate ผ่าน
- `refused`: pipeline จบ แต่ Safety Gate ไม่ยอมรับผล AI; ให้บันทึกใหม่ได้
- `failed`: pipeline ทำงานไม่สำเร็จ; ให้ retry หรือตรวจระบบ

Terminal states คือ `completed`, `refused`, `failed`; retryable terminal states คือ `refused`, `failed`

เพิ่ม metadata:

- `status_message`: ข้อความที่ปลอดภัยสำหรับผู้ใช้ ไม่เผย traceback/path/secret
- `status_updated_at`
- `processing_started_at`
- `processing_finished_at`

เพิ่ม polling endpoint ที่ใช้ได้ก่อน SessionResult เกิด:

```http
GET /v1/sessions/{session_id}/status
```

response ระบุ `status`, `message`, timestamps, `terminal`, `retryable` และ `stalled` พร้อมบังคับ permission ระดับ session โดย `processing` ที่ไม่มี update เกิน 15 นาทีจะถูกทำเครื่องหมาย `stalled=true` เพื่อให้ตรวจสอบได้โดยไม่เปลี่ยนเป็น failed อัตโนมัติ

`GET /v1/sessions` แยก field ชัดเจน:

- `status` = processing lifecycle เท่านั้น
- `ai_label` = primary AI label เมื่อ completed
- `requires_attention` = มี open operational alert หรือไม่

## 9.4 Alert trigger ที่ใช้จริง

สร้าง `high_risk_attention` เมื่อครบทุกเงื่อนไขเท่านั้น:

```text
session.status == completed
AND safety_decision == PASSED
AND risk_level == High
```

- ไม่ใช้ class probability หรือ threshold เพิ่มเติม
- `Moderate` และ `Low` ไม่สร้าง alert นี้
- `REFUSED` ไม่สร้าง high-risk alert แม้ retained doctor-audit probabilities จะสูง
- `FAILED` ไม่สร้าง high-risk alert เพราะไม่มี valid assessment
- alert source คือ `clinical_safety_gate`

Idempotency key:

```text
{session_id}:high_risk_attention:v1
```

Database บังคับ unique key ดังนั้น background retry/replay สร้างได้สูงสุดหนึ่ง record ต่อ session และ contract version

## 9.5 Alert visibility และข้อความ

ผู้ที่ดู alert ได้:

- ผู้ป่วยเจ้าของ session
- แพทย์ที่มี active `AccessPermission`
- ผู้ดูแลที่มี active `AccessPermission`

ผู้ใช้ที่ไม่ได้รับสิทธิ์ต้องไม่เห็นแม้แต่การมีอยู่ของ alert เพิ่ม endpoint:

```http
GET /v1/alerts?open_only=true
```

ข้อความมาตรฐาน:

```text
ECG session requires attention
A valid ECG assessment was categorized as high risk.
Please have an authorized clinician review the ECG and assessment.
```

ต้องแสดง disclaimer ว่าเป็น in-app review notice ไม่ใช่ diagnosis หรือ emergency notification

## 9.6 พฤติกรรม App และ Dashboard

### Patient App

- polling ยอมรับ `completed`, `refused`, `failed` เป็น terminal states
- เมื่อมี `attention_alert` และผล valid ให้แสดงกล่องเตือนใน Session Summary
- REFUSED แสดง `AI Result Unavailable` ตามรอบ 8 และไม่แสดง high-risk alert
- ไม่มีการอ้างว่าแจ้งแพทย์หรือหน่วยฉุกเฉินแล้ว

### Doctor/Caregiver Dashboard

- Patient directory และ session history แยก lifecycle status ออกจาก AI label
- session ที่มี open alert แสดง `Requires attention`
- Session Detail แสดง title/message/disclaimer ของ alert
- polling รายชื่อเดิมทุก 10 วินาทียังใช้ได้ ไม่เพิ่ม WebSocket/Firebase
- permission ของ alert ใช้ ownership/sharing rule เดียวกับ session

## 9.7 Database และ migration

Migration อยู่ที่:

```text
smart-heart-backend/migrations/20260802_add_alert_processing_contract.sql
```

เพิ่ม session status metadata และขยายตาราง `alerts` ด้วย:

- `alert_key` (unique)
- `severity`, `title`, `message`, `status`, `source`
- `contract_version`, `contract_artifact_sha256`
- `acknowledged_at`, `acknowledged_by_user_id` สำหรับรอบต่อไป

Migration รองรับ legacy alerts โดย backfill ค่า audit ก่อนตั้ง NOT NULL และสร้าง index สำหรับ query ตาม user/status/time

ลำดับ migration ก่อน deploy:

1. `20260802_add_fusion_calibration_audit.sql`
2. `20260802_add_safety_gate_audit.sql`
3. `20260802_add_decision_contract_audit.sql`
4. `20260802_add_alert_processing_contract.sql`

ต้อง backup/verify database ก่อน และรัน migration ก่อนเปิด API container รุ่นใหม่

## 9.8 ผลตรวจสอบล่าสุด

- Round 9 service/API contract tests: **9/9 PASS**
- Full backend suite Round 0–9: **103/103 PASS**
- Python compile: **PASS**
- Dashboard production build: **PASS**
- Flutter analyze เฉพาะ 6 ไฟล์ ECG contract ที่แก้: **No issues found** (รันนอก filesystem sandbox เพื่อให้ Flutter เขียน tool cache/telemetry ได้)

## 9.9 Acceptance criteria — สำเร็จแล้วใน local

- [x] status lifecycle แยกจาก AI label
- [x] มี poll-safe status endpoint ก่อน analysis result พร้อมใช้
- [x] refused/failed มีข้อความอธิบายที่ไม่เปิดเผย internal error
- [x] processing ที่ไม่ update เกิน 15 นาทีถูกระบุว่า stalled เพื่อการตรวจสอบ
- [x] สร้าง alert เฉพาะ valid High-risk Safety Gate result
- [x] REFUSED/FAILED/Moderate/Low ไม่สร้าง high-risk alert
- [x] retry/replay ไม่สร้าง alert ซ้ำ
- [x] permission ป้องกัน alert ของผู้ป่วยที่ไม่ได้แชร์
- [x] App และ Dashboard แสดง review notice โดยไม่อ้าง diagnosis/emergency delivery
- [x] contract version/hash และ migration พร้อม
- [x] Flutter/Dart analyze ผ่านโดยไม่มี source diagnostics
- [ ] รัน migration และ smoke test บน GCP — ทำในรอบ deploy หลังได้รับอนุญาตเท่านั้น

---

# รอบที่ 10 — Staging และ Controlled Production Deployment

> สถานะปัจจุบัน: **LOCAL RELEASE CANDIDATE READY / PRODUCTION NOT STARTED (2026-08-02)** — clean release commits และ final manifest ถูกสร้างในเครื่องแล้ว แต่ยังไม่แตะ GCP เพราะเครื่อง local ไม่มี `gcloud` CLI และการ push ไป `https://github.com/tathana/smartheart-care-project.git` รอการอนุมัติปลายทางอย่างชัดเจน รายละเอียดอยู่ที่ `smart-heart-backend/deployment/PRODUCTION_RUNBOOK.md`

## 10.1 หลักการ deploy

- Deploy เฉพาะ immutable commit SHA และ image reference ที่บันทึกใน release manifest
- ห้าม deploy จาก dirty working tree หรือ branch tip ที่ไม่ระบุ SHA
- ห้ามใช้ `latest` สำหรับ TimescaleDB/Nginx/API release
- secrets อยู่ใน server `.env` เท่านั้น ห้าม commit หรือพิมพ์ลง log/manifest
- backup + checksum verification ต้องเกิดใหม่ก่อน migrationทุกครั้ง
- migration ต้องรันก่อน API รุ่นใหม่
- สลับเฉพาะ API/Nginx; ห้าม recreate DB โดยไม่จำเป็น
- ห้ามใช้ `docker compose down -v` หรือคำสั่งที่ลบ database volume
- production smoke test ไม่ผ่านให้ rollback image/source ทันที

## 10.2 Deployment configuration

`docker-compose.prod.yml` เปลี่ยนเป็น fail-closed:

- database credentials ต้องมาจาก environment
- `TIMESCALE_IMAGE`, `NGINX_IMAGE`, `SMARTHEART_API_IMAGE` ต้องระบุชัด
- default `ENABLE_LLM_EXPLANATION=false`
- ไม่มี plaintext production password ใน compose
- database healthcheck ใช้ container environment

ตัวอย่างที่ไม่มี secret จริงอยู่ใน `smart-heart-backend/production.env.example`

## 10.3 Release manifest

ใช้ `deployment/release_manifest.template.json` และ `deployment/new_release_manifest.ps1` หลังสร้าง clean commit ตัว generator ต้อง fail เมื่อ worktree ไม่ clean และบันทึก:

- release/source/previous commit, branch และ UTC timestamp
- migration order
- SHA-256 ของ model/calibration/preprocessing/safety/decision/alert artifacts
- ผล Backend, Dashboard และ Flutter verification

final manifest เป็น environment-specific evidence เก็บใน ignored `smart-heart-backend/release-manifests/` และสำรองแยกจาก Git

## 10.4 Server tooling

- `preflight_server.sh`: exact HEAD, clean tree, `.env`, Dashboard build, compose และ current containers
- `backup_production.sh`: PostgreSQL dump + config + commit + container inspect และ SHA-256 verification
- `migrate_production.sh`: migration 4 ไฟล์ตามลำดับด้วย `ON_ERROR_STOP=1`
- `smoke_production.sh`: public endpoint, DB/API health และ Backend import
- `PRODUCTION_RUNBOOK.md`: build, controlled switch, manual smoke, rollback และ completion record

ทุก shell script ใช้ `set -euo pipefail`; preflight รองรับทั้ง Compose plugin และ legacy `docker-compose`

## 10.5 Local release gates

- Backend Round 0–9: **103/103 PASS**
- Python compile/import: **PASS**
- Dashboard production build: **PASS**
- Flutter analyze เฉพาะ 6 ไฟล์ที่เกี่ยวข้อง: **No issues found**
- Docker Compose production config ด้วย placeholder secrets/images: **PASS**
- Release manifest dirty-tree fail-closed gate: **PASS**
- Bash script syntax ผ่าน Git Bash: **PASS**
- `git diff --check`: **PASS**

## 10.6 Production sequence

1. Review และสร้าง clean release commit
2. Push release branch/commit โดยไม่ force push
3. สร้าง final manifest โดยใช้ current production commit เป็น `previous_commit`
4. Server fetch และ checkout exact release commit แบบ detached
5. รัน read-only preflight
6. ตั้ง `.env` ด้วย secret เดิมและ exact current/tested image refs
7. สร้าง backup ใหม่ ตรวจ checksum และเก็บสำเนานอก VM
8. Build Dashboard/API โดยยังไม่สลับ running container
9. รัน migrations ทั้ง 4 ไฟล์
10. สลับ API แล้ว Nginx ด้วย `up -d --no-deps`
11. รัน automated smoke test
12. รัน authenticated/manual smoke matrix
13. บันทึก completion record หรือ rollback

## 10.7 Smoke matrix

- Login Patient, Doctor และ Caregiver
- Existing session ยังอ่านได้
- Upload fixture ใหม่และ status `uploaded → processing → terminal`
- Normal, PAC, PVC และ REFUSED fixtures
- class order `[Normal, AF, PVC, PAC]`
- Decision/Safety/Alert contract version และ hash
- signal, beats, analysis, status และ alerts endpoints
- valid High-risk สร้าง alert เดียว; REFUSED ไม่สร้าง alert และ raw ECG ยังดูได้
- permission allow/deny ทั้งสาม role
- ไม่มี NaN/Infinity หรือ strict-load failure ใน logs

## 10.8 Rollback triggers

Rollback เมื่อ DB/API unhealthy, migration/schema ผิด, strict-load ไม่ผ่าน, API schema แตก, NaN/Infinity, PVC/PAC สลับ, processing ล้มเหลวซ้ำ, alert ผิด trigger/ซ้ำ หรือ permission รั่ว

Rollback ใช้ previous immutable API image/commit และ restart เฉพาะ API/Nginx โดยคง additive DB columns ไว้ Restore dump เฉพาะเมื่อยืนยัน data/schema corruption และได้รับอนุญาตชัดเจน

## 10.9 Acceptance status

- [x] Local code/test/build/analyze gates ผ่าน
- [x] Compose ไม่มี hard-coded secret และไม่ใช้ implicit latest
- [x] Manifest generator + artifact checksums พร้อม
- [x] Backup/migration/smoke/rollback runbook พร้อม
- [x] Clean release commit สร้างแล้วบน `codex/ai-alignment`
- [ ] Push exact SHA ไป remote
- [x] Final manifest ระบุ release/previous commit จริงและเก็บในเครื่อง
- [ ] Fresh production backup + external copy verified
- [ ] Production migrations applied
- [ ] API/Nginx switched to release image
- [ ] Automated + authenticated smoke matrix ผ่าน
- [ ] Completion record บันทึกครบ

---

## 5. Release Manifest ที่ควรมี

ตัวอย่างข้อมูลที่ต้องบันทึกทุก AI release:

```json
{
  "release": "hybrid_v2_aligned",
  "git_commit": "<commit-sha>",
  "class_order": ["Normal", "AF", "PVC", "PAC"],
  "rhythm_checkpoint_sha256": "9b8205...",
  "fusion_checkpoint_sha256": "1fb51a...",
  "rhythm_calibration_sha256": "<sha256>",
  "fusion_calibration_sha256": "<sha256>",
  "preprocessing_version": "<version>",
  "safety_gate_version": "<version>",
  "decision_contract": "primary_label_plus_probabilities",
  "evaluation_protocol": "corrected_holdout",
  "clinical_validation": false
}
```

### งานที่อยู่นอกขอบเขตของ Release นี้

```text
- Rebuild morphology prediction CSV files
- Rebuild corrected Fusion train/validation/test datasets
- Retrain Rhythm, Morphology หรือ Fusion models
- Refit Rhythm/Fusion calibration temperatures
- Tune thresholds จาก validation/test labels
- แก้ research notebooks เพื่อสร้าง metrics ชุดใหม่
- อ้าง Backend regression ว่าเป็น clinical/model performance validation
```

---

## 6. Definition of Done

ระบบ AI จะถือว่า aligned กับงานทดลองและเอกสารเมื่อ:

- [ ] Class order เป็น `Normal, AF, PVC, PAC` ตลอด pipeline
- [ ] Backend ใช้ corrected Fusion checkpoint hash `1FB51...`
- [ ] Rhythm ใช้ per-class calibration จาก Notebook 14
- [ ] Fusion ใช้ post-fusion calibration จาก Notebook 15
- [ ] 20-D feature order ตรง schema และมี automated test
- [ ] Safety Gate ใน Backend ใช้ contract/thresholds ที่ freeze จาก Notebook 17 และผ่าน equivalent automated tests
- [ ] Uncertainty มีบทบาทตรงกันใน code, diagram และรายงาน
- [ ] Backend preprocessing contract ถูก freeze, versioned และทดสอบด้วย regression fixtures
- [ ] Decision contract ระบุชัดว่า single-primary หรือ multi-label
- [ ] Model/config checksums ถูกบันทึกใน release manifest
- [ ] End-to-end regression ผ่าน
- [ ] App และ Dashboard รุ่นเดิมยังอ่าน API response ได้
- [ ] มี staging evidence และ rollback procedure
- [ ] เอกสารระบุว่าเป็น prototype/engineering validation ไม่ใช่ clinical validation
- [ ] ไม่มี dataset rebuild, retraining, calibration fitting หรือ research metric optimization เกิดขึ้นใน release นี้
- [ ] Known limitation ของ AF2017 morphology lineage ถูกบันทึกโดยไม่อ้างว่าแก้แล้ว

---

## 7. ลำดับที่แนะนำให้เริ่มจริง

ให้เริ่มเฉพาะชุดนี้ก่อน:

```text
รอบ 0: Freeze baseline
รอบ 1: แก้ PVC/PAC class order
รอบ 2: Corrected Fusion checkpoint
รอบ 3: Per-class Rhythm calibration
รอบ 4: Post-fusion calibration
รอบ 5: Safety Gate alignment
รอบ 6: End-to-end regression
```

เมื่อรอบ 0–6 ผ่านแล้วจึงตัดสินใจเรื่อง preprocessing, multi-label และ alert เพื่อไม่ให้ผลเปลี่ยนหลายแกนพร้อมกัน

เมื่ออนุมัติรอบ 7 แล้ว ต้องรัน End-to-End regression เดิมซ้ำก่อนเข้าสู่รอบ 8–10

---

## 8. Change Log Template ต่อรอบ

ใช้ template นี้ทุกครั้ง:

```markdown
### Round X — <ชื่อรอบ>

- Date:
- Branch:
- Commit before:
- Commit after:
- Files changed:
- Model checksum before:
- Model checksum after:
- Config checksum before:
- Config checksum after:
- Tests executed:
- Test results:
- Regression differences:
- Known limitations:
- Decision: PASS / FAIL / ROLLBACK
- Reviewer:
```
