# 📚 กองเอกสารเตรียมสอบ SmartHeart Care — สารบัญรวม

รวบรวมไฟล์ `.md` และ `.html` ทั้งหมดที่ทำไว้ในโปรเจกต์ จัดกลุ่มตามเรื่องที่กรรมการน่าจะถาม
ไฟล์ยังอยู่ที่เดิม ไม่ได้ย้าย — กดลิงก์เปิดได้เลย

อัปเดตสารบัญ: 18 สิงหาคม 2026

---

## 🔎 กรรมการถามแบบนี้ → เปิดไฟล์นี้

| ถ้าโดนถามว่า… | เปิดไฟล์ |
| --- | --- |
| "ระบบทำงานยังไงตั้งแต่ต้นจนจบ" | [SERVICES_STORY.md](../../smart-heart-backend/SERVICES_STORY.md) |
| "โฟลเดอร์ backend มีอะไรบ้าง" | [smart-heart-backend/README.md](../../smart-heart-backend/README.md) |
| "บรรทัดนี้เขียนไว้ทำไม" (main.py) | [MAIN_PY_EXPLAINED.md](../../smart-heart-backend/MAIN_PY_EXPLAINED.md) |
| "โค้ดส่วนที่คุณทำ อธิบายหน่อย" (คนที่ 3) | [docs/code-walkthrough/](../code-walkthrough/README.md) |
| "AI ตัดสินใจยังไง / fusion คืออะไร" | [late_fusion_explanation.md](../../detailedAI/late_fusion_explanation.md) |
| "ทำไมบางเคส AI ไม่ยอมตอบ (REFUSED)" | [validation_report.md](../../smart-heart-backend/artifacts/validation_report.md) + [ai_round5_notebook17_safety_gate.md](../../smart-heart-backend/tests/baselines/ai_round5_notebook17_safety_gate.md) |
| "พิสูจน์ได้ไหมว่า backend ตรงกับ notebook" | [SMARTHEART_AI_ALIGNMENT_WORK_SUMMARY.md](../../SMARTHEART_AI_ALIGNMENT_WORK_SUMMARY.md) + โฟลเดอร์ baselines |
| "ระบบขึ้นเซิร์ฟเวอร์ยังไง / Docker" | [DEPLOYMENT_GUIDE.md](../../smart-heart-backend/deployment/DEPLOYMENT_GUIDE.md) |
| "ความปลอดภัย / ใครเห็นข้อมูลใครได้บ้าง" | [07-security.md](../code-walkthrough/07-security.md) + [08-permission_service.md](../code-walkthrough/08-permission_service.md) |
| "ทดสอบแอปยังไง" | [TEST_CASES.md](../../SmartHeart-Care-App/TEST_CASES.md) |
| ต้องเดโมหน้าเว็บหมอสด | [demo-script-doctor-web.html](../presentation/demo-script-doctor-web.html) |

---

## 1 · เริ่มอ่านที่นี่ (ภาพรวมทั้งระบบ)

| ไฟล์ | ขนาด | อธิบาย |
| --- | --- | --- |
| [SERVICES_STORY.md](../../smart-heart-backend/SERVICES_STORY.md) | 100 KB | "ชีวิตของสัญญาณ ECG หนึ่งเส้น" — เล่าตั้งแต่ผู้ป่วยกดวัดจนหมอเห็นผล ซูมเข้าทีละระดับ **ถ้าเหลือเวลาน้อย อ่านไฟล์นี้ก่อน** |
| [smart-heart-backend/README.md](../../smart-heart-backend/README.md) | 65 KB | คู่มือโครงสร้างโฟลเดอร์ backend ฉบับเตรียมสอบ — ไล่จากภาพใหญ่ลงรายละเอียด ศัพท์เทคนิคมีคำอธิบายกำกับทุกคำที่โผล่ครั้งแรก |
| [SMARTHEART_AI_ALIGNMENT_WORK_SUMMARY.md](../../SMARTHEART_AI_ALIGNMENT_WORK_SUMMARY.md) | 33 KB | สรุปงานรอบ 0–10 ทั้งโปรเจกต์ (backend + app + dashboard + AI + DB + deployment) พร้อม commit ของ release candidate |

## 2 · โค้ด Backend แบบประกบบรรทัด

| ไฟล์ | ขนาด | อธิบาย |
| --- | --- | --- |
| [MAIN_PY_EXPLAINED.md](../../smart-heart-backend/MAIN_PY_EXPLAINED.md) | 140 KB | `main.py` ทั้ง 536 บรรทัด อธิบายทีละบรรทัด + FastAPI 101 |
| [SERVICES_EXPLAINED.md](../../smart-heart-backend/SERVICES_EXPLAINED.md) | 187 KB | ทั้ง 18 ไฟล์ในโฟลเดอร์ `services/` — ไฟล์ไหนทำอะไร ใครเรียกใคร ทำไมเขียนแบบนั้น |

## 3 · โค้ดในความรับผิดชอบคนที่ 3 (8 ไฟล์)

โฟลเดอร์ [docs/code-walkthrough/](../code-walkthrough/) — ทุกไฟล์โครงเดียวกัน: ภาพรวม → อธิบายทีละบล็อก → สัญญา Input/Output → ข้อจำกัดที่รู้ตัว → **คำถามกรรมการ + แนวคำตอบที่พูดได้เลย**

| ไฟล์ | ขนาด | เนื้อหา |
| --- | --- | --- |
| [README.md](../code-walkthrough/README.md) | 9 KB | วิธีใช้ชุดเอกสาร + แผนที่ 8 ไฟล์ |
| [01-analysis_service.md](../code-walkthrough/01-analysis_service.md) | 49 KB | ท่อวิเคราะห์ ECG หลัก |
| [02-stats_service.md](../code-walkthrough/02-stats_service.md) | 23 KB | สถิติ/สรุปผลรายผู้ป่วย |
| [03-alert_service.md](../code-walkthrough/03-alert_service.md) | 36 KB | ระบบแจ้งเตือน |
| [04-gemini_service.md](../code-walkthrough/04-gemini_service.md) | 28 KB | คำอธิบายภาษาคนด้วย LLM |
| [05-processing_status_service.md](../code-walkthrough/05-processing_status_service.md) | 25 KB | สถานะการประมวลผล / state machine |
| [06-auth_service.md](../code-walkthrough/06-auth_service.md) | 26 KB | ลงทะเบียน / ล็อกอิน / JWT |
| [07-security.md](../code-walkthrough/07-security.md) | 31 KB | hashing, token, RBAC |
| [08-permission_service.md](../code-walkthrough/08-permission_service.md) | 28 KB | consent + สิทธิ์หมอเห็นข้อมูลคนไข้ |

## 4 · ฝั่ง AI / โมเดล

| ไฟล์ | ขนาด | อธิบาย |
| --- | --- | --- |
| [detailedAI/late_fusion_explanation.md](../../detailedAI/late_fusion_explanation.md) | 7 KB | Hybrid Late Fusion — Rhythm 4 มิติ + Morphology 16 มิติ = latent 20 มิติ และการให้น้ำหนักแต่ละ modality |
| [smartheart_hybrid_engine_v1/README.md](../../smart-heart-backend/smartheart_hybrid_engine_v1/README.md) | — | สถาปัตยกรรมเอนจิน Phase 2D + artifacts ที่ deploy จริง |
| [morphology/README.md](../../smart-heart-backend/smartheart_hybrid_engine_v1/morphology/README.md) | — | โมดูล beat-level evidence (Phase 1b) — inference flow |
| [AI_ALIGNMENT_REMEDIATION_PLAN.md](../../AI_ALIGNMENT_REMEDIATION_PLAN.md) | 60 KB | แผนปรับ backend ให้ตรงกับ Notebook 14/15/17 — ใช้ตอบ "ทำไมผลในรูปเล่มกับในระบบตรงกัน" |
| [artifacts/validation_report.md](../../smart-heart-backend/artifacts/validation_report.md) | 1 KB | ผล end-to-end 5 เคสคลินิก (Normal / Motion artifact / Flatline / Electrode drop / High uncertainty) พร้อมผล refusal gating |

### หลักฐานการตรวจสอบทีละรอบ — [tests/baselines/](../../smart-heart-backend/tests/baselines/)

ใช้ตอบคำถามแนว "รู้ได้ยังไงว่าแก้แล้วไม่พัง" — แต่ละไฟล์คือ baseline ที่ freeze ไว้หนึ่งรอบ

| รอบ | ไฟล์ | เรื่อง |
| --- | --- | --- |
| base | [ai_baseline_81018e9.md](../../smart-heart-backend/tests/baselines/ai_baseline_81018e9.md) | จุดตั้งต้นก่อนแก้ |
| 1 | [ai_round1_class_order.md](../../smart-heart-backend/tests/baselines/ai_round1_class_order.md) | ลำดับ class |
| 2 | [ai_round2_corrected_fusion.md](../../smart-heart-backend/tests/baselines/ai_round2_corrected_fusion.md) | fusion ที่แก้แล้ว |
| 3 | [ai_round3_per_class_rhythm_calibration.md](../../smart-heart-backend/tests/baselines/ai_round3_per_class_rhythm_calibration.md) | calibration รายคลาส |
| 4 | [ai_round4_post_fusion_calibration.md](../../smart-heart-backend/tests/baselines/ai_round4_post_fusion_calibration.md) | post-fusion calibration |
| 5 | [ai_round5_notebook17_safety_gate.md](../../smart-heart-backend/tests/baselines/ai_round5_notebook17_safety_gate.md) | Clinical Safety Gate |
| 6 | [ai_round6_e2e_contract.md](../../smart-heart-backend/tests/baselines/ai_round6_e2e_contract.md) | สัญญา end-to-end |
| 7 | [ai_round7_preprocessing_contract.md](../../smart-heart-backend/tests/baselines/ai_round7_preprocessing_contract.md) | preprocessing |
| 8 | [ai_round8_decision_contract.md](../../smart-heart-backend/tests/baselines/ai_round8_decision_contract.md) | decision contract |
| 9 | [ai_round9_alert_processing_status.md](../../smart-heart-backend/tests/baselines/ai_round9_alert_processing_status.md) | alert + processing status |
| 10 | [ai_round10_release_deployment.md](../../smart-heart-backend/tests/baselines/ai_round10_release_deployment.md) | release / deployment |

## 5 · Deployment / เซิร์ฟเวอร์

| ไฟล์ | ขนาด | อธิบาย |
| --- | --- | --- |
| [DEPLOYMENT_GUIDE.md](../../smart-heart-backend/deployment/DEPLOYMENT_GUIDE.md) | 94 KB | ฉบับเตรียมสอบ ใช้ได้ 3 โหมด: ตอบในห้องสอบ / ค้นบน SSH ด่วน (ตารางถาม→คำสั่ง) / ปล่อยรุ่นจริง |
| [PRODUCTION_RUNBOOK.md](../../smart-heart-backend/deployment/PRODUCTION_RUNBOOK.md) | 4 KB | ขั้นตอน deploy แบบ fail-closed (ภาษาอังกฤษ) — อ่านคู่กับไฟล์บน |

## 6 · สไลด์ · บทพูด · เดโม

| ไฟล์ | ขนาด | อธิบาย |
| --- | --- | --- |
| [part5-concept-slides.md](../presentation/part5-concept-slides.md) | 89 KB | บทพูด PART 5.5–5.13 (ฉบับเต็ม + ฉบับสั้น) · บทเชื่อมเข้า–ออก · ผังสไลด์ · คำถามที่อาจโดน |
| [demo-script-doctor-web.html](../presentation/demo-script-doctor-web.html) | 155 KB | **บทเดโมหน้า Clinical AI Assessment** — เปิดในเบราว์เซอร์ได้เลย เดินหน้าจอทีละสเต็ป |
| [SLIDE_CONTENT.md](../../smart-heart-backend/SLIDE_CONTENT.md) | 49 KB | ร่างเนื้อหาสไลด์ส่วน backend ที่เพิ่มเข้าเด็ครวม ทุกตัวเลขดึงจากไฟล์จริง |
| [SmartHeart-Part5-Concept-Slides.pptx](../presentation/SmartHeart-Part5-Concept-Slides.pptx) | 65 KB | สไลด์ 6 หน้า พร้อม speaker notes (ภาพตัวอย่างใน [preview/](../presentation/preview/)) |
| [smartheart_nurse_demo.html](../../smartheart-dashboard/smartheart_nurse_demo.html) | 33 KB | หน้าเดโมผลวิเคราะห์แบบ standalone (ของเก่า พ.ค. 69 — เก็บไว้เป็นตัวสำรองถ้าเน็ตล่ม) |

## 7 · ฝั่งแอป

| ไฟล์ | ขนาด | อธิบาย |
| --- | --- | --- |
| [SmartHeart-Care-App/TEST_CASES.md](../../SmartHeart-Care-App/TEST_CASES.md) | 72 KB | Test case ครบชุด: Bluetooth ECG, offline-first, cloud sync, AI analysis, sharing permission |
| [SmartHeart-Care-App/README.md](../../SmartHeart-Care-App/README.md) | 5 KB | วิธีรัน/build แอป Flutter |
| [SmartHeart-Care-App/CHANGELOG.md](../../SmartHeart-Care-App/CHANGELOG.md) | — | ประวัติการเปลี่ยนแปลงรายเวอร์ชัน |

---

## ⚠️ ไฟล์ที่ **ไม่** ต้องอ่าน (กันหลงทาง)

- `smartheart-dashboard/README.md` — เทมเพลตตั้งต้นของ React + Vite ไม่ใช่เอกสารเรา
- `SmartHeart-Care-App/*/build/reports/problems/problems-report.html` — รายงาน build ของ Gradle
- `smart-heart-backend/.pytest_cache/README.md`, `ios/.../LaunchImage.imageset/README.md` — ไฟล์ระบบ

## 🗓️ แผนอ่าน 3 วัน (ถ้าเหลือเวลาน้อย)

1. **วันที่ 1 — เล่าระบบให้ได้**: `SERVICES_STORY.md` → `smart-heart-backend/README.md`
2. **วันที่ 2 — โค้ดส่วนตัวเอง**: `docs/code-walkthrough/` ทั้ง 8 ไฟล์ (เปิดหัวข้อ "คำถามกรรมการ + แนวคำตอบ" ก่อน)
3. **วันที่ 3 — AI + deployment + ซ้อมพูด**: `late_fusion_explanation.md` → `validation_report.md` → `DEPLOYMENT_GUIDE.md` ส่วนที่ 1–3 → ซ้อมด้วย `part5-concept-slides.md`
