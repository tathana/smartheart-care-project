# `services/` — คู่มืออธิบายทั้งโฟลเดอร์ (ฉบับเตรียมสอบ)

> เอกสารนี้อธิบาย **ทั้ง 18 ไฟล์** ในโฟลเดอร์ `services/` — ไฟล์ไหนทำอะไร ใครเรียกใคร และทำไมถึงเขียนแบบนั้น
> ศัพท์เทคนิคทุกคำมีคำอธิบายกำกับตอนโผล่ครั้งแรก
> เอกสารพี่น้อง: [README.md](README.md) (ภาพรวมทั้งโฟลเดอร์ backend) · [MAIN_PY_EXPLAINED.md](MAIN_PY_EXPLAINED.md) (main.py บรรทัดต่อบรรทัด)

---

## สารบัญ

- [ส่วนที่ 0: `services/` คืออะไร ทำไมต้องมี](#ส่วนที่-0-services-คืออะไร-ทำไมต้องมี)
- [ส่วนที่ 1: แผนที่ทั้ง 18 ไฟล์](#ส่วนที่-1-แผนที่ทั้ง-18-ไฟล์)
- [ส่วนที่ 2: 6 แนวคิดร่วมที่โผล่ทุกไฟล์](#ส่วนที่-2-6-แนวคิดร่วมที่โผล่ทุกไฟล์)
- [ส่วนที่ 3: กลุ่ม A — ความปลอดภัยและสิทธิ์ (3 ไฟล์)](#ส่วนที่-3-กลุ่ม-a--ความปลอดภัยและสิทธิ์-3-ไฟล์)
- [ส่วนที่ 4: กลุ่ม B — รับและเก็บข้อมูล (3 ไฟล์)](#ส่วนที่-4-กลุ่ม-b--รับและเก็บข้อมูล-3-ไฟล์)
- [ส่วนที่ 5: กลุ่ม C — สายการผลิต AI (8 ไฟล์)](#ส่วนที่-5-กลุ่ม-c--สายการผลิต-ai-8-ไฟล์)
- [ส่วนที่ 6: กลุ่ม D — ส่งผลออก (4 ไฟล์)](#ส่วนที่-6-กลุ่ม-d--ส่งผลออก-4-ไฟล์)
- [ส่วนที่ 7: เส้นทางเดินของข้อมูลแบบเต็ม](#ส่วนที่-7-เส้นทางเดินของข้อมูลแบบเต็ม)
- [ส่วนที่ 8: แพตเทิร์นที่ใช้ซ้ำ](#ส่วนที่-8-แพตเทิร์นที่ใช้ซ้ำ)
- [ส่วนที่ 9: จุดที่ยังไม่สมบูรณ์](#ส่วนที่-9-จุดที่ยังไม่สมบูรณ์)
- [ส่วนที่ 10: คำถามกรรมการ + คำตอบ](#ส่วนที่-10-คำถามกรรมการ--คำตอบ)
- [ภาคผนวก: ตารางสรุป 18 ไฟล์](#ภาคผนวก-ตารางสรุป-18-ไฟล์)

---

## ส่วนที่ 0: `services/` คืออะไร ทำไมต้องมี

### นิยามสั้น ๆ

`services/` คือ **"สมอง" ของ backend** — ตรรกะการทำงานจริงทั้งหมดอยู่ที่นี่

| ชั้น | โฟลเดอร์ | หน้าที่ | เปรียบเทียบ |
|---|---|---|---|
| API | `main.py` | รับคำขอ, ตรวจบัตร, ส่งต่อ | **พนักงานต้อนรับ** |
| **Service** | **`services/`** | **ทำงานจริง** | **ช่างในโรงงาน** |
| Data | `database/` | เก็บ/ดึงข้อมูล | **คลังสินค้า** |

### ทำไมต้องแยกออกมา — เหตุผล 4 ข้อ

**1. ทดสอบได้โดยไม่ต้องเปิดเซิร์ฟเวอร์**
```python
# ทดสอบ service ตรง ๆ ได้เลย ไม่ต้องยิง HTTP
result = SafetyGateService.evaluate(raw_signal=sig, mobile_sqi=0.8, ...)
assert result["decision"] == "PASSED"
```
นี่คือเหตุผลที่ไฟล์ใน `tests/` ทั้ง 18 ไฟล์เรียก service ตรง ๆ ได้

**2. ใช้ซ้ำได้จากหลายที่**
`StorageService` ถูกเรียกจาก 3 ที่ (`upload`, `inference`, `signal`) ถ้าเขียนไว้ใน `main.py` ต้องคัดลอกโค้ด 3 ชุด

**3. เปลี่ยนข้างในได้โดยไม่กระทบข้างนอก**
ถ้าเปลี่ยนวิธีเก็บไฟล์จากดิสก์เป็น cloud storage → แก้แค่ `storage_service.py` ที่เดียว ไม่มีไฟล์อื่นรู้เรื่อง

**4. `main.py` ไม่บวม**
ถ้ารวมทุกอย่าง `main.py` จะยาวเกิน 4,000 บรรทัด แทนที่จะเป็น 536 บรรทัด

### ข้อมูลเชิงตัวเลข

| หัวข้อ | ค่า |
|---|---|
| จำนวนไฟล์ | 18 |
| ขนาดรวม | ~160 KB |
| ไฟล์ใหญ่สุด | `inference_service.py` (34 KB) |
| ไฟล์เล็กสุด | `permission_service.py` (1.7 KB) |
| `main.py` เรียกตรง | 9 ไฟล์ |
| service เรียกกันเอง | 9 ไฟล์ |

---

## ส่วนที่ 1: แผนที่ทั้ง 18 ไฟล์

### 1.1 แผนผังการเรียกใช้

```
                            main.py
                               │
     ┌──────────┬──────────┬───┴───┬───────────┬──────────┬──────────┐
     ▼          ▼          ▼       ▼           ▼          ▼          ▼
 security   auth_svc  permission upload_svc  analysis  signal   stats/alert/
   (JWT)    (สมัคร/     (สิทธิ์)      │        _service   _service  processing_status
            ล็อกอิน)                  │           │
                                     ▼           │
                            ┌─ storage_service ──┤   (ใช้ร่วมกัน)
                            │                    │
                     inference_service           │
                     (ตัวคุมสายการผลิต)            │
                            │                    │
       ┌────────┬───────────┼──────────┬─────────┤
       ▼        ▼           ▼          ▼         ▼
  preprocess  beat_    morphology  model_    safety_gate ──┐
   _service  detection  _service   loader     _service     │  ทั้ง 3 ตัวนี้
                                                decision ──┤  analysis_service
                                                _service   │  ก็เรียกด้วย
                                             alert_service │  (สร้างเหตุผลย้อนหลัง)
                                             gemini_service┘
```

### 1.2 แบ่งเป็น 4 กลุ่มตามหน้าที่

| กลุ่ม | ไฟล์ | จำนวน | สาระ |
|---|---|---|---|
| **A. ความปลอดภัย** | `security` · `auth_service` · `permission_service` | 3 | ใครเป็นใคร ใครดูอะไรได้ |
| **B. รับ-เก็บข้อมูล** | `upload_service` · `storage_service` · `processing_status_service` | 3 | รับ ECG เข้าระบบ |
| **C. สายการผลิต AI** | `inference` · `preprocess` · `beat_detection` · `morphology` · `model_loader` · `safety_gate` · `decision` · `alert` | 8 | วิเคราะห์สัญญาณ |
| **D. ส่งผลออก** | `analysis_service` · `signal_service` · `stats_service` · `gemini_service` | 4 | ส่งให้ Dashboard |

> 💡 **สังเกต:** กลุ่ม C มี 8 ไฟล์จาก 18 = **เกือบครึ่งหนึ่งของ service ทั้งหมดเป็นเรื่อง AI** ซึ่งสมเหตุสมผลเพราะเป็นหัวใจของโปรเจกต์

---

## ส่วนที่ 2: 6 แนวคิดร่วมที่โผล่ทุกไฟล์

เข้าใจ 6 ข้อนี้แล้ว จะอ่าน service ตัวไหนก็ไม่งง

### 2.1 `@staticmethod` — ทำไมแทบทุกฟังก์ชันเป็นแบบนี้

```python
class AuthService:
    @staticmethod
    def register_user(db: Session, request: RegisterRequest) -> User:
        ...
```

**`@staticmethod`** = ฟังก์ชันที่อยู่ในคลาส แต่ **ไม่ใช้ข้อมูลของ object** (ไม่มี `self`)
เรียกใช้ผ่านชื่อคลาสได้เลย ไม่ต้องสร้าง object ก่อน:
```python
AuthService.register_user(db, request)      # ✅ เรียกได้เลย
# ไม่ต้องเขียน  service = AuthService()  แล้วค่อย  service.register_user(...)
```

**ทำไมออกแบบแบบนี้?**
เพราะ service เหล่านี้เป็น **stateless** (ไม่มีสถานะ) — ข้อมูลทั้งหมดถูกส่งเข้ามาทางพารามิเตอร์ ไม่มีอะไรจำไว้ในตัว
คลาสจึงทำหน้าที่เป็นแค่ **"กล่องจัดกลุ่มฟังก์ชัน" (namespace)** ไม่ใช่ object ที่มีชีวิต

**ข้อยกเว้น 2 ตัว** — `ModelLoaderService` และ `MorphologyService` ใช้ `self` เพราะต้อง**จำโมเดลที่โหลดแล้ว** (ดูข้อ 2.2)

### 2.2 Singleton — โหลดครั้งเดียวใช้ตลอด ★

> หัวข้อนี้อธิบายละเอียดเป็นพิเศษ เพราะเป็นแนวคิดที่เข้าใจยากที่สุดในโฟลเดอร์นี้ และเกี่ยวพันกับเรื่อง "อ่านอย่างเดียว" ที่ต้องอธิบายให้ได้ตอนสอบ

#### ขั้นที่ 1: ปัญหาคืออะไร

ระบบมีไฟล์โมเดล 3 ตัวที่ต้องโหลดเข้าหน่วยความจำก่อนใช้งาน:

| ไฟล์ | ขนาด |
|---|---|
| `cnn_lstm/weights.pt` | 1.3 MB |
| `morphology/weights.pt` | 2.2 MB |
| `fusion/fusion_weights.pt` | 20 KB |

**การโหลดไม่ใช่แค่อ่านไฟล์** — ต้องสร้างโครงสร้างเครือข่ายประสาทเทียมขึ้นมาในหน่วยความจำ แล้วยัดตัวเลขน้ำหนักเข้าไปทีละชั้น ใช้เวลาราว **3–5 วินาที**

**ถ้าโหลดใหม่ทุกครั้งที่มีคนอัปโหลด ECG:**
```
ผู้ป่วยคนที่ 1 อัปโหลด → โหลดโมเดล 4 วิ → วิเคราะห์ 2 วิ → รวม 6 วิ
ผู้ป่วยคนที่ 2 อัปโหลด → โหลดโมเดล 4 วิ → วิเคราะห์ 2 วิ → รวม 6 วิ
ผู้ป่วยคนที่ 3 อัปโหลด → โหลดโมเดล 4 วิ → ...
                          └── เสียเวลาซ้ำ ๆ ทั้งที่โมเดลตัวเดิมเป๊ะ
```
และ**กินหน่วยความจำเพิ่มเรื่อย ๆ** เพราะสร้างโมเดลชุดใหม่ทุกครั้ง

#### ขั้นที่ 2: ปกติเวลาสร้าง object เป็นยังไง

ปกติใน Python เขียน `ClassName()` = **สร้างของใหม่หนึ่งชิ้น**
```python
a = ModelLoaderService()    # สร้างชิ้นที่ 1
b = ModelLoaderService()    # สร้างชิ้นที่ 2 ← คนละชิ้นกับ a
a is b                      # False — คนละชิ้น
```
เปรียบเทียบ: เหมือนสั่งกาแฟ — สั่ง 3 แก้ว ได้ 3 แก้วแยกกัน
**ปัญหา:** ถ้าแต่ละชิ้นต้องโหลดโมเดลของตัวเอง = โหลด 3 รอบ กินหน่วยความจำ 3 เท่า

#### ขั้นที่ 3: Singleton คือการบังคับให้มีชิ้นเดียว

**Singleton** (ซิงเกิลตัน แปลว่า "ตัวเดี่ยว") = แพตเทิร์นที่บังคับว่า **ไม่ว่าใครขอกี่ครั้ง ก็ได้ของชิ้นเดิมเสมอ**

เปรียบเทียบใหม่: เหมือน **ตู้กดน้ำในออฟฟิศ** — ทุกคนเดินไปที่ตู้เดียวกัน ไม่มีใครซื้อตู้ของตัวเอง

#### ขั้นที่ 4: โค้ดทำงานยังไง ★

โค้ดจริงจาก `model_loader_service.py:14-44`
```python
class ModelLoaderService:
    _instance = None                    # ← บรรทัดนี้คือหัวใจ

    @classmethod
    def get_instance(cls):
        if cls._instance is None:       # ถ้ายังไม่เคยสร้าง
            cls._instance = cls()       #   สร้างใหม่ แล้วเก็บไว้
        return cls._instance            # คืนตัวที่เก็บไว้
```

**★ `_instance = None` วางไว้ตรงไหน สำคัญมาก**
```python
class ModelLoaderService:
    _instance = None                    # ← อยู่ตรงนี้ = "ตัวแปรระดับคลาส"

    def __init__(self):
        self.model = None               # ← อยู่ในนี้ = "ตัวแปรระดับ object"
```

| | ตัวแปรระดับ **คลาส** (`_instance`) | ตัวแปรระดับ **object** (`self.model`) |
|---|---|---|
| อยู่ที่ไหน | ติดกับ**ตัวคลาสเอง** | ติดกับ**แต่ละชิ้นที่สร้าง** |
| มีกี่ชุด | **ชุดเดียวในทั้งโปรแกรม** | ชิ้นละชุด |
| เปรียบเทียบ | **ป้ายชื่อร้านที่แขวนหน้าร้าน** | ของในกระเป๋าของลูกค้าแต่ละคน |

เพราะ `_instance` เป็นตัวแปรระดับคลาส → **ทุกที่ในโปรแกรมมองเห็นตัวเดียวกัน** นี่คือกลไกที่ทำให้ Singleton ทำงานได้

#### ขั้นที่ 5: เดินเรื่องทีละครั้ง

```python
loader = ModelLoaderService.get_instance()
```

**ครั้งที่ 1 (ผู้ป่วยคนแรกอัปโหลด):**
```
เข้า get_instance()
  └─ cls._instance is None?  →  ใช่ (ยังไม่เคยสร้าง)
       └─ cls._instance = cls()    ★ สร้างขึ้นมา เก็บไว้ในตัวแปรระดับคลาส
  └─ return cls._instance          → คืน object ชิ้นนี้

จากนั้น:  if not loader.is_loaded:  →  ใช่
              loader.load_model(...)  ★ โหลดไฟล์ 3.5 MB — เสียเวลา 4 วินาที
```

**ครั้งที่ 2 (ผู้ป่วยคนที่สอง):**
```
เข้า get_instance()
  └─ cls._instance is None?  →  ไม่ใช่แล้ว! (มีของเก็บไว้จากครั้งที่แล้ว)
  └─ return cls._instance          → ★ คืนตัวเดิมทันที ไม่สร้างใหม่

จากนั้น:  if not loader.is_loaded:  →  ไม่ใช่ (โหลดไว้แล้ว)
              (ข้าม)                  ★ ไม่โหลดซ้ำ — 0 วินาที
```
**ครั้งที่ 3, 4, 5, ... 1000:** เหมือนครั้งที่ 2 ทุกประการ

ใน `inference_service.py:49-57` จึงเขียนว่า:
```python
loader = ModelLoaderService.get_instance()
if not loader.is_loaded:            # เช็กก่อน
    loader.load_model(config_path, weights_path)   # โหลดเฉพาะครั้งแรก
```

#### ขั้นที่ 6: ผลลัพธ์เป็นตัวเลข

```
                    ไม่ใช้ Singleton        ใช้ Singleton
─────────────────────────────────────────────────────────
เคสที่ 1              4 วิ (โหลด)            4 วิ (โหลด)
เคสที่ 2              4 วิ (โหลด)            0 วิ ✅
เคสที่ 3              4 วิ (โหลด)            0 วิ ✅
...
เคสที่ 100            4 วิ (โหลด)            0 วิ ✅
─────────────────────────────────────────────────────────
รวมเวลาโหลด          400 วินาที             4 วินาที
หน่วยความจำ          เพิ่มเรื่อย ๆ           คงที่ ~3.5 MB
```

#### ขั้นที่ 7: ทำไม `@classmethod` ไม่ใช่ `@staticmethod`

```python
@classmethod
def get_instance(cls):      # ← รับ cls (ตัวคลาส) เข้ามา
```
เพราะต้องเข้าถึงตัวแปรระดับคลาส `cls._instance`
`@staticmethod` ไม่ได้รับ `cls` มา จึงเขียนถึงตัวแปรของคลาสไม่ได้

| | `@staticmethod` | `@classmethod` | เมธอดธรรมดา |
|---|---|---|---|
| รับอะไร | ไม่รับอะไร | รับ `cls` (คลาส) | รับ `self` (object) |
| ใช้เมื่อ | ไม่ต้องแตะข้อมูลใด | ต้องแตะข้อมูลระดับคลาส | ต้องแตะข้อมูลของ object |

#### ขั้นที่ 8: ทำไม service อื่นไม่ต้องใช้

**มีแค่ 2 ไฟล์จาก 18 ที่ใช้ Singleton** คือ `ModelLoaderService` กับ `MorphologyService`
เหตุผล: **มีแค่สองตัวนี้ที่ต้อง "จำอะไรไว้"**

```python
# AuthService — ไม่ต้องจำอะไร ส่งเข้ามาแล้วทำเสร็จจบ
@staticmethod
def login_user(db, request):
    ...
    return token

# ModelLoaderService — ต้องจำโมเดลที่โหลดแล้ว
def __init__(self):
    self.model = None          # ← ต้องจำ
    self.fusion_model = None   # ← ต้องจำ
    self.is_loaded = False     # ← ต้องจำ
```

ศัพท์ที่ใช้เรียก: `AuthService` เป็น **stateless** (ไร้สถานะ) / `ModelLoaderService` เป็น **stateful** (มีสถานะ)

> **กฎง่าย ๆ:** ถ้า service ต้องจำอะไรที่โหลดยาก/สร้างช้า → ใช้ Singleton
> ถ้าไม่ต้องจำอะไร → `@staticmethod` พอ

---

#### ★★ ขั้นที่ 9: "โมเดลถูกใช้แบบอ่านอย่างเดียว" หมายถึงอะไร

**นี่คือเหตุผลจริงที่ Singleton ปลอดภัย — ต้องอธิบายได้**

##### 9.1 Training vs Inference

โมเดล AI ก็คือ **กองตัวเลขจำนวนมาก** (weights) ที่เก็บอยู่ในหน่วยความจำ มี 2 โหมดที่ทำกับกองตัวเลขนี้ได้:

| โหมด | ทำอะไรกับตัวเลข | เกิดตอนไหน |
|---|---|---|
| **Training** (เทรน) | **เขียนทับ** — ปรับตัวเลขให้ทำนายแม่นขึ้น | ตอนสอนโมเดล (ทำใน Jupyter Notebook แยกต่างหาก) |
| **Inference** (อนุมาน) | **อ่าน** — เอาตัวเลขมาคำนวณ ไม่แก้อะไร | ตอนใช้งานจริงบน backend ← **ระบบเราทำแค่นี้** |

**เปรียบเทียบ:** โมเดลเหมือน **ตำราสูตรอาหาร**
- **Training** = เขียนตำรา ลองผิดลองถูก แก้สูตรไปเรื่อย ๆ
- **Inference** = เปิดตำราอ่านแล้วทำอาหาร — **ไม่ได้ขีดเขียนอะไรลงในตำรา**

**ตำราเล่มเดียวให้พ่อครัว 10 คนเปิดอ่านพร้อมกันได้** เพราะไม่มีใครแก้ตำรา — นี่คือเหตุผลที่ Singleton ปลอดภัย

##### 9.2 ★ แต่ถ้าไม่ระวัง โมเดลจะ "เขียน" ได้จริง

**นี่คือส่วนที่คนมักไม่รู้ — การ forward pass บางกรณี *แก้ค่าในโมเดลจริง ๆ***

**BatchNorm** (Batch Normalization) มีตัวแปรภายในชื่อ `running_mean` และ `running_var` ที่เก็บค่าสถิติของข้อมูลที่เคยเห็น

```
โหมด train:  ทุกครั้งที่ข้อมูลไหลผ่าน → ★ อัปเดต running_mean/running_var
                                          └── นี่คือการเขียนทับ!
โหมด eval:   ใช้ค่าที่เรียนไว้แล้วเฉย ๆ  → ไม่แก้อะไรเลย
```

**โมเดลทั้ง 3 ตัวในโปรเจกต์นี้มี BatchNorm หมด:**

| ไฟล์ | มีอะไร |
|---|---|
| `cnn_lstm/cnn_lstm_model.py:14,18` | BatchNorm1d 2 ชั้น |
| `morphology/morphology_model.py:8,11,16,31` | BatchNorm1d 4 ชั้น |
| `fusion/fusion_model.py:13,15` | BatchNorm1d 1 ชั้น + **Dropout(0.3)** |

**ถ้าลืม `.eval()` จะเกิดอะไร:**
```
เคส A ของผู้ป่วยคนที่ 1 ไหลผ่านโมเดล  →  BatchNorm อัปเดตค่าสถิติ
เคส B ของผู้ป่วยคนที่ 2 ไหลผ่านโมเดล  →  อัปเดตอีก
                                          ↓
                    โมเดลค่อย ๆ "เปลี่ยนไป" ตามข้อมูลที่ผ่านเข้ามา
                                          ↓
        ★ เคสเดียวกัน อัปโหลดวันนี้กับพรุ่งนี้ อาจได้ผลไม่เหมือนกัน
```

**ยิ่งกว่านั้น ถ้ามี 2 คนอัปโหลดพร้อมกัน** — ทั้งคู่ใช้โมเดลตัวเดียวกัน (เพราะ Singleton) และทั้งคู่กำลังเขียนทับค่าสถิติเดียวกัน → **ข้อมูลของคนหนึ่งไปรบกวนผลของอีกคน** ซึ่งในระบบการแพทย์คือหายนะ

##### 9.3 สวิตช์ 2 ตัวที่กันไว้

**สวิตช์ที่ 1: `.eval()` — ตอนโหลด** (`model_loader_service.py:96`)
```python
self.model.load_state_dict(state_dict, strict=True)
self.model.eval()      # ← ★ สลับเป็นโหมด "อ่านอย่างเดียว"
```
ทำ 2 อย่าง:
- **BatchNorm** → หยุดอัปเดตค่าสถิติ ใช้ค่าที่เรียนไว้อย่างเดียว
- **Dropout** → ปิดการสุ่มปิดเซลล์ (ที่ `FusionMLP` มี `nn.Dropout(0.3)`)

> **Dropout** = เทคนิคตอนเทรนที่สุ่มปิดบางส่วนของเครือข่ายเพื่อกันการจำข้อมูลมากเกินไป (overfitting)
> ถ้าลืมปิด → **รันเคสเดียวกัน 2 ครั้งได้คนละคำตอบ** เพราะสุ่มคนละแบบ

**สวิตช์ที่ 2: `torch.no_grad()` — ตอนใช้งาน** (`model_loader_service.py:186`)
```python
with torch.no_grad():
    logits = self.model(tensor)
```
> **Gradient** = ค่าที่บอกว่า "ต้องปรับน้ำหนักไปทางไหนถึงจะแม่นขึ้น" — ใช้เฉพาะตอนเทรน

ปกติ PyTorch จะแอบเก็บข้อมูลระหว่างทางไว้เพื่อคำนวณ gradient (เรียกว่า **computation graph**)
`no_grad()` บอกว่า **"ไม่ต้องเก็บ ฉันไม่เทรน"** → **ประหยัดหน่วยความจำ + เร็วขึ้น** และยืนยันเจตนาว่าไม่มีการแก้โมเดล

##### 9.4 ทำไมเรื่องนี้เกี่ยวกับ Singleton

หลักการทั่วไปของการเขียนโปรแกรมที่มีหลายงานทำพร้อมกัน:
```
ของที่ใช้ร่วมกัน + แก้ไขได้      →  ❌ อันตราย ต้องมี lock
ของที่ใช้ร่วมกัน + อ่านอย่างเดียว  →  ✅ ปลอดภัย ใช้ร่วมกันได้เลย
```
ศัพท์: **shared mutable state** (อันตราย) vs **shared immutable state** (ปลอดภัย)

Singleton ทำให้โมเดลกลายเป็น **"ของที่ใช้ร่วมกัน"** — ซึ่งจะปลอดภัยก็ต่อเมื่อมันเป็น **"อ่านอย่างเดียว"** เท่านั้น
```
Singleton (ใช้ร่วมกัน)  +  .eval() + no_grad() (อ่านอย่างเดียว)  =  ✅ ปลอดภัย
Singleton (ใช้ร่วมกัน)  +  ลืม .eval() (ยังเขียนได้)              =  ❌ ผลปนกัน
```
> **สองอย่างนี้ต้องมาคู่กันเสมอ** — จะใช้ Singleton โดยไม่มี `.eval()` ไม่ได้

---

#### 💬 ประโยคตอบกรรมการ

**ถาม: Singleton คืออะไร ทำไมต้องใช้?**
> *"โมเดล 3 ตัวรวมกันประมาณ 3.5 MB และการโหลดเข้าหน่วยความจำใช้เวลาราว 4 วินาทีครับ ถ้าโหลดใหม่ทุกเคสจะช้ามากและกินหน่วยความจำเพิ่มเรื่อย ๆ*
>
> *เราจึงใช้ Singleton pattern คือเก็บ object ไว้ในตัวแปรระดับคลาส ทำให้ไม่ว่าจะเรียกกี่ครั้งก็ได้ตัวเดิมเสมอ โมเดลจึงถูกโหลดแค่ครั้งเดียวตอนเคสแรก เคสที่เหลือใช้ตัวที่อยู่ในหน่วยความจำได้ทันทีครับ"*

**ถาม: "อ่านอย่างเดียว" หมายถึงยังไง?**
> *"หมายถึงตอนใช้งานจริง ข้อมูลไหลผ่านโมเดลออกมาเป็นคำตอบ โดยที่ค่าน้ำหนักในโมเดลไม่ถูกแก้เลยครับ ต่างจากตอนเทรนที่ทุกรอบจะปรับน้ำหนักใหม่*
>
> *แต่ต้องระวังจุดหนึ่งครับ — โมเดลของเรามี BatchNorm ทั้ง 3 ตัว ซึ่งถ้าอยู่ในโหมด train มันจะอัปเดตค่าสถิติภายในทุกครั้งที่มีข้อมูลไหลผ่าน นั่นคือการเขียนทับ ถ้าเราใช้ Singleton แล้วลืมเรียก `.eval()` เคสของผู้ป่วยคนหนึ่งจะไปเปลี่ยนสภาพโมเดลที่อีกคนใช้อยู่ ซึ่งอันตรายมากครับ*
>
> *เราจึงเรียก `.eval()` ทันทีหลังโหลด weights และครอบการทำนายด้วย `torch.no_grad()` ทุกครั้ง เพื่อการันตีว่าโมเดลเป็น read-only จริง ๆ ครับ — พอเป็น shared immutable state แล้ว หลายคำขอใช้ร่วมกันได้โดยไม่ต้องมี lock ครับ"*

> ⚠️ **จุดอ่อนที่ควรรู้ไว้:** `get_instance()` ยังไม่มี lock — ถ้าสองคำขอเข้ามาพร้อมกันเป๊ะ ๆ ตอนที่ยังไม่โหลด อาจโหลดซ้ำ 2 รอบได้
> **ไม่ทำให้ผลผิด แค่เสียเวลาและหน่วยความจำชั่วคราว** แก้ได้ด้วย `threading.Lock` — บอกได้ว่ารู้ปัญหานี้และรู้วิธีแก้

### 2.3 Contract + SHA-256 — หัวใจของ traceability ★★

**นี่คือแนวคิดที่โดดเด่นที่สุดของโปรเจกต์นี้** โผล่ใน 4 service: `preprocess`, `safety_gate`, `decision`, `alert`

**ปัญหาที่แก้:** ถ้าฝังค่าเกณฑ์ไว้ในโค้ด
```python
if sqi < 0.5:              # ❌ เลขนี้มาจากไหน? ใครแก้เมื่อไหร่? เคสเมื่อเดือนก่อนใช้เลขอะไร?
    return "REFUSED"
```

**วิธีที่โปรเจกต์นี้ทำ:**
```python
config, artifact_hash = SafetyGateService.load_config()   # อ่านจากไฟล์ JSON
threshold = config["thresholds"]["mobile_sqi_min"]        # ใช้ค่าจากไฟล์
...
return {
    "gate_version": config["gate_version"],               # บันทึกเวอร์ชัน
    "artifact_sha256": artifact_hash,                     # ★ บันทึกลายนิ้วมือไฟล์
    ...
}
```

> **SHA-256** = อัลกอริทึมที่แปลงไฟล์เป็นข้อความ 64 ตัวอักษร ถ้าไฟล์เปลี่ยนแม้ 1 บิต ค่านี้จะเปลี่ยนทั้งหมด
> เรียกว่า **"ลายนิ้วมือดิจิทัล" (digital fingerprint)** ของไฟล์

**ผลลัพธ์:** ทุกเคสในฐานข้อมูลมีบันทึกว่า *"ผลนี้ตัดสินด้วย safety gate เวอร์ชัน `phase2g-notebook17-v1.0.0` ไฟล์ hash `a3f5...`"*
→ ถ้าเจอปัญหาในอนาคต **ย้อนกลับไปตรวจได้ว่าใช้กติกาชุดไหน** ซึ่งเป็นข้อกำหนดพื้นฐานของซอฟต์แวร์ทางการแพทย์ (**traceability** = การตามรอยย้อนหลัง)

**ยิ่งกว่านั้น — โค้ดยังตรวจว่าไฟล์ contract ถูกแก้ผิดกติกาไหม**

`safety_gate_service.py:33-55` มีการตรวจถึง **7 ข้อ** ก่อนยอมใช้ไฟล์:
```python
if config.get("gate_version") != EXPECTED_GATE_VERSION:
    raise ValueError("Safety gate version mismatch")
if config.get("not_clinical_validation") is not True:
    raise ValueError("Safety artifact must state not_clinical_validation=true")
if config.get("ai_uncertainty", {}).get("used_as_refusal_gate") is not False:
    raise ValueError("AI uncertainty must not be configured as a refusal gate")
# ... อีก 4 ข้อ
```

> 💬 **ประโยคที่ใช้ตอบได้:** *"ระบบไม่ได้แค่อ่านค่าจากไฟล์ แต่ตรวจสอบด้วยว่าไฟล์นั้นยังตรงตามข้อตกลงที่ตกลงกันไว้หรือไม่ ถ้ามีคนแก้ค่าสำคัญโดยไม่ผ่านกระบวนการ ระบบจะปฏิเสธการทำงานทันที ไม่ใช่ทำงานต่อด้วยค่าที่ผิดครับ"*

### 2.4 `lru_cache` — เทคนิคแคชที่ฉลาด

```python
@lru_cache(maxsize=4)
def _load_config_cached(path: str, mtime_ns: int, size: int) -> tuple[str, str]:
    ...อ่านไฟล์ + ตรวจสอบ + คำนวณ SHA-256...

# วิธีเรียก
stat = config_path.stat()
serialized, digest = _load_config_cached(str(config_path), stat.st_mtime_ns, stat.st_size)
```

**`lru_cache`** = **LRU (Least Recently Used) Cache** — จำผลลัพธ์ของฟังก์ชันไว้ ถ้าเรียกด้วยพารามิเตอร์ชุดเดิมอีกจะคืนผลเดิมทันทีโดยไม่รันซ้ำ

**ปัญหา:** ถ้าแคชด้วย `path` อย่างเดียว แล้วมีคนแก้ไฟล์ ระบบจะยังใช้ค่าเก่าตลอดไป

**วิธีแก้ที่โค้ดนี้ใช้ — ใส่ `mtime_ns` (เวลาที่แก้ไขล่าสุด) และ `size` (ขนาดไฟล์) เข้าไปเป็นพารามิเตอร์ด้วย**
```python
del mtime_ns, size    # ← บรรทัดแรกในฟังก์ชัน! ลบทิ้งเลยไม่ได้ใช้
```

พารามิเตอร์ 2 ตัวนี้ **ไม่ได้ถูกใช้ในฟังก์ชันเลย** — มีไว้เพื่อให้ **cache key เปลี่ยนอัตโนมัติเมื่อไฟล์ถูกแก้** เท่านั้น

```
ไฟล์ไม่เปลี่ยน  →  key เดิม  →  คืนค่าจากแคช (เร็วมาก)
ไฟล์ถูกแก้      →  mtime เปลี่ยน  →  key ใหม่  →  อ่านไฟล์ใหม่ + ตรวจสอบใหม่
```

> 💬 **นี่เป็นเทคนิคที่ค่อนข้างสูง** ถ้าอธิบายได้จะดูรู้ลึกมาก — ชื่อทางเทคนิคคือ **cache invalidation by file stat**
> ประโยชน์จริง: safety gate ถูกเรียกทุกเคส ถ้าต้องอ่านไฟล์ + คำนวณ SHA-256 ใหม่ทุกครั้งจะช้าโดยไม่จำเป็น

### 2.5 Fail-closed — เมื่อไม่แน่ใจให้ปฏิเสธ ★

**Fail-closed** = หลักการออกแบบความปลอดภัย: *"เมื่อมีอะไรผิดปกติ ให้หยุด/ปฏิเสธ ไม่ใช่ทำงานต่อ"*
ตรงข้ามคือ **fail-open** (ผิดปกติแล้วปล่อยผ่าน) ซึ่งอันตราย

**โผล่อยู่ 5 จุดในโฟลเดอร์นี้:**

| ไฟล์ | สถานการณ์ | ทำอะไร | ถ้าไม่ทำจะเกิดอะไร |
|---|---|---|---|
| `security.py` | ไม่ตั้ง `JWT_SECRET` บน production | **ไม่ยอมสตาร์ตเซิร์ฟเวอร์** | ใช้กุญแจที่อยู่ในซอร์สโค้ด → ใครก็ปลอม token ได้ |
| `morphology_service.py` | ไม่เจอไฟล์ weights | **โยน `FileNotFoundError`** | สร้างค่า stability ปลอม → **ผ่าน safety gate ทั้งที่ไม่ควรผ่าน** |
| `morphology_service.py` | โมเดลยังไม่โหลด | **โยน `RuntimeError`** | เหมือนข้างบน |
| `safety_gate_service.py` | ไม่มีค่า SQI (เป็น `None`) | **แทนด้วย 0.0 → ตกด่าน → REFUSED** | โยน `TypeError` → เซสชันกลายเป็น FAILED (ผู้ใช้ไม่รู้สาเหตุ) |
| `analysis_service.py` | audit ที่เก็บไว้ไม่ตรงกับ contract ปัจจุบัน | **โยน HTTP 500** | แสดงผลที่คำนวณด้วยกติกาคนละชุดกับตอนบันทึก |

**ตัวอย่างที่ชัดที่สุด** — `morphology_service.py:512-516`:
```python
else:
    # Fail closed: without real weights the analyzer would fabricate
    # morphology/stability and silently satisfy the stability safety gate.
    logger.error(f"[MorphologyService] Weights file not found at {weights_path}!")
    raise FileNotFoundError(f"Morphology weights not found at {weights_path}")
```

คอมเมนต์อธิบายไว้ชัดว่า: ถ้าไม่มี weights จริง ตัววิเคราะห์จะ**สร้างค่า stability ขึ้นมาเอง** แล้ว**ผ่านด่านความปลอดภัยไปเงียบ ๆ** ซึ่งอันตรายกว่าการพังเสียอีก

> 💬 **ประโยคตอบกรรมการ:** *"ระบบออกแบบตามหลัก fail-closed ครับ คือเมื่อมีอะไรผิดปกติจะเลือกหยุดหรือปฏิเสธ แทนที่จะทำงานต่อด้วยข้อมูลที่ไม่น่าเชื่อถือ ในบริบทการแพทย์ ผลที่ผิดอันตรายกว่าการไม่มีผลครับ"*

### 2.6 Audit Dict — คืนค่าพร้อมหลักฐาน

service ที่ตัดสินใจสำคัญจะไม่คืนแค่คำตอบ แต่คืน **"คำตอบ + หลักฐานว่าตัดสินยังไง"**

```python
# ❌ แบบที่ไม่ดี
return "REFUSED"

# ✅ แบบที่โปรเจกต์นี้ทำ
return {
    "decision": "REFUSED",
    "gate_version": "phase2g-notebook17-v1.0.0",
    "artifact_sha256": "a3f5c891...",
    "failed_gates": ["mobile_sqi", "beats_count"],
    "gates": {
        "flatline":   {"metric": "raw_std",    "comparator": ">=", "threshold": 0.05, "observed": 0.42, "status": "PASSED"},
        "mobile_sqi": {"metric": "mobile_sqi", "comparator": ">=", "threshold": 0.50, "observed": 0.31, "status": "FAILED"},
        ...
    },
    "warnings": [...]
}
```

**ทำไมสำคัญ?** เพราะ Dashboard สามารถแสดงให้หมอเห็นได้ว่า:
> *"เคสนี้ถูกปฏิเสธเพราะ SQI = 0.31 ต่ำกว่าเกณฑ์ 0.50"*

แทนที่จะเป็นแค่ *"ปฏิเสธ"* เฉย ๆ — **นี่คือ Explainable AI ในระดับปฏิบัติจริง**

---

## ส่วนที่ 3: กลุ่ม A — ความปลอดภัยและสิทธิ์ (3 ไฟล์)

### 3.1 `security.py` (3.4 KB) — โครงสร้างพื้นฐานความปลอดภัย

**ตำแหน่ง:** ถูกเรียกจาก **ทุก endpoint** ที่ต้องล็อกอิน (13 จาก 16 ตัว) — service ที่ถูกใช้บ่อยที่สุดในระบบ

**มี 5 ฟังก์ชัน + 1 คลาส:**

| ชื่อ | หน้าที่ |
|---|---|
| `_load_jwt_secret()` | อ่านกุญแจเซ็น token (fail-closed บน production) |
| `verify_password()` | เทียบรหัสผ่านกับค่าแฮช |
| `get_password_hash()` | แฮชรหัสผ่านด้วย bcrypt |
| `create_access_token()` | สร้าง JWT |
| `get_current_user()` | ★ ตรวจ token → คืน object `User` |
| `RoleChecker` | จำกัดสิทธิ์ตามบทบาท (ประกาศไว้แต่ยังไม่ได้ใช้) |

#### `_load_jwt_secret()` — ตัวอย่าง fail-closed ที่ชัดที่สุด

```python
_DEV_JWT_FALLBACK = "smartheart-dev-insecure-key-do-not-use-in-production"

def _load_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if secret:
        return secret                              # ① มีค่าจริง → ใช้เลย
    if ENVIRONMENT == "production":
        raise RuntimeError(                        # ② production แต่ไม่ตั้ง → พังทันที
            "JWT_SECRET environment variable must be set when ENVIRONMENT=production."
        )
    return _DEV_JWT_FALLBACK                       # ③ dev → ใช้ค่าสำรอง
```

**ทำไมต้องพังตอนสตาร์ต ไม่ใช่แค่เตือน?**

`SECRET_KEY` คือกุญแจที่ใช้เซ็น JWT ถ้าใครรู้กุญแจนี้ = **ปลอม token เป็นใครก็ได้** รวมถึงหมอ
ค่าสำรอง `_DEV_JWT_FALLBACK` อยู่ในซอร์สโค้ดที่ push ขึ้น GitHub → ใครก็อ่านได้

การพังตั้งแต่สตาร์ต ทำให้ทีมงาน**รู้ทันทีก่อนระบบเปิดรับผู้ใช้** ดีกว่าเปิดใช้แล้วค้นพบทีหลังว่าข้อมูลรั่วมาเป็นเดือน

#### `get_current_user()` — 5 ด่านตรวจ

```python
def get_current_user(token = Depends(oauth2_scheme), db = Depends(get_db)) -> User:
    credentials_exception = HTTPException(401, "Could not validate credentials", ...)
    if not token:                                     # ① ไม่มี token
        raise credentials_exception
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:                           # ② token ไม่มี sub
            raise credentials_exception
    except JWTError:                                  # ③ ลายเซ็นผิด / ④ หมดอายุ
        raise credentials_exception
    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:                                  # ⑤ ผู้ใช้ถูกลบไปแล้ว
        raise credentials_exception
    return user
```

**ทุกด่านโยน error ตัวเดียวกัน (`credentials_exception`) — จงใจ**
ถ้าแยกข้อความ ผู้โจมตีจะรู้ว่า "token ถูกแต่ผู้ใช้ถูกลบ" ต่างจาก "token ผิด" ซึ่งเป็นข้อมูลที่ไม่ควรให้

**ด่าน ⑤ สำคัญ** — ตรวจกับ DB ทุกครั้ง ไม่เชื่อ token อย่างเดียว
แลกด้วย query 1 ครั้งต่อทุกคำขอ = **trade-off ที่เลือกข้างความปลอดภัย**

**ค่าคงที่สำคัญ:**
```python
ALGORITHM = "HS256"                    # HMAC-SHA256 (กุญแจเดียวใช้ทั้งเซ็นและตรวจ)
ACCESS_TOKEN_EXPIRE_MINUTES = 1440     # 24 ชั่วโมง
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/auth/login", auto_error=False)
```

> **`auto_error=False`** สำคัญ — บอกให้ FastAPI **ไม่โยน error เอง** เมื่อไม่มี token แต่ส่ง `None` มาให้เราจัดการ
> ทำให้เราคุมข้อความ error ได้เอง (สอดคล้องกับหลักไม่บอกรายละเอียดมากเกิน)

### 3.2 `auth_service.py` (3.7 KB) — สมัคร/ล็อกอิน

**ไฟล์นี้มีเทคนิคความปลอดภัยระดับสูง 2 อย่าง — เป็นจุดที่ควรเตรียมอธิบาย**

#### ★ เทคนิคที่ 1: ป้องกัน Timing Attack

```python
# Pre-computed bcrypt hash used to keep login timing constant when the user is not
# found, removing a timing oracle that would otherwise enable account enumeration.
_DUMMY_PASSWORD_HASH = get_password_hash("dummy-password-for-constant-time-login")

def login_user(db, request):
    user = ...ค้นหาผู้ใช้...
    if not user:
        # Perform a dummy hash comparison so response time does not reveal
        # whether the account exists
        verify_password(request.password, _DUMMY_PASSWORD_HASH)   # ★ แฮชเปล่า ๆ
        raise HTTPException(401, "Incorrect credentials")
```

**ปัญหาที่กำลังป้องกัน — Timing Attack (การโจมตีด้วยการจับเวลา):**

bcrypt ถูกออกแบบให้**ช้าโดยตั้งใจ** (~200 มิลลิวินาที) ถ้าไม่มีบรรทัดนี้:

```
ผู้ใช้มีจริง → ค้น DB → เทียบรหัสผ่านด้วย bcrypt → ตอบ 401     ⏱️ ~200 ms
ผู้ใช้ไม่มี  → ค้น DB → ตอบ 401 เลย (ข้าม bcrypt)              ⏱️ ~5 ms
                                                              └─ ต่างกัน 40 เท่า!
```

ผู้โจมตีเขียนสคริปต์ยิงอีเมลนับหมื่นแล้ววัดเวลาตอบ → **แยกออกทันทีว่าอีเมลไหนมีบัญชีในระบบ**
ช่องโหว่นี้ชื่อ **user enumeration** (การไล่หาว่ามีบัญชีไหนอยู่บ้าง)

**วิธีแก้:** เมื่อไม่เจอผู้ใช้ ก็ยังทำ bcrypt กับค่าปลอมอยู่ดี → เวลาตอบเท่ากันทั้งสองกรณี

> 💬 **นี่เป็นรายละเอียดที่โปรเจกต์นักศึกษาส่วนใหญ่ไม่มี** ถ้าอธิบายได้จะโดดเด่นมาก
> ประโยคที่ใช้: *"ระบบป้องกัน timing attack ด้วยการทำ dummy hash เมื่อไม่พบผู้ใช้ ทำให้เวลาตอบกลับคงที่ไม่ว่าบัญชีจะมีอยู่จริงหรือไม่ ปิดช่องทางที่ผู้โจมตีจะใช้ไล่หาว่าอีเมลไหนลงทะเบียนไว้ครับ"*

#### ★ เทคนิคที่ 2: ข้อความ error แบบรวม

```python
# ตอนสมัคร
email_taken = db.query(User).filter(User.email == request.email).first() is not None
phone_taken = bool(request.phone) and db.query(User).filter(User.phone == request.phone).first() is not None
if email_taken or phone_taken:
    raise HTTPException(400, detail="These account details are already registered")
    #                              └── ไม่บอกว่าอีเมลหรือเบอร์ที่ซ้ำ

# ตอนล็อกอิน
raise HTTPException(401, detail="Incorrect credentials")
    #                            └── ไม่บอกว่า "ไม่พบผู้ใช้" หรือ "รหัสผ่านผิด"
```

**เหตุผลเดียวกัน** — ถ้าบอกว่า "อีเมลนี้ถูกใช้แล้ว" = ยืนยันให้ผู้โจมตีรู้ว่าอีเมลนี้มีบัญชี

> ⚠️ **ข้อแลกเปลี่ยน (trade-off) ที่ควรพูดถึง:** ผู้ใช้ทั่วไปจะสับสนเล็กน้อย ("ผมผิดตรงไหน?")
> เป็นการชั่งน้ำหนักระหว่าง **ความปลอดภัย vs ประสบการณ์ผู้ใช้** ซึ่งงานที่มีข้อมูลสุขภาพควรเลือกข้างความปลอดภัย

#### `register_user()` — ขั้นตอน 4 ข้อ

```python
① ตรวจอีเมล/เบอร์ซ้ำ           → ซ้ำ = 400
② ตรวจว่า role มีจริง          → ไม่มี = 400
③ แฮชรหัสผ่าน + สร้าง UUID
④ db.add() → commit() → refresh()
```

**`db.refresh(new_user)`** = ดึงข้อมูลกลับจาก DB หลัง commit
จำเป็นเพราะบางคอลัมน์ถูกสร้างโดยฐานข้อมูลเอง (เช่น `created_at` ที่มี `DEFAULT NOW()`) ถ้าไม่ refresh ค่าใน object จะยังเป็น `None`

#### `login_user()` — สร้าง token

```python
access_token = create_access_token(data={"sub": user.user_id, "role": user.role_id})
```
ใส่ **2 ค่าใน payload**: `sub` (ตัวตน) และ `role` (บทบาท)

> ⚠️ **ข้อสังเกต:** `get_current_user()` **ไม่ได้ใช้ `role` จาก token** แต่ query จาก DB ใหม่ทุกครั้ง
> ซึ่งถูกต้องกว่า — ถ้าแอดมินเปลี่ยนบทบาทของใครสักคน token เก่าจะไม่พก role เก่าติดไปด้วย
> (`role` ใน token จึงเป็นข้อมูลสำรองที่ไม่ได้ถูกใช้ตัดสินสิทธิ์จริง)

### 3.3 `permission_service.py` (1.7 KB) — ไฟล์เล็กที่สุด แต่สำคัญที่สุด

**ควบคุมความเป็นส่วนตัวของข้อมูลสุขภาพทั้งระบบ** ด้วยโค้ดแค่ 45 บรรทัด

```python
class PermissionService:
    @staticmethod
    def can_view_patient_data(db, requester: User, patient_id: str) -> bool:
        # 1. Requester is the patient themselves
        if requester.user_id == patient_id:
            return True                                  # ① เป็นเจ้าของเอง

        # 2. Check access_permissions table
        permission = db.query(AccessPermission).filter(
            AccessPermission.owner_user_id == patient_id,      # เจ้าของข้อมูล
            AccessPermission.viewer_user_id == requester.user_id  # คนขอดู
        ).first()

        if permission:
            logger.info(f"Access granted: ...")
            return True                                  # ② ได้รับสิทธิ์
        logger.warning(f"Access denied: ...")
        return False                                     # ③ ไม่มีสิทธิ์

    @staticmethod
    def can_view_session(db, requester: User, session_id: str) -> bool:
        session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if not session:
            return False                                 # ★ ไม่มีเซสชัน = ไม่ให้ดู
        return PermissionService.can_view_patient_data(db, requester, session.user_id)
```

**การออกแบบที่ดี 3 อย่าง:**

**1. ฟังก์ชันที่สองต่อยอดจากฟังก์ชันแรก**
`can_view_session` แค่หาว่าเซสชันนี้เป็นของใคร แล้วส่งต่อให้ `can_view_patient_data`
→ **กฎการอนุญาตมีที่เดียว** ถ้าจะแก้กติกา แก้จุดเดียวจบ

**2. `if not session: return False` — fail-closed อีกครั้ง**
ถ้าไม่เจอเซสชัน ให้ปฏิเสธ (ไม่ใช่โยน error หรือปล่อยผ่าน)
> ⚠️ ผลข้างเคียง: เซสชันที่ไม่มีอยู่จริงจะได้ **403 แทนที่จะเป็น 404**
> ซึ่งบังเอิญเป็นเรื่องดีด้านความปลอดภัย — ผู้โจมตีที่ลองสุ่ม session_id จะแยกไม่ออกว่า "ไม่มี" หรือ "มีแต่ไม่มีสิทธิ์"
> (แต่ถ้าถูกถาม ควรยอมรับว่าไม่ได้ตั้งใจออกแบบมาแบบนั้นตั้งแต่ต้น เป็นผลพลอยได้)

**3. Log ทั้งสองกรณี**
- อนุญาต → `logger.info`
- ปฏิเสธ → `logger.warning` ← **ระดับสูงกว่า เพราะอาจเป็นความพยายามเข้าถึงโดยไม่มีสิทธิ์**
→ เป็นหลักการ **security logging** ที่ทำให้ตรวจสอบย้อนหลังได้

---

## ส่วนที่ 4: กลุ่ม B — รับและเก็บข้อมูล (3 ไฟล์)

### 4.1 `upload_service.py` (5.4 KB) — ประตูทางเข้าของข้อมูล

**ไฟล์นี้เป็นตัวอย่างที่ดีมากของ Transaction Safety** (ความปลอดภัยของธุรกรรม)

#### โครงสร้าง 5 ขั้น

```
STEP 0  ตรวจว่าเซสชันนี้เคยอัปโหลดแล้วหรือยัง (idempotency)
STEP 1  บันทึกไฟล์ลงดิสก์  ← ทำก่อน
STEP 2  บันทึกลงฐานข้อมูล (3 ตาราง)
STEP 3  ถ้า DB พัง → rollback + ★ ลบไฟล์ที่เพิ่งสร้างทิ้ง
STEP 3.5 ลงคิวงาน AI
STEP 4  ตอบกลับ
```

#### STEP 0 — Idempotency

```python
existing_session = db.query(EcgSession).filter(EcgSession.session_id == request.session_id).first()
if existing_session:
    return SessionUploadResponse(status="success", message="Session already exists. Synced.", ...)
```

**สถานการณ์จริงที่เจอบ่อย:** แอปมือถืออัปโหลดตอนสัญญาณไม่ดี → ส่งสำเร็จแต่ไม่ได้รับคำตอบ → แอปลองส่งใหม่

ถ้าไม่มีด่านนี้ = **ข้อมูลซ้ำ + AI รันซ้ำโดยเปล่าประโยชน์**
มีด่านนี้ = ตอบ success กลับไปเลย แอปสบายใจ ข้อมูลไม่ซ้ำ

#### ★ STEP 1–3 — ลำดับที่คิดมาแล้ว

**ทำไมบันทึกไฟล์ก่อน ค่อยบันทึก DB?**

```
ทางเลือก A: DB ก่อน → ไฟล์          ทางเลือก B: ไฟล์ก่อน → DB  ← ที่โค้ดใช้
─────────────────────────────      ─────────────────────────────
ถ้าไฟล์พัง:                          ถ้า DB พัง:
  DB มีแถวชี้ไปไฟล์ที่ไม่มีอยู่           มีไฟล์กำพร้าบนดิสก์
  → AI พังตอนอ่านไฟล์                  → ลบทิ้งได้ทันที (บรรทัด StorageService.delete)
  → ต้องหาและลบแถวเสีย                  → ไม่มีใครรู้ ไม่มีผลกระทบ
```

**หลักการ:** ให้ความเสียหายตกอยู่ที่ระบบที่**กู้คืนง่ายกว่า** — ไฟล์กำพร้าไม่มีอันตราย แต่แถว DB ที่ชี้ไปไฟล์ที่หายไปทำให้ระบบพัง

```python
except Exception as e:
    db.rollback()                                    # ยกเลิกทุกอย่างใน DB
    StorageService.delete_ecg_signal(storage_uri)    # ★ ลบไฟล์ที่เพิ่งสร้าง
    raise ValueError(f"Database transaction failed. File rolled back. ...")
```

> 💬 **ศัพท์ที่ควรใช้:** นี่คือ **compensating transaction** (ธุรกรรมชดเชย) — เมื่อ commit ไม่ได้ ต้องย้อนผลข้างเคียงที่เกิดไปแล้วนอก DB ด้วยตัวเอง เพราะ `db.rollback()` ย้อนได้แค่ฐานข้อมูล ไม่ย้อนไฟล์บนดิสก์ให้

#### STEP 2 — บันทึก 3 ตารางใน transaction เดียว

```python
db.add(new_session)      # ① ecg_sessions — แถวหลัก
db.add(raw_reference)    # ② ecg_raw_references — ที่อยู่ไฟล์ + checksum
db.add(health_note)      # ③ health_notes — อาการที่ผู้ป่วยกรอก (ถ้ามี)
db.commit()              # ★ commit ครั้งเดียว = "ทำทั้งหมด หรือไม่ทำเลย"
```

**Transaction** = กลุ่มคำสั่ง DB ที่ถือเป็นหน่วยเดียว หลักการนี้เรียกว่า **atomicity** (แบ่งแยกไม่ได้)
ถ้าตารางที่ 3 พัง ตารางที่ 1–2 จะไม่ถูกบันทึกด้วย → ไม่มีสภาพ "เซสชันมีแต่ไม่รู้ว่าไฟล์อยู่ไหน"

#### ★ STEP 3.5 — งานเบื้องหลังเปิด DB session ของตัวเอง

```python
def run_background_inference(session_id: str):
    from database.session import SessionLocal
    bg_db = SessionLocal()              # ★ เปิดใหม่ ไม่ใช้ db ตัวเดิม
    try:
        InferenceService.process_session(bg_db, session_id)
    except Exception as e:
        logger.error(f"Background AI inference failed for session {session_id}: {e}")
    finally:
        bg_db.close()

background_tasks.add_task(run_background_inference, request.session_id)
```

**ทำไมต้องเปิด session ใหม่ ใช้ `db` ที่ส่งเข้ามาไม่ได้เหรอ?**

เพราะ `db` มาจาก `Depends(get_db)` ซึ่งมี `finally: db.close()` — **จะถูกปิดทันทีที่ HTTP response ถูกส่งออกไป**
แต่งานเบื้องหลังรันหลังจากนั้น → ถ้าใช้ตัวเดิมจะเจอ error ว่า session ถูกปิดแล้ว

> 💬 **นี่เป็นบั๊กที่เจอบ่อยมากในงานจริงและหาสาเหตุยาก** ("ทำไมโค้ดเดียวกันรันใน endpoint ได้ แต่รันใน background ไม่ได้")
> การที่โค้ดนี้จัดการถูกต้องแสดงว่าเข้าใจ lifecycle ของ DB session

### 4.2 `storage_service.py` (5.9 KB) — "แหล่งความจริงเดียวของสัญญาณ"

Docstring เขียนว่า *"Single source of waveform truth"* — คือทุกคนที่อยากได้สัญญาณดิบต้องผ่านที่นี่เท่านั้น

#### 5 ฟังก์ชัน

| ฟังก์ชัน | หน้าที่ |
|---|---|
| `validate_ecg_signal()` | ตรวจว่าสัญญาณใช้ได้ (ไม่ว่าง, ไม่มี NaN, ไม่มี Inf) |
| `save_ecg_signal()` | ★ บันทึก + คำนวณ checksum |
| `load_ecg_signal()` | อ่านกลับเป็น numpy array |
| `verify_checksum()` | ตรวจว่าไฟล์ยังไม่ถูกแก้ |
| `delete_ecg_signal()` | ลบ (ใช้ตอน rollback) |

#### รูปแบบการเก็บไฟล์

```python
relative_path = os.path.join(year_str, month_str, day_str, f"{session_id}.bin")
# ผลลัพธ์: storage/2026/08/16/abc-123.bin
#          storage/2026/08/16/abc-123.meta.json   ← ไฟล์คู่
```

**ทำไมต้องแยกโฟลเดอร์ตามวันที่?**
ระบบไฟล์จะช้าลงมากเมื่อมีไฟล์เป็นแสนไฟล์ในโฟลเดอร์เดียว (บางระบบไฟล์ถึงกับมีขีดจำกัด)
เทคนิคนี้เรียกว่า **partitioning** (การแบ่งพาร์ทิชัน) — วันละไม่กี่ร้อยไฟล์ จัดการง่าย และสำรองข้อมูลเฉพาะช่วงเวลาได้

**ไฟล์คู่ `.meta.json`** เก็บข้อมูลกำกับ:
```json
{
  "session_id": "abc-123",
  "sampling_rate": 125,
  "dtype": "float32",
  "sample_count": 37500,
  "checksum": "a3f5c891...",
  "created_at": "2026-08-16T10:30:45Z",
  "version": "v1"
}
```

> 💡 **ทำไมต้องมีทั้งที่ข้อมูลนี้อยู่ใน DB แล้ว?** เพื่อให้ไฟล์ **self-describing** (อธิบายตัวเองได้)
> ถ้าวันหนึ่งฐานข้อมูลหาย ยังกู้ข้อมูลจากไฟล์ได้ครบ — เป็นหลักการสำคัญของการเก็บข้อมูลระยะยาว

#### ★ ป้องกัน Path Traversal — Defense in Depth

```python
absolute_path = os.path.abspath(os.path.join(STORAGE_ROOT, relative_path))

# Defense in depth: refuse any resolved path that escapes STORAGE_ROOT,
# even if an unexpected session_id slipped past schema validation.
storage_root_abs = os.path.abspath(STORAGE_ROOT)
if os.path.commonpath([storage_root_abs, absolute_path]) != storage_root_abs:
    raise ValueError("Resolved storage path escapes STORAGE_ROOT")
```

**Path Traversal Attack** = การใส่ `../` ในชื่อไฟล์เพื่อหลุดออกนอกโฟลเดอร์ที่กำหนด
```
session_id = "../../etc/passwd"
→ storage/2026/08/16/../../etc/passwd.bin
→ กลายเป็น /etc/passwd.bin  ← เขียนทับไฟล์ระบบ!
```

**`os.path.commonpath([a, b])`** = หา path ส่วนที่ทั้งสองมีร่วมกัน
- ถ้าผลลัพธ์ยังเป็น `STORAGE_ROOT` → ไฟล์อยู่ในเขตที่อนุญาต ✅
- ถ้าไม่ใช่ → หลุดออกไปแล้ว ❌ ปฏิเสธ

**★ ประเด็นสำคัญ: มีการป้องกัน 2 ชั้น**

```
ชั้นที่ 1: upload_schema.py  →  regex กรอง session_id ตั้งแต่รับเข้ามา
ชั้นที่ 2: storage_service.py →  ตรวจ path ที่คำนวณได้อีกรอบก่อนเขียน
```

คอมเมนต์เขียนไว้ว่า *"even if an unexpected session_id slipped past schema validation"* — คือ **สมมติว่าด่านแรกพลาด ยังมีด่านสอง**

> 💬 **ศัพท์ที่ควรใช้: Defense in Depth (การป้องกันหลายชั้น)**
> หลักการ: อย่าพึ่งการป้องกันชั้นเดียว เพราะทุกชั้นมีโอกาสพลาด
> ประโยคตอบ: *"ระบบใช้หลัก defense in depth ครับ — กรอง session_id ที่ชั้น schema แล้วยังตรวจ path ที่คำนวณได้อีกครั้งก่อนเขียนไฟล์จริง ถึงด่านแรกจะพลาด ด่านสองก็ยังจับได้ครับ"*

#### Checksum — ตรวจความสมบูรณ์ของไฟล์

```python
file_bytes = ecg_array.tobytes()
checksum = hashlib.sha256(file_bytes).hexdigest()    # คำนวณตอนบันทึก
```

เก็บลงตาราง `ecg_raw_references` แล้วตรวจได้ทีหลัง:
```python
def load_ecg_signal(storage_uri, verify=False, expected_checksum=None):
    if verify and expected_checksum:
        if not StorageService.verify_checksum(storage_uri, expected_checksum):
            raise ValueError("ECG file corrupted: Checksum mismatch")
```

**ประโยชน์:** จับ **bit rot** (ไฟล์เสื่อมสภาพเงียบ ๆ บนดิสก์เมื่อเวลาผ่านไป) และการแก้ไขโดยไม่ได้รับอนุญาต
สำคัญมากกับข้อมูลทางการแพทย์ที่ต้องเก็บหลายปี

> ⚠️ **ข้อสังเกต:** `verify=False` เป็นค่าเริ่มต้น และ `inference_service` เรียกโดยไม่ส่ง `verify=True`
> → **checksum ถูกคำนวณและเก็บ แต่ยังไม่ถูกใช้ตรวจจริงในเส้นทางหลัก** เป็นจุดที่ปรับปรุงได้

#### ทำไมเก็บเป็น `.bin` ไม่ใช่ CSV/JSON

```python
ecg_array = np.array(ecg_data, dtype=np.float32)
ecg_array.tofile(absolute_path)          # เขียนแบบไบนารีดิบ
```

| รูปแบบ | ขนาดต่อ 1 ค่า | ECG 5 นาที @125Hz (37,500 ค่า) |
|---|---|---|
| **`.bin` (float32)** | **4 ไบต์** | **150 KB** |
| CSV | ~10 ไบต์ | ~375 KB |
| JSON | ~12 ไบต์ | ~450 KB |

เล็กกว่า **3 เท่า** และอ่านเร็วกว่ามาก (`np.fromfile` ไม่ต้องแปลงข้อความเป็นตัวเลข)
**`float32`** = ทศนิยม 32 บิต ความละเอียดพอสำหรับ ECG (ถ้าใช้ `float64` จะใหญ่เป็น 2 เท่าโดยไม่ได้ประโยชน์เพิ่ม)

### 4.3 `processing_status_service.py` (2.8 KB) — เจ้าของวงจรชีวิตของงาน

Docstring: *"Owns the externally visible lifecycle of an ECG processing job"*

#### สถานะ 5 แบบและการเปลี่ยน

```
   uploaded  ──→  processing  ──┬──→  completed   ✅ สำเร็จ
   (ตั้งต้น)      (AI กำลังทำงาน)    ├──→  refused     ⚠️ สัญญาณไม่ผ่านด่านความปลอดภัย
                                  └──→  failed      ❌ ระบบพัง
                                       └── 3 ตัวนี้ = TERMINAL (จบแล้ว)
```

```python
DEFAULT_MESSAGES = {
    SessionStatus.UPLOADED:   "ECG uploaded; analysis is queued.",
    SessionStatus.PROCESSING: "AI analysis is in progress.",
    SessionStatus.COMPLETED:  "Analysis completed.",
    SessionStatus.REFUSED:    "AI result unavailable because the signal did not pass the safety gate.",
    SessionStatus.FAILED:     "Analysis could not be completed. Please retry or contact support.",
}
TERMINAL = {SessionStatus.COMPLETED, SessionStatus.REFUSED, SessionStatus.FAILED}
```

**★ `REFUSED` vs `FAILED` — คำถามที่ต้องตอบได้**

| | `FAILED` | `REFUSED` |
|---|---|---|
| ความหมาย | **ระบบพัง** (เกิด exception) | **ระบบทำงานปกติ แต่ตั้งใจไม่ให้ผล** |
| สาเหตุ | บั๊ก, ไฟล์หาย, DB ล่ม | สัญญาณคุณภาพต่ำเกินเชื่อถือ |
| ความผิดของ | ระบบ | คุณภาพข้อมูลนำเข้า |
| ผู้ใช้ควรทำ | ลองใหม่/ติดต่อทีมงาน | **วัดใหม่ให้ดีขึ้น** (จัดสายรัด, ชุบน้ำ) |

> 💬 การแยก 2 สถานะนี้คือ **การออกแบบเชิงคลินิก ไม่ใช่แค่เชิงเทคนิค** — ผู้ใช้ต้องรู้ว่าควรทำอะไรต่อ

#### `transition()` — เปลี่ยนสถานะพร้อมประทับเวลา

```python
@classmethod
def transition(cls, session, target: SessionStatus, message=None) -> None:
    now = datetime.now(timezone.utc)
    session.status = target.value                              # ★ .value ไม่ใช่ str(target)
    session.status_message = message or cls.DEFAULT_MESSAGES[target]
    session.status_updated_at = now
    if target == SessionStatus.PROCESSING:
        session.processing_started_at = now
        session.processing_finished_at = None                  # เคลียร์ค่าเก่า (กรณีรันซ้ำ)
    elif target in cls.TERMINAL:
        session.processing_finished_at = now
```

**★ `target.value` ไม่ใช่ `str(target)`** — นี่คือจุดที่โค้ดรุ่นเก่าเคยพลาด และเป็นที่มาของ `coerce_enum` ใน `common_schema.py`
```python
str(SessionStatus.COMPLETED)        # ❌ "SessionStatus.COMPLETED"
SessionStatus.COMPLETED.value       # ✅ "completed"
```

**`datetime.now(timezone.utc)`** — ใช้เวลา **UTC** (เวลามาตรฐานสากล) เสมอ ไม่ใช่เวลาท้องถิ่น
เพราะเซิร์ฟเวอร์กับผู้ใช้อาจอยู่คนละโซนเวลา และถ้าเก็บเป็นเวลาท้องถิ่นจะเกิดปัญหาตอนเปลี่ยน daylight saving

#### ★ `serialize()` — ตรวจจับงานค้าง (stalled)

```python
from services.alert_service import AlertService
contract, _ = AlertService.load_contract()
stale_after = timedelta(seconds=contract["processing_stale_after_seconds"])   # ★ อ่านจาก contract

updated_at = session.status_updated_at
if updated_at is not None and updated_at.tzinfo is None:
    updated_at = updated_at.replace(tzinfo=timezone.utc)      # ★ กัน naive/aware ชนกัน

stalled = (
    status == SessionStatus.PROCESSING
    and updated_at is not None
    and now - updated_at > stale_after
)
```

**ปัญหาที่แก้:** ถ้าเซิร์ฟเวอร์รีสตาร์ตขณะ AI กำลังทำงาน งานนั้นจะหายไป (BackgroundTasks ไม่มีการกู้คืน)
สถานะจะ**ค้างที่ `processing` ตลอดกาล** — แอปมือถือจะรอไม่รู้จบ

**วิธีตรวจจับ:** ถ้าอยู่ในสถานะ `processing` นานเกินเกณฑ์ → ตั้งธง `stalled = True` → หน้าจอแสดงปุ่ม "ลองใหม่" ได้

**รายละเอียดสำคัญ 2 อย่าง:**

**① `tzinfo is None` — ป้องกัน error ที่เจอบ่อย**
Python มี datetime 2 ชนิด: **naive** (ไม่มีโซนเวลา) กับ **aware** (มีโซนเวลา) — **นำมาลบกันตรง ๆ ไม่ได้ จะเกิด `TypeError`**
ค่าที่อ่านจาก DB อาจเป็น naive (ขึ้นกับการตั้งค่าคอลัมน์) โค้ดจึงเติม UTC ให้ก่อนเทียบ

**② เกณฑ์มาจาก contract ไม่ใช่ค่าฝังในโค้ด**
สอดคล้องกับแนวคิด contract-driven ทั้งระบบ

---

## ส่วนที่ 5: กลุ่ม C — สายการผลิต AI (8 ไฟล์)

**นี่คือหัวใจของโปรเจกต์** — 8 ไฟล์ทำงานเป็นสายพานต่อกัน

### 5.1 `inference_service.py` (34 KB) — ตัวคุมสายการผลิต ★★

**ไฟล์ที่ใหญ่ที่สุดในโปรเจกต์** ทำหน้าที่ **Orchestrator** (ผู้ควบคุมวงดนตรี) — ไม่ได้ทำงานหนักเอง แต่สั่งให้ service อื่นทำตามลำดับ

#### `process_session()` — 15 ขั้นตอน

```python
 1. เปลี่ยนสถานะ → PROCESSING                    ProcessingStatusService
 2. โหลดโมเดล (ถ้ายังไม่โหลด)                     ModelLoaderService + MorphologyService
 3. โหลดไฟล์สัญญาณจากดิสก์                        StorageService
 4. preprocess()  ทำความสะอาดสัญญาณ              PreprocessService
 5. create_windows()  ตัดเป็นหน้าต่าง 10 วินาที
 │
 ├─── วนทำทีละ window ───────────────────────────────────────
 │   6. beat_detection()       หา R-peak          BeatDetectionService
 │   7. morphology_analysis()  วิเคราะห์รูปคลื่น     MorphologyService
 │   8. rhythm_analysis()      CNN-LSTM ทำนาย      ModelLoaderService
 │   9. calibration()          ปรับความน่าจะเป็น     calibration_contract
 │  10. late fusion            รวม 4+16 = 20 ค่า   FusionMLP
 │  11. fusion calibration     ปรับผลรวมอีกรอบ
 │  12. consistency_analysis() คะแนนความสอดคล้อง
 └────────────────────────────────────────────────────────────
13. save_analysis()  บันทึกลง DB + รัน safety gate + decision
14. เปลี่ยนสถานะ → COMPLETED หรือ REFUSED
15. ถ้า COMPLETED → สร้าง alert ถ้าจำเป็น         AlertService

หากเกิด exception ที่ใดก็ตาม → db.rollback() + สถานะ FAILED
```

#### ★ ทำไมต้องมี Late Fusion — อธิบายให้เห็นภาพ

```
        window 10 วินาที (1000 ค่า)
                 │
     ┌───────────┴────────────┐
     ▼                        ▼
┌──────────┐          ┌──────────────┐
│ CNN-LSTM │          │  Morphology  │
│ ดูภาพรวม  │          │  ดูทีละ beat  │
│  "จังหวะ"  │          │  "รูปร่าง"     │
└────┬─────┘          └──────┬───────┘
     │ 4 ค่า                  │ 16 ค่า
     │ [normal, af,          │ (สรุปจากทุก beat)
     │  pvc, pac]            │
     └───────────┬────────────┘
                 ▼  รวมเป็นเวกเตอร์ 20 ค่า
          ┌─────────────┐
          │ FusionMLP   │  20 → 64 → 4
          └──────┬──────┘
                 ▼
      [normal, af, pvc, pac] ← ผลสุดท้าย
```

**สองโมเดลมองคนละมุมจริง ๆ:**
- **CNN-LSTM** เก่งเรื่อง **จังหวะ** — AF (หัวใจเต้นพลิ้วไม่เป็นจังหวะ) เห็นได้จากภาพรวมของ RR interval
- **Morphology** เก่งเรื่อง **รูปร่างคลื่นเดี่ยว** — PVC (การเต้นก่อนกำหนดจากหัวใจห้องล่าง) มี QRS กว้างผิดปกติ ต้องดูทีละ beat

> **Late Fusion vs Early Fusion:**
> - **Early fusion** = เอาข้อมูลดิบมารวมกันแล้วป้อนโมเดลเดียว
> - **Late fusion** = ให้แต่ละโมเดลทำนายเสร็จก่อน แล้วเอา**คำตอบ**มารวม ← ที่ใช้ในโปรเจกต์นี้
>
> **ข้อดีของ late fusion:** เทรนแยกกันได้, ดีบักแยกกันได้, และ**อธิบายได้ว่าโมเดลไหนมีอิทธิพลต่อผลมากกว่า** (ฟิลด์ `rhythm_contribution` / `morphology_contribution` ที่ Dashboard แสดง) — ตรงกับเป้าหมาย Explainable AI

#### การคำนวณความไม่แน่นอนด้วย Entropy

```python
norm_probs = probs_array / sum_probs
entropy = -np.sum(norm_probs * np.log(norm_probs + 1e-9))
uncertainty = float(entropy / np.log(4))     # ทำให้อยู่ในช่วง [0, 1]
```

**Entropy (เอนโทรปี)** = การวัด "ความไม่แน่นอน" ของการแจกแจงความน่าจะเป็น

```
มั่นใจมาก: [0.97, 0.01, 0.01, 0.01]  →  entropy ต่ำ  →  uncertainty ≈ 0.06
ไม่มั่นใจ:  [0.25, 0.25, 0.25, 0.25]  →  entropy สูงสุด →  uncertainty = 1.00
```

**`/ np.log(4)`** = หารด้วยค่า entropy สูงสุดของ 4 คลาส เพื่อให้ผลอยู่ในช่วง 0–1 เสมอ (เรียกว่า **normalized entropy**)
**`+ 1e-9`** = กัน `log(0)` ซึ่งเป็นลบอนันต์ (เทคนิคชื่อ **epsilon smoothing**)

> ⚠️ **จุดสำคัญที่ต้องเน้น:** ค่า uncertainty นี้ **ไม่ได้ถูกใช้เป็นเกณฑ์ปฏิเสธ** — เป็นแค่ "คำเตือน"
> `safety_gate.json` ระบุชัดว่า `used_as_refusal_gate: false` และ `safety_gate_service` ตรวจข้อนี้ตอนโหลดไฟล์
> **เหตุผล:** ความไม่แน่นอนของโมเดลยังไม่ได้ผ่านการตรวจสอบทางคลินิกว่าใช้เป็นเกณฑ์ตัดสินได้ จึงเก็บไว้เป็นข้อมูลประกอบเท่านั้น
> → เป็นตัวอย่างของการ **ไม่เคลมเกินกว่าที่พิสูจน์ได้** ซึ่งสำคัญมากในงานการแพทย์

#### เก็บเคสที่ล้มเหลวไว้สอนโมเดลต่อ

```python
if refuse_reason:
    failure_dir = os.path.join("storage", "failure_cases")
    shutil.copy(raw_ref.file_path, os.path.join(failure_dir, f"{session_id}.bin"))
    with open(os.path.join(failure_dir, f"{session_id}.reason.txt"), "w") as f:
        f.write(f"Reason: {refuse_reason}\nUncertainty: {uncertainty:.4f}\n...")
```

เคสที่ถูกปฏิเสธจะถูกคัดลอกไปเก็บพร้อมเหตุผล → **สะสมเป็นชุดข้อมูลสำหรับพัฒนาโมเดลรุ่นถัดไป**
เป็นการออกแบบเชิงระบบที่ดี — ความล้มเหลวถูกเปลี่ยนเป็นข้อมูลที่มีค่า

#### ⚠️ Docstring ที่ล้าสมัย

```python
class InferenceService:
    """
    AI Pipeline Orchestrator (Skeleton).
    Currently uses Fake AI Probabilities to prove the data flow.   ← ★ ไม่จริงแล้ว!
    Focus is on orchestration, not model correctness.
    """
```

**ข้อความนี้เขียนไว้ตอนเริ่มโปรเจกต์ตอนยังใช้ค่าปลอม แต่ตอนนี้รันโมเดลจริงหมดแล้ว**

> 💬 **ถ้ากรรมการอ่านเจอบรรทัดนี้แล้วถาม ต้องตอบได้ทันที:**
> *"คอมเมนต์นั้นตกค้างจากช่วงเริ่มพัฒนาที่ยังทดสอบการไหลของข้อมูลอยู่ครับ ปัจจุบันโค้ดโหลด weights จริงจาก `cnn_lstm/weights.pt` และ `morphology/weights.pt` ด้วย `strict=True` และถ้าไม่มีไฟล์จะโยน `FileNotFoundError` ทันที ไม่มีการใช้ค่าปลอมแล้วครับ — ผมควรลบคอมเมนต์นั้นออก"*
>
> **แนะนำ: แก้คอมเมนต์นี้ก่อนสอบ** เพราะเป็นจุดที่ทำให้เข้าใจผิดได้ง่ายมาก

### 5.2 `preprocess_service.py` (13 KB) — ทำความสะอาดสัญญาณ

**ไฟล์ที่มีการตรวจสอบ contract เข้มที่สุด** — ตรวจถึง **~20 ข้อ** ก่อนยอมใช้ไฟล์ config

#### ★ Pipeline 8 ขั้นที่ถูกล็อกไว้

```python
EXPECTED_PIPELINE_ORDER = [
    "sanitize_non_finite",              # ① กำจัดค่า NaN/Inf
    "polyphase_resample",               # ② ปรับอัตราสุ่ม → 100 Hz
    "bandpass_filter_once",             # ③ กรองความถี่ 0.5–40 Hz (ครั้งเดียว!)
    "split_non_overlapping_windows",    # ④ ตัดเป็น window 1000 ค่า
    "right_zero_pad_partial_window",    # ⑤ เติมศูนย์ท้าย window สุดท้าย
    "clip_outliers_per_window",         # ⑥ ตัดค่าเกิน 5 เท่าส่วนเบี่ยงเบน
    "zscore_per_window",                # ⑦ ปรับสเกลแบบ Z-score
    "cast_float32",                     # ⑧ แปลงเป็น float32
]
```

**ทำไมลำดับต้องล็อกตายตัว?**

> 💬 **นี่คือคำตอบที่สำคัญที่สุดของ service นี้:**
> *"โมเดลถูกเทรนด้วยข้อมูลที่ผ่านการเตรียมด้วยลำดับนี้ ถ้าตอนใช้งานจริงสลับลำดับ เช่นกรองความถี่หลัง normalize แทนที่จะก่อน ข้อมูลที่ป้อนเข้าโมเดลจะมีลักษณะทางสถิติต่างจากตอนเทรน ทำให้ผลเพี้ยนโดยไม่มีอะไรฟ้อง — ปัญหานี้เรียกว่า train/serve skew ครับ ระบบจึงล็อกลำดับไว้ใน contract และตรวจทุกครั้งที่โหลด"*

**Train/Serve Skew** = ความไม่ตรงกันระหว่างการเตรียมข้อมูลตอนเทรนกับตอนใช้งานจริง — เป็นสาเหตุอันดับต้น ๆ ที่โมเดลทำงานได้ดีในแล็บแต่แย่ในสนามจริง

#### อธิบายแต่ละขั้น

**① `_sanitize_non_finite` — ซ่อมค่าเสีย**
```python
sanitized[~finite] = np.interp(missing_indices, np.flatnonzero(finite), sanitized[finite])
```
ใช้ **linear interpolation** (การประมาณค่าเชิงเส้น) เติมค่าที่หายไปจากค่าข้างเคียง
> ถ้าค่าเสียทั้งหมด → คืนอาเรย์ศูนย์ → ตกด่าน flatline ภายหลัง (fail-closed อีกครั้ง)

**② `_resample` — ปรับอัตราการสุ่ม**
```python
divisor = math.gcd(source_fs, target_fs)          # 125, 100 → gcd = 25
return resample_poly(signal, target_fs // divisor, source_fs // divisor)   # up=4, down=5
```
**Sampling rate** = จำนวนจุดที่วัดต่อวินาที อุปกรณ์ Movesense วัดที่ **125 Hz** แต่โมเดลเทรนมาที่ **100 Hz**

**`resample_poly`** = polyphase resampling — วิธีเปลี่ยนอัตราสุ่มที่มีการกรอง anti-aliasing ในตัว
> **Aliasing** = ปรากฏการณ์ที่ความถี่สูงถูกตีความผิดเป็นความถี่ต่ำเมื่อลดอัตราสุ่ม (เหมือนล้อรถในหนังที่ดูเหมือนหมุนถอยหลัง)
> ถ้าลดจุดแบบง่าย ๆ (ตัดทิ้งทีละจุด) จะเกิด aliasing ทำให้สัญญาณเพี้ยน

**การใช้ `gcd`** = หาตัวหารร่วมมาก เพื่อลดอัตราส่วนให้เล็กที่สุด (125:100 → 5:4) ทำให้คำนวณเร็วขึ้นมาก

**③ `_apply_bandpass_filter` — กรองความถี่**
```python
b, a = butter(order, [lowcut / nyquist, highcut / nyquist], btype="band")
return filtfilt(b, a, signal)
```

**Bandpass filter** = ปล่อยผ่านเฉพาะความถี่ในช่วงที่กำหนด ที่นี่คือ **0.5–40 Hz**

| ตัด | ความถี่ | คืออะไร |
|---|---|---|
| ต่ำกว่า 0.5 Hz | ช้ามาก | **baseline wander** — เส้นฐานเลื่อนขึ้นลงจากการหายใจและการขยับตัว |
| สูงกว่า 40 Hz | เร็วมาก | **สัญญาณรบกวนจากกล้ามเนื้อ** และไฟฟ้าจากปลั๊ก (50/60 Hz) |
| **0.5–40 Hz** | — | **สัญญาณหัวใจจริง** ✅ |

**`filtfilt` ไม่ใช่ `lfilter`** — นี่คือรายละเอียดที่ควรอธิบายได้
```
lfilter  = กรองทางเดียว  →  สัญญาณเลื่อนเวลา (phase shift)  →  ตำแหน่ง R-peak เพี้ยน!
filtfilt = กรองไป-กลับ    →  ★ zero-phase  ไม่มีการเลื่อนเวลา
```
สำคัญมากเพราะเราต้องหาตำแหน่ง R-peak ให้ตรงเป๊ะ ถ้าสัญญาณถูกเลื่อนไป 20 มิลลิวินาที การคำนวณ RR interval จะผิด

**`nyquist = 0.5 * fs`** — **ทฤษฎีบท Nyquist**: ความถี่สูงสุดที่วัดได้ = ครึ่งหนึ่งของอัตราสุ่ม
ที่ 100 Hz → Nyquist = 50 Hz → ขอบบน 40 Hz จึงอยู่ในขอบเขตพอดี

**⑥ `_clip_outliers` — ตัดค่าสุดโต่ง**
```python
clipped = np.clip(signal, mean - 5*std, mean + 5*std)
```
ค่าที่ห่างจากค่าเฉลี่ยเกิน 5 เท่าของส่วนเบี่ยงเบนมาตรฐาน มักเป็น**สิ่งแปลกปลอม** (สายหลุด, ขยับแรง) ไม่ใช่สัญญาณหัวใจจริง

**⑦ `_normalize` — Z-score**
```python
normalized = (signal - mean) / (std + epsilon)
```
**Z-score** ทำให้สัญญาณมีค่าเฉลี่ย 0 และส่วนเบี่ยงเบน 1

**ทำไมจำเป็น?** เพราะแอมพลิจูดของ ECG ต่างกันมากตามคน/ตำแหน่งอิเล็กโทรด/ความชื้นของผิว
ถ้าไม่ normalize โมเดลจะเรียนรู้ "ความแรงของสัญญาณ" แทน "รูปแบบของสัญญาณ" ซึ่งไม่ใช่สิ่งที่เราต้องการ

**★ กรณีพิเศษที่ถูกเพิ่มมาแก้บั๊ก:**
```python
result_std = float(np.std(normalized))
if not (abs(result_std - 1.0) <= 1e-5 or result_std <= 1e-5):
    return np.zeros_like(signal)
```
คอมเมนต์อธิบายว่า: window ที่แบนเกือบสนิท (แอมพลิจูดต่ำมาก) พอ normalize จะได้ std ≈ 0.9999 ซึ่ง**ไม่ผ่าน tensor contract** → ทำให้ทั้งเซสชันกลายเป็น `FAILED`

**แก้โดย:** ให้ window แบบนั้นเป็นศูนย์ทั้งหมด → ผ่าน contract ในฐานะ zero window → **ถูกปฏิเสธด้วย flatline gate แทน** ซึ่งเป็นสถานะที่ถูกต้องกว่า

> 💬 **นี่คือตัวอย่างที่ดีมากของการแก้บั๊กอย่างเข้าใจ** — ไม่ได้แค่ทำให้ไม่พัง แต่ทำให้**ล้มเหลวในทางที่ถูกต้อง** (REFUSED เพราะสัญญาณแบน ไม่ใช่ FAILED เพราะระบบพัง)

#### Audit Dict — บันทึกทุกอย่างที่ทำ

```python
audit = {
    "contract_version": "smartheart-preprocessing-v1.0.0",
    "artifact_sha256": "...",
    "pipeline_order": [...8 ขั้น...],
    "source_sampling_rate_hz": 125,
    "target_sampling_rate_hz": 100,
    "input_samples": 37500,
    "non_finite_replaced": 0,          # ซ่อมค่าเสียกี่จุด
    "window_count": 30,
    "windows": [                        # ★ รายละเอียดทุก window
        {"index": 0, "valid_samples_before_padding": 1000, "padded_samples": 0,
         "clipped_samples": 3, "output_mean": 0.0, "output_std": 1.0, ...},
        ...
    ]
}
```

**ทำให้ตอบได้ว่า** "window ที่ 17 มีการตัด outlier 3 จุด และเติมศูนย์ 0 จุด" — ระดับความละเอียดที่งานทางการแพทย์ต้องการ

### 5.3 `beat_detection_service.py` (3.1 KB) — หาตำแหน่งหัวใจเต้น

```python
refractory_distance = int(0.4 * fs)                        # 40 samples @ 100 Hz
adaptive_height = np.mean(signal) + 0.5 * np.std(signal)
peaks, _ = find_peaks(signal, height=adaptive_height, distance=refractory_distance)
```

**R-peak** = ยอดแหลมสูงสุดของคลื่น ECG แต่ละครั้ง (ส่วน R ของคอมเพล็กซ์ P-QRS-T) เป็นหมุดบอกว่า "หัวใจเต้นตรงนี้"

**พารามิเตอร์ 2 ตัวมีที่มาทางสรีรวิทยา:**

| พารามิเตอร์ | ค่า | เหตุผล |
|---|---|---|
| `distance` | 0.4 วินาที = 40 samples | **Refractory period** — ช่วงพักที่หัวใจเต้นซ้ำไม่ได้ทางสรีรวิทยา (สอดคล้องกับ HR สูงสุด ~150 ครั้ง/นาที) |
| `height` | `mean + 0.5×std` | **Adaptive threshold** — ปรับตามสัญญาณแต่ละคน ไม่ใช่ค่าตายตัว |

> **ทำไม threshold ต้อง adaptive?** เพราะแอมพลิจูด ECG ต่างกันมากตามคน ถ้าใช้ค่าคงที่ เช่น 0.5 mV จะเจอปัญหา: คนที่สัญญาณแรงจะได้ peak เกินจริง คนที่สัญญาณอ่อนจะหาไม่เจอเลย

**Fallback เมื่อหาไม่เจอ:**
```python
if len(peaks) == 0:
    logger.warning("No peaks detected with adaptive threshold! Falling back...")
    peaks, _ = find_peaks(signal, distance=refractory_distance)     # ตัดเงื่อนไขความสูงออก
```
ถ้ายังหาไม่เจออีก → `beats_count = 0` → **ตกด่าน beats_count → REFUSED** (fail-closed)

#### ★ การกรอง RR interval — จุดที่เคยเป็นบั๊กและถูกแก้แล้ว

```python
for i in range(1, len(peaks)):
    prev = valid_peaks[-1]
    curr = peaks[i]
    rr_sec = (curr - prev) / float(fs)

    # Reject only beats inside the refractory window of the last accepted
    # beat (RR < 0.3s => likely a double detection). A long RR is a genuine
    # pause/gap, so the beat is kept and becomes the new anchor. Freezing the
    # anchor on a long gap would cascade-reject every subsequent real beat.
    if rr_sec < 0.3:
        logger.debug(f"Rejecting candidate peak at {curr} inside refractory window")
    else:
        valid_peaks.append(int(curr))
        rr_intervals.append(rr_sec)
```

**RR interval** = ระยะเวลาระหว่างการเต้น 2 ครั้งติดกัน ใช้คำนวณอัตราการเต้นหัวใจ (HR = 60 / RR)

**บั๊กเดิม (ตามที่คอมเมนต์อธิบาย):** โค้ดรุ่นก่อนปฏิเสธ beat ที่ RR **ยาวเกินไป** ด้วย
ปัญหาคือถ้าเจอช่วงหยุดเต้นจริง ๆ (pause) แล้วปฏิเสธ beat ถัดไป → **จุดอ้างอิง (anchor) ค้างอยู่ที่เดิม** → beat ที่เหลือทั้งหมดถูกวัดจากจุดเก่า → **ถูกปฏิเสธต่อเนื่องเป็นลูกโซ่**

**การแก้:** ปฏิเสธเฉพาะ RR **สั้นเกินไป** (< 0.3 วินาที = น่าจะนับซ้ำจากยอดเดียวกัน) ส่วน RR ยาวถือว่าเป็นการหยุดเต้นจริง — เก็บไว้และใช้เป็นจุดอ้างอิงใหม่

> 💬 **จุดนี้เล่าเป็นเรื่องได้ดีมากตอนสอบ:**
> *"ตอนแรกเราปฏิเสธ beat ที่ระยะห่างผิดปกติทั้งสองทาง แต่พบว่าถ้าผู้ป่วยมีช่วงหยุดเต้นจริง ระบบจะปฏิเสธ beat ที่เหลือทั้งหมดเป็นลูกโซ่ เพราะจุดอ้างอิงไม่ขยับ เราจึงแก้ให้ปฏิเสธเฉพาะกรณีที่ระยะสั้นกว่า refractory period ซึ่งเป็นการนับซ้ำทางเทคนิค ส่วนระยะที่ยาวถือเป็นข้อมูลทางคลินิกจริงที่ต้องเก็บไว้ครับ — เพราะการหยุดเต้นเป็นสิ่งที่หมอต้องเห็น ไม่ใช่สิ่งที่ควรกรองทิ้ง"*

### 5.4 `morphology_service.py` (6.3 KB) — วิเคราะห์รูปร่างคลื่นต่อ beat

**Morphology** = สัณฐานวิทยา = การศึกษา "รูปร่าง" ในที่นี้คือรูปร่างของคลื่นแต่ละการเต้น

#### การตัด beat

```python
beat_length = 300
pre_r = 100      # 1.0 วินาทีก่อน R-peak (@ 100 Hz)
post_r = 200     # 2.0 วินาทีหลัง R-peak
```

```
        P    QRS    T
        ∿     ╱╲    ∿
    ────┴────┤R├────┴────
        ←100→ │ ←──200──→
              R-peak
        └────── 300 samples ──────┘
```

หน้าต่างนี้ครอบคลุมทั้ง **P wave** (ห้องบนบีบตัว), **QRS complex** (ห้องล่างบีบตัว) และ **T wave** (ห้องล่างคลายตัว) ครบทั้งวงจร

**เลือกไม่สมมาตร (100 ก่อน / 200 หลัง)** เพราะ T wave อยู่หลัง R-peak และกินเวลานานกว่าช่วงก่อนหน้า

#### Z-score รายบีต

```python
std_val = np.std(slice_raw)
if std_val > 1e-6:
    slice_norm = (slice_raw - np.mean(slice_raw)) / std_val
```
normalize **แยกทีละ beat** ไม่ใช่ทั้ง window — ทำให้โมเดลเปรียบเทียบรูปร่างได้โดยไม่ถูกรบกวนจากความแรงของสัญญาณที่ต่างกัน

#### Batch Inference — เทคนิคเพิ่มความเร็ว

```python
batch_tensor = torch.tensor(np.array(beat_tensors)).unsqueeze(1).to(self.device)  # (N, 1, 300)
with torch.no_grad():
    logits = self.model(batch_tensor)          # (N, 3) — ★ ทำทีเดียวทุก beat
    probs = torch.sigmoid(logits).cpu().numpy()
```

**Batch** = ประมวลผลหลายตัวอย่างพร้อมกันในครั้งเดียว
ถ้าวนทำทีละ beat 100 ครั้ง จะช้ากว่ามาก เพราะมี overhead ต่อการเรียกโมเดลแต่ละครั้ง

**`torch.no_grad()`** = บอก PyTorch ว่าไม่ต้องเก็บข้อมูลสำหรับคำนวณ gradient (ใช้เฉพาะตอนเทรน) → **ประหยัดหน่วยความจำและเร็วขึ้น**

**`unsqueeze(1)`** = เพิ่มมิติ channel: `(N, 300)` → `(N, 1, 300)` เพราะ CNN 1 มิติคาดหวังรูปแบบ `(batch, channels, length)`

#### ★ Sigmoid ไม่ใช่ Softmax — ประเด็นที่ควรอธิบายได้

```python
probs = torch.sigmoid(logits)     # ไม่ใช่ softmax!
```

| | Softmax | **Sigmoid** ← ที่ใช้ |
|---|---|---|
| ผลรวม | = 1.0 เสมอ | แต่ละตัวอิสระ ไม่จำเป็นต้องรวมเป็น 1 |
| ใช้เมื่อ | เลือกได้อย่างเดียว (multi-class) | **เลือกได้หลายอย่างพร้อมกัน (multi-label)** |
| ตัวอย่าง | "รูปนี้เป็นแมว **หรือ** หมา" | "beat นี้มี P ผิดปกติ **และ** T ผิดปกติ" |

**เหตุผลทางคลินิก:** beat หนึ่งสามารถผิดปกติได้หลายส่วนพร้อมกัน — P ผิด, QRS ผิด, T ผิด ไม่ได้แยกกัน
ถ้าใช้ softmax จะบังคับให้ผลรวมเป็น 1 ซึ่งไม่ตรงกับความเป็นจริงทางสรีรวิทยา

#### การสรุปฟีเจอร์ (Aggregation)

```python
p_abn_max = float(np.max(p_probs))                        # ★ ใช้ max
t_abn_max = float(np.max(t_probs))                        # ★ ใช้ max
qrs_abn_count = int(np.sum(qrs_probs > qrs_thr))          # ★ ใช้ ratio
qrs_abn_ratio = float(qrs_abn_count / len(rpeaks))
stability = float(1.0 - np.std(qrs_probs))                # ★ ความสม่ำเสมอ
```

**ทำไม P และ T ใช้ `max` แต่ QRS ใช้ `ratio`?**

| | วิธี | เหตุผลทางคลินิก |
|---|---|---|
| **P, T** | `max` | ความผิดปกติแม้**เพียงจุดเดียว**ก็มีความหมาย — ไม่ควรถูกเฉลี่ยจนหายไป |
| **QRS** | `ratio` (สัดส่วน) | สิ่งที่สำคัญคือ **"เกิดบ่อยแค่ไหน"** — PVC 1 ครั้งใน 100 beats ต่างจาก 30 ครั้งใน 100 beats อย่างมีนัยสำคัญทางคลินิก |

**`stability = 1 - std(qrs_probs)`** = ถ้าความน่าจะเป็นของทุก beat ใกล้เคียงกัน (std ต่ำ) → stability สูง → สัญญาณสม่ำเสมอน่าเชื่อถือ
ค่านี้ถูกส่งต่อไปเป็นอินพุตของ **safety gate ตัวที่ 4**

### 5.5 `model_loader_service.py` (10 KB) — ผู้พิทักษ์ประตูของโมเดล

**ไม่ได้แค่ "โหลดโมเดล"** — ตรวจสอบความถูกต้องอย่างเข้มงวดใน 4 ระดับ

#### ระดับที่ 1: ตรวจ provenance ก่อนโหลด

```python
validate_fusion_feature_schema(fusion_schema_path)
fusion_manifest = validate_fusion_checkpoint_manifest(fusion_weights_path)
logger.info("[ModelLoader] Fusion provenance PASS: %s (%s)",
            fusion_manifest["active_checkpoint"]["source_experiment"],
            fusion_manifest["active_checkpoint"]["sha256"])
```

คอมเมนต์อธิบายเหตุผลไว้ชัด:
> *"A checkpoint can load successfully even when callers interpret PVC/PAC in the wrong positions."*

**แปลว่า:** ไฟล์ weights โหลดสำเร็จได้แม้ผู้เรียกจะเข้าใจ**ลำดับคลาสผิด** — เช่นคิดว่าตำแหน่งที่ 3 คือ PAC ทั้งที่จริงเป็น PVC
โมเดลจะทำงานได้ปกติ ไม่มี error แต่**ผลวินิจฉัยสลับกันหมด** โดยไม่มีอะไรฟ้อง

**นี่คือบั๊กประเภทที่อันตรายที่สุด** — เงียบ, ไม่พัง, แต่ผลผิดทั้งหมด
จึงต้องตรวจ **semantic contract** (ข้อตกลงเชิงความหมาย) ไม่ใช่แค่ตรวจว่าไฟล์โหลดได้

> **Provenance** = ที่มาที่ไป — ไฟล์นี้มาจากการทดลองไหน hash เท่าไหร่ ตรงกับที่บันทึกไว้หรือไม่

#### ระดับที่ 2: `strict=True`

```python
self.model.load_state_dict(state_dict, strict=True)
self.model.eval()
```

**`strict=True`** = ชื่อและรูปร่างของทุกพารามิเตอร์ต้องตรงกับโครงสร้างโมเดล**เป๊ะ ๆ**
ถ้าใช้ `strict=False` แล้วมีชั้นไหนไม่ตรง PyTorch จะ**ข้ามไปเงียบ ๆ** → ชั้นนั้นใช้ค่าสุ่มเริ่มต้น → ผลเพี้ยนโดยไม่รู้ตัว

**`.eval()`** = สลับโมเดลเป็นโหมดประเมินผล **สำคัญมาก** เพราะ:
- **Dropout** (การสุ่มปิดบางส่วนของเครือข่ายตอนเทรนเพื่อกัน overfitting) → ต้องปิด ไม่งั้นผลจะไม่คงที่ รันสองครั้งได้คนละคำตอบ
- **BatchNorm** → ต้องใช้ค่าสถิติที่เรียนไว้ ไม่ใช่ค่าจาก batch ปัจจุบัน

> 💬 **"ลืม `.eval()`" เป็นบั๊กคลาสสิกที่ทำให้ผลไม่คงที่** — ถ้าอธิบายได้จะแสดงว่าเข้าใจ PyTorch จริง

#### ★ ระดับที่ 3: Tensor Contract Verification

```python
def verify_contract_and_prepare_tensor(self, window_signal: np.ndarray) -> torch.Tensor:
    if window_signal.shape != (expected_len,):
        raise ValueError(f"Shape mismatch! Expected ({expected_len},), got {window_signal.shape}")
    if window_signal.dtype != np.float32:
        raise ValueError(f"Dtype mismatch! Expected float32, got {window_signal.dtype}")
    if not np.isfinite(window_signal).all():
        raise ValueError("Tensor contract requires finite window values")

    mean_val = np.mean(window_signal)
    std_val = np.std(window_signal)
    if abs(mean_val) > 1e-5:                              # ★ ตรวจว่า normalize จริง
        raise ValueError(f"Per-window Z-score mean mismatch: {mean_val}")
    if not (np.isclose(std_val, 1.0, atol=1e-5) or np.isclose(std_val, 0.0)):
        raise ValueError(f"Per-window Z-score std mismatch: {std_val}")

    tensor = torch.tensor(window_signal, dtype=torch.float32)
    return tensor.unsqueeze(0).unsqueeze(0).to(self.device)   # (1, 1, 1000)
```

**★ นี่คือส่วนที่ควรเน้นตอนสอบ** — ตรวจ **5 อย่าง** ก่อนป้อนเข้าโมเดล:
1. รูปร่างต้องเป็น `(1000,)`
2. ชนิดข้อมูลต้องเป็น `float32`
3. ทุกค่าต้องเป็นตัวเลขจริง (ไม่มี NaN/Inf)
4. **ค่าเฉลี่ยต้อง ≈ 0**
5. **ส่วนเบี่ยงเบนต้อง ≈ 1** (หรือ ≈ 0 สำหรับ window แบน)

**ข้อ 4–5 คือการตรวจว่า preprocessing ทำงานถูกต้องจริง** ไม่ใช่แค่เชื่อว่าทำแล้ว

> 💬 **ประโยคตอบกรรมการ:**
> *"ระบบไม่ได้เชื่อว่าขั้นตอน preprocessing ทำงานถูกต้อง แต่ตรวจซ้ำที่ปากทางเข้าโมเดลว่าข้อมูลมีคุณสมบัติทางสถิติตรงตามที่โมเดลถูกเทรนมาจริงหรือไม่ครับ ถ้ามีใครแก้ pipeline แล้วลืม normalize ระบบจะจับได้ทันทีแทนที่จะให้ผลที่ผิดออกไปเงียบ ๆ"*

#### ระดับที่ 4: ตรวจ calibration provenance

```python
_, rhythm_calibration = load_rhythm_temperatures(rhythm_calibration_path, weights_path)
_, fusion_calibration = load_fusion_temperatures(fusion_calibration_path, fusion_weights_path)
```
คอมเมนต์: *"Validate both calibration artifacts against the exact checkpoints at startup so a bad deployment fails before accepting inference work."*

**ตรวจตั้งแต่ตอนโหลด ไม่รอถึงตอนใช้งาน** — ถ้าไฟล์ calibration ไม่ตรงกับ weights จะพังทันทีก่อนรับงานจริง

#### ⚠️ ข้อบกพร่องที่ต้องรู้

```python
def predict(self, window_signal: np.ndarray) -> dict:
    if not self.is_loaded:
        logger.warning("[ModelLoader] Model not fully loaded. Returning fake prob.")
        return {"normal": 0.91, "af": 0.02, "pvc": 0.05, "pac": 0.02}     # ❌ ค่าปลอม!
```

**ขัดกับหลัก fail-closed ที่ใช้ทุกที่ในระบบ** — ควรโยน exception เหมือน `MorphologyService` ทำ

> 💬 **แต่ต้องรู้ข้อเท็จจริงให้ครบก่อนตอบ:** เส้นทางการทำงานจริงเรียก `predict_logits()` (บรรทัด 251 ใน `inference_service.py`) **ไม่ใช่ `predict()`** และ `predict_logits()` โยน `RuntimeError` ถูกต้อง
> → **ฟังก์ชัน `predict()` นี้เป็นโค้ดที่ไม่ถูกใช้ในเส้นทางหลัก** แต่ควรลบหรือแก้ให้สอดคล้อง
>
> **ถ้ากรรมการจับจุดนี้:** *"ถูกต้องครับ ตรงนั้นเป็น fallback ที่ตกค้างจากช่วงพัฒนา เส้นทางจริงเรียก `predict_logits()` ซึ่ง fail-closed ถูกต้อง แต่ฟังก์ชัน `predict()` ควรถูกแก้ให้สอดคล้องกันครับ เพราะถ้ามีคนเรียกในอนาคตจะได้ค่าปลอมโดยไม่รู้ตัว"*

### 5.6 `safety_gate_service.py` (6.7 KB) — ด่านความปลอดภัย ★★

**service ที่สำคัญที่สุดในเชิงจริยธรรมการแพทย์** — ตัดสินว่า "ควรให้ผลหรือไม่"

#### 4 ด่าน ทั้งหมดใช้กติกาเดียวกัน

```python
GATE_NAMES = ("flatline", "mobile_sqi", "beats_count", "stability")
REQUIRED_COMPARATOR = "pass_if_greater_than_or_equal"     # ทุกด่านใช้ >= เหมือนกันหมด
```

| ด่าน | วัดอะไร | ผ่านเมื่อ | จับปัญหาอะไร |
|---|---|---|---|
| `flatline` | `np.std(raw)` | ≥ เกณฑ์ | **สายหลุด / เซ็นเซอร์ไม่ติดผิว** (สัญญาณแบนราบ) |
| `mobile_sqi` | ค่า SQI จากแอป | ≥ เกณฑ์ | มือถือประเมินแล้วว่าสัญญาณคุณภาพต่ำ |
| `beats_count` | จำนวน beat ทั้งหมด | ≥ เกณฑ์ | **หา beat ไม่เจอพอ** (สัญญาณรบกวนมากเกิน) |
| `stability` | ค่าเฉลี่ย morphology_stability | ≥ เกณฑ์ | **ขยับตัวมาก** สัญญาณไม่สม่ำเสมอ |

**ทำไมทุกด่านต้องใช้ `>=` เหมือนกัน?**
เพื่อ**ลดโอกาสสับสน** — ถ้าบางด่านใช้ `>` บางด่านใช้ `<` โอกาสเขียนกลับด้านโดยไม่ตั้งใจสูงมาก และบั๊กแบบนั้นจะเงียบ
โค้ดยัง**บังคับตรวจ**ตอนโหลดไฟล์ด้วย:
```python
if any(comparators.get(name) != REQUIRED_COMPARATOR for name in GATE_NAMES):
    raise ValueError("All four safety gates must use pass-if-greater-than-or-equal semantics")
```

#### ★★ Uncertainty ไม่ใช่ด่าน — จุดที่สำคัญที่สุด

```python
if config.get("ai_uncertainty", {}).get("used_as_refusal_gate") is not False:
    raise ValueError("AI uncertainty must not be configured as a refusal gate")
```

```python
warnings = []
warning_threshold = float(config["ai_uncertainty"]["warning_if_greater_than"])
if observations["uncertainty"] > warning_threshold:
    warnings.append("High model uncertainty — interpret with caution")
```

**ความไม่แน่นอนของโมเดลถูกใช้เป็น "คำเตือน" เท่านั้น ไม่ใช่เกณฑ์ปฏิเสธ** และโค้ดบังคับให้เป็นเช่นนั้นเสมอ

> 💬 **ประโยคที่ควรเตรียมไว้ตอบ — นี่เป็นจุดขายของงาน:**
> *"ทีมออกแบบแยกชัดเจนระหว่าง 'คุณภาพของสัญญาณ' กับ 'ความมั่นใจของโมเดล' ครับ*
>
> *ด่านปฏิเสธทั้งสี่วัดคุณภาพสัญญาณ ซึ่งเป็นสิ่งที่วัดได้โดยตรงและตรวจสอบได้ทางกายภาพ — สายหลุดก็คือสายหลุด ไม่ต้องตีความ*
>
> *ส่วนความไม่แน่นอนของโมเดลเป็นค่าที่ยังไม่ผ่านการตรวจสอบทางคลินิกว่าเชื่อถือได้แค่ไหน ถ้าเอามาใช้เป็นเกณฑ์ปฏิเสธ เท่ากับเรากำลังเคลมว่าโมเดล 'รู้ตัวว่าไม่รู้' ซึ่งเรายังพิสูจน์ไม่ได้ครับ*
>
> *เราจึงเก็บไว้เป็นข้อมูลประกอบให้หมอเห็น แต่ไม่ให้มันตัดสินใจแทน — และเขียนกฎนี้ล็อกไว้ในไฟล์ contract พร้อมโค้ดที่ตรวจทุกครั้งที่โหลด เพื่อไม่ให้ใครเปลี่ยนโดยไม่ตั้งใจครับ"*

#### จัดการค่าที่หายไปแบบ fail-closed

```python
observations = {
    "raw_std": float(np.std(raw)),
    # A missing SQI cannot be verified, so treat it as 0.0 — this fails the
    # mobile_sqi gate (clean REFUSED) instead of raising a TypeError.
    "mobile_sqi": float(mobile_sqi) if mobile_sqi is not None else 0.0,
    ...
}
```

**ถ้าไม่มีค่า SQI → แทนด้วย 0.0 → ตกด่านแน่นอน → REFUSED**

**เปรียบเทียบทางเลือก:**

| ทางเลือก | ผลลัพธ์ |
|---|---|
| โยน `TypeError` | สถานะ = `FAILED` → ผู้ใช้เห็น "ระบบขัดข้อง" ทั้งที่จริงคือข้อมูลไม่ครบ |
| แทนด้วย 1.0 (เต็ม) | ❌ **อันตราย** — ผ่านด่านทั้งที่ไม่มีข้อมูลยืนยัน |
| **แทนด้วย 0.0** ← ที่เลือก | สถานะ = `REFUSED` → ผู้ใช้เห็น "สัญญาณไม่ผ่านเกณฑ์ กรุณาวัดใหม่" ✅ |

> คอมเมนต์เขียนว่า *"clean REFUSED"* — คือ**ล้มเหลวในทางที่ถูกต้องและสื่อสารได้**

#### ข้อความอธิบายที่ผู้ใช้อ่านรู้เรื่อง

```python
FAILURE_MESSAGES = {
    "flatline":    "Flatline detected. ECG sensor appears to be disconnected.",
    "mobile_sqi":  "Mobile SQI is below the required minimum.",
    "beats_count": "Insufficient heartbeats detected across the recording.",
    "stability":   "Extremely low signal stability or excessive motion artifacts detected.",
}
```

แต่ละด่านที่ตกมีข้อความบอกสาเหตุ → ผู้ใช้รู้ว่าต้องแก้อะไร ไม่ใช่แค่ "ล้มเหลว"

#### ★ การประกาศขอบเขตอย่างซื่อสัตย์

```python
if config.get("not_clinical_validation") is not True:
    raise ValueError("Safety artifact must state not_clinical_validation=true")

if amplitude.get("threshold_transfer_to_movesense_scale_validated") is not False:
    raise ValueError("Movesense scale limitation must remain explicit until separately validated")
```

**ไฟล์ contract ถูกบังคับให้ประกาศ 2 ข้อจำกัดอย่างชัดเจน:**
1. **นี่ไม่ใช่การตรวจสอบทางคลินิก** (`not_clinical_validation: true`)
2. **เกณฑ์ยังไม่ได้ถูกตรวจสอบกับสเกลของ Movesense** (`threshold_transfer_..._validated: false`)

> 💬 **นี่เป็นจุดที่ควรพูดถึงด้วยความภูมิใจ ไม่ใช่ปกปิด:**
> *"ระบบถูกออกแบบให้ประกาศขอบเขตของตัวเองอย่างชัดเจนครับ ไฟล์ contract บังคับให้ระบุว่านี่เป็น engineering prototype ไม่ใช่การตรวจสอบทางคลินิก และเกณฑ์ยังไม่ได้ถูกตรวจสอบกับสเกลสัญญาณของอุปกรณ์ Movesense โดยเฉพาะ — ถ้ามีใครลบข้อความนี้ออกจากไฟล์ ระบบจะปฏิเสธการทำงานทันทีครับ*
>
> *เราคิดว่าการยอมรับข้อจำกัดอย่างเปิดเผยและบังคับให้มันติดอยู่กับระบบ สำคัญกว่าการทำให้ดูสมบูรณ์แบบครับ"*

### 5.7 `decision_service.py` (5.4 KB) — แปลงตัวเลขเป็นคำตัดสิน

#### กติกาที่ล็อกไว้

```python
EXPECTED_CONTRACT_VERSION = "smartheart-decision-v1.0.0"
DECISION_MODE = "single_primary_argmax_with_probability_indicators"
CLASS_ORDER = ("Normal", "AF", "PVC", "PAC")
```

**`argmax`** = เลือกตัวที่มีค่าสูงสุด
```python
primary_key = max(PROBABILITY_KEYS, key=lambda key: probabilities[key])
calculated_primary = CLASS_ORDER[PROBABILITY_KEYS.index(primary_key)]
```

**"single primary"** = ให้คำตอบหลัก**เพียงคำตอบเดียว** ไม่ใช่หลายป้ายพร้อมกัน

**"class_order_tie_break"** = ถ้าความน่าจะเป็นเท่ากันเป๊ะ ให้เลือกตามลำดับใน `CLASS_ORDER`
→ ทำให้ผลลัพธ์ **deterministic** (รันกี่ครั้งก็ได้ผลเดิม) ซึ่งจำเป็นสำหรับการทดสอบและการตรวจสอบย้อนหลัง

#### ★ ปฏิเสธความสามารถที่ยังไม่ได้ตรวจสอบ

```python
if config.get("secondary_alerts_enabled") is not False:
    raise ValueError("Secondary probability alerts are not enabled in this prototype")
if config.get("secondary_probability_thresholds") is not None:
    raise ValueError("Decision contract must not define unvalidated secondary thresholds")
if config.get("multi_label_decision_enabled") is not False:
    raise ValueError("Full multi-label decision is not enabled")
```

**โค้ดบังคับว่าฟีเจอร์ 3 อย่างต้องปิดอยู่** — เพราะยังไม่ได้ตรวจสอบว่าใช้ได้จริง

> 💬 *"ระบบไม่เพียงแค่ไม่เปิดใช้ฟีเจอร์ที่ยังไม่ได้ตรวจสอบ แต่บังคับให้มันปิดอยู่ ถ้ามีคนเปิดในไฟล์ config ระบบจะไม่ยอมทำงาน — เป็นการป้องกันไม่ให้ความสามารถที่ยังพิสูจน์ไม่ได้หลุดขึ้น production โดยไม่ตั้งใจครับ"*

#### สัญญาว่าจะแสดงผลยังไงเมื่อถูกปฏิเสธ

```python
required_refused = {
    "result_valid": False,
    "display_primary_label": False,          # ★ ไม่แสดงป้ายวินิจฉัย
    "probability_visibility": "doctor_audit_only",   # ★ ตัวเลขเห็นได้เฉพาะหมอ
    "raw_ecg_visibility": "authorized_viewers",      # ★ แต่สัญญาณดิบยังดูได้
    "stored_primary_label": "Unknown",
    "stored_risk_level": "Unknown",
}
```

**ออกแบบมาอย่างรอบคอบมาก** — เมื่อถูก REFUSED:

| ข้อมูล | ผู้ป่วย/ผู้ดูแล | หมอ |
|---|---|---|
| ป้ายวินิจฉัย | ❌ ไม่แสดง | ❌ ไม่แสดงเป็นผลทางการ |
| ตัวเลขความน่าจะเป็น | ❌ | ✅ (เพื่อตรวจสอบ) |
| **สัญญาณ ECG ดิบ** | ✅ | ✅ |

**ทำไมยังให้ดูสัญญาณดิบได้ทั้งที่ AI ปฏิเสธ?**
เพราะ **AI ปฏิเสธไม่ได้แปลว่าข้อมูลไร้ค่า** — หมออาจดูสัญญาณเองแล้วเห็นบางอย่างได้ การซ่อนสัญญาณดิบจะเป็นการปิดกั้นข้อมูลทางการแพทย์โดยไม่จำเป็น

> 💬 **หลักการที่ควรพูด:** *"ระบบปฏิเสธที่จะให้ 'คำวินิจฉัยของ AI' เมื่อสัญญาณไม่ผ่านเกณฑ์ แต่ไม่ได้ปิดกั้น 'ข้อมูลดิบ' จากผู้เชี่ยวชาญครับ — AI ถอยออกมา แต่ไม่ขวางหมอ"*

### 5.8 `alert_service.py` (4.4 KB) — สร้างการแจ้งเตือน

#### เงื่อนไขการแจ้งเตือน — ต้องครบ 4 ข้อ

```python
eligible = (
    str(raw_status).lower() == "completed"       # ① วิเคราะห์เสร็จสมบูรณ์
    and result is not None                       # ② มีผลลัพธ์
    and result.safety_decision == "PASSED"       # ③ ★ ผ่านด่านความปลอดภัย
    and result.risk_level == "High"              # ④ ความเสี่ยงสูง
)
if not eligible:
    return None
```

**★ ข้อ ③ สำคัญมาก: เซสชันที่ถูก REFUSED จะไม่สร้าง alert**

**เหตุผล:** ถ้าสัญญาณคุณภาพต่ำจนเชื่อถือไม่ได้ แล้ว AI บังเอิญให้ค่า AF สูง → ถ้าแจ้งเตือน = **ปลุกหมอด้วยข้อมูลขยะ**
เกิดบ่อย ๆ จะกลายเป็น **alert fatigue** (ความล้าจากการแจ้งเตือน) — หมอเริ่มเพิกเฉยการแจ้งเตือนทั้งหมด รวมถึงเคสจริง
**เป็นปัญหาที่มีการศึกษาจริงในวงการการแพทย์และทำให้เกิดอันตรายต่อผู้ป่วยมาแล้ว**

#### ★ จัดการ Race Condition ด้วย Savepoint

```python
key = cls.alert_key(session.session_id)        # "session_id:high_risk_attention:v1"
existing = db.query(Alert).filter(Alert.alert_key == key).first()
if existing:
    return existing                             # มีแล้ว ไม่สร้างซ้ำ

alert = Alert(alert_id=f"alert_{uuid.uuid4().hex}", alert_key=key, ...)

# Insert inside a savepoint so a concurrent writer racing on the unique
# alert_key rolls back only this insert, not the surrounding inference
# transaction. On conflict, return the alert the other writer created.
try:
    with db.begin_nested():                     # ★ savepoint
        db.add(alert)
        db.flush()
except IntegrityError:
    return db.query(Alert).filter(Alert.alert_key == key).first()
return alert
```

**Race Condition** = สถานการณ์ที่ 2 กระบวนการทำงานพร้อมกันแล้วผลลัพธ์ขึ้นกับว่าใครเสร็จก่อน

**ปัญหาที่ป้องกัน:**
```
เวลา    กระบวนการ A              กระบวนการ B
────────────────────────────────────────────────
t1      เช็ก: ยังไม่มี alert
t2                              เช็ก: ยังไม่มี alert   ← ทั้งคู่เห็นว่าไม่มี
t3      INSERT สำเร็จ
t4                              INSERT → ชน unique key! → IntegrityError
```

**`db.begin_nested()`** = สร้าง **savepoint** (จุดบันทึกย่อยภายใน transaction ใหญ่)

**ทำไมต้องใช้ savepoint?**
ถ้า INSERT พังโดยไม่มี savepoint → **transaction ทั้งก้อนพัง** → ผลวิเคราะห์ AI ที่ทำมาเป็นนาทีจะถูก rollback ทิ้งหมด **เพราะแค่สร้าง alert ซ้ำ**

มี savepoint → rollback แค่ INSERT ตัวเดียว → transaction ใหญ่รอดต่อไปได้ → คืน alert ที่อีกฝ่ายสร้างไว้แล้ว

> 💬 **นี่เป็นรายละเอียดระดับสูงมาก** ถ้าอธิบายได้จะแสดงถึงความเข้าใจเรื่อง transaction อย่างลึกซึ้ง
> ประโยค: *"การสร้าง alert อยู่ใน savepoint ครับ เพราะถ้ามีสองกระบวนการชนกันที่ unique key แล้วไม่มี savepoint จะทำให้ transaction ของการวิเคราะห์ AI ทั้งก้อนถูก rollback ทิ้ง — เราจะเสียผลวิเคราะห์ที่ใช้เวลาเป็นนาทีเพียงเพราะแจ้งเตือนซ้ำ ซึ่งไม่คุ้มกันเลยครับ"*

#### `alert_key` — กุญแจกันซ้ำ

```python
@classmethod
def alert_key(cls, session_id: str) -> str:
    return f"{session_id}:{cls.ALERT_TYPE}:v1"
```
รูปแบบ `sessionID:ประเภท:เวอร์ชัน` มี **unique constraint** ที่ระดับ DB
→ แม้โค้ดจะพลาด ฐานข้อมูลก็ยังกันซ้ำให้ (defense in depth อีกครั้ง)

**การใส่ `:v1`** เผื่ออนาคตถ้าต้องการสร้าง alert รุ่นใหม่สำหรับเซสชันเดิมโดยไม่ชนกับของเก่า

---

## ส่วนที่ 6: กลุ่ม D — ส่งผลออก (4 ไฟล์)

### 6.1 `analysis_service.py` (24 KB) — ผู้ประกอบร่างผลลัพธ์ ★★

**ไฟล์ใหญ่อันดับ 2** — รวบรวมผลจากทุกตารางมาประกอบเป็นคำตอบเดียวให้ Dashboard

#### ลำดับการทำงาน

```
① ดึงข้อมูลเซสชัน + ผู้ป่วย (ไม่เจอ → 404)
② ดึง SessionResult (ไม่เจอ → 404 "Analysis not yet ready")
③ ดึงข้อมูลระดับ window + beat + late fusion
④ คำนวณค่าเฉลี่ยความน่าจะเป็นข้าม window
⑤ ★ สร้าง safety gate ย้อนหลัง (ถ้าข้อมูลเก่าไม่มีบันทึก)
⑥ ★ รัน DecisionService ใหม่ + ตรวจว่าตรงกับที่บันทึกไว้
⑦ ★ กรองข้อมูลตาม viewer_role
⑧ ประกอบเป็น AIAnalysisResponse
```

#### ★ จุดที่ 5: `_reconstruct_safety_gates()` — แก้ปัญหาข้อมูลเก่า

```python
def _reconstruct_safety_gates(db, session, windows) -> tuple[list, list]:
    """Re-evaluate the safety gates whose inputs are still stored.

    Sessions written before the structured safety audit have an empty
    failed-gates list even though they were refused, and the dashboard used
    to render that as "all four passed" on a refused result.
    """
```

**ปัญหาที่เกิดจริง:**
เซสชันเก่าที่บันทึกก่อนมีระบบ audit แบบมีโครงสร้าง → ฟิลด์ `failed_gates` เป็นลิสต์ว่าง
Dashboard เห็นลิสต์ว่างแล้วตีความว่า **"ไม่มีด่านไหนตก = ผ่านหมดทั้ง 4 ด่าน"**
→ **แสดงผลขัดแย้งกันเอง: "REFUSED" แต่ "ทุกด่านผ่าน"** ซึ่งทำให้หมอสับสนอย่างมาก

**วิธีแก้ที่ฉลาด — คำนวณย้อนหลังจากข้อมูลที่ยังเก็บอยู่:**

```python
# mobile_sqi — stored on the session at upload time
if session.reliability_score is not None:
    evaluated.append("mobile_sqi")
    if float(session.reliability_score) < float(thresholds["mobile_sqi_min"]):
        failed.append("mobile_sqi")

# beats_count — นับจากตาราง ecg_beats
beats_count = db.query(func.count(EcgBeat.beat_id)).filter(...).scalar() or 0
evaluated.append("beats_count")
if int(beats_count) < int(thresholds["beats_count_min"]):
    failed.append("beats_count")

# stability — เฉลี่ยจากตาราง window_morphology_features
stability = db.query(func.avg(WindowMorphologyFeature.morphology_stability)).filter(...).scalar()
```

**★ และซื่อสัตย์เรื่อง flatline:**
```
`flatline` is never reconstructed: it needs the raw waveform, which this
read path deliberately does not load.
```
ด่าน flatline ต้องใช้สัญญาณดิบ ซึ่งเส้นทางอ่านผลนี้**จงใจไม่โหลด** (จะช้าเกินไป)
→ **ไม่เดา แต่บอกตรง ๆ ว่าประเมินไม่ได้**

**ผลลัพธ์คืนกลับ 3 ค่า:**
```python
safety_gates_evaluated = [...]     # ด่านไหนที่ประเมินได้จริง
safety_gates_source = "recorded" | "derived" | "unavailable"
failed_safety_gates = [...]        # ด่านไหนตก
```

**`safety_gates_source` บอกที่มาของข้อมูล:**

| ค่า | ความหมาย |
|---|---|
| `recorded` | มีบันทึกตอนประมวลผลจริง — เชื่อถือได้เต็มที่ |
| `derived` | สร้างย้อนหลังจากข้อมูลที่เหลืออยู่ — เชื่อได้บางส่วน |
| `unavailable` | ไม่มีข้อมูลพอจะประเมิน — **ไม่รู้** |

> 💬 **นี่คือหลักการ Explainable AI ที่ทำได้ดีมาก:**
> *"ระบบไม่เดาแทนข้อมูลที่ไม่มีครับ ถ้าเซสชันเก่าไม่ได้บันทึกว่าด่านไหนตก ระบบจะคำนวณย้อนหลังเฉพาะด่านที่ยังมีข้อมูลอยู่ และบอกอย่างชัดเจนว่าค่าที่แสดงมาจากบันทึกจริงหรือคำนวณย้อนหลัง ส่วนด่านที่ประเมินไม่ได้ก็บอกว่าประเมินไม่ได้ ไม่ใช่บอกว่าผ่านครับ*
>
> *เพราะการแสดง 'ผ่าน' ทั้งที่จริง ๆ คือ 'ไม่รู้' เป็นการให้ข้อมูลผิดกับหมอ ซึ่งอันตรายกว่าการบอกว่าไม่รู้ครับ"*

#### ★ จุดที่ 6: ตรวจสอบว่า contract ไม่ถูกเปลี่ยนหลังบันทึก

```python
decision = DecisionService.decide(session_calibrated_probabilities, safety_decision)
stored_decision_fields = (
    session_result.decision_contract_version,
    session_result.decision_mode,
    session_result.decision_artifact_sha256,
)
if any(stored_decision_fields) and stored_decision_fields != (
    decision["contract_version"], decision["decision_mode"], decision["artifact_sha256"],
):
    raise HTTPException(500, detail="Stored decision contract audit does not match the active artifact")
```

**ตรรกะ:**
1. รัน `DecisionService` ใหม่ด้วยความน่าจะเป็นที่เก็บไว้
2. เทียบ **version / mode / SHA-256** ที่บันทึกตอนประมวลผล กับที่ใช้อยู่ตอนนี้
3. **ถ้าไม่ตรง → ปฏิเสธที่จะแสดงผล (500)**

**ป้องกันอะไร:** ถ้ามีคนแก้ไฟล์ `decision_contract.json` หลังจากเซสชันถูกประมวลผลไปแล้ว
→ การแสดงผลด้วยกติกาใหม่ทับผลที่คำนวณด้วยกติกาเก่า = **ข้อมูลที่หมอเห็นไม่ตรงกับที่ระบบตัดสินจริง**

> 💬 *"ระบบเลือกที่จะไม่แสดงผลเลย ดีกว่าแสดงผลที่อาจไม่ตรงกับกติกาที่ใช้ตัดสินจริงตอนนั้นครับ"*

#### ★ จุดที่ 7: กรองข้อมูลตามบทบาทผู้ดู

```python
doctor_audit = viewer_role == "role_doctor"
expose_probabilities = decision["result_valid"] or doctor_audit
```

**ตารางความจริง:**

| ผลถูกต้อง? | ผู้ดู | เห็นตัวเลข? |
|---|---|---|
| ✅ PASSED | ผู้ป่วย | ✅ |
| ✅ PASSED | หมอ | ✅ |
| ❌ REFUSED | **ผู้ป่วย** | **❌** |
| ❌ REFUSED | **หมอ** | **✅ (เพื่อตรวจสอบ)** |

ธงนี้ควบคุม **4 ส่วนของคำตอบ**:
```python
probabilities   = probabilities_obj if expose_probabilities else None
beat_morphology = BeatMorphologySchema(...) if expose_probabilities else None
window_details  = window_details if expose_probabilities else []
late_fusion     = LateFusionSchema(...) if expose_probabilities else None
```

**เหตุผลที่ต่างกัน:**
- **ผู้ป่วยเห็นตัวเลขจากผลที่ถูกปฏิเสธ** → อาจตีความว่า "ผมเป็น AF 35%" ทั้งที่ผลนั้นเชื่อถือไม่ได้เลย → **สร้างความวิตกโดยไม่มีมูล**
- **หมอต้องเห็น** → เพื่อตรวจสอบว่าระบบทำงานถูกต้อง และตัดสินใจเองว่าจะเชื่อหรือไม่

> 💬 **ประเด็นจริยธรรมที่ตอบได้ดี:** *"ระดับรายละเอียดของข้อมูลถูกออกแบบให้สอดคล้องกับความสามารถในการตีความของผู้ดูครับ ไม่ใช่การปิดบังข้อมูลจากผู้ป่วย แต่เป็นการไม่ให้ข้อมูลที่ผู้ป่วยไม่มีบริบทพอจะตีความอย่างปลอดภัย ในขณะที่ผู้เชี่ยวชาญยังเห็นทุกอย่างเพื่อตรวจสอบระบบได้ครับ"*

#### ความสม่ำเสมอของแหล่งความน่าจะเป็น

```python
# SessionResult uses the mean of final calibrated probabilities across
# windows. The API must expose the same probability source so argmax
# and the displayed indicators cannot disagree on multi-window sessions.
count_ai = len(ai_rows)
probabilities_obj = ProbabilitySchema(
    calibrated=ProbabilityCalibratedSchema(
        normal_prob_cal=sum(row.normal_prob_cal for row in ai_rows) / count_ai,
        ...
    )
)
```

**ปัญหาที่ป้องกัน:** ถ้า `SessionResult` เก็บค่าเฉลี่ยข้าม window แต่ API แสดงค่าจาก window แรกเท่านั้น
→ Dashboard อาจแสดง **"ผลวินิจฉัย: AF" แต่ "ความน่าจะเป็น: Normal 0.8"** ซึ่งขัดแย้งกันเองต่อหน้าหมอ

### 6.2 `signal_service.py` (9.7 KB) — ดึงสัญญาณไปวาดกราฟ

#### 2 โหมดการทำงาน

```python
is_sliced = start_sample is not None and end_sample is not None and 0 <= start < end <= total
```

| โหมด | เงื่อนไข | ทำอะไร | ใช้ตอน |
|---|---|---|---|
| **ภาพรวม** | ไม่ส่งพารามิเตอร์ | **ลดเหลือ 3,000 จุด** | ดูทั้งเซสชัน |
| **ซูม** | ส่ง start/end | ตัดช่วง ความละเอียดเต็ม | หมอซูมดูจุดผิดปกติ |

```python
target_points = 3000
if total_samples > target_points:
    indices = np.linspace(0, total_samples - 1, target_points, dtype=int)
    signal_ds = signal[indices]
```

**`np.linspace(0, n-1, 3000)`** = สร้างดัชนี 3,000 ตัวกระจายเท่า ๆ กันทั่วสัญญาณ

**ทำไม 3,000?** เพราะจอคอมพิวเตอร์กว้างประมาณ 1,920 พิกเซล — วาด 30,000 จุดกับ 3,000 จุด **ตาคนแยกไม่ออก** แต่ขนาดข้อมูลต่างกัน 10 เท่า

#### ★ `_snap_to_peak()` — แก้ปัญหา marker ลอยข้างยอดคลื่น

**นี่คือส่วนที่แก้ปัญหาจริงที่พบตอนใช้งาน และอธิบายได้ดีมาก**

**ปัญหา:**
```
ตรวจจับ R-peak  →  ทำที่ 100 Hz บนสัญญาณที่ "ผ่านการกรองแล้ว"
วาดกราฟ         →  ใช้สัญญาณ "ดิบ" ที่ 125 Hz
                    └── คนละอัตราสุ่ม + คนละเวอร์ชันของสัญญาณ
```

การแปลงพิกัดข้ามระบบทำให้ marker คลาดไป 1 สัมภาระ (sample) — และเนื่องจาก **QRS complex กว้างแค่ ~3 samples ที่ 125 Hz** การพลาดไปแค่ 1 จุดทำให้ marker ดู **"ลอยอยู่บนขาขึ้นของคลื่น"** แทนที่จะอยู่บนยอด ซึ่งดูไม่น่าเชื่อถือสำหรับหมอ

**วิธีแก้:**
```python
R_PEAK_SNAP_RADIUS = 2      # ~16 ms ที่ 125 Hz

@staticmethod
def _snap_to_peak(signal, idx, radius=None):
    lo, hi = max(0, idx - radius), min(n, idx + radius + 1)      # หน้าต่างค้นหา ±2
    b_lo, b_hi = max(0, idx - 25), min(n, idx + 26)              # หน้าต่างหาเส้นฐาน ±25
    baseline = float(np.mean(signal[b_lo:b_hi]))
    return lo + int(np.argmax(np.abs(signal[lo:hi] - baseline)))  # ★ หาค่าที่ห่างเส้นฐานมากสุด
```

**3 รายละเอียดที่คิดมาแล้ว:**

**① ทำไม radius = 2 เท่านั้น?**
```
2 samples @ 125 Hz = 16 มิลลิวินาที
RR interval ต่ำสุด = 300 มิลลิวินาที
→ 16 ms << 300 ms  →  ★ เป็นไปไม่ได้เลยที่จะกระโดดข้ามไปหา beat ข้างเคียง
```
คอมเมนต์ในโค้ดคำนวณไว้ให้แล้ว — **เลือกค่าอย่างมีเหตุผล ไม่ได้เดา**

**② ทำไมใช้ `abs(signal - baseline)` ไม่ใช่ `max(signal)`?**
เพราะ ECG บางลีดมี **QRS หัวกลับ (inverted)** — ยอดชี้ลงแทนที่จะชี้ขึ้น
ถ้าใช้ `max` จะไปเกาะสัญญาณรบกวนที่อยู่ข้าง ๆ แทนที่จะเป็นท้องคลื่นจริง
การหา **"ค่าที่ห่างจากเส้นฐานมากที่สุด"** ครอบคลุมทั้งยอดและท้อง

**③ ทำไมต้อง snap ในพิกัดดิบก่อนค่อยลดจุด?**
```
snap ในพิกัดดิบ    →  ±2 samples = ±16 ms      ✅
snap ในพิกัด 3000 จุด →  ±2 points = ±120 ms     ❌ กระโดดข้าม beat ได้เลย!
```

**④ และที่สำคัญที่สุด:**
```
Display-only: the stored r_peak_index the model consumed is untouched.
```
**การ snap เกิดเฉพาะตอนแสดงผล ไม่ไปแตะค่าที่บันทึกไว้ในฐานข้อมูล** ที่โมเดลใช้จริง
→ **ผลวิเคราะห์ไม่ถูกเปลี่ยนโดยการปรับการแสดงผล** — แยกเรื่องการนำเสนอออกจากข้อมูลจริงอย่างชัดเจน

> 💬 **จุดนี้เล่าได้ดีมาก:** *"เราพบว่า marker R-peak บนกราฟดูเหมือนลอยอยู่ข้างยอดคลื่น สาเหตุคือการตรวจจับทำที่ 100 Hz บนสัญญาณที่ผ่านการกรอง แต่กราฟวาดสัญญาณดิบที่ 125 Hz ทำให้พิกัดคลาดไป 1 จุด ซึ่งเห็นได้ชัดเพราะ QRS กว้างแค่ 3 จุด*
>
> *เราแก้ด้วยการเลื่อน marker ไปหายอดที่ใกล้ที่สุดในรัศมี 2 จุด ซึ่งเท่ากับ 16 มิลลิวินาที — น้อยกว่าระยะห่างระหว่างการเต้นที่สั้นที่สุด 300 มิลลิวินาทีมาก จึงเป็นไปไม่ได้ที่จะกระโดดข้ามไปหา beat อื่นครับ*
>
> *และที่สำคัญคือการปรับนี้เกิดเฉพาะตอนแสดงผล ค่าที่โมเดลใช้จริงในฐานข้อมูลไม่ถูกแตะเลยครับ"*

#### การแปลงพิกัด

```python
raw_beat_pos = raw_window_start + beat.r_peak_index * (source_fs / PIPELINE_FS)
#                                                       └── 125/100 = 1.25
```
คูณด้วยอัตราส่วนอัตราสุ่มเพื่อแปลงจากพิกัด 100 Hz → 125 Hz

```python
offset_sec = (w.window_start - session_start).total_seconds()
```
ใช้ **เวลาจริงจาก DB** ไม่ใช่สมมติว่าแต่ละ window ห่างกัน 10 วินาทีเป๊ะ
→ marker ยังตรงแม้ window ไม่ต่อเนื่องกัน (คอมเมนต์อธิบายไว้)

### 6.3 `stats_service.py` (2.2 KB) — สถิติหน้าแรก

```python
return {
    "total_sessions": total,
    "normal_count": normal,
    "abnormal_count": abnormal,
    "refused_count": refused,       # ★ นับแยก ไม่รวมกับ abnormal
    "avg_heart_rate": avg_hr,
    "hr_trend": hr_trend,           # 10 เซสชันล่าสุด
}
```

**★ `refused_count` แยกออกมาต่างหาก** — ไม่นับรวมกับ `abnormal`
เพราะ "ปฏิเสธเพราะสัญญาณไม่ดี" **ไม่ใช่** "ผิดปกติ" ถ้านับรวมกันจะทำให้ตัวเลขความผิดปกติสูงเกินจริง

**รองรับข้อมูลรูปแบบเก่า:**
```python
refused = sum(1 for s in sessions if str(s.status).lower() in ("refused", "sessionstatus.refused"))
#                                                               └────── ข้อมูลเก่า ──────┘
```
เช็ก 2 รูปแบบ (แก้ปัญหาเดียวกับ `coerce_enum`)

> ⚠️ **ข้อสังเกต:** ที่นี่ใช้การเทียบสตริงตรง ๆ แทนที่จะเรียก `coerce_enum` — **ไม่สม่ำเสมอกับที่อื่น** ควรใช้ฟังก์ชันเดียวกันทั้งระบบ

> ⚠️ **ปัญหาประสิทธิภาพ:** `sessions = query.all()` ดึงทุกแถวมานับใน Python
> ควรใช้ `func.count()` ให้ฐานข้อมูลนับให้ — เร็วกว่ามากและไม่กินหน่วยความจำ

### 6.4 `gemini_service.py` (5.8 KB) — คำอธิบายภาษาคน (ปิดอยู่)

#### ด่านตรวจ 2 ชั้นก่อนเรียก API

```python
enable_llm = os.getenv("ENABLE_LLM_EXPLANATION", "false").lower() == "true"
api_key = os.getenv("GEMINI_API_KEY", "").strip()

if not enable_llm:
    logger.info("[GeminiService] LLM Explanation is disabled.")
    return ""              # ★ ค่าเริ่มต้นคือปิด
if not api_key:
    logger.warning("[GeminiService] LLM is enabled but GEMINI_API_KEY is not configured.")
    return ""
```

**Feature Flag** = สวิตช์เปิด/ปิดฟีเจอร์จากภายนอกโดยไม่ต้องแก้โค้ด
`docker-compose.yml` ตั้ง `ENABLE_LLM_EXPLANATION=false` → **ระบบที่รันจริงตอนนี้ไม่เรียก LLM เลย**

#### ★ ความเป็นส่วนตัวใน prompt

```python
prompt = (
    f"ข้อมูลผู้ป่วย (ไม่ระบุตัวตน): อายุ {age_str}, เพศ {gender_str}\n"
    ...
)
```

**ส่งไปเฉพาะ อายุ + เพศ + ตัวเลขผลวิเคราะห์** — **ไม่ส่งชื่อ อีเมล เบอร์โทร หรือ session_id**
Docstring ระบุว่า *"PDPA compliance"*

> **PDPA** = พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล (Personal Data Protection Act) ของไทย — บังคับใช้กับข้อมูลสุขภาพอย่างเข้มงวด
> การส่งข้อมูลออกไปยังบริการภายนอก (Google) ต้องระวังเป็นพิเศษ

#### กฎเหล็กใน prompt

```
3. ห้ามทำตัวเป็นผู้จ่ายยา หรือแนะนำยารักษาโรคโดยเด็ดขาด
4. ปิดท้ายข้อความด้วยคำเตือนทางการแพทย์ว่า 'คำแนะนำนี้เป็นการวิเคราะห์ผลเบื้องต้นจาก AI
   โปรดปรึกษาแพทย์ผู้เชี่ยวชาญเพื่อทำการตรวจวินิจฉัยโดยละเอียด'
```

**ข้อจำกัดทางจริยธรรมถูกเขียนไว้ใน prompt โดยตรง** — ป้องกันไม่ให้ LLM แนะนำยา ซึ่งเกินขอบเขตที่ระบบควรทำ

#### พารามิเตอร์ที่เลือกอย่างมีเหตุผล

```python
"generationConfig": {
    "temperature": 0.3,          # ★ ต่ำ = คำตอบคงเส้นคงวา ไม่สร้างสรรค์เกินไป
    "maxOutputTokens": 350
}
response = requests.post(url, json=payload, headers=headers, timeout=5.0)   # ★ timeout
```

| พารามิเตอร์ | ค่า | เหตุผล |
|---|---|---|
| `temperature` | 0.3 | **ควบคุมความสุ่มของ LLM** (0 = คงที่, 1+ = สร้างสรรค์) งานการแพทย์ต้องการความคงเส้นคงวา ไม่ใช่ความหลากหลาย |
| `maxOutputTokens` | 350 | จำกัดความยาว ไม่ให้ตอบยืดเยื้อ |
| `timeout` | 5.0 วินาที | **สำคัญมาก** — ถ้า Google ตอบช้า จะไม่ค้างการประมวลผลของเราไปเรื่อย ๆ |

#### การจัดการความล้มเหลว 2 ชั้น

```python
# ใน gemini_service
except Exception as e:
    logger.error(f"[GeminiService] API Call failed: {e}")
    raise RuntimeError(f"Gemini API failure: {e}")        # โยนขึ้นไป

# ใน inference_service (บรรทัด 606-607)
except Exception as le:
    logger.error(f"Failed to obtain LLM explanation (falling back to static template): {le}")
    # ← ไม่ทำอะไรต่อ = ใช้ recommendation ที่สร้างจากเทมเพลตไปตามเดิม
```

**ผลลัพธ์: ถ้า Gemini ล่ม ระบบยังทำงานต่อได้ปกติ** เพียงแค่ได้ข้อความสำเร็จรูปแทนข้อความจาก LLM
เรียกว่า **graceful degradation** (การเสื่อมสภาพอย่างนุ่มนวล) — ฟีเจอร์เสริมพังไม่ทำให้ฟีเจอร์หลักพัง

> 💬 **คำเตือนสำคัญ — ต้องเตรียมพูดให้ชัด:**
> *"ต้องแยกให้ชัดนะครับว่าโมเดลที่ทำหน้าที่วินิจฉัยคือ CNN-LSTM, Morphology และ Fusion ที่เราเทรนเองทั้งหมด*
>
> *ส่วน Gemini เป็นเพียงตัวเสริมที่แปลผลตัวเลขให้เป็นภาษาที่ผู้ป่วยเข้าใจง่ายเท่านั้น ไม่มีส่วนในการตัดสินใจทางคลินิกเลย และตอนนี้ปิดสวิตช์อยู่ครับ — ระบบที่รันจริงไม่ได้เรียกใช้ LLM"*

---

## ส่วนที่ 7: เส้นทางเดินของข้อมูลแบบเต็ม

### 7.1 ตอนอัปโหลด

```
[แอปมือถือ] POST /v1/sessions
      │
      ▼
[main.py] ── security.get_current_user() ──→ ตรวจ JWT
      │      ── เขียนทับ user_id ด้วยค่าจาก token
      ▼
[upload_service.process_upload()]
      ├─ ① เช็กซ้ำ (idempotency)
      ├─ ② [storage_service] เขียนไฟล์ .bin + .meta.json + คำนวณ SHA-256
      ├─ ③ บันทึก 3 ตาราง (ecg_sessions / ecg_raw_references / health_notes)
      │     └─ ถ้าพัง → rollback + ★ ลบไฟล์ทิ้ง
      └─ ④ ลงคิว BackgroundTask (เปิด DB session ใหม่)
      │
      ▼
ตอบกลับทันที { status: "success", session_id }
```

### 7.2 ตอน AI ทำงานเบื้องหลัง

```
[inference_service.process_session()]
  │
  ├─ [processing_status_service] → PROCESSING
  ├─ [model_loader] + [morphology_service] โหลดโมเดล (ครั้งแรกเท่านั้น)
  ├─ [storage_service] อ่านไฟล์
  ├─ [preprocess_service] ทำความสะอาด 8 ขั้น + สร้าง audit
  │
  ├── วนทีละ window ──────────────────────────────────
  │    ├─ [beat_detection_service]  หา R-peak
  │    ├─ [morphology_service]      ResNet1D → 3 ค่าต่อ beat → สรุป 16 ฟีเจอร์
  │    ├─ [model_loader]            ★ ตรวจ tensor contract → CNN-LSTM → 4 logits
  │    ├─ calibration_contract      ปรับด้วย temperature scaling
  │    ├─ FusionMLP                 20 ค่า → 4 ค่า
  │    └─ fusion calibration        ปรับอีกรอบ
  │
  ├─ [safety_gate_service] ★ ประเมิน 4 ด่าน → PASSED / REFUSED
  ├─ [decision_service]    ★ argmax → ป้ายวินิจฉัย + audit
  ├─ บันทึกลง DB (ecg_windows / ai_analysis / ecg_beats / beat_analysis / session_results)
  ├─ ถ้า REFUSED → คัดลอกไฟล์ไป storage/failure_cases/ พร้อมเหตุผล
  ├─ [gemini_service] (ปิดอยู่) — ถ้าเปิดจะเขียนทับ recommendation
  ├─ [processing_status_service] → COMPLETED หรือ REFUSED
  └─ [alert_service] ★ ถ้า PASSED + High risk → สร้าง alert ใน savepoint
```

### 7.3 ตอนหมอเปิดดูผล

```
[Dashboard] GET /v1/analysis/{session_id}
      │
      ▼
[main.py] ── [permission_service.can_view_session()] ──→ ไม่มีสิทธิ์ = 403
      │
      ▼
[analysis_service.get_analysis_by_session_id(viewer_role=...)]
      ├─ ดึงข้อมูล 3 ระดับ (session / window / beat)
      ├─ [safety_gate_service] ★ สร้าง gate ย้อนหลังถ้าข้อมูลเก่าไม่มีบันทึก
      ├─ [decision_service]    ★ รันใหม่ + ตรวจว่าตรงกับที่บันทึกไว้ (ไม่ตรง = 500)
      ├─ ★ กรองข้อมูลตาม viewer_role
      └─ ประกอบเป็น AIAnalysisResponse
```

---

## ส่วนที่ 8: แพตเทิร์นที่ใช้ซ้ำ

### แพตเทิร์นที่ 1: โครง service มาตรฐาน

```python
import logging
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from database.models import ...
from schemas.xxx_schema import ...

logger = logging.getLogger(__name__)

class XxxService:
    """คำอธิบายหน้าที่ของ service นี้"""

    @staticmethod
    def do_something(db: Session, param: str) -> ReturnType:
        # ① ตรวจข้อมูลนำเข้า
        # ② ทำงานจริง
        # ③ บันทึก log
        # ④ คืนค่า
```

### แพตเทิร์นที่ 2: Contract-driven

```python
@lru_cache(maxsize=4)
def _load_contract_cached(path: str, mtime_ns: int, size: int) -> tuple[str, str]:
    del mtime_ns, size                          # ใช้เป็น cache key เท่านั้น
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if config.get("version") != EXPECTED_VERSION:
        raise ValueError("...")                 # ตรวจทุกข้อที่สำคัญ
    return json.dumps(config, sort_keys=True), _sha256(Path(path))

class XxxService:
    DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "..." / "config.json"

    @staticmethod
    def load_contract(path=None) -> tuple[dict, str]:
        p = Path(path or XxxService.DEFAULT_CONFIG).resolve()
        stat = p.stat()
        serialized, digest = _load_contract_cached(str(p), stat.st_mtime_ns, stat.st_size)
        return json.loads(serialized), digest
```

### แพตเทิร์นที่ 3: Singleton สำหรับของหนัก

```python
class XxxService:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_model(self):
        ...
        self.is_loaded = True

# เรียกใช้
svc = XxxService.get_instance()
if not svc.is_loaded:
    svc.load_model()
```

### แพตเทิร์นที่ 4: Fail-closed

```python
if not os.path.exists(weights_path):
    logger.error("Weights not found!")
    raise FileNotFoundError(...)          # ❌ ห้ามคืนค่าปลอมเด็ดขาด

value = float(x) if x is not None else 0.0   # ค่าที่ทำให้ "ตกเกณฑ์" ไม่ใช่ "ผ่านเกณฑ์"
```

### แพตเทิร์นที่ 5: คืนค่าพร้อม audit

```python
return {
    "decision": "PASSED",
    "contract_version": config["version"],
    "artifact_sha256": artifact_hash,
    "details": {...},              # หลักฐานว่าตัดสินยังไง
}
```

### แพตเทิร์นที่ 6: Idempotency

```python
existing = db.query(X).filter(X.unique_key == key).first()
if existing:
    return existing                # ไม่สร้างซ้ำ ไม่โยน error
```

### ✅ เช็กลิสต์ก่อนเขียน service ใหม่

```
□ เป็น @staticmethod หรือเปล่า (ถ้าไม่ต้องจำสถานะ ควรเป็น)
□ ถ้าโหลดของหนัก ใช้ Singleton หรือยัง
□ ถ้ามีค่าเกณฑ์ อยู่ในไฟล์ contract ไม่ใช่ฝังในโค้ด
□ ถ้าตัดสินใจสำคัญ คืน audit พร้อม SHA-256 หรือยัง
□ เมื่อข้อมูลไม่ครบ เลือกทางที่ปลอดภัย (fail-closed) หรือยัง
□ ถ้าเขียนไฟล์ + DB มี rollback ครบทั้งสองฝั่งหรือยัง
□ มี logger.info / warning ในจุดสำคัญหรือยัง
□ ถ้าอาจถูกเรียกซ้ำ เป็น idempotent หรือยัง
□ ตรรกะสิทธิ์อยู่ใน service ไม่ใช่ใน main.py
```

---

## ส่วนที่ 9: จุดที่ยังไม่สมบูรณ์

| # | ไฟล์ | ปัญหา | ผลกระทบ | วิธีแก้ |
|---|---|---|---|---|
| 1 | `inference_service.py` | **Docstring บอกว่าใช้ค่าปลอม** ทั้งที่รันโมเดลจริงแล้ว | **เข้าใจผิดร้ายแรงตอนสอบ** | ★ แก้ก่อนสอบ |
| 2 | `model_loader_service.py` | `predict()` คืนค่าปลอมเมื่อโมเดลไม่โหลด | ขัดหลัก fail-closed (แต่ไม่อยู่ในเส้นทางหลัก) | โยน exception แทน |
| 3 | `analysis_service.py` | N+1 query ในลูป window (บรรทัด 127) | ช้าเมื่อมี window เยอะ | `joinedload` |
| 4 | `stats_service.py` | ดึงทุกแถวมานับใน Python | กินหน่วยความจำ | ใช้ `func.count()` |
| 5 | `stats_service.py` | เทียบสตริงเองแทน `coerce_enum` | ไม่สม่ำเสมอ | ใช้ `coerce_enum` |
| 6 | `storage_service.py` | `verify=False` เป็นค่าเริ่มต้น | **checksum เก็บไว้แต่ไม่ได้ใช้ตรวจ** | เปิด verify ในเส้นทางหลัก |
| 7 | `model_loader_service.py` | `get_instance()` ไม่มี lock | อาจโหลดซ้ำถ้าเรียกพร้อมกัน | ใส่ `threading.Lock` |
| 8 | `inference_service.py` | `_consistency_analysis()` คืน 0.95 ตายตัว | placeholder — กระทบเฉพาะ `AiAnalysis.consistency_score` ระดับหน้าต่าง (ระดับเซสชันคำนวณจริง) | ★ **ต้องรู้ไว้** |
| 9 | `upload_service.py` | BackgroundTasks หายเมื่อรีสตาร์ต | งานค้าง (มี `stalled` ตรวจจับแล้ว) | Celery / RQ |
| 10 | `security.py` | `RoleChecker` ประกาศแต่ไม่ได้ใช้ | โค้ดตาย | ลบหรือนำมาใช้ |
| 11 | ทั่วไป | ไม่มี rate limiting | เสี่ยงถูก brute force ที่ endpoint ล็อกอิน | เพิ่ม slowapi |

### ⚠️ ข้อ 8 — `_consistency_analysis()` ต้องเตรียมตอบให้ดี

```python
@staticmethod
def _consistency_analysis(calibrated_probs: Dict[str, float]) -> float:
    # Placeholder for logical safety check
    return 0.95
```

**★ ค่านี้ไปไหนบ้าง — ต้องแยกให้ชัด เพราะมี `consistency_score` 2 ตัวคนละที่มา**

```python
# ① ค่าจาก placeholder → เก็บใน AiAnalysis (ระดับหน้าต่าง)
#    inference_service.py:153, 165, 350
consistency_score = InferenceService._consistency_analysis(...)   # = 0.95 เสมอ
ai_analysis = AiAnalysis(consistency_score=wa["consistency_score"], ...)

# ② ค่าที่คำนวณจริง → เก็บใน SessionResult (ระดับเซสชัน)
#    inference_service.py:618
session_result = SessionResult(consistency_score=1.0 - uncertainty, ...)
#                                                 └── มาจาก entropy ของความน่าจะเป็น = ค่าจริง
```

**และ `analysis_service` ใช้ตัวที่ ② ซึ่งเป็นค่าจริง:**
```python
# analysis_service.py:256
morph_consistency = "High" if session_result.consistency_score >= 0.8 else (...)
#                              └── = 1.0 - uncertainty  ★ เปลี่ยนตามเคสจริง ไม่ได้คงที่
```

**สรุปผลกระทบที่แท้จริง:**

| ฟิลด์ | ค่า | กระทบไหม |
|---|---|---|
| `SessionResult.consistency_score` | `1.0 - uncertainty` | ✅ **ค่าจริง** — `pipeline_status.morphology_consistency` ที่ Dashboard แสดงจึงถูกต้อง |
| `AiAnalysis.consistency_score` (ต่อหน้าต่าง) | **0.95 ตายตัว** | ⚠️ **ค่าปลอม** — โผล่ใน `window_details[].ai_analysis` |

> **ขอบเขตของปัญหาจำกัดกว่าที่เห็นตอนแรก** — ตัวเลขระดับเซสชันที่หมอเห็นเป็นหลักคำนวณจริง ส่วนที่เป็น placeholder คือค่าระดับหน้าต่างที่แสดงในตารางเจาะลึก

> 💬 **ถ้ากรรมการถาม ต้องตอบตรง ๆ:**
> *"ครับ ฟังก์ชัน `_consistency_analysis` ยังเป็น placeholder คืนค่า 0.95 คงที่อยู่ แต่ต้องแยกให้ชัดว่าค่านี้ไปอยู่ที่ `AiAnalysis` ระดับหน้าต่างเท่านั้นครับ*
>
> *ส่วน `consistency_score` ระดับเซสชันที่ Dashboard ใช้แสดง morphology consistency คำนวณจริงจาก `1 - uncertainty` ซึ่งมาจาก entropy ของความน่าจะเป็น จึงเปลี่ยนตามแต่ละเคสจริงครับ*
>
> *แผนของตัว placeholder คือคำนวณจากความสอดคล้องระหว่างหน้าต่าง เช่นถ้าหน้าต่างที่ 1 บอก Normal แต่หน้าต่างที่ 2 บอก AF สลับไปมา ควรได้คะแนนต่ำ ตอนนี้ยังไม่ได้ทำเพราะให้ความสำคัญกับ safety gate และ decision contract ก่อน ซึ่งมีผลต่อความปลอดภัยโดยตรงมากกว่าครับ"*

> **การยอมรับตรง ๆ ดีกว่าถูกจับได้** — และการแยกให้ชัดว่า "ส่วนไหนกระทบ ส่วนไหนไม่กระทบ" แสดงว่าเข้าใจโค้ดของตัวเองจริง

---

## ส่วนที่ 10: คำถามกรรมการ + คำตอบ

**ถาม: ทำไมต้องแยก `services/` ออกจาก `main.py`?**
> เพื่อ separation of concerns ครับ — `main.py` รับผิดชอบแค่รับ-ส่ง HTTP ส่วนตรรกะจริงอยู่ใน service ทำให้ (1) ทดสอบ service ได้โดยไม่ต้องเปิดเซิร์ฟเวอร์ ซึ่งเป็นเหตุผลที่ไฟล์ใน `tests/` เรียก service ตรง ๆ ได้ (2) ใช้ซ้ำจากหลายที่ได้ เช่น `StorageService` ถูกเรียกจาก 3 service (3) เปลี่ยนข้างในได้โดยไม่กระทบข้างนอก

**ถาม: `inference_service.py` ใหญ่ถึง 34 KB ไม่ควรแยกเหรอ?**
> ควรแยกครับ เป็นจุดที่ปรับปรุงได้ ตอนนี้มันทำ 2 หน้าที่ปนกัน — orchestration (สั่งงานตามลำดับ) กับ persistence (บันทึกลง DB) โดย `_save_analysis()` เพียงฟังก์ชันเดียวยาวเกิน 250 บรรทัด ควรแยกเป็น `InferencePersistenceService` ต่างหาก
>
> แต่ที่ยังไม่แยกเพราะโค้ดส่วนนี้ถูกทดสอบด้วย contract test ครบทั้ง 10 รอบแล้ว การรีแฟคเตอร์ตอนนี้มีความเสี่ยงกว่าประโยชน์ที่ได้ครับ

**ถาม: Contract คืออะไร ทำไมต้องมี?**
> ไฟล์ JSON ที่ล็อกค่าพารามิเตอร์สำคัญไว้นอกโค้ดครับ ทุกครั้งที่ใช้ ระบบจะคำนวณ SHA-256 ของไฟล์แล้วบันทึกลง audit
>
> ประโยชน์ 3 ข้อ: (1) ตามรอยย้อนหลังได้ว่าเคสไหนใช้กติกาเวอร์ชันอะไร (2) ตรวจจับการแก้ค่าที่ไม่ผ่านกระบวนการ — ถ้าไฟล์ถูกแก้ผิดกติกา ระบบปฏิเสธการทำงานทันที (3) `analysis_service` ตรวจว่า contract ที่ใช้ตอนแสดงผลตรงกับตอนบันทึกไหม ถ้าไม่ตรงจะไม่ยอมแสดงผลเลยครับ

**ถาม: ทำไม uncertainty ไม่ใช้เป็นเกณฑ์ปฏิเสธ?**
> เพราะเราแยกระหว่าง "คุณภาพสัญญาณ" กับ "ความมั่นใจของโมเดล" ครับ
>
> ด่านปฏิเสธทั้งสี่วัดคุณภาพสัญญาณ ซึ่งตรวจสอบได้ทางกายภาพ ส่วนความไม่แน่นอนของโมเดลยังไม่ได้ผ่านการตรวจสอบทางคลินิก ถ้าเอามาใช้เป็นเกณฑ์ปฏิเสธ เท่ากับเคลมว่าโมเดลรู้ตัวว่าไม่รู้ ซึ่งยังพิสูจน์ไม่ได้ครับ
>
> เราจึงเก็บเป็นข้อมูลประกอบให้หมอเห็น และเขียนกฎนี้ล็อกไว้ใน contract พร้อมโค้ดที่ตรวจทุกครั้งที่โหลด เพื่อไม่ให้ใครเปลี่ยนโดยไม่ตั้งใจครับ

**ถาม: Singleton คืออะไร ทำไมต้องใช้?**
> แพตเทิร์นที่บังคับให้มี object เพียงตัวเดียวในทั้งโปรแกรมครับ ใช้กับ `ModelLoaderService` และ `MorphologyService` เพราะการโหลดโมเดลจากไฟล์ใช้เวลา 3–5 วินาที ถ้าโหลดใหม่ทุกเคสจะช้ามากและกินหน่วยความจำเพิ่มเรื่อย ๆ
>
> โมเดลถูกใช้แบบอ่านอย่างเดียวด้วย `.eval()` และ `torch.no_grad()` จึงใช้ร่วมกันหลายคำขอได้อย่างปลอดภัยครับ

**ถาม: ระบบป้องกันการโจมตีอะไรบ้าง?**
> 5 อย่างหลักครับ:
> 1. **Timing attack** — `auth_service` ทำ dummy hash เมื่อไม่พบผู้ใช้ ให้เวลาตอบคงที่
> 2. **Path traversal** — `storage_service` ตรวจ path ด้วย `commonpath` เป็นชั้นที่สอง หลังจาก schema กรอง regex แล้ว
> 3. **IDOR** — ตัวตนมาจาก token เสมอ ไม่เชื่อค่าที่ client ส่งมา และ `upload_service` เขียนทับ user_id ด้วยค่าจาก token
> 4. **User enumeration** — ข้อความ error รวมเป็นแบบเดียว ไม่บอกว่าอีเมลมีอยู่จริงไหม
> 5. **JWT forgery** — fail-closed ถ้าไม่ตั้ง `JWT_SECRET` บน production จะไม่ยอมสตาร์ตเลยครับ

**ถาม: ถ้า Gemini API ล่มจะเป็นยังไง?**
> ระบบยังทำงานปกติครับ `gemini_service` โยน exception ขึ้นไป แล้ว `inference_service` จับไว้และใช้ข้อความสำเร็จรูปที่สร้างจากเทมเพลตแทน — เรียกว่า graceful degradation ครับ ฟีเจอร์เสริมพังไม่ทำให้ฟีเจอร์หลักพัง
>
> และจริง ๆ ตอนนี้ `ENABLE_LLM_EXPLANATION` เป็น false อยู่แล้ว ระบบที่รันจริงไม่ได้เรียก LLM เลยครับ

**ถาม: ทำไม `morphology_service` ใช้ sigmoid ไม่ใช้ softmax?**
> เพราะเป็นปัญหาแบบ multi-label ครับ — beat หนึ่งสามารถผิดปกติได้หลายส่วนพร้อมกัน ทั้ง P, QRS และ T
>
> softmax จะบังคับให้ผลรวมเป็น 1 ซึ่งหมายความว่า "เลือกได้อย่างเดียว" ไม่ตรงกับความจริงทางสรีรวิทยา ส่วน sigmoid ให้แต่ละคลาสมีความน่าจะเป็นอิสระต่อกันครับ

**ถาม: ทำไมต้องมี safety gate ในเมื่อโมเดลก็มีค่าความมั่นใจอยู่แล้ว?**
> เพราะเป็นคนละเรื่องกันครับ ความมั่นใจของโมเดลบอกว่า "โมเดลคิดว่าตอบถูกแค่ไหน" แต่ safety gate บอกว่า "ข้อมูลนำเข้าดีพอให้โมเดลตอบได้ไหม"
>
> โมเดลอาจมั่นใจมากกับสัญญาณขยะได้ครับ เพราะมันไม่เคยเห็นสัญญาณขยะตอนเทรน — ปรากฏการณ์นี้เรียกว่า out-of-distribution
>
> safety gate จึงตรวจที่ต้นทางว่าสัญญาณมีคุณสมบัติทางกายภาพครบไหม สายหลุดไหม หา beat เจอพอไหม ซึ่งเป็นสิ่งที่วัดได้โดยตรงไม่ต้องพึ่งโมเดลครับ

---

## ภาคผนวก: ตารางสรุป 18 ไฟล์

| # | ไฟล์ | ขนาด | กลุ่ม | ใครเรียก | หน้าที่หลัก |
|---|---|---|---|---|---|
| 1 | `security.py` | 3.4 KB | A | main + auth | bcrypt, JWT, `get_current_user` |
| 2 | `auth_service.py` | 3.7 KB | A | main | สมัคร/ล็อกอิน + กัน timing attack |
| 3 | `permission_service.py` | 1.7 KB | A | main | ★ ตรวจสิทธิ์ดูข้อมูลผู้ป่วย |
| 4 | `upload_service.py` | 5.4 KB | B | main | รับ ECG + transaction safety |
| 5 | `storage_service.py` | 5.9 KB | B | upload, inference, signal | อ่าน/เขียนไฟล์ + checksum |
| 6 | `processing_status_service.py` | 2.8 KB | B | main, inference | วงจรชีวิตงาน + ตรวจงานค้าง |
| 7 | `inference_service.py` | **34 KB** | C | upload | ★★ ตัวคุมสายการผลิต AI |
| 8 | `preprocess_service.py` | 13 KB | C | inference, model_loader | ทำความสะอาดสัญญาณ 8 ขั้น |
| 9 | `beat_detection_service.py` | 3.1 KB | C | inference | หา R-peak |
| 10 | `morphology_service.py` | 6.3 KB | C | inference | ResNet1D วิเคราะห์รูปคลื่นต่อ beat |
| 11 | `model_loader_service.py` | 10 KB | C | inference, analysis | โหลด + ตรวจ tensor contract |
| 12 | `safety_gate_service.py` | 6.7 KB | C | inference, analysis | ★★ 4 ด่านปฏิเสธ |
| 13 | `decision_service.py` | 5.4 KB | C | inference, analysis | argmax + กติกาการแสดงผล |
| 14 | `alert_service.py` | 4.4 KB | C | inference, main, status | แจ้งเตือน + savepoint |
| 15 | `analysis_service.py` | **24 KB** | D | main | ★★ ประกอบผลส่ง Dashboard |
| 16 | `signal_service.py` | 9.7 KB | D | main | สัญญาณ + snap R-peak |
| 17 | `stats_service.py` | 2.2 KB | D | main | สถิติหน้าแรก |
| 18 | `gemini_service.py` | 5.8 KB | D | inference | LLM แปลผล (**ปิดอยู่**) |

### 6 ไฟล์ที่ควรอ่านให้ลึกที่สุดก่อนสอบ

| ลำดับ | ไฟล์ | เหตุผล |
|---|---|---|
| 1 | `safety_gate_service.py` | จุดขายด้านจริยธรรม AI การแพทย์ |
| 2 | `inference_service.py` | หัวใจของระบบ ถูกถามแน่นอน |
| 3 | `analysis_service.py` | Explainable AI + การกรองตามบทบาท |
| 4 | `preprocess_service.py` | อธิบาย train/serve skew ได้ |
| 5 | `auth_service.py` | เทคนิคความปลอดภัยที่โดดเด่น |
| 6 | `model_loader_service.py` | tensor contract + provenance |

---

## สรุปให้จำ 8 ข้อ

1. **`services/` = สมองของระบบ** ตรรกะทั้งหมดอยู่ที่นี่ `main.py` แค่รับ-ส่ง
2. **18 ไฟล์ ใช้ครบทุกตัว** — 9 ตัว `main.py` เรียกตรง อีก 9 ตัว service เรียกกันเอง
3. **`inference_service` คือตัวคุม** — ไม่ทำงานหนักเอง แต่สั่ง 8 service ตามลำดับ
4. **Contract + SHA-256** = ค่าสำคัญอยู่ในไฟล์ JSON ไม่ฝังในโค้ด + บันทึกลายนิ้วมือทุกครั้ง
5. **Fail-closed ทุกจุด** — ไม่แน่ใจให้ปฏิเสธ ไม่เดา
6. **Safety gate 4 ด่านวัดคุณภาพสัญญาณ** ส่วน uncertainty เป็นแค่คำเตือน
7. **`REFUSED` ≠ `FAILED`** — ตั้งใจไม่ให้ผล vs ระบบพัง
8. **Singleton สำหรับโมเดล** — โหลดครั้งเดียวใช้ตลอด
