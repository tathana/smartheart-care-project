# SmartHeart Care — ย้ายไป Render Free Tier (เพื่อใช้หางาน)

เป้าหมาย: มี live demo ที่เข้าถึงได้ตลอดเวลา ไม่มีค่าใช้จ่าย เพื่อใช้แนบในใบสมัครงาน
(มีคลิปสาธิตสำรองไว้แล้ว อันนี้คือของเสริมให้ดูน่าเชื่อถือขึ้น)

ยืนยันแล้ว: schema ไม่ได้ใช้ TimescaleDB hypertable จริง (เป็นแค่ comment ปิดไว้) —
ย้ายไป Postgres ธรรมดาได้โดยไม่ต้องแก้ schema

---

## Phase 0 — เตรียมของก่อนเริ่ม
- [x] ยืนยันว่ามีบัญชี Render อยู่แล้ว (เคยใช้กับ AquaSight) — workspace "AquaSight"
- [x] เตรียมค่า `JWT_SECRET` ใหม่สำหรับ production — ใช้ `generateValue: true` ใน render.yaml ให้ Render สุ่มเองไม่ต้องคิดเอง
- [x] ตัดสินใจเรื่อง `GEMINI_API_KEY` — **ไม่ใช้** (`ENABLE_LLM_EXPLANATION=false`, ไม่ตั้งค่า key)
- [x] ตัดสินใจเรื่อง seed data — ใช้ข้อมูล ECG จริงจาก dataset ที่ใช้เทรนโมเดล (MIT-BIH/PhysioNet) ผ่าน `fixture_manifest.json` ไม่ใช้ข้อมูลปลอม

## Phase 1 — เตรียมโค้ดให้พร้อมสำหรับ Render (ทำในเครื่อง ไม่กระทบของเดิม)
- [x] เขียน `render.yaml` (Render Blueprint) ในตัว repo (`smart-heart-backend/render.yaml`)
- [x] CORS — ไม่ต้องแก้โค้ด เพราะ `main.py` อ่านจาก `ALLOWED_ORIGINS` env var อยู่แล้ว (comma-separated)
- [x] ไม่ต้องมี Nginx ใน config ของ Render (Render จัดการ HTTPS/routing เองอยู่แล้ว) — `docker-compose.prod.yml` เดิมยังเก็บไว้เป็นหลักฐาน GCP deployment เดิม
- [x] เตรียมสคริปต์ `scripts/seed_demo_data.py` (ยังไม่ได้รันจริง รอ Phase ถัดไป)

## Phase 2 — Deploy จริงบน Render (ทำผ่านหน้าเว็บ Render เอง) ✅ เสร็จแล้ว
- [x] เข้า Render Dashboard → New → Blueprint → เชื่อม repo `smartheart-care-project` (branch `release/doctor-dashboard`, blueprint path `smart-heart-backend/render.yaml`)
- [x] เจอ bug ตอน deploย 2 รอบ แก้ไปแล้ว (ดูหัวข้อ "บันทึกปัญหาที่เจอ" ด้านล่าง)
- [x] deploy สำเร็จ, ทดสอบแล้วตอบ 200 OK จริงที่ `https://smartheart-api.onrender.com`
- [ ] รัน seed data เข้าฐานข้อมูลใหม่ (ยังไม่ทำ — รอหลัง Phase 3)

## Phase 3 — Deploy Dashboard (React) 🔄 กำลังทำอยู่
- [x] เลือก Render Static Site (ไม่ใช้ Vercel — เหตุผล: อยู่ account/dashboard เดียวกับ backend ทั้งหมด จัดการง่ายกว่า ไม่ใช่เพราะ technical ดีกว่า)
- [x] ตั้งค่าฟอร์ม: root dir `smartheart-dashboard`, build `npm install && npm run build`, publish dir `dist`, env var `VITE_API_BASE_URL=https://smartheart-api.onrender.com/v1`
- [ ] กด Deploy แล้วรอผล
- [ ] หลัง deploy เสร็จ: กลับไปแก้ `ALLOWED_ORIGINS` ใน `smartheart-api` ให้เป็น URL จริงของ dashboard (ตอนนี้ยังเป็น placeholder `http://localhost:5173`)

## Phase 4 — อัปเดตเอกสาร
- [ ] อัปเดต README หัวข้อ "Running Locally"/deployment ให้มีลิงก์ demo ใหม่บน Render
- [ ] เก็บข้อมูลเดิมเรื่อง GCP deployment ไว้ในเอกสาร (เป็นหลักฐานว่าเคย deploy cloud จริงจัง ไว้โชว์วันสัมภาษณ์)

---

## บันทึกปัญหาที่เจอตอน deploy จริง (ไว้ย้อนมาเรียนทีหลัง)

ตอน deploy จริงมันไม่เนียนรอบเดียว เจอ 2 ปัญหาที่เป็นเคสเรียนรู้ได้ดี:

### 1. Blueprint หา `render.yaml` ไม่เจอ
- **อาการ**: ฟอร์ม "New Blueprint" ขึ้น "Blueprint file render.yaml not found on main branch"
- **สาเหตุ**: Render default จะมองหา `render.yaml` ที่ **root ของ repo** และ branch **`main`** แต่ของเราอยู่ที่ `smart-heart-backend/render.yaml` และ push ไปที่ branch `release/doctor-dashboard`
- **แก้**: มีช่อง "Branch" กับ "Blueprint Path" ในฟอร์มให้ระบุเองได้ — เปลี่ยน branch เป็น `release/doctor-dashboard` และใส่ path `smart-heart-backend/render.yaml`
- **บทเรียน**: เครื่องมือ infra-as-code มักสมมติ (assume) ว่าไฟล์ config อยู่ที่ root ของ repo — ถ้าโปรเจกต์เป็น monorepo (มีหลายโฟลเดอร์ย่อยอย่างเรา) ต้องระบุ path ให้ชัดเจนเสมอ

### 2. Build สำเร็จ แต่ deploy fail ใน 7.7 วินาที — หา Dockerfile ไม่เจอ
- **อาการ**: `error: failed to read dockerfile: open Dockerfile: no such file or directory`
- **สาเหตุ**: ใน `render.yaml` เขียน `dockerfilePath: ./Dockerfile` ซึ่ง Render ตีความ path นี้ **สัมพันธ์กับ root ของ repo** (ไม่ใช่สัมพันธ์กับตำแหน่งที่ไฟล์ render.yaml วางอยู่) แต่ Dockerfile จริงอยู่ใน `smart-heart-backend/`
- **แก้**: เพิ่ม `rootDir: smart-heart-backend` ให้ service — บอก Render ว่าให้ใช้โฟลเดอร์นี้เป็นฐานสำหรับทุก path ที่เกี่ยวกับ service นี้ (`dockerfilePath` รวมถึง build context ด้วย)
- **บทเรียน**: `rootDir` คือ key สำคัญเวลาทำ monorepo กับ Render — ถ้าไม่ตั้ง ทุก path ใน service นั้นจะอ้างอิงจาก repo root เสมอ

### 3. Build ผ่าน, container รันขึ้น แต่ crash ทันที — `ModuleNotFoundError: No module named 'psycopg'`
- **อาการ**: container start แล้ว exit ทันทีตอน connect database
- **สาเหตุ**: `requirements.txt` ไม่ได้ pin เวอร์ชัน SQLAlchemy ไว้ (เขียนแค่ `sqlalchemy` เฉยๆ) พอ build บน Render (เครื่องใหม่ ไม่มี cache เดิม) มันเลยดึง SQLAlchemy เวอร์ชันล่าสุดมา ซึ่งเปลี่ยนพฤติกรรม default: ถ้า URL เป็น `postgresql://...` เฉยๆ (ไม่ระบุ driver) มันจะเลือกใช้ driver `psycopg` (เวอร์ชัน 3) แทน `psycopg2` (เวอร์ชัน 2) — แต่เราติดตั้งไว้แค่ `psycopg2-binary`
- **แก้**: แก้โค้ดใน `database/session.py` ให้ใส่ `+psycopg2` ต่อท้าย scheme ของ `DATABASE_URL` อย่างชัดเจนก่อนส่งให้ `create_engine()` กันไม่ให้ library เดาเอง
- **บทเรียน**: dependency ที่ไม่ pin เวอร์ชัน (`requirements.txt` ไม่มีเลขเวอร์ชันกำกับ) อาจทำงานได้ปกติในเครื่อง dev (เพราะมี cache/เวอร์ชันเก่าอยู่แล้ว) แต่พอ build ใหม่จากศูนย์ (เช่นบน CI/CD หรือ cloud ที่ไม่มีอะไรเลย) อาจได้เวอร์ชันใหม่กว่าที่พฤติกรรมเปลี่ยนไปแบบไม่รู้ตัว — นี่คือเหตุผลที่โปรเจกต์จริงมักจะ pin เวอร์ชัน dependency ไว้เป๊ะๆ (เช่น `sqlalchemy==2.0.x`) ไม่ปล่อยลอยไว้

### แนวคิดอื่นที่เจอระหว่างทาง
- **Blueprint (Render)**: ไฟล์ `render.yaml` ไฟล์เดียวนิยามได้หลาย service พร้อมกัน (database + web service) และเชื่อม env var ระหว่างกันอัตโนมัติ (`fromDatabase`) ต่างจากการสร้างทีละ service ด้วยมือที่ต้อง copy connection string เอง
- **`sync: false` ใน render.yaml**: หมายถึง "ค่านี้ให้คนกรอกเองตอน deploy ครั้งแรก ไม่ generate อัตโนมัติ" ใช้กับ `ALLOWED_ORIGINS` เพราะตอนเขียน render.yaml เรายังไม่รู้ URL ของ dashboard (ต้อง deploy dashboard ก่อนถึงจะรู้)
- **Vite env var เป็น build-time ไม่ใช่ runtime**: `VITE_API_BASE_URL` ต้องตั้งค่า**ก่อน**กด build เพราะ Vite จะ "ฝัง" ค่าเข้าไปในไฟล์ JS ที่ build ออกมาเลย (ต่างจาก backend ที่อ่าน env var ตอน runtime ได้) ถ้าตั้งทีหลังต้อง rebuild ใหม่ถึงจะมีผล
- **ทำไมเลือก Render Static Site แทน Vercel**: ทั้งคู่ฟรีและรองรับ React/Vite ดีพอกัน เลือก Render เพราะ backend+DB อยู่ที่นี่แล้ว จัดการ account เดียวง่ายกว่า ไม่ใช่เพราะ technical ดีกว่า — Vercel เด่นเรื่อง edge CDN/preview deployment ซึ่งเหมาะกับเว็บจริงที่มีคนใช้เยอะมากกว่า demo โชว์พอร์ต

---

**หมายเหตุสำคัญ**: การสร้าง service/database บน Render (Phase 2) ต้องทำผ่านการ login เข้าหน้าเว็บ Render เอง
ผมเตรียมไฟล์ config ให้ครบ แต่กดสร้างจริงต้องเป็นคุณ (เรื่อง account/billing ไม่ควรให้ทำแทน)
