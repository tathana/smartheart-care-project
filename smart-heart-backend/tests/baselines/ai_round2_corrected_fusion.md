# AI Integration Round 2 — Corrected Fusion Checkpoint

สถานะ: **PASS (local only, ยังไม่ได้ deploy ไป GCP)**

## วัตถุประสงค์

เปลี่ยนเฉพาะ Fusion MLP checkpoint รุ่นเดิมเป็น corrected checkpoint จาก Notebook 14
โดยคง pipeline ก่อนเข้า Fusion และ configuration อื่นทั้งหมดไว้เหมือน Round 1

## Provenance

Source:

```text
D:/Capstone Project/SmartHeart_Probabilistic_AI/experiments/phase2d_corrected/checkpoints/best_fusion_cnn_lstm_corrected.pt
```

Research notebook:

```text
notebooks/02_phase2_hybrid/14_corrected_fusion_evaluation.ipynb
```

| Artifact | SHA256 |
|---|---|
| Replaced/pre-fix Fusion checkpoint | `e20896064f83090d3c346e6697653d36801c77622cd528593df3dd91417c7609` |
| Corrected source checkpoint | `1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811` |
| Backend destination after replacement | `1fb51a70c17f2182e209043095f6981298bd949911f9737eefa32f4373c1a811` |

ต้นทาง, Notebook 14 metrics และ destination hash ตรงกัน

## Model contract

- Architecture: `FusionMLP(20, 64, 32, 4)`
- Input: rhythm probabilities 4-D + morphology features 16-D
- Output: logits 4-D
- Class order: `[Normal, AF, PVC, PAC]`
- State-dict load: `strict=True` ผ่านทุก key
- Zero-vector smoke output: shape `(4,)`, finite ทุกค่า

Backend ตรวจทั้ง `feature_schema.json` และ `fusion_checkpoint_manifest.json` ตอน load model
หาก class order, filename หรือ SHA256 ไม่ตรง ระบบจะหยุดก่อน inference

## Research metric qualification

Notebook 14 รายงาน corrected hold-out Fusion test:

- Macro F1: `0.8688379016903506`
- Macro AUROC: `0.9724890652238767`
- Best validation epoch: `1`
- Train split ใช้ train เท่านั้น
- Checkpoint selection ใช้ validation
- Final evaluation ใช้ test หนึ่งครั้ง

ตัวเลขเหล่านี้ผูกกับ complete Notebook 14 protocol ซึ่งรวม per-class rhythm calibration
และ corrected research dataset ไม่ควรกล่าวว่า Backend Round 2 เพียงลำพัง reproduce metric นี้
เพราะ Backend ยังใช้ scalar rhythm temperature จนกว่าจะผ่าน Round 3

Known research limitation: train rhythm meta-features เป็น in-sample ไม่ใช่ out-of-fold

## Regression comparison: Round 1 → Round 2

Checkpoint/config checksum เปลี่ยนเพียงรายการเดียว:

```text
fusion_checkpoint: e2089606...7609 -> 1fb51a70...a811
```

สิ่งที่เท่ากับ Round 1 ทุก fixture:

- raw ECG และ preprocessed window
- R-peaks และ beat count
- morphology summary และ morphology vector 16-D
- rhythm logits และ probabilities
- scalar rhythm calibration เดิม
- Fusion input 20-D

สิ่งที่ตั้งใจให้เปลี่ยน:

- Fusion logits
- Fusion probabilities
- uncertainty ที่คำนวณจาก Fusion output
- primary prediction บาง fixture

| Fixture | Round 1 | Round 2 |
|---|---:|---:|
| AF research fixture | PAC | AF |
| PAC research fixture | Normal | Normal |
| PVC research fixture | Normal | PVC |
| Normal research fixture | Normal | Normal |
| Synthetic clean | Normal | Normal |

ตารางนี้เป็น integration fixture evidence ไม่ใช่การประเมิน clinical performance หรือการ tune threshold

Safety decisions ของ fixture ทั้ง 9 รายการไม่เปลี่ยน:

- clean/research fixtures: PASSED
- flatline, insufficient beats, low SQI, severe noise: REFUSED ตามเดิม

## Verification

- Unit/integration/regression tests: **20/20 ผ่าน**
- Python compile: **ผ่าน**
- Fixtures: **9/9 ประมวลผลจบ**
- Fusion output: shape 4 และไม่มี NaN/Infinity ทุก fixture
- Round 2 output SHA256: `929F1D1997AD0DFE23BEFC5FF3652B7981F5C954FACE2E9ED313E5E003791B52`
- รันซ้ำได้ hash เดิม: **Deterministic PASS**
- Tampered checkpoint rejection test: **PASS**

## Files changed/added in Round 2

```text
smartheart_hybrid_engine_v1/fusion/fusion_weights.pt
smartheart_hybrid_engine_v1/fusion/fusion_checkpoint_manifest.json
smartheart_hybrid_engine_v1/class_contract.py
services/model_loader_service.py
tests/test_ai_round2_corrected_fusion.py
tests/baselines/ai_round2_corrected_fusion.json
tests/baselines/ai_round2_corrected_fusion.md
```

## Acceptance criteria

- [x] Corrected source checksum ตรง Notebook 14 metrics artifact
- [x] Destination checksum ตรง source
- [x] เก็บ old/new hashes ใน release manifest
- [x] Class order `[Normal, AF, PVC, PAC]`
- [x] `strict=True` ผ่าน
- [x] Output shape 4 และ finite
- [x] Fixture ทุกประเภทประมวลผลจบ
- [x] มี regression ยืนยันว่า pre-Fusion pipeline ไม่เปลี่ยน
- [x] มี fail-fast ป้องกัน checkpoint ผิดไฟล์หรือถูกแก้ไข
- [x] ไม่เปลี่ยน calibration, preprocessing, thresholds หรือ database
- [x] ไม่แตะ GCP

## Rollback

คืน `fusion_weights.pt` เป็น artifact hash `e20896064...7609` และคืน manifest/source code
ของ Round 2 เท่านั้น โดยไม่ต้อง migrate ฐานข้อมูลและไม่แตะข้อมูลผู้ใช้
