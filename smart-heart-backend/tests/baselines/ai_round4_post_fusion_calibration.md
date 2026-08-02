# AI Integration Round 4 — Post-fusion Calibration

สถานะ: **PASS (local only, ยังไม่ได้ deploy/migrate GCP)**

## วัตถุประสงค์

นำ per-class post-fusion temperature scaling จาก Notebook 15 มาใช้หลัง Corrected
Fusion MLP และก่อนบันทึก/ส่ง final probabilities ให้ API และ Dashboard

Round 3 ใช้:

```text
final_probability = sigmoid(raw_fusion_logit)
```

Round 4 ใช้:

```text
calibrated_fusion_logit[c] = raw_fusion_logit[c] / fusion_temperature[c]
final_probability[c] = sigmoid(calibrated_fusion_logit[c])
```

## Calibration contract

Class order:

```text
[Normal, AF, PVC, PAC]
```

| Class | Temperature |
|---|---:|
| Normal | `1.2175499200820923` |
| AF | `1.3190358877182007` |
| PVC | `1.3979216814041138` |
| PAC | `1.781643271446228` |

Reference vector test สำหรับ logits `[-2, -1, 1, 2]`:

```text
calibrated logits:
[-1.642643120427581, -0.7581294863249698, 0.7153476573849048, 1.1225591744729704]

final probabilities:
[0.1621057335282855, 0.31905251266520157, 0.6715817180123478, 0.754463108421488]
```

Backend ตรงกับ reference ภายใน absolute tolerance `1e-12`

## Provenance

- Method: `positive_per_class_temperature_scaling`
- Objective: `BCEWithLogitsLoss`
- Optimizer: `L-BFGS`
- Fit split: `validation`
- Final evaluation split: `test`
- Test labels used for optimization: `false`
- Source notebook: `15_post_fusion_calibration.ipynb`
- Source Corrected Fusion checkpoint SHA256:
  `1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811`
- Original research temperature artifact SHA256:
  `8e5dc6fe55c577735266c51349c71a0ce69011cfb14ff2822d1dfa65828aa811`
- Enriched deployment artifact SHA256:
  `06ad8c5aba677b20dcf35617fa15a7c6d55b5b652ed3dce22177d9d665017513`

Deployment artifact เพิ่ม checkpoint hash, source artifact hash, Notebook/metrics provenance
และ test-optimization declaration โดยไม่เปลี่ยน temperature values

## Notebook 15 reference metrics

| Test metric | Before | After |
|---|---:|---:|
| ECE mean | `0.024978909543956` | `0.014290049897464435` |
| Brier mean | `0.03413996815488669` | `0.031804170699915875` |
| BCE/NLL | `0.13019724318250916` | `0.11212040040305131` |
| Macro F1 @ 0.5 | `0.8688379016903506` | `0.8688379016903506` |

จึงไม่กล่าวอ้างว่า calibration เพิ่ม F1 เพราะ Notebook 15 แสดงว่า F1 ที่ threshold 0.5
คงเดิม ประโยชน์ที่วัดได้คือ calibration error/Brier/NLL ดีขึ้นภายใต้ research protocol

## Fail-fast validation

Backend ปฏิเสธ artifact หาก:

- method หรือ fit split ไม่ตรง
- test labels ถูกระบุว่าใช้ optimize
- class order สลับ
- temperature ขาด/เกิน, ไม่เป็นตัวเลข, NaN/Infinity หรือไม่มากกว่า 0
- source Fusion checkpoint hash ไม่ตรงกับ checkpoint ที่โหลด
- runtime Fusion logits ไม่ครบ 4 ค่าหรือมี NaN/Infinity

Rhythm และ Fusion calibration ถูก validate ตอน Model Loader startup ก่อนรับ inference work
และตรวจซ้ำผ่าน version-aware cache เมื่อไฟล์เปลี่ยน ไม่มี silent uncalibrated fallback

## Audit persistence

เพิ่ม nullable internal columns ใน `ai_analysis`:

```text
fusion_logits_json
fusion_probs_raw_json
fusion_calibration_method
fusion_calibration_artifact_sha256
```

ต่อหนึ่ง ECG window ระบบเก็บ:

- raw Fusion logits ตาม canonical class order
- probabilities ก่อน post-fusion calibration แบบ named mapping
- final calibrated probabilities ใน columns เดิม
- calibration method และ deployment artifact SHA256

API field names เดิมไม่เปลี่ยน App/Dashboard จึงยังอ่าน `normal_prob_cal`, `af_prob_cal`,
`pvc_prob_cal`, `pac_prob_cal` เหมือนเดิม แต่ค่ากลายเป็นผลหลัง Notebook 15 calibration

## Database migration safety

เพิ่ม migration แบบ idempotent:

```text
migrations/20260802_add_fusion_calibration_audit.sql
```

ใช้ `ADD COLUMN IF NOT EXISTS` และทุก column เป็น nullable จึงไม่ rewrite ข้อมูล session เก่า
และรันซ้ำได้

**ข้อกำหนดตอน deploy:** ต้อง backup/verify database ตามขั้นตอนเดิม แล้วรัน migration นี้ให้สำเร็จ
ก่อนสลับ API container ไปใช้ code รอบ 4 มิฉะนั้น ORM จะอ้าง column ที่ production DB ยังไม่มี

รอบนี้ยังไม่ได้รัน migration บน GCP

## Regression comparison: Round 3 → Round 4

Artifacts เดิมทุกตัวมี checksum เท่ารอบ 3 และมี artifact ใหม่เพียง:

```text
fusion_calibration = 06ad8c5a...17513
```

สิ่งที่เท่ากับ Round 3 ทุก fixture:

- checkpoints และ Rhythm calibration
- raw/preprocessed ECG
- R-peaks และ morphology
- Rhythm logits/probabilities
- Fusion input 20-D
- raw Fusion logits

สิ่งที่ตั้งใจให้เปลี่ยน:

- calibrated Fusion logits
- final Fusion probabilities
- entropy/uncertainty downstream

Binary decisions ที่ threshold `0.5`, primary labels และ safety decisions ของ fixture ทั้ง 9
ไม่เปลี่ยนจาก Round 3

## Verification

- Unit/integration/regression tests: **41/41 ผ่าน**
- Python compile: **ผ่าน**
- Fixtures: **9/9 ประมวลผลจบ**
- Reference formula tolerance: **PASS ที่ `1e-12`**
- Probability range `[0,1]`: **PASS**
- No NaN/Infinity: **PASS**
- Threshold 0.5 decisions preserved: **PASS**
- DB audit columns และ idempotent migration contract: **PASS**
- Round 4 output SHA256:
  `28DD2F56372B81794798CE1CB168A8549F51257CB8FAA81D81A9356EC3FA9F9E`
- รันซ้ำได้ hash เดิม: **Deterministic PASS**

## Files changed/added in Round 4

```text
smartheart_hybrid_engine_v1/fusion/fusion_calibration.json
smartheart_hybrid_engine_v1/calibration_contract.py
smartheart_hybrid_engine_v1/README.md
services/inference_service.py
services/model_loader_service.py
database/models.py
schema.sql
migrations/20260802_add_fusion_calibration_audit.sql
scripts/run_ai_baseline.py
tests/test_fusion_calibration_contract.py
tests/test_ai_round4_post_fusion_calibration.py
tests/baselines/ai_round4_post_fusion_calibration.json
tests/baselines/ai_round4_post_fusion_calibration.md
```

## Acceptance criteria

- [x] Temperature values ตรง Notebook 15
- [x] Fit จาก validation และไม่ใช้ test labels optimize
- [x] Artifact ผูกกับ Corrected Fusion checkpoint hash
- [x] Class order `[Normal, AF, PVC, PAC]`
- [x] Reference calculation ตรงภายใน `1e-6` (ผลจริง `1e-12`)
- [x] เก็บ raw Fusion logits และ final calibrated probabilities เพื่อ audit
- [x] Calibration artifact checksum ถูกบันทึก
- [x] Probability ทุกค่าอยู่ใน `[0,1]`
- [x] API field names เดิมไม่เปลี่ยน
- [x] ไม่กล่าวอ้างว่า F1 เพิ่มขึ้น
- [x] ไม่มี silent fallback
- [x] ไม่เปลี่ยน checkpoints, preprocessing, morphology หรือ thresholds
- [x] ยังไม่แตะ GCP

## Rollback

Rollback code path ให้ใช้ `sigmoid(raw_fusion_logits)` และหยุดเขียน audit fields ได้ทันที
Nullable columns สามารถคงไว้โดยไม่กระทบ code เก่า ไม่แนะนำให้ drop columns เพราะอาจลบ audit data
ที่สร้างหลัง deploy
