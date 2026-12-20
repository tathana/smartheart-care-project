# SmartHeart Care — ย้ายไป Render Free Tier (เพื่อใช้หางาน)

เป้าหมาย: มี live demo ที่เข้าถึงได้ตลอดเวลา ไม่มีค่าใช้จ่าย เพื่อใช้แนบในใบสมัครงาน
(มีคลิปสาธิตสำรองไว้แล้ว อันนี้คือของเสริมให้ดูน่าเชื่อถือขึ้น)

ยืนยันแล้ว: schema ไม่ได้ใช้ TimescaleDB hypertable จริง (เป็นแค่ comment ปิดไว้) —
ย้ายไป Postgres ธรรมดาได้โดยไม่ต้องแก้ schema

---

## Phase 0 — เตรียมของก่อนเริ่ม
- [ ] ยืนยันว่ามีบัญชี Render อยู่แล้ว (เคยใช้กับ AquaSight)
- [ ] เตรียมค่า `JWT_SECRET` ใหม่สำหรับ production (สร้างใหม่ ไม่ใช้ของเดิมที่เคยอยู่บน GCP ซ้ำ เผื่อหลุด)
- [ ] ตัดสินใจเรื่อง `GEMINI_API_KEY` — จะเปิด LLM explanation feature บน demo นี้ไหม (ถ้าเปิดต้องมี API key แยกสำหรับ demo สาธารณะ ระวังโควต้า)
- [ ] ตัดสินใจเรื่อง seed data — จะใส่ข้อมูลตัวอย่าง (เช่น user ทดสอบ + session ECG ตัวอย่าง) ลงฐานข้อมูลใหม่ไหม เพื่อให้ demo มีอะไรให้ดู ไม่ใช่หน้าจอเปล่า

## Phase 1 — เตรียมโค้ดให้พร้อมสำหรับ Render (ทำในเครื่อง ไม่กระทบของเดิม)
- [ ] เขียน `render.yaml` (Render Blueprint) ในตัว repo — นิยาม 1 Web Service (FastAPI) + 1 Postgres database ในไฟล์เดียว เพื่อให้ตอน deploy กดแค่ "New Blueprint" แล้วเลือก repo จบ
- [ ] ปรับ `main.py`/CORS ให้รองรับ origin ใหม่ (โดเมน Render จะเป็น `*.onrender.com` ไม่ใช่ `smartheart-care.duckdns.org` เดิม)
- [ ] ไม่ต้องมี Nginx ใน config ของ Render (Render จัดการ HTTPS/routing เองอยู่แล้ว) — `docker-compose.prod.yml` เดิมยังเก็บไว้ได้สำหรับอธิบายของเดิมที่เคย deploy บน GCP ใน README ไม่ต้องลบ
- [ ] เตรียมสคริปต์/ไฟล์ seed data ตาม Phase 0

## Phase 2 — Deploy จริงบน Render (ต้องทำผ่านหน้าเว็บ Render เอง)
- [ ] เข้า Render Dashboard → New → Blueprint → เชื่อม repo `smartheart-care-project`
- [ ] ใส่ค่า environment variables ที่ต้องการ (`JWT_SECRET`, `GEMINI_API_KEY` ถ้าใช้)
- [ ] รอ deploy เสร็จ ทดสอบว่า API ตอบจริง (`/health` หรือ endpoint ที่มี)
- [ ] รัน seed data เข้าฐานข้อมูลใหม่

## Phase 3 — Deploy Dashboard (React)
- [ ] เลือก: Render Static Site หรือ Vercel (คุ้นมือจาก AquaSight)
- [ ] ตั้งค่า `VITE_API_BASE_URL` (หรือตัวแปรเทียบเท่า) ให้ชี้ไปที่ Render backend URL ใหม่

## Phase 4 — อัปเดตเอกสาร
- [ ] อัปเดต README หัวข้อ "Running Locally"/deployment ให้มีลิงก์ demo ใหม่บน Render
- [ ] เก็บข้อมูลเดิมเรื่อง GCP deployment ไว้ในเอกสาร (เป็นหลักฐานว่าเคย deploy cloud จริงจัง ไว้โชว์วันสัมภาษณ์)

---

**หมายเหตุสำคัญ**: การสร้าง service/database บน Render (Phase 2) ต้องทำผ่านการ login เข้าหน้าเว็บ Render เอง
ผมเตรียมไฟล์ config ให้ครบ แต่กดสร้างจริงต้องเป็นคุณ (เรื่อง account/billing ไม่ควรให้ทำแทน)
