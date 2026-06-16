# SmartHeart Care App - Professional Test Cases

เอกสารนี้เป็นชุด Test Case สำหรับแอป SmartHeart Care ฝั่ง Flutter Mobile โดยครอบคลุมการทำงานหลักของผู้ใช้, Bluetooth ECG device, ECG monitoring/recording, offline-first storage, cloud sync, AI analysis, health note และ sharing permission

## 1. Document Control

| รายการ | รายละเอียด |
| --- | --- |
| Project | SmartHeart Care App |
| Application Version | 1.1.0 |
| Platform | Flutter Mobile, Android focus |
| Test Case Version | 1.0 |
| Created Date | 2026-06-15 |
| Source Reviewed | `lib/main.dart`, `screens/`, `providers/`, `services/`, `features/ecg/` |
| Owner | QA / Development Team |

## 2. Scope

### In Scope

- Authentication: login, registration, logout, token handling, offline fallback
- Navigation and main screens: Login, Register, Home, Bluetooth, Monitoring, History, Session Detail, Settings, Sharing
- BLE device flow: permission, scan, filter Movesense, connect, disconnect, adapter off
- ECG monitoring: live ECG stream, heart rate stream, sample rate, recording, cancel, 10-second minimum, 5-minute maximum
- Signal quality: 10-second windows, good/bad session decision, unstable signal warning
- Local persistence: SQLite/session model, raw ECG data, sync status, health note
- Cloud/API integration: session upload, polling analysis, permission management, fetch sessions, fetch signal
- Offline-first behavior: offline save, pending sync, retry upload
- AI analysis: upload, processing, completed, failed, timeout, safety refusal
- Security and privacy: JWT, logout clearing token, protected API calls
- Usability and accessibility checks for elderly-friendly app usage

### Out of Scope

- Formal medical validation of ECG diagnosis accuracy
- Backend model training quality
- iOS/macOS/Windows/Linux platform-specific release certification
- Dashboard UI full regression, except mobile-to-cloud data visibility assumptions

## 3. Test Environment

| Area | Requirement |
| --- | --- |
| Mobile Device | Android device with Bluetooth LE support |
| OS | Android 12+ recommended for bluetoothScan/bluetoothConnect permission coverage |
| ECG Device | Movesense ECG/BLE device or controlled BLE simulator |
| Backend | SmartHeart backend running at configured `Endpoints.baseUrl` |
| Network Modes | Online WiFi, offline/airplane mode, backend unavailable |
| Local Storage | Fresh install state and existing-user state |
| Firebase | Firebase initialized with valid configuration |
| Test Accounts | Patient, doctor, caregiver |
| Logs | Flutter debug console, backend logs, database inspection if needed |

## 4. Priority and Test Type

| Code | Meaning |
| --- | --- |
| P0 | Critical. Failure blocks safe app usage or data integrity. |
| P1 | High. Major user flow, sync, or medical-data workflow. |
| P2 | Medium. Important edge case or usability behavior. |
| P3 | Low. Cosmetic, text, minor UX, non-blocking behavior. |

| Type | Meaning |
| --- | --- |
| Unit | Pure logic/provider/model/service unit test |
| Widget | Flutter widget test with mocked providers/services |
| Integration | API, repository, storage, or provider integration |
| E2E | End-to-end user flow |
| Manual HW | Requires physical BLE/ECG device or OS permission behavior |
| Negative | Invalid/error-path behavior |
| Security | Token, permission, privacy, access control |
| Performance | Latency, memory, load, long-running behavior |

## 5. Standard Test Data

| Key | Value |
| --- | --- |
| Valid Patient Name | Test Patient |
| Valid Age | 65 |
| Valid Phone | 0812345678 |
| Valid Email | patient.test@example.com |
| Valid Password | 1234 |
| Duplicate Phone | Existing phone stored in local/cloud DB |
| Duplicate Email | Existing email stored in local/cloud DB |
| Invalid Email | patient.test |
| Invalid Phone Short | 081234567 |
| Invalid Phone Prefix | 1812345678 |
| Invalid Phone Alpha | 08123abc78 |
| Doctor Email | doctor.test@example.com |
| Caregiver Phone | 0899999999 |
| Device Name | Movesense 123456 |
| Non-target Device | Generic BLE Device |
| Session ID | UUID generated per recording |
| Sampling Rates | 125, 250, 500 Hz |

### ECG Signal Data

| Dataset | Description | Expected Use |
| --- | --- | --- |
| ECG_GOOD_10S | Physically valid ECG, at least `sampleRate * 10` samples | Valid recording, Good window |
| ECG_GOOD_5MIN | Physically valid ECG, 300 seconds | Auto-stop and long recording |
| ECG_SHORT | Fewer than `sampleRate * 10` samples | Recording too short |
| ECG_FLATLINE | Constant zero or near-zero signal | Bad/invalid SQI |
| ECG_NOISY | High-noise signal | Bad SQI / unstable warning |
| ECG_CLIPPED | Repeated max/min clipping values | Bad physical validity |
| ECG_MIXED_WINDOWS | Multiple 10-second windows with Good and Bad segments | Session quality ratio checks |

## 6. Entry and Exit Criteria

### Entry Criteria

- App builds successfully for target platform.
- Firebase configuration exists and app startup does not crash.
- Backend/API environment is known and reachable for online tests.
- Test accounts and BLE device are prepared.
- Fresh-install and existing-data states are available.

### Exit Criteria

- All P0 and P1 test cases pass or have approved known-issue sign-off.
- No unresolved blocker in login, recording, local save, history, sync, or logout.
- Data integrity verified: session samples, duration, sample rate, sync status, and user ownership remain consistent.
- Failed/negative paths show safe user feedback and do not corrupt stored data.

## 7. ชุดทดสอบฟังก์ชันการทำงาน

### 7.1 การเริ่มต้นแอปพลิเคชันและการกำหนดเส้นทาง

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-APP-001 | P0 | E2E | แอปพลิเคชันเริ่มทำงานได้สำเร็จ | ติดตั้งแอปใหม่แบบไม่มีข้อมูลเดิม | เปิดแอปพลิเคชัน | ระบบเริ่มต้น Firebase, SyncService และพยายามโหลดโมเดลตรวจสอบคุณภาพ ECG จากนั้นแสดงหน้าจอ Login โดยไม่เกิดการ Crash |
| TC-APP-002 | P1 | Widget | เส้นทางเริ่มต้นของแอปเป็นหน้า Login | เปิดแอปพลิเคชันแล้ว | ตรวจสอบหน้าจอแรกที่แสดง | หน้าจอ Login แสดงชื่อ `SmartHeart Care`, `Medical ECG Monitor`, ช่องกรอกเบอร์โทรศัพท์/รหัสผ่าน ปุ่ม LOGIN และลิงก์ `Create New Patient` |
| TC-APP-003 | P1 | Manual HW | ล็อกการแสดงผลเป็นแนวตั้ง | อุปกรณ์รองรับการหมุนหน้าจอ | หมุนอุปกรณ์เป็นแนวนอนจากหน้าจอหลักใดก็ได้ | แอปยังคงแสดงผลในแนวตั้งหรือกลับสู่แนวตั้งโดยอัตโนมัติ และ UI ยังคงใช้งานได้ตามปกติ |
| TC-APP-004 | P1 | Integration | การโหลดโมเดลคุณภาพ ECG ล้มเหลวแต่ไม่กระทบการใช้งาน | จำลองกรณีไฟล์หายหรือเสียหายที่ `assets/ecg_quality_model.json` | เปิดแอปพลิเคชัน | ระบบบันทึก Log ว่าการโหลดโมเดลล้มเหลว แต่ยังสามารถเปิดหน้าจอ Login ได้ตามปกติ |
| TC-APP-005 | P2 | Widget | ความสม่ำเสมอของ Material Theme | เปิดแอปพลิเคชันแล้ว | ตรวจสอบปุ่ม ช่องกรอกข้อมูล และขนาดตัวอักษร | ปุ่มและช่องกรอกข้อมูลมีพื้นที่กดขนาดใหญ่และขนาดตัวอักษรที่อ่านง่าย เหมาะสำหรับผู้สูงอายุ |

### 7.2 การเข้าสู่ระบบ

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-AUTH-001 | P0 | Widget, Negative | เข้าสู่ระบบโดยไม่กรอกเบอร์โทรศัพท์และรหัสผ่าน | อยู่ที่หน้าจอ Login | แตะปุ่ม LOGIN | Snackbar แสดง `Please enter phone number and password`; ผู้ใช้ยังอยู่ที่หน้า Login |
| TC-AUTH-002 | P1 | Widget, Negative | เข้าสู่ระบบโดยกรอกเฉพาะเบอร์โทรศัพท์ | Phone `0812345678`, ไม่กรอกรหัสผ่าน | กรอกเบอร์โทรศัพท์ แล้วแตะ LOGIN | Snackbar ตรวจสอบข้อมูลแบบเดียวกันปรากฏขึ้น และไม่ควรส่งคำขอ Authentication จนสำเร็จ |
| TC-AUTH-003 | P1 | Widget, Negative | เข้าสู่ระบบโดยกรอกเฉพาะรหัสผ่าน | ไม่กรอกเบอร์โทรศัพท์, password `1234` | กรอกรหัสผ่าน แล้วแตะ LOGIN | Snackbar ตรวจสอบข้อมูลแบบเดียวกันปรากฏขึ้น และไม่ควรส่งคำขอ Authentication จนสำเร็จ |
| TC-AUTH-004 | P0 | Integration | เข้าสู่ระบบผ่าน Cloud สำเร็จ | Backend ส่งสถานะ 200 พร้อม access token, user_id, full_name | กรอกเบอร์โทรศัพท์/รหัสผ่านที่ถูกต้อง แล้วแตะ LOGIN | Token ถูกบันทึก, สร้างหรืออัปเดตผู้ใช้ในเครื่อง, ตั้งค่า current user, trigger sync และนำทางไปหน้า Home |
| TC-AUTH-005 | P0 | Integration, Negative | ข้อมูลเข้าสู่ระบบไม่ถูกต้อง | Backend login ล้มเหลวหรือส่ง null และไม่พบผู้ใช้ใน local | กรอกเบอร์โทรศัพท์/รหัสผ่านที่ไม่ถูกต้อง แล้วแตะ LOGIN | Snackbar แสดง `Invalid phone number or password`; ผู้ใช้ยังอยู่ที่หน้า Login |
| TC-AUTH-006 | P1 | Integration | Cloud ใช้งานไม่ได้ แต่เข้าสู่ระบบจาก local สำเร็จ | Local DB มีผู้ใช้ที่ตรงกัน และ Backend เข้าถึงไม่ได้ | กรอกเบอร์โทรศัพท์/รหัสผ่านที่ถูกต้องใน local | Login สำเร็จผ่าน local repository, ตั้งค่า current user และนำทางไปหน้า Home |
| TC-AUTH-007 | P1 | Integration, Negative | Cloud ใช้งานไม่ได้ และเข้าสู่ระบบจาก local ไม่สำเร็จ | ไม่มีผู้ใช้ที่ตรงกันใน local | กรอกข้อมูลเข้าสู่ระบบที่ไม่ถูกต้อง | Login ล้มเหลวอย่างปลอดภัย พร้อมแสดง provider error และไม่มีการนำทาง |
| TC-AUTH-008 | P1 | Security | บันทึก JWT token หลังจากเข้าสู่ระบบผ่าน Cloud | เข้าสู่ระบบผ่าน Cloud สำเร็จ | ตรวจสอบ key `smartheart_jwt_token` ใน SharedPreferences | มี Token อยู่และถูกนำกลับมาใช้โดย API client |
| TC-AUTH-009 | P2 | Widget | ช่องรหัสผ่านถูกปิดบัง | อยู่ที่หน้าจอ Login | พิมพ์รหัสผ่าน | ตัวอักษรรหัสผ่านถูกซ่อน |
| TC-AUTH-010 | P1 | E2E | นำทางไปหน้าลงทะเบียน | อยู่ที่หน้าจอ Login | แตะ `Create New Patient` | หน้าจอ Register เปิดขึ้น |

### 7.3 การลงทะเบียน

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-REG-001 | P0 | Widget, Negative | ส่งฟอร์มลงทะเบียนว่าง | อยู่ที่หน้าจอ Register | แตะ `Register Patient` | แสดงข้อความตรวจสอบข้อมูลที่จำเป็นสำหรับชื่อ, email, อายุ, เบอร์โทรศัพท์ และรหัสผ่าน |
| TC-REG-002 | P1 | Widget, Negative | รูปแบบ email ไม่ถูกต้อง | Email `patient.test` | กรอกข้อมูลอื่นให้ถูกต้อง แล้วส่งฟอร์ม | ช่องข้อมูลแสดง `Please enter a valid email`; ระบบไม่อนุญาตให้ลงทะเบียน |
| TC-REG-003 | P1 | Widget, Negative | ไม่กรอก email | ไม่กรอก email | ส่งฟอร์ม | ช่องข้อมูลแสดง `Please enter email`; ระบบไม่อนุญาตให้ลงทะเบียน |
| TC-REG-004 | P1 | Widget, Negative | อายุไม่ใช่ตัวเลข | Age `abc` | ส่งฟอร์ม | ช่องข้อมูลแสดง `Invalid age`; ระบบไม่อนุญาตให้ลงทะเบียน |
| TC-REG-005 | P1 | Widget, Negative | อายุเป็นศูนย์หรือติดลบ | Age `0` หรือ `-1` | ส่งฟอร์ม | ช่องข้อมูลแสดง `Invalid age`; ระบบไม่อนุญาตให้ลงทะเบียน |
| TC-REG-006 | P1 | Widget, Negative | เบอร์โทรศัพท์สั้นกว่า 10 หลัก | Phone `081234567` | ส่งฟอร์ม | ช่องข้อมูลแสดง `Phone number must be 10 digits` |
| TC-REG-007 | P1 | Widget, Negative | เบอร์โทรศัพท์ไม่ได้ขึ้นต้นด้วย 0 | Phone `1812345678` | ส่งฟอร์ม | ช่องข้อมูลแสดง `Phone number must start with 0` |
| TC-REG-008 | P1 | Widget, Negative | เบอร์โทรศัพท์มีตัวอักษร | Phone `08123abc78` | ส่งฟอร์ม | ช่องข้อมูลแสดง `Phone number must contain only digits` |
| TC-REG-009 | P1 | Widget, Negative | รหัสผ่านสั้นกว่า 4 ตัวอักษร | Password `123` | ส่งฟอร์ม | ช่องข้อมูลแสดง `Password must be at least 4 characters` |
| TC-REG-010 | P0 | Integration, Negative | เบอร์โทรศัพท์ซ้ำ | Repository แจ้งว่าเบอร์โทรศัพท์มีอยู่แล้ว | ส่งฟอร์มที่ถูกต้องโดยใช้เบอร์โทรศัพท์ซ้ำ | การลงทะเบียนล้มเหลวพร้อมข้อความ `This phone number is already registered.` |
| TC-REG-011 | P0 | Integration, Negative | email ซ้ำ | Repository แจ้งว่า email มีอยู่แล้ว | ส่งฟอร์มที่ถูกต้องโดยใช้ email ซ้ำ | การลงทะเบียนล้มเหลวพร้อมข้อความ `This email is already registered.` |
| TC-REG-012 | P0 | Integration, Negative | การลงทะเบียนกับ Cloud ล้มเหลว | Backend `/v1/auth/register` ล้มเหลว | ส่งฟอร์มที่ถูกต้อง | Snackbar แสดง `Registration failed: Cloud registration failed. Please try again.` และไม่ควรบันทึกผู้ใช้ลง local |
| TC-REG-013 | P0 | Integration | ลงทะเบียนกับ Cloud และเข้าสู่ระบบ Cloud สำเร็จ | Backend register ส่ง 201 และ login ส่ง 200 | ส่งฟอร์มผู้ป่วยใหม่ที่ถูกต้อง | ผู้ใช้ถูกบันทึกด้วย cloud user id, hashed password และ linked status; snackbar แสดง `Patient registered successfully`; แอปกลับไปหน้า Login หลังหน่วงเวลา |
| TC-REG-014 | P1 | Security | รหัสผ่านถูกจัดเก็บเป็น SHA-256 hash | ลงทะเบียนสำเร็จ | ตรวจสอบข้อมูลผู้ใช้ใน local | ไม่พบ plain password; `password_hash` มีค่า SHA-256 hash |
| TC-REG-015 | P2 | Widget | ปุ่มย้อนกลับกลับไปหน้า Login | อยู่ที่หน้าจอ Register | แตะปุ่มย้อนกลับบน app bar | หน้าจอ Login ปรากฏขึ้น |

### 7.4 หน้า Home และการนำทาง

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-HOME-001 | P0 | E2E | หน้า Home หลังเข้าสู่ระบบแสดงสถานะยังไม่เชื่อมต่อ | เข้าสู่ระบบแล้ว และยังไม่มีอุปกรณ์ BLE | ตรวจสอบหน้า Home | การ์ดสถานะแสดง `Not Connected`; การ์ด Start ECG ถูกล็อกหรือเป็นสีเทา |
| TC-HOME-002 | P1 | Widget | เริ่ม ECG โดยไม่มีอุปกรณ์ | อยู่หน้า Home และไม่มี connectedDevice | แตะ `Start ECG` | Snackbar แสดง `Please connect device first`; ไม่มีการนำทาง |
| TC-HOME-003 | P1 | E2E | นำทางไปหน้า Bluetooth | อยู่หน้า Home | แตะ `Connect Device` | หน้าจอ Bluetooth Devices เปิดขึ้น |
| TC-HOME-004 | P1 | E2E | นำทางไปหน้า History | อยู่หน้า Home | แตะ `View History` | หน้าจอ History เปิดขึ้น |
| TC-HOME-005 | P1 | Widget | แสดงสถานะอุปกรณ์ที่เชื่อมต่อแล้ว | Provider มี connectedDevice | เปิดหน้า Home | การ์ดสถานะแสดง `Device Connected` และชื่ออุปกรณ์ ปุ่ม Start ECG ใช้งานได้ |
| TC-HOME-006 | P0 | E2E | เริ่ม ECG เมื่อเชื่อมต่ออุปกรณ์แล้ว | Provider มี connectedDevice | แตะ `Start ECG` | หน้าจอ Monitoring เปิดขึ้น |
| TC-HOME-007 | P0 | Security | Logout จากหน้า Home ล้าง session | เข้าสู่ระบบแล้วและเชื่อมต่ออุปกรณ์อยู่ | แตะไอคอน logout | Auth current user ถูกล้าง, เรียก Bluetooth disconnect และแอปกลับไปหน้า Login |
| TC-HOME-008 | P2 | Widget | Offline banner แสดงตามสถานะเครือข่าย | จำลองสถานะ offline | เปิดหน้า Home | Offline banner แสดงสถานะ offline โดยไม่ขัดขวางการใช้งาน local |
| TC-NAV-001 | P1 | Widget | Bottom nav ไปหน้า Home | อยู่หน้าจอใดก็ได้ที่มี bottom nav | แตะรายการ Home | นำทางไปหน้า Home และ current index เป็น Home |
| TC-NAV-002 | P1 | Widget | Bottom nav ไปหน้า History | อยู่หน้าจอใดก็ได้ที่มี bottom nav | แตะรายการ History | นำทางไปหน้า History และ current index เป็น History |
| TC-NAV-003 | P1 | Widget | Bottom nav ไปหน้า Settings | อยู่หน้าจอใดก็ได้ที่มี bottom nav | แตะรายการ Settings | นำทางไปหน้า Settings และ current index เป็น Settings |

### 7.5 ขั้นตอนการเชื่อมต่ออุปกรณ์บลูทูธ

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-BT-001 | P0 | Manual HW | ขอสิทธิ์ Bluetooth และ Location | ติดตั้งแอปใหม่บน Android 12+ | เปิดหน้า Bluetooth แล้วแตะ scan | แอปขอสิทธิ์ location, bluetoothScan, bluetoothConnect และ bluetooth |
| TC-BT-002 | P0 | Manual HW, Negative | Bluetooth adapter ปิดอยู่ | ปิด Bluetooth | แตะ `Scan Movesense Devices` | Snackbar แสดง `Please turn on Bluetooth`; ไม่เริ่ม scan |
| TC-BT-003 | P1 | Manual HW | สถานะปุ่ม Scan | Bluetooth เปิดอยู่ | แตะ scan | ปุ่มเปลี่ยนเป็น `Scanning...` พร้อม progress indicator; scan หมดเวลาใน 15 วินาทีหรือสามารถหยุดได้ |
| TC-BT-004 | P1 | Manual HW | การ scan แสดงเฉพาะอุปกรณ์ Movesense | มีอุปกรณ์ Movesense และ BLE ทั่วไปอยู่ใกล้กัน | เริ่ม scan | รายการแสดงเฉพาะอุปกรณ์ที่ชื่อขึ้นต้นด้วย `Movesense`; ซ่อนอุปกรณ์ทั่วไป |
| TC-BT-005 | P2 | Widget | สถานะเมื่อไม่มีผลการ scan | ไม่มีอุปกรณ์ที่ตรงเงื่อนไข | เปิดหน้า Bluetooth ก่อน scan หรือหลังไม่พบอุปกรณ์ | แสดง `Tap 'Scan' to find devices` หรือ `Searching for devices...` ขณะ scan |
| TC-BT-006 | P0 | Manual HW, E2E | เชื่อมต่ออุปกรณ์ Movesense สำเร็จ | มองเห็นอุปกรณ์ Movesense | แตะแถวของอุปกรณ์ | หยุด scan, snackbar แสดง `Connecting...`, native connect สำเร็จ, provider บันทึก device และ MAC, snackbar แสดง `Connected to <device>` และนำทางไปหน้า Monitoring |
| TC-BT-007 | P0 | Manual HW, Negative | เชื่อมต่อไม่สำเร็จ | native connect throw error | แตะแถวของอุปกรณ์ | Snackbar แสดง `Connection Failed: <error>`; provider ยังคง disconnected |
| TC-BT-008 | P1 | Manual HW | ตัดการเชื่อมต่อจากหน้า Bluetooth | มีอุปกรณ์ที่เชื่อมต่ออยู่ | แตะ `Disconnect` | Provider ล้าง connectedDevice และ macAddress; สถานะแสดง `Not Connected` |
| TC-BT-009 | P0 | Manual HW | ปิด adapter ระหว่างเชื่อมต่อหรือ scan | กำลังเชื่อมต่อหรือกำลัง scan | ปิด Bluetooth จาก OS | ล้างผลการ scan, scanning เป็น false และ provider disconnect |
| TC-BT-010 | P1 | Widget | ย้อนกลับจากหน้า Bluetooth แล้วหยุด scan | Scan กำลังทำงาน | แตะปุ่มย้อนกลับบน app bar | เรียก FlutterBluePlus.stopScan และแอปกลับหน้า Home |
| TC-BT-011 | P1 | Unit | native disconnect event ล้าง provider | Provider เชื่อมต่ออยู่ และ connection stream emit false | Emit false บน connectionStream | Provider ล้าง connectedDevice และ macAddress แล้ว notify listeners |

### 7.6 การติดตามและบันทึก ECG

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-MON-001 | P0 | Widget, Negative | เริ่ม monitoring โดยไม่มีอุปกรณ์เชื่อมต่อ | อยู่หน้า Monitoring และไม่มี connectedDevice | แตะ `START MONITOR` | Snackbar แสดง `Please connect a device before monitoring`; monitoring ยังคงเป็น false |
| TC-MON-002 | P0 | Manual HW | เริ่ม monitoring เมื่อเชื่อมต่ออุปกรณ์แล้ว | อุปกรณ์เชื่อมต่อแล้ว และ selected sample rate เป็น 125 | แตะ `START MONITOR` | เรียก native `startECG(sampleRate: 125)`, subscribe streams และปุ่ม `PAUSE VIEW` กับ `REC` ปรากฏขึ้น |
| TC-MON-003 | P1 | Manual HW | Heart rate stream อัปเดต UI | monitoring ทำงานอยู่ | Emit ค่า HR เช่น 72, 75 | แผง heart rate อัปเดตจาก `-- bpm` เป็นค่าล่าสุด |
| TC-MON-004 | P1 | Widget | สถานะ Signal ก่อนครบ window 10 วินาทีแรก | monitoring ทำงานอยู่ และมี sample น้อยกว่า 10 วินาที | ตรวจสอบแผง Signal | แสดง `Checking...` |
| TC-MON-005 | P1 | Unit/Integration | window สัญญาณดีอัปเดต UI | monitoring ทำงานอยู่ และ feed ECG_GOOD_10S | รอให้ buffer ครบ 10 วินาที | แผง Signal แสดง `Good`; internal quality เป็น good |
| TC-MON-006 | P1 | Unit/Integration | window สัญญาณไม่ดีอัปเดต UI | monitoring ทำงานอยู่ และ feed ECG_FLATLINE หรือ ECG_NOISY | รอให้ buffer ครบ 10 วินาที | แผง Signal แสดง `Bad`; ถ้ากำลัง recording จะบันทึก window เป็น bad |
| TC-MON-007 | P1 | Widget | เมนู sample rate แสดงเฉพาะเมื่อเชื่อมต่อและไม่ได้ monitoring | เชื่อมต่ออุปกรณ์แล้วและอยู่ idle | เปิดไอคอน settings ในสถานะอุปกรณ์ | แสดงตัวเลือก 125 Hz, 250 Hz, 500 Hz และซ่อนเมนูระหว่าง monitoring |
| TC-MON-008 | P1 | Unit | เปลี่ยน sample rate | เชื่อมต่อแล้วและอยู่ idle | เลือก 250 Hz | MonitoringProvider selectedSampleRate กลายเป็น 250 และสถานะอุปกรณ์แสดง 250 Hz |
| TC-MON-009 | P1 | Manual HW | Pause monitoring | monitoring ทำงานอยู่ | แตะ `PAUSE VIEW` | เรียก native stopECG, ยกเลิก subscriptions, monitoring เป็น false และ Bluetooth ยังคงเชื่อมต่ออยู่ |
| TC-MON-010 | P0 | E2E | เริ่ม recording session | monitoring ทำงานอยู่ | แตะ `REC` | isRecordingSession เป็น true, timer เริ่มที่ 00:00 และ reset ECG/HR buffers กับ window results |
| TC-MON-011 | P0 | E2E, Negative | หยุด recording ก่อนครบ 10 วินาที | recording ทำงานอยู่และมี sample น้อยกว่า `sampleRate * 10` | แตะ STOP | Snackbar แสดง `Recording too short. Please record for at least 10 seconds.` ล้าง buffers และไม่บันทึก session |
| TC-MON-012 | P0 | E2E | หยุด recording ที่ถูกต้องและสัญญาณดีขณะ online | recording มี ECG ดีอย่างน้อย 10 วินาที, user login แล้ว และ network online | แตะ STOP | บันทึก session ลง local พร้อม duration, avg HR, samples, Good quality, HRV metrics; แอปนำทางไป Processing และเริ่ม upload/analysis |
| TC-MON-013 | P0 | E2E | หยุด recording ที่ถูกต้องและสัญญาณดีขณะ offline | recording ถูกต้อง และ network offline | แตะ STOP | บันทึก session ลง local, snackbar แสดง `Session saved locally (Offline)`, แอปนำทางไป History และ sync status ยังคง pending |
| TC-MON-014 | P0 | Unit/Integration | Average HR คำนวณจาก recorded HR history | Recording HR history มี 70, 80, 90 | หยุด valid recording | Session averageHeartRate เป็น 80 |
| TC-MON-015 | P1 | Unit | fallback duration จากจำนวน samples | Timer duration เป็น 0 แต่มี samples | หยุด recording | Duration คำนวณจาก samples/sampleRate และกำหนดขั้นต่ำ 1 วินาทีเมื่อมีข้อมูลที่ถูกต้อง |
| TC-MON-016 | P0 | Unit/Integration | ตัดสิน session เป็น Bad จาก quality ratio | Window results มี good ratio ต่ำกว่า 0.95 | หยุด valid recording | Session signalQuality เป็น `Bad`; การ export/upload ถูกจำกัดในหน้ารายละเอียด |
| TC-MON-017 | P1 | Unit/Integration | ตัดสิน session เป็น Good จาก quality ratio | Window results ดีทั้งหมดหรือ ratio >= 0.95 | หยุด valid recording | Session signalQuality เป็น `Good` |
| TC-MON-018 | P1 | Widget | เตือนสัญญาณไม่นิ่งหลัง bad window ต่อเนื่อง 3 ครั้ง | recording ทำงานอยู่ และ feed bad 10s windows จำนวนสามครั้ง | ตรวจสอบ snackbar | Snackbar แสดง `Signal quality is unstable. Please check electrode placement.` เพียงครั้งเดียว |
| TC-MON-019 | P1 | E2E | Auto-stop เมื่อครบ 5 นาที | recording ถึง 300 วินาที | รอหรือจำลอง timer | recording หยุดและเริ่ม flow การบันทึกอัตโนมัติ |
| TC-MON-020 | P0 | Manual HW | Bluetooth หลุดระหว่าง monitoring | monitoring ทำงานอยู่แต่ไม่ได้ recording | ตัดการเชื่อมต่ออุปกรณ์หรือปิด BT | monitoring หยุด, provider disconnect, แอปกลับหน้า Home และ snackbar แสดง `Bluetooth is not connected` |
| TC-MON-021 | P0 | Manual HW | Bluetooth หลุดระหว่าง recording | recording ทำงานอยู่ | ตัดการเชื่อมต่ออุปกรณ์หรือปิด BT | recording ถูกยกเลิกโดยไม่บันทึก, buffers ถูกล้าง, แอปกลับหน้า Home และ snackbar แสดง `Bluetooth is not connected` |
| TC-MON-022 | P1 | Widget | กดย้อนกลับระหว่าง recording แล้วมี dialog ยืนยัน | recording ทำงานอยู่ | กดปุ่ม back ของอุปกรณ์ | Dialog `Cancel Recording?` ปรากฏขึ้น; `No, Continue` ยังคง recording; `Yes, Cancel` ล้าง recording และออกจากหน้าจอ |
| TC-MON-023 | P1 | Negative | native start ECG ล้มเหลว | อุปกรณ์เชื่อมต่อแล้ว แต่ native startECG throw error | แตะ `START MONITOR` | Snackbar แสดง `Failed to start: <error>`; monitoring ยังคงเป็น false |
| TC-MON-024 | P1 | Reliability | dispose แล้วหยุด ECG stream | ออกจากหน้า Monitoring ขณะ stream ทำงาน | ออกจากหน้าจอ | subscriptions ถูกยกเลิกและเรียก native stopECG; ไม่มี memory/stream leak |

### 7.7 การประมวลผลสัญญาณและ SQI

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-SIG-001 | P0 | Unit | HRV input ว่าง | Signal ว่าง | Call `SignalProcessing.calculateHRV([], 125)` | คืนค่า metrics เป็นศูนย์ ได้แก่ hr_avg, rr_mean, rr_std, rmssd, cv_rr |
| TC-SIG-002 | P1 | Unit | สัญญาณสั้นกว่า 2 วินาที | Signal length < `fs * 2` | Call calculateHRV | คืนค่า metrics เป็นศูนย์อย่างปลอดภัย |
| TC-SIG-003 | P1 | Unit | สัญญาณลักษณะ pulse ที่ถูกต้อง | ECG มี R peaks ที่ตรวจจับได้ | Call calculateHRV | คืนค่า HR average และ RR metrics ที่ไม่เป็นศูนย์และอยู่ใน tolerance ที่คาดหวัง |
| TC-SIG-004 | P1 | Unit | กรอง RR interval ที่เป็นไปไม่ได้ทางสรีรวิทยา | สัญญาณมี peak ใกล้หรือไกลเกินไป | Call calculateHRV | interval นอกช่วง 0.25s ถึง 2.0s ถูกละเว้น |
| TC-SIG-005 | P1 | Unit | ผล SQI เมื่อสัญญาณไม่ valid ทางกายภาพ | ECG_FLATLINE | Call MobileSqiService.calculateWindowSqi | คืนค่า 0.20 เมื่อสัญญาณไม่ valid ทางกายภาพ |
| TC-SIG-006 | P1 | Unit | ผล SQI เมื่อ ML ประเมินว่า bad | สัญญาณ valid ทางกายภาพแต่โมเดลบอกว่า bad | Call calculateWindowSqi | คืนค่า 0.40 |
| TC-SIG-007 | P1 | Unit | ผล SQI เมื่อสัญญาณ good | สัญญาณ valid ทางกายภาพและโมเดลบอกว่า good | Call calculateWindowSqi | คืนค่า 0.95 |
| TC-SIG-008 | P1 | Unit | session quality ratio เมื่อไม่มี window | Empty windowResults | Call calculateSessionQualityRatio([]) | คืนค่า 1.0 |
| TC-SIG-009 | P1 | Unit | session quality ratio แบบผสม | `[true, true, false, true]` | Call calculateSessionQualityRatio | คืนค่า 0.75 |
| TC-SIG-010 | P0 | Integration | ขนาด window 10 วินาทีเปลี่ยนตาม sample rate | Sample rates 125, 250, 500 | Feed data จนถึง `rate * 10` | ประเมินคุณภาพพอดีเมื่อ window มีจำนวน sample ตามที่คาดหวัง |

### 7.8 ประวัติและรายละเอียดการบันทึก

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-HIS-001 | P0 | Widget, Negative | เปิด History โดยยังไม่ได้ login | ไม่มี current user | เปิดหน้า History | ข้อความกลางหน้าจอแสดง `Please login to view history` |
| TC-HIS-002 | P1 | Widget | สถานะ loading ของ History | User login แล้ว, provider loading และยังไม่มี sessions | เปิดหน้า History | แสดง CircularProgressIndicator |
| TC-HIS-003 | P1 | Widget | สถานะ error ของ History | SessionProvider มี error | เปิดหน้า History | แสดงข้อความ Error และปุ่ม Retry |
| TC-HIS-004 | P1 | Widget | History ว่าง | Login แล้วแต่ไม่มี sessions | เปิดหน้า History | แสดงไอคอน, `No session recorded` และปุ่ม Refresh |
| TC-HIS-005 | P1 | Integration | โหลด local sessions ก่อน | Local DB มี sessions | เปิดหน้า History | Sessions แสดงจาก local repository ได้อย่างรวดเร็ว |
| TC-HIS-006 | P1 | Integration | รวม cloud sessions เข้ากับ local storage เมื่อ online | Online และ cloud ส่ง sessions ใหม่กลับมา | Refresh History | Cloud sessions ใหม่ถูกบันทึกลง local และแสดงในรายการ |
| TC-HIS-007 | P1 | Widget | เนื้อหา session card | มี session ที่มี date, duration, HR | เปิดหน้า History | Card แสดง date, duration ในรูปแบบ mm:ss, HR bpm และ sync icon |
| TC-HIS-008 | P1 | Widget | AI badge ใน History | Session มี aiLabel `Normal`, aiConfidence 0.91 | เปิดหน้า History | Badge แสดง `Normal`, certainty `91.0%` |
| TC-HIS-009 | P1 | Widget | AI safety refusal badge | Session aiLabel `Unknown` | เปิดหน้า History | Badge แสดง `Analysis Refused`; ซ่อน certainty |
| TC-HIS-010 | P1 | Integration | Retry upload ขณะ offline | Session status pending/error และ network offline | แตะ retry icon | Snackbar แสดง `Cannot retry while offline`; ไม่เริ่ม sync |
| TC-HIS-011 | P1 | Integration | Retry upload ขณะ online | Session status pending/error และ network online | แตะ retry icon | เรียก SyncService.syncSessionById สำหรับ session นั้น |
| TC-HIS-012 | P0 | E2E | เปิด session detail | มี session อยู่แล้ว | แตะ session card | Session Detail เปิดขึ้นด้วย arguments ที่ถูกต้องและข้อมูล session แบบ raw/loaded |
| TC-DET-001 | P1 | Widget, Negative | เปิด Detail โดยไม่มี arguments | เปิด route โดยตรงและไม่มี args | นำทางไป SessionDetail | แสดง `Error: No session data` |
| TC-DET-002 | P1 | Widget | รายละเอียดผล Good | Session เป็น Good/Normal/Excellent | เปิดหน้า Detail | Result card แสดง `Good` สำหรับ legacy Normal และใช้ styling สีเขียว |
| TC-DET-003 | P1 | Widget | รายละเอียดผล Bad | Session เป็น Bad/Poor | เปิดหน้า Detail | Result card แสดงผล bad พร้อม styling สีแดง |
| TC-DET-004 | P1 | Widget | Quality breakdown | Session มี windowResults | เปิดหน้า Detail | แสดง Total, Good, Bad, Pass % ที่คำนวณจาก windows |
| TC-DET-005 | P1 | Widget | ค่าใน session detail | Session มี timestamp, duration, avg HR | เปิดหน้า Detail | Date, duration mm:ss และ avg heart rate แสดงถูกต้อง |
| TC-DET-006 | P1 | Widget | ECG playback เมื่อไม่มีข้อมูล | Session ecgSamples ว่าง | เปิดหน้า Detail | พื้นที่ playback แสดง `No recorded ECG available for this session` |
| TC-DET-007 | P1 | Widget | ECG playback เมื่อมีข้อมูล | Session มี ecgSamples และ samplingRate | เปิดหน้า Detail | แสดงกราฟ Recorded ECG, play/pause control, slider และข้อความ sampling rate |
| TC-DET-008 | P1 | Integration | ดึง signal จาก Cloud สำหรับ lightweight session | Session มีอยู่แต่ ecgSamples ว่าง และ online | เปิดหน้า Detail | แอป fetch `/v1/sessions/{sessionId}/signal`, scale signal, cache ลง local และอัปเดต UI |
| TC-DET-009 | P1 | Widget | ปุ่ม Upload ถูก disable ระหว่าง syncing | Good session ที่ syncStatus เป็น syncing | เปิดหน้า Detail | ปุ่มแสดง `Uploading...` และถูก disable |
| TC-DET-010 | P1 | Widget | ไม่สามารถ Upload สำหรับ bad session | Bad session | เปิดหน้า Detail | แสดง `Export Unavailable` พร้อมคำอธิบายว่าคุณภาพต่ำเกินไป |
| TC-DET-011 | P1 | Integration | queue manual upload | Good session ที่ไม่ได้ syncing | แตะ `Upload to Cloud` | เรียก SyncService.syncSessionById และ snackbar แสดง `Queued session for Cloud Upload...` |

### 7.9 บันทึกสุขภาพ

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-NOTE-001 | P1 | Widget | แสดง Health note เฉพาะ session ที่ดี | เปิด Good และ Bad sessions | เปรียบเทียบหน้า Detail | Good session แสดง Health Note section ส่วน Bad session ไม่แสดง |
| TC-NOTE-002 | P1 | Widget | การแสดงผลเมื่อยังไม่มี note | Good session ที่ไม่มี note | เปิดหน้า Detail | แสดง `No health note added` และ edit icon |
| TC-NOTE-003 | P1 | Integration | เพิ่ม health note ใหม่ | Good session ที่ไม่มี note | แตะ edit, กรอกข้อความ, Save | note ถูกบันทึกลง local, healthNoteId ถูกกำหนด, snackbar แสดง `Health note saved successfully` และ note ปรากฏ |
| TC-NOTE-004 | P1 | Integration | note ว่างถูกละเว้น | อยู่ใน edit mode และกรอกค่าว่าง/ช่องว่างเท่านั้น | แตะ Save | ไม่เกิดการบันทึก, ไม่ crash และหน้าจอยังคงเสถียร |
| TC-NOTE-005 | P1 | Integration | แก้ไข health note ที่มีอยู่ | Good session ที่มี note | แตะ edit, เปลี่ยนข้อความ, Save | ใช้ note id เดิมและอัปเดต content |
| TC-NOTE-006 | P1 | Widget | ยกเลิกการแก้ไข | อยู่ใน edit mode และมีข้อความที่พิมพ์ไว้ | แตะ Cancel | ปิด edit mode, controller ถูกล้าง และ note เดิมยังคงอยู่ |
| TC-NOTE-007 | P1 | Integration | ยกเลิกการยืนยันลบ note | Session มี note | แตะ delete แล้วเลือก Cancel | note ยังคงเดิม |
| TC-NOTE-008 | P1 | Integration | ยืนยันลบ note | Session มี note และ healthNoteId | แตะ delete แล้วเลือก Delete | note ถูก soft-delete/ถูกนำออกจาก UI ของ session และ snackbar แสดง `Health note deleted` |
| TC-NOTE-009 | P1 | Negative | ลบ note แต่ไม่มี id | Session มี note แต่ healthNoteId เป็น null | แตะ delete และยืนยัน | Snackbar แสดง `Error: Note ID missing. Cannot delete.` |
| TC-NOTE-010 | P1 | Integration | ตัวบ่งชี้ sync status ของ Health note | Note status เป็น pending/syncing/synced/error | เปิดหน้า Detail | แสดง hourglass, spinner, cloud_done หรือ error icon ตามสถานะ |

### 7.10 โหมดออฟไลน์ การจัดเก็บในเครื่อง และการซิงก์

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-SYNC-001 | P0 | Integration | บันทึก session ลง local | Valid SessionModel | Call SessionProvider.saveSession | Session ถูกจัดเก็บใน repository และถูกเพิ่มไว้ด้านบนสุดของ provider list |
| TC-SYNC-002 | P0 | Integration | trigger auto sync หลังบันทึก local | Online | Save session | SyncService.notifyDataChanged trigger debounced sync |
| TC-SYNC-003 | P0 | Integration | ยกเลิก sync เมื่อ offline | Network offline และมี pending session | Trigger sync | Sync abort อย่างปลอดภัย และ session ยังคง pending |
| TC-SYNC-004 | P0 | Integration, Negative | JWT หายระหว่าง upload | Online แต่ไม่มี token | Process sync session | Session status กลายเป็น error พร้อม auth error และแอปไม่ crash |
| TC-SYNC-005 | P0 | Integration, Negative | validation ล้มเหลวเพราะ ECG samples หาย | Pending session totalSamples > 0 แต่ ecgSamples ว่าง | Sync session | Sync ล้มเหลวพร้อม validation error และ status error |
| TC-SYNC-006 | P0 | Integration, Negative | sampling rate ไม่ถูกต้อง | Pending session samplingRate <= 0 | Sync session | Sync ล้มเหลวและ status กลายเป็น error |
| TC-SYNC-007 | P0 | Integration | session sync สำเร็จ | Online, token ถูกต้อง และ upload ได้ 200/201 | Trigger sync | Session status อัปเดตเป็น syncing แล้ว synced, syncError เป็น null และ lastSyncAt ถูกตั้งค่า |
| TC-SYNC-008 | P1 | Integration | API upload ล้มเหลว | Backend ส่ง 400/500 | Trigger sync | Session status กลายเป็น error และ syncError เก็บเหตุผลที่ล้มเหลว |
| TC-SYNC-009 | P1 | Reliability | ป้องกันการ sync session เดิมซ้ำ | syncSessionById ถูกเรียกสองครั้งอย่างรวดเร็ว | Trigger สองครั้ง | ครั้งที่สองถูกข้ามขณะที่ session id นั้นกำลัง syncing |
| TC-SYNC-010 | P1 | Reliability | global sync guard | triggerSync ถูกเรียกระหว่างกำลัง syncing | Trigger สองครั้ง | global sync ครั้งที่สองถูกข้าม |
| TC-SYNC-011 | P1 | Integration | กลับมา online แล้ว trigger sync | Network offline และมี pending data | เปลี่ยน NetworkService เป็น online | SyncService trigger global sync |
| TC-SYNC-012 | P1 | Integration | sync pending health note | Note pending และ firebaseUid ถูกต้อง | Trigger sync | Firestore note ถูก set พร้อม content และ isDeleted false; note status กลายเป็น synced |
| TC-SYNC-013 | P1 | Integration | sync health note ที่ถูกลบ | Note isDeleted true | Trigger sync | Firestore note ถูก mark isDeleted true และ local note status เป็น synced |
| TC-SYNC-014 | P1 | Integration, Negative | health note sync error | Firestore write ล้มเหลว | Trigger sync | Note status กลายเป็น error และ UI ได้รับการแจ้งเตือน |
| TC-SYNC-015 | P1 | Data Integrity | การอัปเดต sync status ไม่ลบ ECG samples | Session มี raw samples และ status pending | Update sync status | Raw ECG samples ยังคงใช้งานได้หลังอัปเดต status |

### 7.11 การอัปโหลดและวิเคราะห์ ECG ด้วย AI

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-AI-001 | P0 | Integration | Upload และ analyze สำเร็จ | Valid SessionUploadRequest, backend upload สำเร็จ และ analysis completed | Call EcgProvider.uploadAndAnalyze | State เปลี่ยน idle -> uploading -> processing -> completed; currentSessionId และ analysisResult ถูกตั้งค่า |
| TC-AI-002 | P1 | Widget | สถานะ uploading บน Processing screen | Provider state เป็น uploading | เปิด ProcessingScreen | ข้อความแสดง `Uploading ECG securely...` |
| TC-AI-003 | P1 | Widget | สถานะ processing บน Processing screen | Provider state เป็น processing | เปิด ProcessingScreen | ข้อความแสดง `AI is analyzing your ECG...` |
| TC-AI-004 | P0 | E2E | นำทางเมื่อ processing completed | Provider กลายเป็น completed พร้อมผลลัพธ์ | สังเกตแอป | local session AI label/confidence ถูกอัปเดตเมื่อพบ session แล้วนำทางไป ResultScreen |
| TC-AI-005 | P0 | E2E, Negative | นำทางเมื่อ processing failed | Provider กลายเป็น failed | สังเกตแอป | Snackbar แสดง error และแอปกลับไปหน้า Monitoring |
| TC-AI-006 | P1 | Integration | polling analysis ดำเนินต่อเมื่อเจอ 404 ชั่วคราว | Upload ส่ง session id กลับมา, analysis call แรกเป็น 404 แล้ว completed | Call pollAnalysis | 404 ถูกละเว้นระหว่าง polling และสุดท้ายคืน completed result |
| TC-AI-007 | P1 | Integration, Negative | analysis server ส่ง failed status | Analysis response status `failed` | Call uploadAndAnalyze | Provider state กลายเป็น failed พร้อมข้อความ server analysis failure |
| TC-AI-008 | P1 | Integration, Negative | polling timeout | Analysis ไม่ completed จนครบ max attempts | Call pollAnalysis | Throws ApiException 408; provider message `Analysis took too long...` |
| TC-AI-009 | P1 | Integration, Negative | ECG data ไม่ถูกต้อง API 400 | Backend ส่ง 400 | Call uploadAndAnalyze | Provider state failed; message `Invalid ECG data detected...` |
| TC-AI-010 | P1 | Integration, Negative | ข้อมูลไม่ครบ API 422 | Backend ส่ง 422 | Call uploadAndAnalyze | Provider state failed; message `Incomplete data. Please check your connection and recording device.` |
| TC-AI-011 | P1 | Integration, Negative | ไม่พบ session API 404 | Backend ส่ง 404 ต่อเนื่องหลัง upload | Call uploadAndAnalyze | Provider state failed หรือ timeout ตาม polling; ผู้ใช้ได้รับ error ที่ปลอดภัย |
| TC-AI-012 | P1 | Integration, Negative | Server error API 500 | Backend ส่ง 500 | Call uploadAndAnalyze | Provider state failed; message `Server error during analysis. Our team has been notified.` |
| TC-AI-013 | P1 | Integration | Retry หลัง analysis ล้มเหลว | Provider มี lastRequest และ state failed | Call retry | Request เดิมถูก upload/analyze อีกครั้ง |
| TC-AI-014 | P2 | Integration, Negative | Retry โดยไม่มี last request | Provider reset และไม่มี lastRequest | Call retry | Provider state failed พร้อมข้อความ `No previous session found to retry.` |
| TC-AI-015 | P1 | Widget | แสดงผล Normal | analysis label `Normal`, confidence 0.95 | เปิด ResultScreen | แสดง Normal, confidence 95.0%, สีความเสี่ยงแบบ normal, reasoning และ recommendation |
| TC-AI-016 | P1 | Widget | แสดงผล Abnormal | analysis label ไม่ใช่ Normal/Unknown | เปิด ResultScreen | แสดง warning styling, risk chip, reasoning และ recommendation |
| TC-AI-017 | P1 | Widget | แสดงผล Safety refusal | label `Unknown` | เปิด ResultScreen | แสดง `Analysis Refused`, `Deterministic Safety Gate Active`, `SAFETY SHIELD ACTIVE` และไม่แสดง confidence |
| TC-AI-018 | P1 | Widget | Action บันทึก ECG ใหม่ | ResultScreen มี result | แตะ `Record New ECG` | Provider reset และนำทางไป Monitoring |
| TC-AI-019 | P1 | Widget | Action กลับหน้าเมนูหลัก | ResultScreen มี result | แตะ `Back to Main Menu` | Provider reset และกลับ route ก่อนหน้าหรือ Home |

### 7.12 หน้าจออัปโหลดสำหรับการเก็บข้อมูล ECG ทางคลินิก

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-UP-001 | P1 | Widget | หน้าจอ acquisition เมื่อยังไม่เชื่อมต่อ | ไม่มีอุปกรณ์เชื่อมต่อ | เปิด UploadScreen | แสดง `No Sensor Connected` และปุ่ม `Connect ECG Sensor` |
| TC-UP-002 | P1 | E2E | ปุ่ม connect sensor | UploadScreen อยู่สถานะ disconnected | แตะ `Connect ECG Sensor` | BluetoothScreen เปิดขึ้น |
| TC-UP-003 | P1 | Manual HW | เริ่ม real ECG stream อัตโนมัติเมื่อเชื่อมต่อ | BluetoothProvider connected | เปิด UploadScreen | เรียก native startECG(125), waveform เริ่มทำงาน และ streaming เป็น true |
| TC-UP-004 | P1 | Widget | SQI gating ต่ำกว่า threshold | rollingSqiScore < 0.60 | ตรวจสอบปุ่ม start | `Start 5-Minute Acquisition` ถูก disable และ helper แจ้งให้ keep still |
| TC-UP-005 | P1 | Widget | SQI gating ผ่านเงื่อนไข | rollingSqiScore >= 0.60 | ตรวจสอบปุ่ม start | ปุ่ม start ใช้งานได้ และ helper แจ้งว่าสัญญาณ stable |
| TC-UP-006 | P1 | Widget | bypass test recording | เชื่อมต่อแล้ว แต่ SQI ต่ำ | แตะ `Bypass Gating & Record (For Testing)` | Recording เริ่มขึ้นแม้ SQI ต่ำ |
| TC-UP-007 | P1 | E2E | progress ระหว่าง recording | recording ทำงานอยู่ | Stream ECG samples | progress bar, elapsed, remaining และเปอร์เซ็นต์อัปเดตตามจำนวน samples ที่เก็บได้ |
| TC-UP-008 | P1 | Widget | ซ่อน Stop & Save ก่อนครบ 10 วินาที | Recording elapsed < 10s | ตรวจสอบปุ่ม | แสดงเฉพาะ Cancel Session; Stop & Save ถูกซ่อน |
| TC-UP-009 | P0 | E2E | Stop & Save หลังครบ 10 วินาที | Recording elapsed >= 10s | แตะ Stop & Save | Finalize data, คำนวณ SQI, นำทางไป Processing และเรียก uploadAndAnalyze |
| TC-UP-010 | P1 | E2E | Auto-save เมื่อครบ 5 นาที | Samples ถึง 37,500 ที่ 125 Hz | บันทึกต่อไป | Recording finalize อัตโนมัติและเริ่ม analysis |
| TC-UP-011 | P1 | Widget | Cancel recording | recording ทำงานอยู่ | แตะ Cancel Session | Recording หยุดและ buffer ถูกล้าง |
| TC-UP-012 | P1 | Widget | กดย้อนกลับระหว่าง recording | recording ทำงานอยู่ | กด back | Dialog `Cancel Session?`; Continue ยังคง recording, Cancel ยกเลิกและออก |
| TC-UP-013 | P1 | Integration | ข้อมูล upload สั้นถูก padding | Final upload data < 1250 samples | Finish recording ผ่าน test hook | Data ถูก padding ให้มีอย่างน้อย 1250 samples ก่อน upload |
| TC-UP-014 | P1 | Reliability | dispose แล้วหยุด ECG | streaming ทำงานอยู่ | ออกจาก UploadScreen | listener ถูกยกเลิกและเรียก native stopECG |

### 7.13 สิทธิ์การแชร์ข้อมูล

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-SHARE-001 | P1 | Integration | โหลด active permissions | Token ถูกต้อง และ backend ส่ง list กลับมา | เปิด SharingScreen | แสดง loading indicator แล้วแสดง active permission list |
| TC-SHARE-002 | P1 | Widget | permission list ว่าง | Backend ส่ง empty list | เปิด SharingScreen | แสดง `Not shared with anyone yet` และ guidance text |
| TC-SHARE-003 | P1 | Widget, Negative | Grant access โดยไม่กรอก identity | อยู่ที่ SharingScreen | แตะ GRANT ACCESS โดยไม่กรอกข้อมูล | ช่องข้อมูลแสดง `Please enter registered email or phone` |
| TC-SHARE-004 | P0 | Integration | Grant doctor ด้วย email | Identity เป็น doctor email และ permission clinical_monitoring | Submit grant | API payload ใช้ email และ clinical_monitoring; snackbar success; list reload |
| TC-SHARE-005 | P0 | Integration | Grant caregiver ด้วย phone | Identity เป็น caregiver phone และ permission personal_care | Submit grant | API payload ใช้ phone และ personal_care; snackbar success; list reload |
| TC-SHARE-006 | P1 | Integration, Negative | Grant permission ล้มเหลว | Backend ส่ง false/error | Submit grant | Snackbar `Failed to grant access. Please check the email/phone number.` หรือ `Error: <e>` |
| TC-SHARE-007 | P1 | Widget | styling ของ permission card ตาม role | List มี doctor และ caregiver permissions | เปิดหน้าจอ | Doctor ใช้ hospital icon/Clinical Monitoring; caregiver ใช้ home icon/Personal Care |
| TC-SHARE-008 | P1 | Widget | ยกเลิก revoke | มี permission อยู่แล้ว | แตะ delete แล้วเลือก Cancel | Permission ยังคงอยู่ |
| TC-SHARE-009 | P0 | Integration | Revoke สำเร็จ | มี permission อยู่แล้ว | แตะ delete แล้วเลือก Revoke | API ถูกเรียก, snackbar แสดง `Revoked access from <name>` และ list reload |
| TC-SHARE-010 | P1 | Integration, Negative | Revoke ล้มเหลว | Backend ส่ง false/error | ยืนยัน revoke | Snackbar `Failed to revoke access.` หรือ error และ loading state ถูกล้าง |
| TC-SHARE-011 | P1 | Security | โหลด permission โดยไม่มี JWT | Token หาย | เปิด SharingScreen | getPermissions คืน empty อย่างปลอดภัย และแอปไม่ crash |

### 7.14 การตั้งค่าและการออกจากระบบ

| ID | ความสำคัญ | ประเภท | สถานการณ์ทดสอบ | เงื่อนไขก่อนทดสอบ / ข้อมูล | ขั้นตอน | ผลลัพธ์ที่คาดหวัง |
| --- | --- | --- | --- | --- | --- | --- |
| TC-SET-001 | P1 | Widget | Profile card แสดง current user | เข้าสู่ระบบแล้ว | เปิด Settings | แสดงชื่อและอายุของ current user |
| TC-SET-002 | P1 | Widget | ค่า default profile เมื่อไม่มี user | ไม่มี currentUser | เปิด Settings | แสดง `User` และ age `--` โดยไม่ crash |
| TC-SET-003 | P1 | Widget | Device info เมื่อ disconnected | ไม่มี connectedDevice | เปิด Settings | แสดง Device `Not connected`, Status `Disconnected` และ helper text |
| TC-SET-004 | P1 | Widget | Device info เมื่อ connected | Provider connected | เปิด Settings | แสดงชื่ออุปกรณ์, Status `Connected` และ sampling rate |
| TC-SET-005 | P1 | E2E | นำทางไป Manage Sharing | อยู่ที่ Settings | แตะ Manage Sharing | SharingScreen เปิดขึ้น |
| TC-SET-006 | P2 | Widget | About dialog | อยู่ที่ Settings | แตะ About App | Dialog แสดง SmartHeart Care, version 1.1.0 และ legalese |
| TC-SET-007 | P0 | Security, E2E | Logout จาก Settings | เข้าสู่ระบบแล้วและเชื่อมต่ออุปกรณ์อยู่ | แตะ LOGOUT | Auth token ถูกล้าง, currentUser เป็น null, เรียก Bluetooth disconnect และล้าง navigation stack กลับไปหน้า Login |

## 8. Non-Functional Test Cases

### 8.1 Security and Privacy

| ID | Priority | Type | Scenario | Preconditions / Data | Steps | Expected Result |
| --- | --- | --- | --- | --- | --- | --- |
| TC-SEC-001 | P0 | Security | Protected API includes Authorization header | Token exists | Call ApiClient/CloudApiService protected endpoint | Request includes `Authorization: Bearer <token>`. |
| TC-SEC-002 | P0 | Security | Protected API without token fails safely | No token | Attempt upload/fetch | App shows/records safe error; no unauthorized data is uploaded. |
| TC-SEC-003 | P0 | Security | Logout removes JWT | Logged in | Logout | SharedPreferences no longer has `smartheart_jwt_token`. |
| TC-SEC-004 | P0 | Security | User can only load own local sessions | Two users with sessions | Login as user A and open History | Only user A sessions are shown. |
| TC-SEC-005 | P0 | Security | Sharing grant requires registered identity | Unregistered email/phone | Grant permission | Permission is not granted and user sees failure feedback. |
| TC-SEC-006 | P1 | Security | Sensitive ECG data not logged in full by CloudApiService | Upload large session | Inspect logs | CloudApiService requestBody logging is false for massive ECG upload. |
| TC-SEC-007 | P1 | Security | Password never displayed after entry | Login/Register | Enter password | UI obscures password and no plain password appears in logs. |

### 8.2 Performance and Reliability

| ID | Priority | Type | Scenario | Preconditions / Data | Steps | Expected Result |
| --- | --- | --- | --- | --- | --- | --- |
| TC-PERF-001 | P0 | Performance | 5-minute recording memory stability | Real or simulated 37,500 samples | Record 5 minutes | App remains responsive, no crash, no major memory growth beyond expected sample buffer. |
| TC-PERF-002 | P1 | Performance | History list with many sessions | 100+ sessions | Open History and scroll | List remains smooth and responsive. |
| TC-PERF-003 | P1 | Performance | Session detail ECG playback with large samples | 5-minute session | Open playback, drag slider, play/pause | UI remains responsive; playback loops safely. |
| TC-PERF-004 | P1 | Reliability | Rapid monitor start/pause | Device connected | Tap start/pause repeatedly | No duplicate stream subscriptions; state remains consistent. |
| TC-PERF-005 | P1 | Reliability | Rapid sync retry taps | Pending/error session | Tap retry repeatedly | Duplicate sync guard prevents concurrent sync of same session. |
| TC-PERF-006 | P1 | Reliability | Backend slow response timeout | Backend delays beyond configured timeouts | Login/upload/fetch | User receives timeout/network error; app does not freeze. |
| TC-PERF-007 | P1 | Reliability | App background during recording | Recording active | Background app briefly, resume | Expected behavior is defined and verified: recording continues or stops safely without corrupting partial data. |
| TC-PERF-008 | P1 | Reliability | App killed after offline save | Offline saved pending session | Force close and relaunch | Pending session remains in History and can sync when online. |

### 8.3 Accessibility and Usability

| ID | Priority | Type | Scenario | Preconditions / Data | Steps | Expected Result |
| --- | --- | --- | --- | --- | --- | --- |
| TC-UX-001 | P1 | Accessibility | Large touch targets | All main screens | Inspect buttons/cards | Primary actions are easy to tap and not crowded. |
| TC-UX-002 | P1 | Accessibility | Text readability | Login/Home/Monitoring/History/Detail | Inspect on small and large screens | Text wraps or fits without clipping; important values remain readable. |
| TC-UX-003 | P1 | Accessibility | Color is not sole indicator | History/Detail/Sync/Signal | Inspect status displays | Status also uses text/icons, not only color. |
| TC-UX-004 | P2 | Usability | Elderly-friendly flow to record ECG | Logged in, device available | Complete connect -> monitor -> record -> history | Flow is discoverable with clear labels and feedback. |
| TC-UX-005 | P2 | Usability | Error messages are actionable | Trigger validation, offline, BT off, API fail | Observe messages | Messages explain what user should do next. |
| TC-UX-006 | P2 | Usability | No hidden blocking loading states | Trigger sharing load, history load, AI processing | Observe screen | Loading indicators appear and controls are disabled where needed. |

## 9. Smoke Test Suite

Run this suite before every demo/build submission.

| ID | Priority | Scenario | Steps | Expected Result |
| --- | --- | --- | --- | --- |
| SMOKE-001 | P0 | Launch app | Open app | Login screen appears, no crash. |
| SMOKE-002 | P0 | Login | Login with valid account | Home appears. |
| SMOKE-003 | P0 | Connect BLE | Scan and connect Movesense | Monitoring opens with connected device. |
| SMOKE-004 | P0 | Start monitoring | Tap START MONITOR | Live ECG/HR area active. |
| SMOKE-005 | P0 | Record valid session offline | Turn network offline, record >10s, stop | Session saved locally and visible in History. |
| SMOKE-006 | P0 | Sync pending session | Turn network online, retry/upload | Session status becomes synced or clear error shown. |
| SMOKE-007 | P1 | Open session detail | Tap latest session | Detail and ECG playback appear. |
| SMOKE-008 | P1 | Add health note | Add note to good session | Note saved and displayed. |
| SMOKE-009 | P1 | Sharing screen | Open Settings -> Manage Sharing | Screen loads without crash. |
| SMOKE-010 | P0 | Logout | Tap logout | Returned to Login and token cleared. |

## 10. Regression Checklist by Change Area

| Change Area | Must Run |
| --- | --- |
| Auth or User model | TC-AUTH-001 to TC-AUTH-010, TC-REG-001 to TC-REG-015, TC-SEC-001 to TC-SEC-004 |
| Bluetooth native bridge | TC-BT-001 to TC-BT-011, TC-MON-020 to TC-MON-024 |
| Monitoring/Recording UI | TC-MON-001 to TC-MON-024, TC-SIG-010 |
| SQI/ECG quality model | TC-SIG-001 to TC-SIG-010, TC-MON-005 to TC-MON-018 |
| Session persistence | TC-HIS-001 to TC-HIS-012, TC-DET-001 to TC-DET-011, TC-SYNC-001, TC-SYNC-015 |
| Sync service/API | TC-SYNC-001 to TC-SYNC-015, TC-AI-001 to TC-AI-014 |
| AI result UI | TC-AI-015 to TC-AI-019, TC-HIS-008, TC-HIS-009 |
| Health notes | TC-NOTE-001 to TC-NOTE-010, TC-SYNC-012 to TC-SYNC-014 |
| Sharing permissions | TC-SHARE-001 to TC-SHARE-011, TC-SEC-005 |
| UI theme/responsive changes | TC-APP-005, TC-UX-001 to TC-UX-006 |

## 11. Recommended Automation Plan

| Automation Level | Recommended Cases |
| --- | --- |
| Unit tests | User.hashPassword, User.generateFirebaseUid, SessionModel serialization/copyWith, SignalProcessing.calculateHRV, MobileSqiService with mocked model, EcgProvider state transitions, MonitoringProvider, BluetoothProvider |
| Widget tests | Login validation, Register validation, Home locked/unlocked ECG card, History empty/error/list states, Session Detail display, ResultScreen normal/unknown/abnormal, Settings device states |
| Integration tests | AuthProvider with fake repository/API, SessionProvider load/save/update, SyncService with fake CloudApiService, EcgRepository polling, CloudApiService permission payloads |
| Manual hardware tests | Bluetooth permissions, adapter off, Movesense scan filtering, native connect/disconnect, live ECG stream, disconnect during monitoring/recording |
| E2E tests | Register/login -> connect -> monitor -> record -> save -> history -> detail -> note -> sync -> logout |

## 12. Defect Reporting Template

Use this structure for each failed test.

```text
Defect ID:
Related Test Case:
Title:
Priority / Severity:
Environment:
Build Version:
Preconditions:
Steps to Reproduce:
Actual Result:
Expected Result:
Evidence:
Logs:
Workaround:
Owner:
Status:
```

## 13. Test Execution Summary Template

```text
Test Cycle:
Build Version:
Tester:
Date:
Environment:

Total Test Cases:
Passed:
Failed:
Blocked:
Not Run:

P0 Failed:
P1 Failed:

Release Recommendation:
Known Risks:
Sign-off:
```
