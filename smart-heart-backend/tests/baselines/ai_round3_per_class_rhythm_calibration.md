# AI Integration Round 3 — Per-class Rhythm Calibration

สถานะ: **PASS (local only, ยังไม่ได้ deploy ไป GCP)**

## วัตถุประสงค์

แทน scalar rhythm temperature เดิม `T=1.084839` ด้วย per-class temperature vector
จาก corrected protocol ของ Notebook 14 เพื่อให้ 4-D rhythm probabilities ที่ส่งเข้า
Corrected Fusion checkpoint ตรงกับกระบวนการทดลอง

## Calibration contract

Class order เดียวตลอด pipeline:

```text
[Normal, AF, PVC, PAC]
```

Per-class temperatures:

| Class | Temperature |
|---|---:|
| Normal | `0.6905071139335632` |
| AF | `0.7867396473884583` |
| PVC | `0.8228640556335449` |
| PAC | `0.8521382212638855` |

สูตรที่ Backend ใช้:

```text
calibrated_logit[c] = rhythm_logit[c] / temperature[c]
calibrated_probability[c] = sigmoid(calibrated_logit[c])
```

Reference vector test สำหรับ logits `[-2, -1, 1, 2]`:

```text
calibrated logits:
[-2.8964220058599266, -1.271068520976982, 1.2152675683835448, 2.3470370769587285]

probabilities:
[0.05233071978387333, 0.21907439378820528, 0.7712296572685532, 0.9126984303390775]
```

Backend ตรงกับ reference ภายใน absolute tolerance `1e-12`

## Provenance

- Method: `per_class_temperature_scaling`
- Fit split: `validation`
- Source experiment: `phase2d_corrected_holdout_fusion`
- Source notebook: `14_corrected_fusion_evaluation.ipynb`
- Source metrics: `experiments/phase2d_corrected/metrics/final_test_metrics.json`
- Source Rhythm checkpoint SHA256:
  `9b8205335481e79e5ae3e2a15244276f9a75b261dc5f14a3d9d00da6e26d131e`

Artifact hashes:

| Artifact | SHA256 |
|---|---|
| Scalar calibration เดิม | `c4110018ae8edcf2c68abe18aef56a8914e61c0da29981836cc098f455f4cb88` |
| Per-class calibration ใหม่ | `576189057e790dea12412913c63ab37908fdc642da88290ebb8f4a7e70a62aac` |

## Fail-fast validation

Backend ปฏิเสธ calibration artifact ทันทีหาก:

- method ไม่ใช่ per-class temperature scaling
- fit split ไม่ใช่ validation
- class order ไม่ใช่ `[Normal, AF, PVC, PAC]`
- class ขาด/เกิน
- temperature ไม่ใช่ตัวเลข, เป็น NaN/Infinity หรือไม่มากกว่า 0
- source Rhythm checkpoint hash ไม่ตรงกับ checkpoint ที่ Backend โหลด
- runtime logits ไม่ครบ 4 ค่าหรือมี NaN/Infinity

ไม่มี silent fallback กลับไปใช้ scalar `T=1.084839` เพราะจะทำให้ผลไม่ตรงกับงานวิจัย
โดยไม่มี error แจ้งเตือน

Artifact ถูก resolve จากตำแหน่ง Backend source ไม่ขึ้นกับ current working directory
และ validated result ถูก cache เฉพาะช่วงที่ขนาด/เวลาแก้ไขไฟล์ calibration และ checkpoint
ไม่เปลี่ยน จึงไม่ต้องอ่านและ hash checkpoint ซ้ำทุก ECG window

## Regression comparison: Round 2 → Round 3

Checksum ที่เปลี่ยนเพียงรายการเดียว:

```text
rhythm_calibration: c4110018...4cb88 -> 57618905...2aac
```

สิ่งที่เท่ากับ Round 2 ทุก fixture:

- Rhythm, Fusion และ Morphology checkpoints
- feature schema และ morphology thresholds
- raw ECG และ preprocessing
- R-peaks และ beat count
- morphology summary และ 16-D vector
- raw Rhythm logits และ uncalibrated probabilities

สิ่งที่ตั้งใจให้เปลี่ยน:

- calibrated Rhythm logits/probabilities
- 4 ค่าแรกของ Fusion input 20-D
- Fusion logits/probabilities และ uncertainty downstream

16 ค่า morphology ท้าย Fusion input ไม่เปลี่ยน

Primary labels ของ regression fixtures ยังคงเหมือน Round 2:

| Fixture | Round 2 | Round 3 |
|---|---:|---:|
| AF research fixture | AF | AF |
| PAC research fixture | Normal | Normal |
| PVC research fixture | PVC | PVC |
| Normal research fixture | Normal | Normal |
| Synthetic clean | Normal | Normal |

ตารางนี้เป็น integration regression evidence ไม่ใช่การวัด clinical performance ใหม่
และไม่มีการ tune threshold จาก fixtures

Safety decisions ของ fixture ทั้ง 9 รายการไม่เปลี่ยน:

- research/clean fixtures: PASSED
- flatline, insufficient beats, low SQI และ severe noise: REFUSED ตามเดิม

## Verification

- Unit/integration/regression tests: **30/30 ผ่าน**
- Python compile: **ผ่าน**
- Fixtures: **9/9 ประมวลผลจบ**
- Reference formula tolerance: **PASS ที่ `1e-12`**
- Calibrated probabilities อยู่ใน `[0,1]`: **PASS**
- Fusion outputs ไม่มี NaN/Infinity: **PASS**
- Round 3 output SHA256:
  `7FD101B1C0BA9020CA9B1C75C2EF8F6D07EF6922D3AC81A8792B355111308575`
- รันซ้ำได้ hash เดิม: **Deterministic PASS**

## Files changed/added in Round 3

```text
smartheart_hybrid_engine_v1/cnn_lstm/calibration.json
smartheart_hybrid_engine_v1/calibration_contract.py
smartheart_hybrid_engine_v1/README.md
services/inference_service.py
tests/test_class_order_contract.py
tests/test_rhythm_calibration_contract.py
tests/test_ai_round3_per_class_calibration.py
tests/baselines/ai_round3_per_class_rhythm_calibration.json
tests/baselines/ai_round3_per_class_rhythm_calibration.md
```

## Acceptance criteria

- [x] ใช้ค่าจาก Notebook 14 ครบ 4 class
- [x] Fit split ระบุ validation
- [x] Source Rhythm checkpoint hash ตรง
- [x] Class order `[Normal, AF, PVC, PAC]`
- [x] PVC/PAC ไม่สลับ
- [x] Formula ตรง reference ภายใน tolerance `1e-6` (ผลจริง `1e-12`)
- [x] ไม่มี silent scalar fallback
- [x] Corrected Fusion checkpoint ไม่เปลี่ยน
- [x] Morphology, preprocessing และ thresholds ไม่เปลี่ยน
- [x] API/DB field names ไม่เปลี่ยน
- [x] ไม่แตะ GCP

## Rollback

คืน `cnn_lstm/calibration.json` เป็น scalar artifact hash `c4110018...4cb88`
และ rollback `calibration_contract.py` กับ code path ของ Round 3 โดยไม่ต้อง migrate ฐานข้อมูล
และไม่แตะข้อมูลผู้ใช้
