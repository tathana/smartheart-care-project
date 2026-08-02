# 🚀 คู่มือการนำโมเดลไปใช้งาน: SmartHeart Multi-Scale ECG Reasoning Engine (Phase 2D)

แพ็กเกจนี้บรรจุ **"สมองกล AI"** และไฟล์ตั้งค่า (Artifacts) ที่เสร็จสมบูรณ์ระดับ Production สำหรับโปรเจกต์ SmartHeart (Phase 2D Hybrid Fusion)

---

## 🏗️ โครงสร้างสถาปัตยกรรม (Architecture Overview)

ระบบ AI ของเราไม่ได้มีแค่โมเดลเดียว แต่เป็น **"ระบบ 3 ประสาน (3-Stage Pipeline)"** ที่ทำงานร่วมกันดังนี้:

### 1. 🧬 โมเดลระดับจังหวะเต้น (Beat-level Morphology)
อยู่ในโฟลเดอร์: `morphology/`
*   **ไฟล์โมเดล:** `weights.pt` (สถาปัตยกรรมตระกูล ResNet1D_Morph)
*   **หน้าที่:** เหมือนกล้องจุลทรรศน์ คอยส่องดูคลื่นหัวใจ **ทีละจังหวะ (Beat)**
*   **Input ที่ต้องการ:** อาเรย์คลื่นหัวใจ 1 Beat ขนาดยาว **300 จุด ที่ความถี่ 100Hz** (หั่นโดยให้ R-Peak อยู่ตรงกลาง)
*   **Output:** ความน่าจะเป็น 3 ค่า `[p_prob, qrs_prob, t_prob]` (บ่งบอกความผิดปกติของแต่ละคลื่น)

### 2. ⏳ โมเดลระดับภาพรวมเวลา (Window-level Rhythm)
อยู่ในโฟลเดอร์: `cnn_lstm/`
*   **ไฟล์โมเดล:** `weights.pt` (สถาปัตยกรรม CNN-LSTM)
*   **หน้าที่:** ดูภาพรวมของจังหวะหัวใจในกรอบเวลา 10 วินาที
*   **Input ที่ต้องการ:** อาเรย์คลื่นหัวใจ 10 วินาทีรวดเดียว ขนาดยาว **1,000 จุด ที่ความถี่ 100Hz**
*   **Output:** ค่า Logits 4 ค่า `[Normal, AF, PVC, PAC]`
*   **⚠️ ข้อควรระวัง (CRITICAL):** ก่อนนำค่าไปใช้ ต้องหาร Rhythm logits ด้วย **per-class temperature** ตามลำดับ `[Normal, AF, PVC, PAC]` แล้วจึงผ่าน `Sigmoid` ห้ามใช้ scalar temperature เดิมหรือสลับตำแหน่ง PVC/PAC (ดู provenance และค่าที่ใช้จริงใน `cnn_lstm/calibration.json`)
*   **Post-fusion calibration:** หลัง Fusion MLP ต้องหาร Fusion logits ด้วย per-class temperatures ใน `fusion/fusion_calibration.json` ก่อน `Sigmoid` ห้ามส่ง `sigmoid(raw_fusion_logits)` เป็น final probabilities โดยตรง ระบบเก็บ raw logits/raw probabilities และ calibration artifact hash ไว้สำหรับ audit
*   **Safety Gate:** ใช้ 4 deterministic refusal gates จาก `safety/safety_gate.json` เท่านั้น ได้แก่ raw flatline, Mobile SQI, beat count และ morphology stability ค่า AI uncertainty เป็น indicator/warning ไม่ใช่เหตุ REFUSED ผลจาก Notebook 17 เป็น simulated-signal functional verification ไม่ใช่ clinical validation และ flatline metric ยังไม่ผ่านการยืนยันกับ amplitude scale ของ Movesense

### 3. 🧠 โมเดลวิเคราะห์ขั้นสุดท้าย (Hierarchical Fusion)
อยู่ในโฟลเดอร์: `fusion/`
*   **ไฟล์โมเดล:** `fusion_weights.pt` (สถาปัตยกรรม MLP เล็กๆ)
*   **หน้าที่:** รับข้อมูลจากโมเดลที่ 1 และ 2 มาตัดสินใจขั้นเด็ดขาด เพื่อป้องกันความผิดพลาด
*   **Input ที่ต้องการ:** เวกเตอร์ตัวเลข 20 มิติ (**ต้องเรียงลำดับเป๊ะๆ** ตามไฟล์ `feature_schema.json`)
*   **Output:** ค่าความน่าจะเป็นสุดท้าย (Final Calibrated Probabilities) สำหรับ `[Normal, AF, PVC, PAC]`

### 4. Decision Contract สำหรับ Prototype

Source of truth คือ `decision/decision_contract.json` รุ่น `smartheart-decision-v1.0.0`:

* ใช้ค่าเฉลี่ย post-fusion calibrated probabilities ของทุก 10-second window
* เลือก Primary label เพียงหนึ่งค่าด้วย argmax ตามลำดับ tie-break `[Normal, AF, PVC, PAC]`
* แสดง class probability indicators ครบ 4 ค่าเมื่อ Safety Gate ผ่าน
* ไม่มี secondary probability threshold, secondary alert หรือ full multi-label decision
* เมื่อ Safety Gate REFUSED ให้เก็บ `Unknown` เป็นผลหลัก, ไม่แสดง risk/confidence เป็นข้อสรุป และยังให้ผู้มีสิทธิ์ดู raw ECG
* Doctor เปิด invalid model outputs เพื่อ technical audit ได้ แต่ Patient/Caregiver ไม่ได้รับ probabilities ของ REFUSED session

### 5. Alert และ Processing Status Contract

Source of truth คือ `operational/alert_processing_contract.json` รุ่น `smartheart-alert-processing-v1.0.0`:

* สถานะ lifecycle คือ `uploaded`, `processing`, `completed`, `refused`, `failed` และต้องแยกจาก primary AI label
* `processing` ที่ไม่มี update เกิน 15 นาทีรายงาน `stalled=true` เพื่อการตรวจสอบ แต่ไม่เปลี่ยนผลเป็น failed เอง
* สร้าง `high_risk_attention` เฉพาะ session ที่ `completed` + Safety Gate `PASSED` + risk `High`
* ใช้ unique idempotency key ต่อ session เพื่อป้องกัน alert ซ้ำเมื่อ retry/replay
* ไม่สร้าง alert จาก probability threshold และไม่สร้าง high-risk alert สำหรับ REFUSED/FAILED
* เป็น in-app review notice ผ่าน polling ไม่ใช่ diagnosis, emergency dispatch หรือ guaranteed push notification

---

## ⚙️ หน้าที่ของทีม Backend / Data Engineer (สำคัญมาก 🚨)

สัญญาณ ECG ที่แอปส่งมา จะต้องถูกเตรียมข้อมูลแบบเป็นมาตรฐานเดียวกัน (Single Pathway):

1. **Preprocessing contract รุ่น `smartheart-preprocessing-v1.0.0`:**
   * แทนค่า NaN/Infinity ด้วย linear interpolation โดยไม่แก้ raw data ที่จัดเก็บ
   * แปลงความถี่ด้วย polyphase resampling เป็น **100 Hz**
   * กรอง Bandpass 0.5–40 Hz แบบ zero-phase จำนวน **หนึ่งครั้ง**
   * แบ่งเป็นหน้าต่างไม่ซ้อนกันขนาด 10 วินาที และเก็บหน้าต่างสุดท้ายโดยเติมศูนย์ทางขวา
   * clip outliers ที่ mean ± 5 standard deviations แยกต่อ window
   * ทำ **Z-score แยกต่อ 10-second window** แล้ว cast เป็น `float32`
   * ตรวจทุก window ให้ finite, shape `(1000,)` ก่อนสร้าง tensor `(1, 1, 1000)`

   Source of truth คือ `preprocessing/preprocessing_config.json` ห้าม filter, resample หรือ normalize ซ้ำใน service ชั้นอื่น
   การเลือก polyphase + first-order bandpass เป็น production engineering contract ตามภาพออกแบบและเส้นทางเดิมของ Backend;
   ไม่ควรกล่าวว่าเหมือน training `ECGDataset` ทุกขั้น เพราะ training dataset ใช้ linear interpolation และ per-window Z-score
   แต่ไม่ได้เรียก bandpass filter จริง

2. **การสกัดจังหวะเต้น (Beat Extraction):**
   * นำสัญญาณ 100Hz ไปเข้าตัวหา R-Peak (เช่น `NeuroKit2` หรือ `BioSPPy`)
   * เมื่อเจอตำแหน่ง R-Peak ให้ตัดหน้า-หลัง เพื่อให้ได้อาร์เรย์ **300 จุด โดยมี R-Peak อยู่ตรงกลาง**
   * *(ข้อควรระวัง: โมเดล Morphology ต้องการ Input เป็น 300 จุด ถ้า Beat อยู่ขอบเกินไป ให้ Padding ด้วย 0)*

---

## 🔄 ลำดับการรันโค้ด (Execution Flow)

1.  **รันโมเดลที่ 1 (Morphology):** นำ Beats 300 จุด (ที่ 100Hz) ทั้งหมดที่หาเจอ โยนเข้าโมเดล `morphology/weights.pt` เพื่อให้ได้ค่า Probability ของ P, QRS, T กลับมา
2.  **รันโมเดลที่ 2 (CNN-LSTM):** โยนสัญญาณยาว 1,000 จุด (ที่ 100Hz) เข้าโมเดล `cnn_lstm/weights.pt` -> นำ Logits หารด้วยค่า `T` -> ผ่าน `Sigmoid`
3.  **รวมเบาะแส:** ใช้คลาส `MorphologyAggregator` (ส่ง Threshold จากโฟลเดอร์ `thresholds/` เข้าไปให้มันด้วย) เพื่อสรุปรวมค่า P, QRS, T ของทุกๆ Beat ให้กลายเป็นตัวแทนของ 10 วินาที
4.  **จัดรูป Feature:** คลาส Aggregator จะคืนค่าเวกเตอร์ 16 มิติ ให้เอาไปต่อกับความน่าจะเป็น 4 มิติจากขั้นตอนที่ 2
5.  **สร้างผล prototype:** โยนเวกเตอร์ 20 มิตินี้เข้า `fusion_weights.pt` ทำ post-fusion calibration แล้วส่ง Primary label และ Class Probability Indicators ตาม Decision Contract ไปยัง App/Dashboard โดยไม่อ้างว่าเป็นผลวินิจฉัย

*จัดทำโดย: ทีมวิจัยและพัฒนา AI โปรเจกต์ SmartHeart*
