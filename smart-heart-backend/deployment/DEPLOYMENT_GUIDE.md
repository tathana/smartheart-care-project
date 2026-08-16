# SmartHeart — คู่มือ Deployment และการดูแลเซิร์ฟเวอร์ (ฉบับเตรียมสอบ)

> เอกสารนี้เขียนให้ใช้ได้ **3 โหมด** อ่านเฉพาะส่วนที่ต้องใช้พอ
>
> | สถานการณ์ | อ่านส่วนไหน |
> |---|---|
> | 🎤 **โดนถามในห้องสอบ** ว่าระบบขึ้นเซิร์ฟเวอร์ยังไง | ส่วนที่ 1 → 3 แล้วข้ามไป 4 และ 12 |
> | 🚨 **อาจารย์สั่งให้หาอะไรด่วนบน SSH** | ส่วนที่ 0 แล้วเปิด **ส่วนที่ 6 (ตารางถาม→คำสั่ง)** |
> | 🚀 **จะปล่อยรุ่นใหม่ขึ้น production จริง** | ส่วนที่ 8 → 9 (และเปิด `PRODUCTION_RUNBOOK.md` คู่กัน) |
>
> **ระดับความมั่นใจของข้อมูล** — ทุกอย่างในเอกสารนี้ยืนยันจากไฟล์จริงในโปรเจกต์ ยกเว้นรายการที่ทำเครื่องหมาย ⬜ ซึ่งต้องเข้า SSH ไปเติมครั้งเดียว (ดูส่วนที่ 13)

---

## สารบัญ

| # | หัวข้อ | ใช้ตอนไหน |
|---|---|---|
| 0 | [การ์ดฉุกเฉิน 30 วินาที](#0-การ์ดฉุกเฉิน-30-วินาที) | โดนถามกะทันหัน |
| 1 | [Deployment คืออะไร และทำไมโปรเจกต์นี้ทำให้มันยุ่งยากขนาดนี้](#1-deployment-คืออะไร-และทำไมโปรเจกต์นี้ทำให้มันยุ่งยากขนาดนี้) | ตอบเชิงแนวคิด |
| 2 | [ศัพท์ที่ต้องรู้ก่อน (15 คำ)](#2-ศัพท์ที่ต้องรู้ก่อน-15-คำ) | ตอบเชิงแนวคิด |
| 3 | [แผนผังระบบ production ของจริง](#3-แผนผังระบบ-production-ของจริง) | ตอบเชิงแนวคิด |
| 4 | ★ [ประสิทธิภาพและขีดจำกัด (วัดจริง 2026-08-17)](#4-ประสิทธิภาพและขีดจำกัด-วัดจริง-2026-08-17) | **โดนถามว่ารับได้กี่คน** |
| 5 | [เข้า SSH ยังไง (3 ทาง)](#5-เข้า-ssh-ยังไง-3-ทาง) | ก่อนพิมพ์คำสั่ง |
| 6 | [★ ตารางถาม → คำสั่ง (ส่วนที่ใช้จริงตอนโดนสั่งหาของ)](#6--ตารางถาม--คำสั่ง-ส่วนที่ใช้จริงตอนโดนสั่งหาของ) | **หาของด่วน** |
| 7 | [กล่องแดง — คำสั่งที่ห้ามพิมพ์เด็ดขาด](#7-กล่องแดง--คำสั่งที่ห้ามพิมพ์เด็ดขาด) | อ่านก่อนแตะอะไร |
| 8 | [ขั้นตอน deploy รุ่นใหม่ (9 เฟส)](#8-ขั้นตอน-deploy-รุ่นใหม่-9-เฟส) | ปล่อยรุ่นใหม่ |
| 9 | [Rollback — เมื่อไร และทำยังไง](#9-rollback--เมื่อไร-และทำยังไง) | ของพัง |
| 10 | [Troubleshooting — ไล่ตามอาการ](#10-troubleshooting--ไล่ตามอาการ) | ของพัง |
| 11 | [ตารางอ้างอิง](#11-ตารางอ้างอิง) | ค้นชื่อ/ค่า |
| 12 | [คำถามที่กรรมการน่าจะถาม + คำตอบ](#12-คำถามที่กรรมการน่าจะถาม--คำตอบ) | ซ้อมก่อนสอบ |
| 13 | [ช่องที่ต้องเติมเอง (เข้า SSH ครั้งเดียวจบ)](#13-ช่องที่ต้องเติมเอง-เข้า-ssh-ครั้งเดียวจบ) | ทำก่อนวันสอบ |

---

## 0. การ์ดฉุกเฉิน 30 วินาที

**ระบบอยู่ที่ไหน**

| รายการ | ค่า |
|---|---|
| Cloud | Google Cloud Platform (Compute Engine) |
| Project ID | `smartheart-care-499317` |
| Zone | `asia-southeast1-a` (สิงคโปร์) |
| ชื่อ VM | `smartheart-server` |
| OS | Ubuntu 22.04.5 LTS |
| โดเมนสาธารณะ | `https://smartheart-care.duckdns.org` |
| ใบรับรอง TLS | Let's Encrypt (mount จาก `/etc/letsencrypt`) |
| Path ของ repo บน VM | `/home/thanaphatchainarong/smartheart-care-project/smart-heart-backend` |
| สเปกเครื่อง | **2 vCPU** (Intel Xeon 2.20GHz) · **RAM 3.8 GB** · ดิสก์ 19.2 GB |
| ผู้ใช้ SSH | `thanaphatchainarong` |

**3 container ที่ต้องจำชื่อ**

| ชื่อ container (production) | คืออะไร | พอร์ต |
|---|---|---|
| `smartheart_nginx` | ประตูหน้า รับ HTTPS + เสิร์ฟ Dashboard | 80, 443 → ออกอินเทอร์เน็ต |
| `smartheart_api_prod` | FastAPI + AI engine | 8000 → **ภายในเท่านั้น** |
| `smartheart_db_prod` | TimescaleDB (PostgreSQL 15) | 5432 → **ภายในเท่านั้น** |

> ⚠️ ชื่อชุด `_prod` มาจาก `docker-compose.prod.yml` ส่วนชื่อ `smartheart_api` / `smartheart_db` (ไม่มี `_prod`) คือชุด **dev บนเครื่องตัวเอง** ถ้าพิมพ์คำสั่งแล้วขึ้น `No such container` ให้ `docker ps` ดูชื่อจริงก่อนเสมอ

**4 บรรทัดแรกที่ควรพิมพ์เมื่อเข้า SSH**

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'
```

```bash
df -h / && free -h
```

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://smartheart-care.duckdns.org/
```

```bash
docker logs --tail 50 smartheart_api_prod
```

**ห้ามพิมพ์เด็ดขาด** → `docker compose down -v` (ลบฐานข้อมูลทั้งก้อน) ดูรายการเต็มในส่วนที่ 7

---

## 1. Deployment คืออะไร และทำไมโปรเจกต์นี้ทำให้มันยุ่งยากขนาดนี้

**Deployment** = การย้ายระบบจาก "รันบนโน้ตบุ๊กตัวเอง" ไปเป็น "รันบนเครื่องที่เปิดตลอด 24 ชม. และคนอื่นเข้าถึงได้จริงผ่านอินเทอร์เน็ต"

โปรเจกต์ทั่วไปจะจบแค่ "อัปโหลดโค้ดแล้วสั่งรัน" แต่ระบบนี้มีเงื่อนไขพิเศษ 3 ข้อที่ทำให้ต้องมีขั้นตอนมากกว่านั้น:

**1) ข้อมูลในฐานข้อมูลเป็นข้อมูลสุขภาพที่ลบแล้วไม่กลับมา**
สัญญาณ ECG ที่ผู้ใช้อัดไว้ + ผลวิเคราะห์ AI + alert ถ้าหายคือหายถาวร ไม่มีวิธี regenerate ดังนั้นทุกขั้นตอนออกแบบเป็น **fail-closed** = ถ้าไม่แน่ใจให้หยุด ไม่ใช่ลุยต่อ และต้อง **backup ก่อนแตะทุกครั้ง**

**2) ผล AI ต้องพิสูจน์ย้อนหลังได้ (traceability)**
ถ้าอีก 6 เดือนอาจารย์ถามว่า "เคสวันที่ 5 ส.ค. ที่บอกว่า PVC ใช้โมเดลตัวไหน ค่า threshold เท่าไร" ต้องตอบได้ จึงมี **release manifest** เก็บ SHA-256 ของไฟล์โมเดลและไฟล์ contract ทุกไฟล์ในรุ่นนั้น (ดูส่วนที่ 8.1)

**3) ระบบมี 3 ฝั่งที่ต้องเข้าคู่กัน**
แอปมือถือ (Flutter) + Dashboard หมอ (React) + Backend (FastAPI) ถ้า deploy backend รุ่นใหม่แล้ว API เปลี่ยนรูปแบบคำตอบ แอปที่ผู้ใช้ลงไว้แล้วจะพังทันที จึงต้องมี **smoke test** ยิงจริงทั้ง 3 บทบาท (Patient / Doctor / Caregiver) หลัง deploy ทุกครั้ง

> 🎤 **ประโยคที่ใช้ตอบสอบได้เลย:** "ผมออกแบบขั้นตอน deploy แบบ fail-closed ครับ เพราะข้อมูลเป็นข้อมูลสุขภาพที่กู้คืนไม่ได้ ทุกรุ่นมี manifest บันทึก hash ของโมเดล และมี rollback path ที่ไม่แตะฐานข้อมูล"

---

## 2. ศัพท์ที่ต้องรู้ก่อน (15 คำ)

| ศัพท์ | ความหมายแบบเข้าใจง่าย | ในโปรเจกต์นี้คือ |
|---|---|---|
| **VM** (Virtual Machine) | คอมพิวเตอร์เสมือนที่เช่าจากผู้ให้บริการคลาวด์ | `smartheart-server` บน GCP |
| **SSH** | วิธีเข้าไปพิมพ์คำสั่งในเครื่องเซิร์ฟเวอร์จากระยะไกล แบบเข้ารหัส | ปุ่ม SSH ในหน้า GCP Console |
| **Docker image** | "แม่พิมพ์" ของกล่องซอฟต์แวร์ สร้างครั้งเดียวใช้ซ้ำได้ | `smartheart-api:<release-id>` |
| **Container** | กล่องที่กำลังรันอยู่จริง สร้างจาก image | `smartheart_api_prod` |
| **Volume** | พื้นที่เก็บข้อมูลที่ **อยู่นอกกล่อง** ลบ container แล้วข้อมูลไม่หาย | `db_data_prod` (ฐานข้อมูล) |
| **Bind mount** | ผูกโฟลเดอร์ของเครื่องจริงเข้าไปในกล่อง | `./storage` → `/app/storage` |
| **Compose** | ไฟล์สูตรที่สั่งรันหลาย container พร้อมกัน | `docker-compose.prod.yml` |
| **Reverse proxy** | ตัวกลางรับคำขอจากอินเทอร์เน็ตแล้วส่งต่อเข้าข้างใน | Nginx |
| **TLS / HTTPS** | การเข้ารหัสข้อมูลระหว่างทาง (แม่กุญแจในเบราว์เซอร์) | Let's Encrypt |
| **Healthcheck** | คำสั่งที่ Docker รันซ้ำ ๆ เพื่อเช็กว่ากล่องยังไหวอยู่ | `pg_isready` / `curl /` |
| **Migration** | สคริปต์แก้โครงสร้างฐานข้อมูลแบบมีลำดับ | 4 ไฟล์ใน `migrations/` |
| **Idempotent** | รันซ้ำกี่รอบผลก็เหมือนเดิม ไม่พัง | migration ทั้ง 4 ไฟล์เป็นแบบนี้ |
| **Smoke test** | ทดสอบเร็ว ๆ หลังติดตั้งว่า "เสียบไฟแล้วไม่มีควันขึ้น" | `smoke_production.sh` |
| **Rollback** | ถอยกลับไปรุ่นก่อนหน้าเมื่อรุ่นใหม่มีปัญหา | ส่วนที่ 9 |
| **Immutable tag / digest** | การอ้าง image ด้วยเลขที่เปลี่ยนไม่ได้ แทนคำว่า `latest` | บังคับใน compose prod |

> 🎤 **ถ้าโดนถาม "ทำไมห้ามใช้ `latest`"** — เพราะ `latest` ชี้ไปคนละ image ได้ในแต่ละวัน ถ้าเซิร์ฟเวอร์รีสตาร์ตเองแล้วดึง `latest` ใหม่ ระบบจะเปลี่ยนรุ่นโดยเราไม่รู้ตัว ซึ่งทำให้ traceability พังทันที ในไฟล์ `docker-compose.prod.yml` จึงเขียน `${TIMESCALE_IMAGE:?...}` = ถ้าไม่ระบุค่า ให้ compose ปฏิเสธการรันไปเลย

---

## 3. แผนผังระบบ production ของจริง

```
                        ┌──────────────────────────────┐
   📱 แอปมือถือ         │  smartheart-care.duckdns.org │
   (Flutter)  ─────────▶│      DNS: DuckDNS (ฟรี)      │
   💻 Dashboard หมอ     └──────────────┬───────────────┘
   (React ในเบราว์เซอร์)                │ HTTPS :443
                                       ▼
╔═══════════════════════════════════════════════════════════════════╗
║  GCP VM: smartheart-server  (Ubuntu 22.04, asia-southeast1-a)     ║
║                                                                   ║
║   ┌─────────────────────────────────────────────────────────┐     ║
║   │ container: smartheart_nginx            พอร์ต 80, 443    │     ║
║   │  • :80  → redirect 301 ไป https                         │     ║
║   │  • /    → เสิร์ฟไฟล์ static ของ Dashboard               │     ║
║   │           (mount จาก smartheart-dashboard/dist)          │     ║
║   │  • /v1/ → proxy_pass ไป http://api:8000                 │     ║
║   │  • gzip เปิด (สำคัญ: JSON สัญญาณ ECG ก้อนใหญ่มาก)      │     ║
║   │  • TLS cert mount แบบ read-only จาก /etc/letsencrypt    │     ║
║   └────────────────────────┬────────────────────────────────┘     ║
║                            │ เครือข่ายภายใน Docker เท่านั้น       ║
║                            ▼                                      ║
║   ┌─────────────────────────────────────────────────────────┐     ║
║   │ container: smartheart_api_prod          พอร์ต 8000       │     ║
║   │  • FastAPI (uvicorn) + AI engine (PyTorch CPU)          │     ║
║   │  • ENVIRONMENT=production → บังคับต้องมี JWT_SECRET      │     ║
║   │  • mount: ./storage  → /app/storage   (ไฟล์ ECG ดิบ)    │     ║
║   │  • mount: ./artifacts→ /app/artifacts (ไฟล์ debug .npy) │     ║
║   │  • healthcheck: curl http://localhost:8000/ ทุก 30 วิ    │     ║
║   └────────────────────────┬────────────────────────────────┘     ║
║                            │                                      ║
║                            ▼                                      ║
║   ┌─────────────────────────────────────────────────────────┐     ║
║   │ container: smartheart_db_prod           พอร์ต 5432       │     ║
║   │  • TimescaleDB (PostgreSQL 15)                          │     ║
║   │  • ❌ ไม่เปิดพอร์ตออกอินเทอร์เน็ต (ตั้งใจ = กันโจมตี DB)│     ║
║   │  • volume: db_data_prod  ← ข้อมูลทั้งหมดอยู่ตรงนี้       │     ║
║   │  • healthcheck: pg_isready ทุก 10 วิ                     │     ║
║   └─────────────────────────────────────────────────────────┘     ║
╚═══════════════════════════════════════════════════════════════════╝
```

**คำอธิบายการไหลของข้อมูล (อ่านออกเสียงได้เลยตอนชี้แผนผัง)**

> ระบบจัดวางเป็น **สถาปัตยกรรมสามชั้น (three-tier architecture)** โดยแบ่งหน้าที่ตามระดับความเสี่ยง คำขอทุกครั้งจากแอปมือถือหรือ Dashboard จะเริ่มจากการแปลงชื่อโดเมนเป็นหมายเลข IP ผ่านระบบ DNS แล้ววิ่งเข้าสู่พอร์ต 443 ในรูปแบบที่เข้ารหัสด้วย TLS มาสิ้นสุดที่ Nginx ซึ่งทำหน้าที่เป็น **reverse proxy** และเป็นจุดเดียวของทั้งระบบที่เปิดสู่อินเทอร์เน็ต Nginx จะถอดรหัสการเชื่อมต่อ ณ จุดนี้ (**TLS termination**) แล้วแยกเส้นทางตาม path — คำขอที่ไม่ใช่ API จะได้รับไฟล์ static ของ Dashboard กลับไปโดยตรง ส่วนคำขอที่ขึ้นต้นด้วย `/v1/` จะถูกส่งต่อเข้าสู่ FastAPI ผ่านเครือข่ายภายในของ Docker ซึ่งไม่มีเส้นทางเชื่อมออกสู่ภายนอก ชั้น API ทำหน้าที่ตรวจสอบสิทธิ์ด้วย JWT บันทึกสัญญาณดิบลงระบบไฟล์ที่ผูกไว้นอก container แล้ว**ตอบรับกลับทันทีก่อนจะประมวลผลด้วยโมเดล AI แบบเบื้องหลัง (asynchronous processing)** เพื่อไม่ให้ผู้ใช้ต้องรอ ส่วนชั้นล่างสุดคือฐานข้อมูล TimescaleDB ซึ่งปิดการเข้าถึงจากภายนอกโดยสิ้นเชิง และเก็บข้อมูลไว้ใน volume ที่แยกอายุการใช้งานออกจากตัว container การจัดวางเช่นนี้ทำให้**พื้นที่ที่ถูกโจมตีได้ (attack surface) จำกัดอยู่ที่ Nginx เพียงจุดเดียว** ขณะที่ข้อมูลถาวรทั้งหมดอยู่นอกวงจรชีวิตของ container จึงสามารถเปลี่ยนรุ่นของระบบได้โดยข้อมูลไม่สูญหาย

**จุดที่ควรชี้ให้กรรมการเห็น 3 จุด**

1. **DB ไม่เปิดพอร์ตออกเน็ต** — ต่างจากไฟล์ dev (`docker-compose.yml`) ที่เปิด `5432:5432` ไว้เพื่อความสะดวกตอนพัฒนา เวอร์ชัน production ตัดทิ้งโดยเจตนา ใครจะแตะ DB ต้องเข้า SSH ก่อนเท่านั้น
2. **API ไม่เปิดพอร์ตออกเน็ตเหมือนกัน** — เข้าถึงได้ผ่าน Nginx ทางเดียว ทำให้บังคับ HTTPS ได้ 100%
3. **`depends_on: condition: service_healthy` เป็นลูกโซ่** — Nginx รอ API healthy, API รอ DB healthy ระบบจึงไม่มีช่วง "เปิดแล้วแต่ยังต่อ DB ไม่ติด"

---

## 4. ประสิทธิภาพและขีดจำกัด (วัดจริง 2026-08-17)

> **สัญลักษณ์:** ✅ = วัดจริงบนเซิร์ฟเวอร์ · 📐 = คำนวณจากคอนฟิกจริง ไม่ได้ทดสอบตรง ๆ
> ทุกตัวเลขในส่วนนี้มีคำสั่งกำกับไว้ให้รันซ้ำเองได้ทั้งหมด

### 4.1 สเปกเซิร์ฟเวอร์ ✅

| รายการ | ค่า |
|---|---|
| ผู้ให้บริการ | Google Cloud Platform — Compute Engine |
| โซน | `asia-southeast1-a` (สิงคโปร์ — ใกล้ไทยที่สุด ทำให้ latency ต่ำ) |
| **CPU** | **2 vCPU** — Intel Xeon @ 2.20GHz |
| **RAM** | **3.8 GB** (ระบบใช้จริง 687 MB — เหลือเยอะ) |
| ดิสก์ | 19.2 GB (ใช้ไป ~81%) |
| OS | Ubuntu 22.04.5 LTS |
| สถาปัตยกรรม | Docker Compose 3 container: Nginx → FastAPI → TimescaleDB |

**คำสั่งตรวจ:**

```bash
nproc && free -h | head -2 && df -h / | tail -1 && lscpu | grep 'Model name'
```

> **วิธีอ่าน:** บรรทัดแรกคือจำนวน core · `available` ในบรรทัด Mem คือแรมที่ยังใช้ได้ · ตัวเลข `Use%` ของดิสก์ **ถ้าเกิน 95% ต้องจัดการทันที** (ดูส่วนที่ 10)

ยืนยันชื่อรุ่นเครื่องจาก GCP โดยตรง (2 vCPU + 4 GB ตรงกับ `e2-medium`):

```bash
curl -s -H 'Metadata-Flavor: Google' http://metadata.google.internal/computeMetadata/v1/instance/machine-type; echo
```

### 4.1.1 ทำไมสเปกนี้ถึงเหมาะกับระบบนี้

| ทางเลือก | เหตุผล |
|---|---|
| **2 vCPU (ไม่ใช่ 1)** | การอนุมานของ AI เป็นงานที่กิน CPU เต็ม ๆ ถ้ามี core เดียว งาน AI จะยึด CPU ทั้งหมดจนคำขออื่นหยุดรอ **การมี 2 core ทำให้ Nginx และ API ยังตอบคำขอปกติได้ขณะที่ AI กำลังทำงาน** ซึ่งจำเป็น เพราะระบบต้องตอบรับการอัปโหลดทันทีแล้วค่อยประมวลผลเบื้องหลัง |
| **RAM 3.8 GB (ไม่ใช่ 2 GB)** | PyTorch พร้อมโมเดลกินหน่วยความจำเป็นหลักหลายร้อยเมกะไบต์ตั้งแต่ตอนโหลด เครื่องระดับ 2 GB เสี่ยงถูกระบบสั่งปิดโปรเซส (OOM) ตอนโหลดโมเดล ซึ่งจะทำให้ระบบล้มแบบกู้เองไม่ได้ |
| **ไม่ใช้ GPU** ★ | เป็นการตัดสินใจที่ตั้งใจ ไม่ใช่ข้อจำกัด — ติดตั้ง PyTorch เวอร์ชัน CPU ทำให้ image เล็กลงจาก ~4 GB เหลือ ~800 MB build เร็วขึ้นมาก และ **ที่ความเร็ว 1.2 วินาทีต่อ session งานระดับนี้ไม่คุ้มกับค่า GPU ที่แพงกว่าหลายเท่า** GPU คุ้มเมื่อประมวลผลเป็นชุดใหญ่พร้อมกัน ไม่ใช่ทีละ session แบบนี้ |
| **โซนสิงคโปร์** | เป็นภูมิภาคของ GCP ที่ใกล้ประเทศไทยที่สุด ระบบส่งสัญญาณ ECG เป็น JSON ก้อนใหญ่ ระยะทางจึงมีผลต่อเวลาตอบจริง |
| **ดิสก์ 19.2 GB** | เพียงพอสำหรับ image + ฐานข้อมูล + ไฟล์สัญญาณในช่วงพัฒนา **แต่เป็นทรัพยากรที่ตึงที่สุดในบรรดาทั้งหมด** (ใช้ไป 81% แล้ว) จึงเป็นตัวที่ต้องเฝ้าดูก่อนเพื่อน |

**หลักฐานว่าสเปกนี้พอดี ไม่ใหญ่เกินและไม่เล็กเกิน:**

| ทรัพยากร | ใช้จริง | เหลือ | สรุป |
|---|---|---|---|
| RAM | 687 MB | 82% | มีที่เหลือรองรับงานพุ่งสูงชั่วคราว ไม่ได้จ่ายเกินจำเป็น |
| CPU | load 0.17 ตอนว่าง | เกือบทั้งหมด | ตันเฉพาะตอนมีงาน AI หลายชิ้นพร้อมกัน |
| ดิสก์ | 81% | 19% | **ตึงที่สุด — ต้องเฝ้าดู** |

**ถ้าถูกถามว่า "ทำไมไม่ใช้เครื่องใหญ่กว่านี้"**

> "เพราะวัดแล้วยังไม่จำเป็นครับ แรมใช้ไปแค่ 18% และ CPU ตันเฉพาะตอนมีคนอัปโหลดพร้อมกันหลายคน ซึ่งไม่ใช่รูปแบบการใช้งานจริงของระบบนี้ **การจ่ายเพิ่มโดยไม่มีข้อมูลว่าคอขวดอยู่ตรงไหนไม่ใช่วิธีที่ถูกต้อง** ผมเลือกวัดก่อนแล้วค่อยปรับครับ ถ้าจำเป็นจริงการเพิ่มสเปกทำได้ในไม่กี่นาทีโดยไม่ต้องแก้โค้ด"

**ถ้าถูกถามว่า "ทำไมไม่ใช้ GPU ทั้งที่เป็นงาน deep learning"**

> "GPU ได้เปรียบเมื่อประมวลผลข้อมูลเป็นชุดใหญ่พร้อมกันครับ แต่ระบบนี้ทำทีละ session ตามที่ผู้ใช้ส่งเข้ามา ซึ่ง CPU ทำได้ใน 1.2 วินาทีอยู่แล้ว **การใช้ GPU จะเพิ่มค่าใช้จ่ายหลายเท่าเพื่อลดเวลาที่ผู้ใช้ไม่ได้รอด้วยซ้ำ** เพราะระบบตอบรับกลับไปก่อนแล้วค่อยประมวลผลเบื้องหลังครับ ส่วนขั้นตอนการเทรนโมเดลเป็นคนละขั้นตอนกัน ทำแยกไว้ต่างหากไม่ได้อยู่บนเซิร์ฟเวอร์ตัวนี้ครับ"

### 4.2 ความเร็วที่วัดได้จริง ✅

| สิ่งที่วัด | ผลที่ได้ (2026-08-17) |
|---|---|
| **AI วิเคราะห์ 1 session** | **เฉลี่ย 1.18 วินาที** · เร็วสุด 0.18 · ช้าสุด 1.72 · p95 1.71 ⚠️ **จาก 3 เคส** |
| เรียก API 1 ครั้งจากภายนอก | **เฉลี่ย 0.094 วินาที** · ช้าสุด 0.302 |
| ยิงพร้อมกัน 20 คำขอ | **เสร็จครบ ไม่มี error** · เร็วสุด 1.042 · กลาง 1.113 · ช้าสุด 1.204 |
| RAM ที่ระบบใช้ | 687 MB / 3.8 GB — แรมไม่ใช่คอขวด |

**คำสั่งที่ 1 — เวลาที่ AI ใช้จริง** (ระบบบันทึก `processing_started_at` / `processing_finished_at` ไว้ทุก session อยู่แล้ว)

ต้องโหลด `.env` และตั้ง `q()` ตามส่วน 6.3 ก่อน แล้วรัน:

```bash
q "SELECT COUNT(*) AS เคส, ROUND(AVG(EXTRACT(EPOCH FROM (processing_finished_at - processing_started_at)))::numeric,2) AS เฉลี่ย, ROUND(MIN(EXTRACT(EPOCH FROM (processing_finished_at - processing_started_at)))::numeric,2) AS เร็วสุด, ROUND(MAX(EXTRACT(EPOCH FROM (processing_finished_at - processing_started_at)))::numeric,2) AS ช้าสุด, ROUND(percentile_cont(0.95) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM (processing_finished_at - processing_started_at)))::numeric,2) AS p95 FROM ecg_sessions WHERE processing_finished_at IS NOT NULL AND processing_started_at IS NOT NULL;"
```

> **วิธีอ่าน:** `เคส` คือจำนวนตัวอย่าง — **ต้องดูตัวเลขนี้เสมอ** ถ้าน้อยกว่า 10 ให้พูดจำนวนเคสควบคู่ไปกับค่าเฉลี่ยทุกครั้ง · `p95` = 95% ของเคสเสร็จภายในเวลานี้ เป็นตัวเลขที่วงการวัดประสิทธิภาพใช้จริง
>
> **ตัวเลขนี้แม่นขึ้นเองทุกครั้งที่มีการอัปโหลด** — รันซ้ำก่อนวันสอบเพื่อได้ค่าล่าสุด

**คำสั่งที่ 2 — เวลาตอบของ API**

```bash
for i in $(seq 10); do curl -sS -o /dev/null -w '%{time_total}\n' https://smartheart-care.duckdns.org/; done | awk '{s+=$1; if($1>m)m=$1} END {printf "เฉลี่ย %.3f วินาที | ช้าสุด %.3f วินาที | จาก %d ครั้ง\n", s/NR, m, NR}'
```

> **วิธีอ่าน:** ค่านี้**รวมการเปิดการเชื่อมต่อ TLS ใหม่ทุกครั้ง** จึงสูงกว่าความเร็วจริงของ API มาก แอปจริงเปิดการเชื่อมต่อครั้งเดียวแล้วใช้ซ้ำ (nginx ตั้ง `keepalive_timeout 65`)

**คำสั่งที่ 3 — ยิงพร้อมกันหลายคำขอ**

```bash
seq 20 | xargs -P 20 -I{} curl -sS -o /dev/null -w '%{time_total}\n' https://smartheart-care.duckdns.org/ | sort -n | awk '{a[NR]=$1} END {printf "เร็วสุด %.3f | กลาง %.3f | ช้าสุด %.3f วินาที | สำเร็จ %d/20\n", a[1], a[int(NR/2)], a[NR], NR}'
```

> **วิธีอ่าน:** สิ่งที่สำคัญที่สุดคือ **`สำเร็จ` ต้องเป็น 20/20** — แปลว่าไม่มีคำขอไหนถูกปฏิเสธหรือ timeout · ถ้าตัวเลข "ช้าสุด" ไม่ต่างจาก "เร็วสุด" มาก แปลว่ารับไหวสบาย
>
> ⚠️ **อย่ายิงหนักกว่า 20 บน production ช่วงใกล้สอบ** ถ้าจะทดสอบจริงจังให้ทำบนเครื่อง dev

### 4.3 รองรับพร้อมกันได้เท่าไร 📐

```
ประมวลผล AI ได้  ~1 session/วินาที  =  ~60 session/นาที
รับคำขออ่านข้อมูลพร้อมกันได้  15 คำขอ  (เกินนั้นเข้าคิว)
```

**คอขวดเรียงตามลำดับที่ชนก่อน:**

| ลำดับ | คอขวด | มาจากไหน | ชนเมื่อไร |
|---|---|---|---|
| 🔴 1 | **CPU 2 cores** | สเปกเครื่อง | มีคนอัปโหลดพร้อมกันตั้งแต่ 3 คนขึ้นไป |
| 🟡 2 | uvicorn 1 worker | `Dockerfile` ไม่ได้ใส่ `--workers` | ใช้ CPU ได้ไม่เต็มทั้ง 2 core |
| 🟢 3 | DB pool 15 connection | `create_engine()` ใช้ค่า default (5+10) | ยังไม่เคยชน เพราะ CPU ตันก่อน |

**คำสั่งยืนยันคอขวดแต่ละตัว:**

```bash
docker exec smartheart_api_prod ps aux | grep -c '[u]vicorn'
```
> ได้ `1` = ยืนยันว่ารัน worker เดียว

```bash
docker stats --no-stream
```
> ดู `CPU %` ของ `smartheart_api_prod` ตอนมีงาน AI วิ่ง — ถ้าเข้าใกล้ 200% แปลว่าใช้ครบทั้ง 2 core แล้ว (Docker นับ 100% ต่อ 1 core)

**แปลเป็นการใช้งานจริง:** ผู้ป่วย 100 คน วัดวันละ 3 ครั้ง = 300 ครั้ง/วัน → ระบบทำเสร็จภายใน **5 นาที** เพดานไม่ใช่ข้อจำกัดสำหรับสเกลของโปรเจกต์นี้

### 4.4 พูดในห้องสอบ 3 ประโยค

> "เซิร์ฟเวอร์เป็น VM **2 core RAM 3.8 GB** บน Google Cloud โซนสิงคโปร์ครับ
>
> AI ใช้เวลาวิเคราะห์ **เฉลี่ย 1.2 วินาทีต่อ session** จากข้อมูลจริงบน production 3 เคส ที่ระบบบันทึกเวลาเริ่มและเวลาเสร็จไว้ทุกครั้ง
>
> คอขวดคือ CPU 2 core ครับ ประมวลผลได้ราว **60 session ต่อนาที** ผมยังไม่ได้ทำ load test อย่างเป็นทางการ แต่ทดสอบยิงพร้อมกัน 20 คำขอแล้ว **เสร็จครบทุกคำขอ ไม่มี error** ช้าสุด 1.2 วินาทีครับ"

### 4.5 ระวัง 3 จุดตอนอ้างตัวเลข

1. **AI 1.18 วินาที มาจาก 3 เคส** — พูดจำนวนเคสออกไปเองพร้อมค่าเฉลี่ยเสมอ
   ✅ *"เฉลี่ย 1.2 วินาที จากเคสจริง 3 เคสครับ ยังเก็บสถิติได้ไม่มาก"*
   ❌ *"เฉลี่ย 1.2 วินาทีครับ"* → โดนถาม "จากกี่เคส" แล้วจะดูเหมือนปกปิด
2. **การทดสอบ 20 คำขอใช้ endpoint `/`** ซึ่งไม่แตะฐานข้อมูลเลย ([`main.py:173`](../main.py:173)) → **ยังไม่ได้ทดสอบ connection pool จริง** ถ้าถูกถามลึกให้ตอบตามนี้
3. **0.094 วินาที ไม่ใช่ความเร็วของ API** — เป็นเวลารวมการเปิด TLS ใหม่ ความเร็วจริงต่อคำขอเร็วกว่านี้มาก

### 4.6 วัดให้แม่นกว่านี้ (ถ้ามีเวลา)

ความเร็ว API ล้วน ๆ ไม่รวม TLS และ Nginx:

```bash
docker exec smartheart_api_prod sh -c 'for i in 1 2 3 4 5; do curl -s -o /dev/null -w "%{time_total}\n" http://localhost:8000/; done'
```
> **วิธีอ่าน:** นี่คือความเร็วของ FastAPI เพียว ๆ ควรต่ำกว่า 0.094 วินาทีมาก ส่วนต่างคือค่าใช้จ่ายของ TLS + Nginx

แยกดูว่า 94 มิลลิวินาทีหมดไปกับอะไร:

```bash
curl -sS -o /dev/null -w 'DNS %{time_namelookup} | เชื่อมต่อ %{time_connect} | TLS %{time_appconnect} | เริ่มได้ข้อมูล %{time_starttransfer} | รวม %{time_total}\n' https://smartheart-care.duckdns.org/
```
> **วิธีอ่าน:** ตัวเลขเป็นสะสม ไม่ใช่แยกส่วน — ค่า TLS ลบด้วยค่าเชื่อมต่อ = เวลาที่ใช้จับมือเข้ารหัสจริง ๆ ปกติจะเป็นก้อนที่ใหญ่ที่สุด

### 4.7 สิ่งที่ยังไม่มี (ตอบตรง ๆ ถ้าถูกถาม)

| ยังไม่มี | ผลกระทบ | ทางแก้ที่รู้อยู่แล้ว |
|---|---|---|
| load test อย่างเป็นทางการ | ตัวเลขรองรับผู้ใช้เป็นการคำนวณ ไม่ใช่ผลทดสอบ | ใช้ `hey` หรือ `ab` บนเครื่อง dev |
| ระบบแจ้งเตือนเมื่อเซิร์ฟเวอร์ล่ม | ต้องเข้าไปดูเองถึงจะรู้ | uptime monitoring |
| การขยายแบบเพิ่มเครื่อง | เป็น VM เครื่องเดียว มี single point of failure | แยก AI worker + คิวงาน |
| การใช้ CPU ครบทั้ง 2 core | uvicorn รัน worker เดียว | `--workers 2` (ระวังแรม เพราะโมเดลถูกโหลดซ้ำต่อ worker) |

> ทั้งหมดนี้เป็นข้อจำกัดที่**รู้ตัวและระบุไว้แล้ว** ไม่ใช่จุดที่มองข้าม — การตอบแบบนี้ได้แต้มมากกว่าการอ้างว่าทำได้ทุกอย่าง

## 5. เข้า SSH ยังไง (3 ทาง)

**ทางที่ 1 — SSH-in-browser (ที่ใช้อยู่ ง่ายสุด ไม่ต้องติดตั้งอะไร)**

GCP Console → Compute Engine → VM instances → แถว `smartheart-server` → กดปุ่ม **SSH**
เปิดหน้าต่างใหม่ ล็อกอินอัตโนมัติด้วยบัญชี Google ที่ใช้อยู่ ปุ่ม **UPLOAD FILE / DOWNLOAD FILE** ด้านบนใช้ย้ายไฟล์เข้า-ออกได้เลย (เช่นดาวน์โหลดไฟล์ backup)

**ทางที่ 2 — gcloud CLI (ถ้าติดตั้งไว้)**

```bash
gcloud compute ssh smartheart-server --project smartheart-care-499317 --zone asia-southeast1-a
```

> หมายเหตุ: เอกสารเก่าในโปรเจกต์ระบุว่าเครื่อง local **ยังไม่มี** `gcloud` CLI ถ้าจะใช้ทางนี้ต้องติดตั้ง Google Cloud SDK ก่อน

**ทางที่ 3 — ดาวน์โหลดไฟล์ออกมาโดยไม่ต้องเข้า SSH**

```bash
gcloud compute scp smartheart-server:~/ไฟล์ที่ต้องการ . --zone asia-southeast1-a
```

**สิ่งแรกที่ต้องทำหลังเข้า SSH ได้** — ไปยืนที่โฟลเดอร์ backend ก่อน เพราะคำสั่ง `docker compose` เกือบทั้งหมดต้องรันจากตรงนั้น

```bash
cd ~/smartheart-care-project/smart-heart-backend && pwd && ls
```

✅ ยืนยันแล้วว่า path นี้ถูกต้อง (ตรวจเมื่อ 2026-08-17)

---

## 6. ★ ตารางถาม → คำสั่ง (ส่วนที่ใช้จริงตอนโดนสั่งหาของ)

> วิธีใช้: หาแถวที่ตรงกับคำถาม → copy คำสั่ง → วางใน SSH
> คำสั่งทุกอันในส่วนนี้เป็น **read-only** ไม่เปลี่ยนแปลงระบบ ยกเว้นที่เขียนกำกับไว้

### 6.1 "ระบบยังทำงานอยู่ไหม"

ดูทุก container พร้อมสถานะ healthy:

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'
```

> อ่านผล: คอลัมน์ Status ต้องขึ้น `Up ... (healthy)` ทั้ง 3 ตัว ถ้าเห็น `(unhealthy)` หรือ `Restarting` → ข้ามไปส่วนที่ 10

เช็กเฉพาะ health ทีละตัว (ตอบสั้น ๆ ว่า `healthy`):

```bash
for c in smartheart_db_prod smartheart_api_prod smartheart_nginx; do printf '%s: ' "$c"; docker inspect --format='{{.State.Health.Status}}' "$c" 2>/dev/null || echo 'ไม่พบ container'; done
```

ยิงจากภายนอกจริง ๆ ว่าเว็บตอบไหม (ต้องได้ `200`):

```bash
curl -sS -o /dev/null -w 'HTTP %{http_code} | เวลาตอบ %{time_total}s\n' https://smartheart-care.duckdns.org/
```

ดูว่า container แต่ละตัวรันมานานแค่ไหน / เคยรีสตาร์ตกี่ครั้ง:

```bash
docker inspect --format='{{.Name}} started={{.State.StartedAt}} restarts={{.RestartCount}}' smartheart_api_prod smartheart_db_prod smartheart_nginx
```

### 6.2 "ขอดู log หน่อย"

Log ล่าสุด 100 บรรทัดของ API:

```bash
docker logs --tail 100 smartheart_api_prod
```

Log แบบไหลสด (กด `Ctrl+C` เพื่อออก):

```bash
docker logs -f --tail 20 smartheart_api_prod
```

เฉพาะ error ใน 1 ชั่วโมงที่ผ่านมา:

```bash
docker logs --since 1h smartheart_api_prod 2>&1 | grep -iE 'error|exception|traceback|refused|failed'
```

Log ของ session ที่ระบุ (แทน `<session_id>` ด้วยรหัสจริง):

```bash
docker logs --since 24h smartheart_api_prod 2>&1 | grep '<session_id>'
```

Log การเข้าเว็บ (Nginx) — ดูว่ามีใครเรียก API บ้าง:

```bash
docker logs --tail 50 smartheart_nginx
```

ถ้า `docker logs` ของ nginx ว่าง ให้อ่านไฟล์ตรง ๆ:

```bash
docker exec smartheart_nginx tail -n 50 /var/log/nginx/access.log
```

```bash
docker exec smartheart_nginx tail -n 50 /var/log/nginx/error.log
```

นับ HTTP status ของ 1000 คำขอล่าสุด (ดูอัตราความผิดพลาดเร็ว ๆ):

```bash
docker logs --tail 1000 smartheart_nginx 2>&1 | grep -oE '" [0-9]{3} ' | sort | uniq -c | sort -rn
```

### 6.3 "ขอดูข้อมูลในฐานข้อมูล"

**ขั้นแรกเสมอ** — โหลดค่าลับจาก `.env` เข้า shell โดยไม่พิมพ์ค่าออกจอ (รันจากโฟลเดอร์ `smart-heart-backend`):

```bash
set -a; . ./.env; set +a; echo "โหลด .env แล้ว (ผู้ใช้ DB: $POSTGRES_USER)"
```

จากนั้นตั้งคำสั่งลัดไว้ใช้ทั้ง session:

```bash
q() { docker exec -i smartheart_db_prod psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"; }
```

ต่อไปนี้เรียกสั้น ๆ ว่า `q "SQL"` ได้เลย

| อาจารย์ถาม | คำสั่ง |
|---|---|
| มีผู้ใช้กี่คน แยกตามบทบาท | `q "SELECT role_id, COUNT(*) FROM users GROUP BY role_id ORDER BY 2 DESC;"` |
| มี session ทั้งหมดกี่ครั้ง แยกตามสถานะ | `q "SELECT status, COUNT(*) FROM ecg_sessions GROUP BY status;"` |
| 10 session ล่าสุดคืออะไร | `q "SELECT session_id, user_id, start_time, status, avg_heart_rate FROM ecg_sessions ORDER BY start_time DESC LIMIT 10;"` |
| วันนี้มีอัปโหลดกี่ครั้ง | `q "SELECT COUNT(*) FROM ecg_sessions WHERE start_time >= CURRENT_DATE;"` |
| ผล AI ของ session นี้คืออะไร | `q "SELECT final_label, final_confidence, risk_level, safety_decision, recommendation FROM session_results WHERE session_id='<session_id>';"` |
| มี alert อะไรบ้าง | `q "SELECT alert_id, severity, title, status, alert_time FROM alerts ORDER BY alert_time DESC LIMIT 10;"` |
| มีเคสที่ AI ปฏิเสธ (REFUSED) กี่เคส | `q "SELECT safety_decision, COUNT(*) FROM session_results GROUP BY safety_decision;"` |
| เคส REFUSED ตกด่านไหน | `q "SELECT session_id, safety_failed_gates_json FROM session_results WHERE safety_decision='REFUSED' ORDER BY created_at DESC LIMIT 5;"` |
| มี session ค้างประมวลผลไหม | `q "SELECT session_id, status, status_updated_at FROM ecg_sessions WHERE status IN ('uploaded','processing') ORDER BY status_updated_at;"` |
| session นี้ตรวจเจอ beat ผิดปกติกี่จังหวะ | `q "SELECT ba.beat_label, COUNT(*) FROM ecg_beats b JOIN beat_analysis ba ON ba.beat_id=b.beat_id WHERE b.session_id='<session_id>' GROUP BY 1;"` |
| ตารางทั้งหมดในฐานข้อมูลมีอะไรบ้าง | `q "\dt"` |
| ตารางนี้มีคอลัมน์อะไร | `q "\d ecg_sessions"` |
| ฐานข้อมูลใหญ่แค่ไหน | `q "SELECT pg_size_pretty(pg_database_size(current_database()));"` |

เข้าโหมดโต้ตอบ (พิมพ์ SQL เองต่อเนื่อง ออกด้วย `\q`):

```bash
docker exec -it smartheart_db_prod psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

> 🔒 **ข้อควรระวังตอนสอบ** — ตาราง `users` มี `email`, `phone`, `password_hash` เป็นข้อมูลส่วนบุคคล ถ้าต้องโชว์จอให้กรรมการดู ให้ `SELECT` เฉพาะคอลัมน์ที่จำเป็น อย่า `SELECT *` และอย่าโชว์ `password_hash` (แม้จะ hash แล้วก็ตาม) — ประโยคนี้พูดออกไปได้เลย เป็นแต้มบวกด้าน privacy

### 6.4 "ไฟล์สัญญาณ ECG เก็บไว้ที่ไหน"

โครงสร้าง: `storage/ปี/เดือน/วัน/<session_id>.bin` (สัญญาณดิบ) + `.meta.json` (ข้อมูลกำกับ)

ดูไฟล์ล่าสุด 10 ไฟล์:

```bash
ls -lt storage/*/*/*/ | head -20
```

หาไฟล์ของ session ที่ระบุ:

```bash
find storage -name '<session_id>*' -exec ls -lh {} \;
```

ดู metadata ของ session:

```bash
cat storage/2026/08/*/<session_id>.meta.json
```

เทียบกับที่ฐานข้อมูลบันทึกไว้ (ต้องตรงกัน):

```bash
q "SELECT file_path, checksum, source_sampling_rate FROM ecg_raw_references WHERE session_id='<session_id>';"
```

เคสที่ประมวลผลล้มเหลว:

```bash
ls -lt storage/failure_cases/ | head
```

พื้นที่ที่ storage กินไป:

```bash
du -sh storage/ artifacts/ && du -sh storage/*/*/*/ | tail -10
```

### 6.5 "โดเมน / ใบรับรอง / เครือข่าย"

วันหมดอายุใบรับรอง (สำคัญ — หมดอายุแล้วแอปจะเชื่อมต่อไม่ได้ทั้งระบบ):

```bash
sudo openssl x509 -enddate -noout -in /etc/letsencrypt/live/smartheart-care.duckdns.org/fullchain.pem
```

หรือดูจากฝั่งนอกโดยไม่ต้องใช้ sudo:

```bash
echo | openssl s_client -connect smartheart-care.duckdns.org:443 -servername smartheart-care.duckdns.org 2>/dev/null | openssl x509 -noout -subject -dates
```

รายการใบรับรองทั้งหมด + กำหนดต่ออายุอัตโนมัติ:

```bash
sudo certbot certificates
```

โดเมนชี้มาที่ IP ถูกตัวไหม (เทียบกับ IP ภายนอกของ VM):

```bash
dig +short smartheart-care.duckdns.org && curl -s ifconfig.me && echo
```

พอร์ตที่เปิดอยู่จริงบนเครื่อง:

```bash
sudo ss -tulpn | grep -E ':80|:443|:8000|:5432'
```

> อ่านผล: ควรเห็นเฉพาะ 80 กับ 443 ที่ผูกกับ `0.0.0.0` ถ้าเห็น 5432 หรือ 8000 ผูกกับ `0.0.0.0` แปลว่ามีการเปิดพอร์ตออกเน็ตโดยไม่ตั้งใจ = ช่องโหว่

### 6.6 "เครื่องเหลือที่เท่าไร / แรมพอไหม"

```bash
df -h / && echo '---' && free -h && echo '---' && uptime
```

Docker กินพื้นที่ไปเท่าไร (image เก่ามักเป็นตัวการหลัก):

```bash
docker system df
```

ดู CPU/RAM ที่แต่ละ container ใช้อยู่ตอนนี้ (กด `Ctrl+C` ออก):

```bash
docker stats --no-stream
```

หา 10 โฟลเดอร์ที่กินที่มากสุดใน home:

```bash
du -h --max-depth=2 ~ 2>/dev/null | sort -rh | head -10
```

> 📌 **สถานะที่เคยเห็น: ใช้ไป 80.9% ของ 19.2 GB** — ควรรู้ตัวเลขนี้ไว้ก่อนโดนถาม ถ้าเกิน 90% ให้ดูส่วนที่ 10 หัวข้อ "ดิสก์ใกล้เต็ม"

### 6.7 "ตอนนี้รันโค้ดเวอร์ชันไหนอยู่"

commit ที่ deploy อยู่:

```bash
git log -1 --format='%H%n%h %s%n%ci'
```

มีไฟล์ถูกแก้บนเซิร์ฟเวอร์โดยไม่ผ่าน git ไหม (ควรว่างเปล่า):

```bash
git status --porcelain && echo '(ว่าง = สะอาด ถูกต้อง)'
```

image ที่แต่ละ container ใช้อยู่จริง:

```bash
docker inspect --format='{{.Name}} → {{.Config.Image}}' smartheart_api_prod smartheart_db_prod smartheart_nginx
```

Dashboard ที่เสิร์ฟอยู่ build เมื่อไร:

```bash
ls -l ../smartheart-dashboard/dist/index.html
```

ตรวจว่าโมเดล AI ที่รันอยู่ ตรงกับที่ manifest บันทึกไว้ไหม (หลักฐานเชิง traceability):

```bash
docker exec smartheart_api_prod sha256sum smartheart_hybrid_engine_v1/cnn_lstm/weights.pt smartheart_hybrid_engine_v1/fusion/fusion_weights.pt smartheart_hybrid_engine_v1/safety/safety_gate.json
```

แล้วเทียบกับไฟล์ manifest ของรุ่นนั้น:

```bash
cat release-manifests/smartheart-186a0497c12f.json
```

> 🎤 นี่คือคำสั่งที่ "โชว์ของ" ได้ดีที่สุดในเอกสารนี้ — ถ้ากรรมการถามว่าพิสูจน์ได้ไหมว่าโมเดลไม่ถูกสลับ ให้รัน 2 คำสั่งนี้แล้วชี้ว่า hash ตรงกัน

### 6.8 "ลองเรียก API ให้ดูหน่อย"

Health check (ไม่ต้องล็อกอิน):

```bash
curl -s https://smartheart-care.duckdns.org/ | head -c 300; echo
```

ดูว่า API ต้องการ token จริง (ควรได้ `401` = ระบบกันคนไม่มีสิทธิ์ได้):

```bash
curl -s -o /dev/null -w 'ไม่มี token ได้ HTTP %{http_code}\n' https://smartheart-care.duckdns.org/v1/sessions
```

ทดสอบล็อกอินแล้วเก็บ token (⚠️ **จะพิมพ์รหัสผ่านลงจอ** ถ้ามีคนดูอยู่ ให้ใช้ `read -s` แทน):

```bash
read -s -p 'password: ' PW; echo; TOKEN=$(curl -s -X POST https://smartheart-care.duckdns.org/v1/auth/login -H 'Content-Type: application/json' -d "{\"email\":\"<อีเมล>\",\"password\":\"$PW\"}" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("access_token",""))'); PW=; echo "ได้ token ยาว ${#TOKEN} ตัวอักษร"
```

ใช้ token เรียกข้อมูล:

```bash
curl -s -H "Authorization: Bearer $TOKEN" https://smartheart-care.duckdns.org/v1/sessions | head -c 500; echo
```

รายการ endpoint ทั้งหมดดูได้จากหน้าเอกสารอัตโนมัติของ FastAPI (ถ้าเปิดไว้):

```bash
curl -s https://smartheart-care.duckdns.org/openapi.json | python3 -c 'import sys,json; [print(m.upper(), p) for p,v in json.load(sys.stdin)["paths"].items() for m in v]'
```

### 6.9 คำสั่งฉุกเฉินที่ **เปลี่ยนระบบ** (ใช้เมื่อจำเป็นเท่านั้น)

รีสตาร์ตเฉพาะ API (ไม่แตะ DB, ข้อมูลไม่หาย, ระบบดับราว 10–30 วินาที):

```bash
docker restart smartheart_api_prod
```

โหลด config Nginx ใหม่โดยไม่ตัดการเชื่อมต่อ:

```bash
docker exec smartheart_nginx nginx -t && docker exec smartheart_nginx nginx -s reload
```

> `nginx -t` คือการตรวจไวยากรณ์ก่อน ถ้าไม่ผ่านจะไม่ reload — อย่าข้ามขั้นนี้

---

## 7. กล่องแดง — คำสั่งที่ห้ามพิมพ์เด็ดขาด

```
╔═══════════════════════════════════════════════════════════════════╗
║  ⛔ ห้ามพิมพ์บนเซิร์ฟเวอร์ production                              ║
╠═══════════════════════════════════════════════════════════════════╣
║  docker compose down -v      ← ลบ volume = ลบฐานข้อมูลทั้งหมด     ║
║  docker volume rm ...        ← เหมือนกัน กู้ไม่ได้                 ║
║  docker volume prune         ← ลบ volume ที่ไม่มี container ใช้    ║
║  docker system prune -a --volumes  ← ล้างทุกอย่างรวม volume        ║
║  docker compose down         ← หยุดทั้งระบบพร้อมกัน (ไม่จำเป็น)    ║
║  docker compose up -d        ← ไม่ใส่ --no-deps จะ recreate DB ด้วย║
║  git pull / git checkout <branch>  ← ต้อง fetch + switch --detach  ║
║                                      ไปที่ commit ที่ระบุเท่านั้น   ║
║  git push --force            ← ทำลายประวัติ                       ║
║  แก้ไฟล์ .env หรือ nginx.conf ตรง ๆ โดยไม่ backup ก่อน            ║
║  เปลี่ยนชื่อ volume db_data_prod                                  ║
╚═══════════════════════════════════════════════════════════════════╝
```

**ถ้าจะทำอะไรที่ไม่แน่ใจ ให้ถามตัวเอง 3 ข้อ**
1. คำสั่งนี้แตะ volume หรือ container `smartheart_db_prod` ไหม → ถ้าใช่ **หยุด**
2. มี backup ที่ verify checksum แล้วภายในวันนี้ไหม → ถ้าไม่มี **backup ก่อน** (ส่วนที่ 8.3)
3. ถ้าพังแล้วถอยกลับยังไง → ถ้าตอบไม่ได้ **อย่าทำ**

> 🎤 **ประโยคที่ใช้ได้ถ้ากรรมการถามระหว่างสอบว่า "ลองลบดูสิ"** — "ขออนุญาตไม่รันครับ เพราะเป็นฐานข้อมูล production ที่มีข้อมูลสุขภาพจริง ผมมีสภาพแวดล้อม dev แยกที่สาธิตให้ดูได้ครับ"

---

## 8. ขั้นตอน deploy รุ่นใหม่ (9 เฟส)

> ส่วนนี้เป็นฉบับ **อธิบายว่าแต่ละเฟสกันปัญหาอะไร** ถ้าจะลงมือจริงให้เปิด [`PRODUCTION_RUNBOOK.md`](PRODUCTION_RUNBOOK.md) คู่กัน (เป็นฉบับคำสั่งล้วน ภาษาอังกฤษ)
>
> ⚠️ **runbook เขียนอ้าง branch `codex/ai-alignment`** ซึ่งเป็นชื่อรุ่นเดิม ตอน deploy จริงให้แทนด้วย branch/commit ที่กำลังจะปล่อยจริง

### 8.1 เฟส 1 — ตรวจรับรุ่นบนเครื่องตัวเอง

ทำอะไร: commit ให้สะอาด → รัน backend tests + Python compile + Dashboard build + `flutter analyze` → สร้าง manifest

```powershell
.\deployment\new_release_manifest.ps1 -PreviousCommit <commit-ที่รันอยู่บน-production>
```

**กันอะไร:** กันการเอาโค้ดที่ยังเทสต์ไม่ผ่านขึ้นเซิร์ฟเวอร์ และสร้าง "ใบกำกับรุ่น" ไว้พิสูจน์ย้อนหลัง

manifest ที่ได้หน้าตาแบบนี้ (ของจริงในโปรเจกต์):

```json
{
  "release_id": "smartheart-186a0497c12f",
  "source_commit": "186a0497c12fc969db8f4c14087700501ca111df",
  "previous_commit": "81018e9a46d093d976b212e9c6e133ff7a335f21",
  "deployment_status": "candidate_not_deployed",
  "required_migrations": [ "...4 ไฟล์..." ],
  "artifacts_sha256": { "cnn_lstm/weights.pt": "9b8205...", "...": "..." },
  "verification": { "backend_tests": "103 passed", "dashboard_build": "passed" }
}
```

> **`previous_commit` คือหัวใจของ rollback** — ถ้าไม่จดไว้ตอนนี้ เวลาของพังจะไม่รู้ว่าต้องถอยกลับไปตรงไหน

### 8.2 เฟส 2 — Preflight บนเซิร์ฟเวอร์ (read-only ไม่เปลี่ยนอะไร)

```bash
git fetch origin
git switch --detach <release-commit>
bash smart-heart-backend/deployment/preflight_server.sh <release-commit>
```

สคริปต์จะตรวจ 7 ข้อ แล้วหยุดทันทีที่ข้อใดข้อหนึ่งไม่ผ่าน (`set -euo pipefail`):
HEAD ตรง commit ที่ระบุ · worktree สะอาด · มีไฟล์ `.env` · Dashboard build แล้ว · compose ไฟล์ valid · container ทั้ง 3 ตัวมีอยู่จริง

**ทำไม `switch --detach` ไม่ใช่ `git pull`:** `pull` จะดึงยอด branch ล่าสุด ณ ตอนนั้น ซึ่งอาจมี commit ที่ยังไม่ได้เทสต์ปนมา ส่วน `switch --detach <commit>` ล็อกไปที่จุดที่ตรวจแล้วเป๊ะ ๆ

### 8.3 เฟส 3 — Backup ที่พิสูจน์ได้ว่าใช้ได้จริง

```bash
set -a; . smart-heart-backend/.env; set +a
bash smart-heart-backend/deployment/backup_production.sh
```

สคริปต์เก็บ: dump ฐานข้อมูล (`-Fc` custom format) + compose + nginx.conf + `.env` + commit ปัจจุบัน + `docker ps` + `docker inspect` แล้วสร้าง SHA-256 และ **รัน `sha256sum -c` ตรวจซ้ำทันที** ผลลัพธ์ไปอยู่ที่ `~/smartheart-backups/predeploy-<เวลา UTC>/`

**จุดที่คนมักพลาด:** backup ที่ยังอยู่บน VM เดียวกับระบบ **ไม่นับเป็น backup** เพราะถ้า VM หาย backup หายด้วย ต้องดาวน์โหลดออกมา (ปุ่ม DOWNLOAD FILE ในหน้า SSH)

### 8.4 เฟส 4 — Build โดยยังไม่สลับระบบ

```bash
cd smartheart-dashboard && npm ci && npm run build
cd ../smart-heart-backend && docker compose --env-file .env -f docker-compose.prod.yml build api
```

**กันอะไร:** build ใช้เวลาหลายนาทีและอาจล้มเหลว การ build ก่อนแล้วค่อยสลับ ทำให้ช่วงเวลาที่ระบบดับสั้นที่สุด (ระบบเก่ายังรันอยู่ตลอดช่วง build)

> `npm ci` ≠ `npm install` — `ci` ติดตั้งตาม `package-lock.json` เป๊ะ ๆ ได้ผลเหมือนเดิมทุกครั้ง ส่วน `install` อาจอัปเวอร์ชันย่อยให้เอง

### 8.5 เฟส 5 — Migration ฐานข้อมูล

```bash
set -a; . .env; set +a
bash deployment/migrate_production.sh
```

รัน 4 ไฟล์ **ตามลำดับ** ด้วย `ON_ERROR_STOP=1` (เจอ error แล้วหยุดทันที ไม่รันต่อ):

| ลำดับ | ไฟล์ | เพิ่มอะไร |
|---|---|---|
| 1 | `20260802_add_fusion_calibration_audit.sql` | คอลัมน์บันทึกการ calibrate ของ fusion |
| 2 | `20260802_add_safety_gate_audit.sql` | คอลัมน์บันทึกผล safety gate |
| 3 | `20260802_add_decision_contract_audit.sql` | คอลัมน์บันทึก decision contract |
| 4 | `20260802_add_alert_processing_contract.sql` | คอลัมน์/ตารางฝั่ง alert |

**ทำไมต้อง migrate ก่อนสลับ API:** API รุ่นใหม่จะเขียนลงคอลัมน์ใหม่ ถ้าสลับ API ก่อนแล้วค่อย migrate จะมีช่วงที่ API เขียนลงคอลัมน์ที่ยังไม่มี = error ทุกคำขอ

**ทำไม migration ทั้ง 4 เป็นแบบ additive:** เพิ่มคอลัมน์อย่างเดียว ไม่ลบ ไม่แก้ของเดิม → API รุ่นเก่ายังทำงานได้ปกติหลัง migrate = ยัง rollback ได้โดยไม่ต้อง restore DB

### 8.6 เฟส 6 — สลับบริการแบบควบคุม

```bash
docker compose --env-file .env -f docker-compose.prod.yml up -d --no-deps api
docker compose --env-file .env -f docker-compose.prod.yml up -d --no-deps nginx
docker compose --env-file .env -f docker-compose.prod.yml ps
```

**`--no-deps` คือคำที่สำคัญที่สุดในเอกสารนี้** — แปลว่า "สร้างใหม่เฉพาะบริการที่ระบุ ห้ามแตะบริการที่มันพึ่งพา" ถ้าไม่ใส่ compose จะ recreate `db` ตามไปด้วย ซึ่งเสี่ยงกับข้อมูลโดยไม่จำเป็น

### 8.7 เฟส 7 — Smoke test

```bash
bash deployment/smoke_production.sh <release-commit>
```

อัตโนมัติ 4 ข้อ: เว็บตอบ · DB healthy · API healthy · โหลดโมเดลเข้าได้จริง (`ModelLoaderService`)

**แล้วต้องทำมือต่ออีก** (สคริปต์เตือนไว้เอง เพราะต้องใช้บัญชีจริง):
ล็อกอิน 3 บทบาท · เปิด session เดิมได้ · อัปโหลด fixture ใหม่ได้ · lifecycle ครบ (uploaded → processing → completed) · เคส Normal/PAC/PVC/REFUSED · endpoint `signal`/`beats`/`analysis`/`alerts` · เคสที่ต้องถูกปฏิเสธสิทธิ์ต้องถูกปฏิเสธจริง

**บันทึกผลเป็นเวลาและ HTTP code เท่านั้น — ห้ามเก็บ token หรือข้อมูลผู้ป่วยลง manifest**

### 8.8 เฟส 8 — ตัดสินใจ: จบ หรือ ถอย

ถ้าผ่านหมด → เปลี่ยน `deployment_status` ใน manifest เป็น `deployed` แล้วเฝ้า log ต่ออีกระยะ
ถ้าไม่ผ่าน → ส่วนที่ 9

### 8.9 เฟส 9 — บันทึกหลักฐาน

ต้องจดครบ 10 อย่าง: release commit · previous commit · SHA-256 ของ manifest · path + checksum ของ backup · image ที่ใช้ · ผล migration · ผล smoke · ชื่อคนที่ deploy · เวลา UTC · ผลการตัดสินใจ

> 🎤 **นี่คือส่วนที่ทำให้โปรเจกต์ดูเป็นระดับ production จริง** — ถ้ากรรมการถามว่า "ต่างจากโปรเจกต์นักศึกษาทั่วไปยังไง" ตอบเรื่องนี้ได้เต็มปาก

---

## 9. Rollback — เมื่อไร และทำยังไง

### 9.1 ⚠️ ทำก่อน: จดจุดกลับให้แน่นอน

ตอนนี้ image ของ API ใช้ tag `smart-heart-backend-api:release` ซึ่ง **เป็น tag ที่ชี้ไปที่ image ใหม่ได้ทุกครั้งที่ build** ถ้า build ทับแล้วอยากถอย จะไม่มีจุดอ้างอิงเหลือ

**ป้องกันด้วยการจด image ID (เลข sha256 ที่เปลี่ยนไม่ได้) เก็บไว้:**

```bash
docker inspect --format='{{.Id}}' smart-heart-backend-api:release | tee ~/current-api-image-id.txt
```

ดูว่ายังมี image รุ่นเก่าเหลืออยู่ให้ถอยกลับไหม:

```bash
docker image ls --format 'table {{.Repository}}:{{.Tag}}\t{{.ID}}\t{{.Size}}\t{{.CreatedSince}}' | grep -i smartheart
```

> ถ้าเห็นแค่บรรทัดเดียว = **ตอนนี้ยังไม่มีรุ่นเก่าให้ถอยกลับ** ต้อง build จาก commit เก่าใหม่ ซึ่งใช้เวลาหลายนาที ให้เผื่อเวลาไว้

**เวลาถอยจริงให้ใช้ image ID แทน tag** ในไฟล์ `.env`:

```
SMARTHEART_API_IMAGE=sha256:<image-id-ที่จดไว้>
```

### 9.2 เมื่อไรถึงต้องถอย

**ถอยทันทีถ้าเจอข้อใดข้อหนึ่ง (ไม่ต้องรอ ไม่ต้องดีเบัก)**

| อาการ | ทำไมถึงต้องถอยทันที |
|---|---|
| container ไม่ healthy | ระบบใช้งานไม่ได้อยู่แล้ว |
| โหลดโมเดล/calibration/contract ไม่สำเร็จ (strict load fail) | AI จะทำงานผิดโดยไม่แจ้งเตือน |
| migration error | โครงสร้างฐานข้อมูลอาจค้างกลางทาง |
| API schema เพี้ยน | แอปมือถือของผู้ใช้จริงจะพังทั้งหมด |
| เจอ NaN / Infinity ในผลลัพธ์ | ตัวเลขที่ส่งให้หมอเชื่อถือไม่ได้ |
| PVC/PAC สลับกัน | ผลวินิจฉัยผิดคลาส = อันตรายที่สุด |
| ประมวลผลล้มเหลวซ้ำ ๆ | มีบั๊กเชิงระบบ |
| **สิทธิ์รั่ว** (เห็นข้อมูลคนอื่น) | ละเมิดความเป็นส่วนตัว ร้ายแรงสุด |

**ขั้นตอนถอย 6 ข้อ**

1. หยุดส่ง test upload ใหม่ทั้งหมดก่อน
2. เก็บหลักฐานไว้ก่อนแก้ (ไม่งั้นจะไม่รู้ว่าเกิดอะไรขึ้น):

```bash
docker logs --since 30m smartheart_api_prod > ~/rollback-api.log 2>&1; docker logs --since 30m smartheart_nginx > ~/rollback-nginx.log 2>&1; docker inspect smartheart_api_prod smartheart_nginx smartheart_db_prod > ~/rollback-inspect.json; ls -lh ~/rollback-*
```

3. แก้ `SMARTHEART_API_IMAGE` ใน `.env` กลับเป็น image เดิม (ค่าที่จดไว้จาก `previous_commit`)
4. สร้างเฉพาะ API และ Nginx ใหม่ — **ห้ามแตะ DB**:

```bash
docker compose --env-file .env -f docker-compose.prod.yml up -d --no-deps api nginx
```

5. ทดสอบซ้ำ: health + ล็อกอิน + เปิด session เดิม
6. **ไม่ต้อง restore ฐานข้อมูล** — คอลัมน์ที่ migration เพิ่มไว้เป็น additive อยู่ต่อได้ไม่มีปัญหา จะ restore ก็ต่อเมื่อ **ยืนยันแล้วว่าข้อมูล/โครงสร้างเสียหายจริง และได้รับอนุมัติแล้วเท่านั้น**

> 🎤 **คำถามที่มักตามมา: "ทำไมไม่ restore DB ทุกครั้งให้ชัวร์?"** — เพราะ restore จะทำให้ข้อมูลที่ผู้ใช้อัปโหลดมา *หลัง* จุด backup หายไปหมด การถอยเฉพาะ API จึงปลอดภัยกว่าเสมอ ถ้า schema เป็น additive

---

## 10. Troubleshooting — ไล่ตามอาการ

### อาการ: เว็บ/แอปเข้าไม่ได้เลย

ไล่จากนอกเข้าใน ทีละชั้น:

```bash
curl -sI https://smartheart-care.duckdns.org/ | head -3
```

| ผลที่ได้ | แปลว่า | ไปดูต่อที่ |
|---|---|---|
| ต่อไม่ติดเลย / timeout | Nginx ตาย หรือ firewall / DNS ผิด | `docker ps` + `dig` (5.5) |
| SSL error | ใบรับรองหมดอายุ | 5.5 → ต่ออายุ certbot |
| 502 Bad Gateway | Nginx อยู่ แต่ต่อ API ไม่ได้ | log ของ API (5.2) |
| 200 | เว็บปกติ ปัญหาอยู่ที่แอปหรือเครือข่ายฝั่งผู้ใช้ | ดูหัวข้อถัดไป |

### อาการ: แอปขึ้น "Cloud registration failed" / ล็อกอินไม่ได้

สาเหตุที่เคยเจอจริง 3 แบบ ตรวจตามลำดับนี้:

1. **อีเมลหรือเบอร์ซ้ำ** — คอลัมน์ `email` และ `phone` เป็น `UNIQUE` สมัครซ้ำจะถูกปฏิเสธ:

```bash
q "SELECT user_id, role_id FROM users WHERE email='<อีเมล>' OR phone='<เบอร์>';"
```

2. **เครือข่าย (เช่น WiFi มหาลัย) บล็อก TLS ปลายทาง** — ทดสอบด้วยเน็ตมือถือเทียบ ถ้าเน็ตมือถือผ่านแต่ WiFi ไม่ผ่าน = เครือข่าย ไม่ใช่เซิร์ฟเวอร์
3. **ตัวแอปที่ลงในเครื่องเป็นบิลด์เก่า** ที่ยังชี้ไปที่ IP เครื่อง dev — ตรวจ `_env` ใน [`endpoints.dart`](../../SmartHeart-Care-App/lib/core/api/endpoints.dart:7) ต้องเป็น `_Env.cloud`

**ตัดสินว่าเป็นฝั่งไหนได้ใน 1 คำสั่ง** — ถ้าคำขอวิ่งมาถึงเซิร์ฟเวอร์จริง จะมีบรรทัดโผล่ใน log Nginx:

```bash
docker logs --since 10m smartheart_nginx 2>&1 | grep -E 'auth/(login|register)'
```

> ไม่มีบรรทัดเลย = คำขอไปไม่ถึงเซิร์ฟเวอร์ → ปัญหาอยู่ฝั่งเครือข่าย/แอป **ไม่ใช่ backend** (ข้อนี้ช่วยประหยัดเวลาดีบักได้มาก)

### อาการ: อัปโหลดได้ แต่ผลไม่ออก (ค้างที่ processing)

```bash
q "SELECT session_id, status, status_message, status_updated_at FROM ecg_sessions ORDER BY status_updated_at DESC LIMIT 10;"
```

```bash
docker logs --since 1h smartheart_api_prod 2>&1 | grep -iE 'error|traceback|refused' | tail -30
```

ตรวจว่าไฟล์สัญญาณเขียนลงดิสก์จริงไหม (ถ้าดิสก์เต็มจะเขียนไม่ได้):

```bash
find storage -name '<session_id>*' -ls; df -h /
```

### อาการ: container ขึ้น unhealthy หรือรีสตาร์ตวนซ้ำ

```bash
docker inspect --format='{{json .State.Health}}' smartheart_api_prod | python3 -m json.tool | tail -30
```

ดูสาเหตุที่ตายครั้งล่าสุด:

```bash
docker inspect --format='ExitCode={{.State.ExitCode}} OOMKilled={{.State.OOMKilled}} Error={{.State.Error}}' smartheart_api_prod
```

> `OOMKilled=true` = แรมไม่พอ (PyTorch กินแรมเยอะตอนโหลดโมเดล) → ดู `free -h`

### อาการ: ดิสก์ใกล้เต็ม

หาตัวการก่อน:

```bash
docker system df && du -sh storage/ artifacts/ ~/smartheart-backups/ 2>/dev/null
```

ที่ **ลบได้ปลอดภัย** ตามลำดับความเสี่ยงจากน้อยไปมาก:

1. image เก่าที่ไม่มี container ใช้ (ปลอดภัยที่สุด แต่ **อย่าลบ image ของรุ่นก่อนหน้าที่ใช้ rollback**):

```bash
docker image ls --format 'table {{.Repository}}:{{.Tag}}\t{{.Size}}\t{{.CreatedSince}}'
```

2. ไฟล์ debug ใน `artifacts/debug/` (ไฟล์ `.npy` เป็นผลกลาง ๆ ไว้ตรวจสอบ ลบแล้วระบบยังทำงานปกติ) — ดูขนาดก่อน:

```bash
du -sh artifacts/debug/ && ls artifacts/debug/ | wc -l
```

3. backup เก่าใน `~/smartheart-backups/` — **ต้องดาวน์โหลดออกไปเก็บที่อื่นก่อนลบเท่านั้น**

❌ **ห้ามลบ** `storage/` (ไฟล์ ECG จริงของผู้ใช้) และ volume `db_data_prod`

---

## 11. ตารางอ้างอิง

### 11.1 ไฟล์ในโฟลเดอร์ `deployment/`

| ไฟล์ | ทำอะไร | รันที่ไหน |
|---|---|---|
| `DEPLOYMENT_GUIDE.md` | **เอกสารนี้** — ฉบับอธิบาย + ค้นหาด่วน | อ่าน |
| `PRODUCTION_RUNBOOK.md` | ฉบับคำสั่งล้วน ภาษาอังกฤษ 9 เฟส | อ่าน |
| `preflight_server.sh` | ตรวจ 7 ข้อก่อน deploy (read-only) | เซิร์ฟเวอร์ |
| `backup_production.sh` | dump DB + config + checksum | เซิร์ฟเวอร์ |
| `migrate_production.sh` | รัน migration 4 ไฟล์ตามลำดับ | เซิร์ฟเวอร์ |
| `smoke_production.sh` | ทดสอบเร็ว 4 ข้อหลัง deploy | เซิร์ฟเวอร์ |
| `new_release_manifest.ps1` | สร้าง manifest + hash โมเดล | เครื่อง Windows |
| `release_manifest.template.json` | แม่แบบ manifest | - |

### 11.2 ตัวแปรใน `.env` บนเซิร์ฟเวอร์

| ตัวแปร | บังคับ? | ถ้าไม่มีจะเกิดอะไร |
|---|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | ✅ | compose ปฏิเสธการรัน |
| `ENVIRONMENT=production` | ✅ | API ไม่บังคับ JWT_SECRET |
| `JWT_SECRET` | ✅ | API ไม่ยอมสตาร์ตใน production |
| `ALLOWED_ORIGINS` | ✅ | Dashboard ถูก CORS บล็อก |
| `TIMESCALE_IMAGE` / `NGINX_IMAGE` / `SMARTHEART_API_IMAGE` | ✅ | compose ปฏิเสธการรัน (กัน `latest`) |
| `ENABLE_LLM_EXPLANATION` | ไม่ | default `false` |
| `GEMINI_API_KEY` | ไม่ | default ว่าง |

ดูว่ามีตัวแปรอะไรบ้าง **โดยไม่โชว์ค่าลับ**:

```bash
cut -d= -f1 .env | grep -v '^#' | grep -v '^$'
```

### 11.3 API endpoints ทั้งหมด (จาก `main.py`)

| Method | Path | หมวด |
|---|---|---|
| GET | `/` | Health |
| POST | `/v1/auth/register` · `/v1/auth/login` | Auth |
| GET | `/v1/auth/me` | Auth |
| GET | `/v1/permissions` | สิทธิ์ |
| POST | `/v1/permissions/grant` · `/v1/permissions/revoke` | สิทธิ์ |
| GET | `/v1/patients` | หมอ/ผู้ดูแล |
| POST | `/v1/sessions` | อัปโหลด ECG |
| GET | `/v1/sessions` · `/v1/sessions/stats` | รายการ |
| GET | `/v1/sessions/{id}/status` | สถานะประมวลผล |
| GET | `/v1/sessions/{id}/signal` · `/v1/sessions/{id}/beats` | สัญญาณ/จังหวะ |
| GET | `/v1/analysis/{id}` | ผล AI |
| GET | `/v1/alerts` | การแจ้งเตือน |

### 11.4 ตารางฐานข้อมูล 15 ตาราง

| กลุ่ม | ตาราง |
|---|---|
| ผู้ใช้และสิทธิ์ | `roles`, `users`, `access_permissions`, `devices` |
| การวัด | `ecg_sessions`, `ecg_raw_references`, `health_notes` |
| ผลระดับ session | `session_results`, `alerts` |
| ผลระดับหน้าต่างเวลา | `ecg_windows`, `rr_features`, `window_morphology_features`, `ai_analysis` |
| ผลระดับจังหวะหัวใจ | `ecg_beats`, `beat_analysis` |

ค่าใน `ecg_sessions.status`: `uploaded` → `processing` → `completed` / `refused` / `failed`
ค่าใน `session_results.safety_decision`: `PASSED` / `REFUSED`

---

## 12. คำถามที่กรรมการน่าจะถาม + คำตอบ

**Q: ระบบ deploy ไว้ที่ไหน ใช้บริการอะไร**
A: Google Cloud Platform, Compute Engine VM ชื่อ `smartheart-server` โซน `asia-southeast1-a` (สิงคโปร์ เลือกเพราะ latency ต่ำสุดสำหรับผู้ใช้ในไทย) รัน Ubuntu 22.04 LTS ใช้ Docker Compose คุม 3 container และเปิดสาธารณะที่ `https://smartheart-care.duckdns.org`

**Q: ทำไมใช้ Docker**
A: 3 เหตุผล — (1) สภาพแวดล้อมเหมือนกันทั้งเครื่อง dev และ production ตัดปัญหา "เครื่องผมรันได้" (2) แยกฐานข้อมูล/API/Nginx ออกจากกัน อัปเดตทีละส่วนได้โดยไม่กระทบตัวอื่น (3) rollback ทำได้ด้วยการชี้กลับไป image เดิม ไม่ต้องรื้อติดตั้งใหม่

**Q: ฐานข้อมูลปลอดภัยยังไง**
A: ไม่เปิดพอร์ต 5432 ออกอินเทอร์เน็ตเลย (ในไฟล์ compose ของ production ตัดส่วน `ports` ทิ้งโดยเจตนา) เข้าถึงได้เฉพาะจากเครือข่ายภายใน Docker และคนที่มีสิทธิ์ SSH เท่านั้น รหัสผ่านอยู่ในไฟล์ `.env` ที่ไม่ถูก commit ขึ้น git

**Q: ข้อมูลผู้ป่วยส่งผ่านเน็ตแบบเข้ารหัสไหม**
A: ครับ HTTPS/TLS 1.2–1.3 ด้วยใบรับรองจาก Let's Encrypt และ Nginx บังคับ redirect 301 จาก HTTP ไป HTTPS ทุกคำขอ ฝั่งแอปมือถือชี้ไปที่ `https://` โดยตรง

**Q: ถ้า deploy แล้วพังจะทำยังไง**
A: มี rollback path ที่เขียนไว้ล่วงหน้า — backup + verify checksum ก่อนแตะทุกครั้ง, migration ออกแบบเป็น additive ทำให้ API รุ่นเก่ายังทำงานได้หลัง migrate, เวลาถอยจึงเปลี่ยนแค่ image ของ API แล้ว `up -d --no-deps` โดยไม่แตะฐานข้อมูลเลย ข้อมูลที่ผู้ใช้อัปโหลดระหว่างนั้นจึงไม่หาย

**Q: พิสูจน์ได้ไหมว่าโมเดล AI ที่รันบนเซิร์ฟเวอร์คือตัวเดียวกับที่รายงานผลไว้**
A: ได้ครับ ทุกรุ่นมี release manifest เก็บ SHA-256 ของไฟล์โมเดลและ contract ทั้ง 9 ไฟล์ ผมสามารถรัน `sha256sum` ในตัว container แล้วเทียบกับ manifest ให้ดูได้เดี๋ยวนี้ *(แล้วรันคำสั่งในส่วน 6.7 ให้ดู)*

**Q: ใครแตะเซิร์ฟเวอร์ได้บ้าง**
A: เข้าผ่าน GCP IAM ของบัญชีที่ได้รับสิทธิ์เท่านั้น ไม่มีการเปิด SSH ด้วยรหัสผ่าน และ `.env` ที่มีความลับไม่เคยขึ้น git

**Q: ระบบนี้พร้อมใช้กับผู้ป่วยจริงหรือยัง**
A: ยังครับ ระบบนี้เป็น engineering prototype ไม่ใช่อุปกรณ์การแพทย์ที่ได้รับการรับรอง ค่าความน่าจะเป็นที่แสดงเป็นตัวชี้วัดเชิงวิศวกรรม ไม่ใช่ diagnosis probability ที่ผ่านการตรวจสอบทางคลินิก และ threshold ต่าง ๆ มาจาก experiment contract ไม่ใช่มาตรฐานฉุกเฉินสากล *(ตอบตรง ๆ แบบนี้ได้แต้มมากกว่าเลี่ยง)*

**Q: ถ้าเซิร์ฟเวอร์ล่มตอนกลางคืน รู้ได้ยังไง**
A: ตอนนี้ยังไม่มีระบบแจ้งเตือนอัตโนมัติครับ มีแค่ `restart: always` ที่ทำให้ container ที่ตายกลับมาเองและ healthcheck ที่ทำเครื่องหมาย unhealthy ไว้ให้ตรวจย้อนหลังได้ การเพิ่ม uptime monitoring เป็นงานลำดับถัดไปที่ผมระบุไว้แล้ว *(ยอมรับข้อจำกัดแล้วบอกแผนต่อ ดีกว่าอ้างว่ามี)*

---

## 13. ช่องที่ต้องเติมเอง (เข้า SSH ครั้งเดียวจบ)

ก่อนวันสอบ ให้เข้า SSH หนึ่งครั้งแล้วรันชุดคำสั่งข้างล่าง จากนั้นเอาค่าที่ได้มาเติมในตารางนี้

```bash
echo "=== 1. path ของ repo ==="; find ~ -maxdepth 4 -name docker-compose.prod.yml 2>/dev/null
echo "=== 2. container ที่รันอยู่จริง ==="; docker ps --format '{{.Names}} | {{.Image}} | {{.Status}}'
echo "=== 3. commit ที่ deploy อยู่ ==="; git -C "$(dirname "$(find ~ -maxdepth 4 -name docker-compose.prod.yml 2>/dev/null | head -1)")/.." log -1 --format='%h %s (%ci)' 2>/dev/null
echo "=== 4. ดิสก์ ==="; df -h / | tail -1
echo "=== 5. ใบรับรองหมดอายุ ==="; echo | openssl s_client -connect smartheart-care.duckdns.org:443 -servername smartheart-care.duckdns.org 2>/dev/null | openssl x509 -noout -enddate
```

| ช่อง | ค่าที่ได้ | ตรวจเมื่อ |
|---|---|---|
| Path ของ repo บน VM | `/home/thanaphatchainarong/smartheart-care-project/smart-heart-backend` | 2026-08-17 ✅ |
| ใช้ compose ไฟล์ไหน | `docker-compose.prod.yml` (มีทั้งสองไฟล์ในโฟลเดอร์) | 2026-08-17 ✅ |
| ชื่อ container จริง | `smartheart_db_prod` ยืนยันแล้ว | 2026-08-17 ✅ |
| CPU / RAM | **2 vCPU (Xeon 2.20GHz) / 3.8 GB** (ใช้ไป 687 MB) | 2026-08-17 ✅ |
| commit ที่ deploy อยู่ | `e2ee52a` บน branch `release/doctor-dashboard` (ตรงกับ origin) | 2026-08-17 ✅ |
| image ของ API ที่รันอยู่ | tag `smart-heart-backend-api:release` ⚠️ เปลี่ยนได้ ไม่ immutable<br>**image ID (ใช้ถอยกลับ): `sha256:7fc8342f49468d59f673c4004824a01e0ed70f981b08114873c3cbb0b2c98b34`**<br>สำเนาบนเซิร์ฟเวอร์: `~/current-api-image-id.txt` | 2026-08-17 ✅ |
| ดิสก์เหลือเท่าไร | ~19% ของ 19.2 GB (ใช้ไป 80.9%) | 2026-08-16 |
| ใบรับรองหมดอายุ | **11 ก.ย. 2026 17:44 GMT** (เหลือ ~25 วัน) | 2026-08-17 ✅ |
| `JWT_SECRET` | ยาว 64 ตัวอักษร = สุ่มจริง ปลอดภัย ✅ | 2026-08-17 ✅ |
| `POSTGRES_PASSWORD` | ยาว 16 ตัวอักษร ไม่ใช่ค่า dev ✅ | 2026-08-17 ✅ |
| `ALLOWED_ORIGINS` | `https://smartheart-care.duckdns.org` (จำกัดโดเมนเดียว ✅) | 2026-08-17 ✅ |

**เรื่องที่รู้อยู่แล้วว่าต้องตามต่อ**

0. 🟡 **ไม่มี release manifest ของรุ่นที่ deploy อยู่จริง** — บนเซิร์ฟเวอร์รัน `e2ee52a` แต่ใน `release-manifests/` มีแค่ `186a049` กับ `534c7e7` แปลว่ารุ่นที่ใช้งานอยู่ตอนนี้ยังไม่มีใบกำกับรุ่น สร้างย้อนหลังได้ด้วย `new_release_manifest.ps1`
0b. 🟡 **image ใช้ tag `:release` ซึ่งเปลี่ยนได้** — ขัดกับหลัก immutable ที่ compose บังคับไว้ และทำให้ rollback ไม่มีจุดอ้างอิงที่แน่นอน **ควรจด image ID ไว้** (ดู 9.1 ด้านล่าง)
0c. 🟡 **HEAD อยู่บน branch ไม่ใช่ detached** — runbook กำหนดให้ `git switch --detach <commit>` เพื่อล็อกรุ่น การอยู่บน branch เปิดโอกาสให้ `git pull` ดึงโค้ดที่ยังไม่ได้ทดสอบเข้ามาโดยไม่ตั้งใจ
1. `release-manifests/smartheart-186a0497c12f.json` ยังระบุ `deployment_status: candidate_not_deployed` — และรุ่นนั้นไม่ใช่รุ่นที่รันอยู่จริงแล้ว ควรแก้สถานะให้ตรงความจริง
2. `PRODUCTION_RUNBOOK.md` ยังอ้าง branch `codex/ai-alignment` ซึ่งไม่ใช่ branch ปัจจุบัน (`release/doctor-dashboard`)
3. เอกสาร `AI_ALIGNMENT_REMEDIATION_PLAN.md` และ `SMARTHEART_AI_ALIGNMENT_WORK_SUMMARY.md` ยังเขียนสถานะว่า *"PRODUCTION NOT STARTED (2026-08-02)"*
4. บนเซิร์ฟเวอร์มีข้อความ `*** System restart required ***` ค้างอยู่ (จาก kernel update) — **อย่ารีบูตช่วงใกล้สอบ** ให้รอหลังสอบเสร็จ
5. `smartheart-dashboard/README.md` ยังเป็น template เปล่าของ Vite ไม่มีคำอธิบายวิธี build/deploy

---

---

*เอกสารนี้ครอบคลุมเฉพาะส่วน deployment และการดูแลเซิร์ฟเวอร์*
*โครงสร้างโค้ด backend ดูที่ [`../README.md`](../README.md) · รายละเอียด `main.py` ดูที่ [`../MAIN_PY_EXPLAINED.md`](../MAIN_PY_EXPLAINED.md) · รายละเอียด services ดูที่ [`../SERVICES_EXPLAINED.md`](../SERVICES_EXPLAINED.md)*
