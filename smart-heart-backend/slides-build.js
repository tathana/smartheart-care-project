const pptxgen = require("pptxgenjs");

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";           // 13.333 x 7.5
pres.author = "SmartHeart Care";
pres.title = "SmartHeart Care — Backend (สไลด์เพิ่มเติม)";

// ─── palette (sampled from the original deck) ───
const C = {
  blue:      "2562EB",
  blueSoft:  "E8EFFD",
  dark:      "0E1729",   // title text
  codeBg:    "0E1B2E",   // dark code block
  codeText:  "D5DEEB",
  codeMute:  "6A7993",
  codeGreen: "8CD3A6",
  codeBlue:  "7FA9F5",
  card:      "F1F5F9",
  cardAlt:   "F7FAFB",
  gray:      "64738B",
  capt:      "334054",
  green:     "16A24A",
  red:       "DB2525",
  amber:     "C2760B",
  amberBg:   "FDF6E7",
  white:     "FFFFFF",
  line:      "DDE3EC",
};

const F = { th: "Leelawadee UI", mono: "Consolas" };

// ─── geometry ───
const G = {
  L: 0.59, R: 12.74, W: 12.15,
  colW: 5.87, col2X: 6.87,
  bodyTop: 1.87, bodyBot: 6.42,
};

// ─── shared chrome ───
function chrome(slide, part, title, subtitle, caption) {
  slide.background = { color: C.white };

  slide.addText("S M A R T H E A R T   C A R E   ·   F i n a l   P r o j e c t", {
    x: G.L, y: 0.30, w: 8, h: 0.3, margin: 0,
    fontFace: F.th, fontSize: 11, bold: true, color: C.blue, charSpacing: 1,
  });

  slide.addText(
    [
      { text: part, options: { color: C.blue, bold: true } },
      { text: "   " + title, options: { color: C.dark, bold: true } },
    ],
    { x: G.L, y: 0.66, w: G.W, h: 0.6, margin: 0, fontFace: F.th, fontSize: 26, valign: "middle" }
  );

  slide.addText(subtitle, {
    x: G.L, y: 1.40, w: G.W, h: 0.34, margin: 0,
    fontFace: F.th, fontSize: 13, color: C.gray, valign: "middle",
  });

  slide.addText(caption, {
    x: G.L, y: 6.80, w: G.W, h: 0.42, margin: 0,
    fontFace: F.th, fontSize: 12.5, bold: true, color: C.capt, align: "center", valign: "middle",
  });
}

function panel(slide, x, y, w, h, fill) {
  slide.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.06, fill: { color: fill }, line: { type: "none" },
  });
}

function arrowDown(slide, cx, y, h, color) {
  slide.addShape(pres.ShapeType.line, {
    x: cx, y, w: 0, h,
    line: { color: color || C.line, width: 1.75, endArrowType: "triangle" },
  });
}

function arrowRight(slide, x, cy, w) {
  slide.addShape(pres.ShapeType.line, {
    x, y: cy, w, h: 0,
    line: { color: C.blue, width: 1.75, endArrowType: "triangle" },
  });
}

// ══════════════════════════════════════════════════════════════
// SLIDE 0 — PART 5.5  Authentication & Authorization (ฉบับแก้)
// ใช้แทนหน้า 43 เดิม ที่โชว์ RoleChecker ซึ่งเป็นโค้ดตาย (ไม่ถูกเรียกใช้)
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  chrome(
    s,
    "PART 5.5",
    "Authentication & Authorization (JWT + RBAC)",
    "ระบบยืนยันตัวตนด้วย JSON Web Token (JWT) และควบคุมสิทธิ์การเข้าถึงตามบทบาทของผู้ใช้งาน (RBAC)",
    "ความปลอดภัยระดับ Production — เข้ารหัสรหัสผ่าน ยืนยันตัวตนด้วย JWT และควบคุมสิทธิ์ตามบทบาท"
  );

  // ── left: dark code block ──
  panel(s, G.L, G.bodyTop, G.colW, 4.60, C.codeBg);
  s.addText("services/security.py", {
    x: G.L + 0.28, y: G.bodyTop + 0.16, w: 4, h: 0.26, margin: 0,
    fontFace: F.mono, fontSize: 12, color: C.codeMute,
  });

  const M = C.codeMute, TX = C.codeText, KW = C.codeBlue, ST = C.codeGreen, NUM = "F2B84B";
  const code = [
    [{ t: "# JWT signing — HS256, อายุ 24 ชม.", c: M, th: true }],
    [{ t: "def ", c: KW }, { t: "create_access_token", c: TX }, { t: "(data: dict) -> str:", c: M }],
    [{ t: "    to_encode = data.copy()", c: TX }],
    [{ t: "    to_encode.update({", c: TX }, { t: '"exp"', c: ST }, { t: ": utcnow()+timedelta(", c: M }],
    [{ t: "                      minutes=", c: M }, { t: "1440", c: NUM }, { t: ")})", c: M }],
    [{ t: "    return ", c: KW }, { t: "jwt.encode(to_encode, SECRET_KEY,", c: TX }],
    [{ t: "                      algorithm=", c: M }, { t: '"HS256"', c: ST }, { t: ")", c: M }],
    [{ t: "", c: M }],
    [{ t: "# ตรวจ 5 ด่านทุกคำขอ ก่อนเข้าถึงข้อมูลใด ๆ", c: M, th: true }],
    [{ t: "def ", c: KW }, { t: "get_current_user", c: TX }, { t: "(token, db):", c: M }],
    [{ t: "    if not ", c: KW }, { t: "token:            ", c: TX }, { t: "raise", c: NUM }, { t: "  # 1", c: M }],
    [{ t: "    payload = jwt.decode(token, SECRET_KEY)", c: TX }],
    [{ t: "    if ", c: KW }, { t: 'payload["sub"] is None: ', c: TX }, { t: "raise", c: NUM }, { t: "  # 2", c: M }],
    [{ t: "    # JWTError → ลายเซ็นผิด / หมดอายุ", c: M, th: true }, { t: "        # 3,4", c: M }],
    [{ t: "    user = db.query(User).filter(...).first()", c: TX }],
    [{ t: "    if ", c: KW }, { t: "user is None:      ", c: TX }, { t: "raise", c: NUM }, { t: "  # 5", c: M }],
    [{ t: "    return ", c: KW }, { t: "user", c: TX }],
  ];
  code.forEach((line, i) => {
    s.addText(
      line.map((r) => ({ text: r.t, options: { color: r.c, fontFace: r.th ? F.th : F.mono } })),
      { x: G.L + 0.28, y: G.bodyTop + 0.56 + i * 0.235, w: G.colW - 0.44, h: 0.235, margin: 0, fontSize: 10 }
    );
  });

  // ── right: JWT anatomy ──
  panel(s, G.col2X, G.bodyTop, G.colW, 1.73, C.cardAlt);
  s.addText("โครงสร้าง JWT — 3 ส่วนคั่นด้วยจุด", {
    x: G.col2X + 0.22, y: G.bodyTop + 0.11, w: G.colW - 0.44, h: 0.24, margin: 0,
    fontFace: F.th, fontSize: 12.5, bold: true, color: C.dark,
  });

  const seg = [
    ["eyJhbGci…", "Header", "อัลกอริทึม HS256", "2562EB"],
    ["eyJzdWIi…", "Payload", "user_id และเวลาหมดอายุ", "16A24A"],
    ["4pcPyMD…", "Signature", "ตรวจสอบด้วย SECRET_KEY", "C2760B"],
  ];
  const sw = 1.71, sg = 0.15;
  seg.forEach(([raw, name, desc, col], i) => {
    const x = G.col2X + 0.22 + i * (sw + sg);
    s.addShape(pres.ShapeType.roundRect, {
      x, y: 2.30, w: sw, h: 0.32, rectRadius: 0.05,
      fill: { color: C.white }, line: { color: col, width: 1.25 },
    });
    s.addText(raw, {
      x, y: 2.30, w: sw, h: 0.32, margin: 0,
      fontFace: F.mono, fontSize: 10, color: col, align: "center", valign: "middle",
    });
    s.addText([
      { text: name, options: { bold: true, color: col, fontSize: 10.5, breakLine: true } },
      { text: desc, options: { color: C.gray, fontSize: 9.5 } },
    ], { x, y: 2.66, w: sw, h: 0.44, margin: 0, fontFace: F.th, align: "center", valign: "top", lineSpacingMultiple: 1.15 });
    if (i < 2) {
      s.addText(".", {
        x: x + sw, y: 2.30, w: sg, h: 0.32, margin: 0,
        fontFace: F.mono, fontSize: 14, bold: true, color: C.gray, align: "center", valign: "middle",
      });
    }
  });
  s.addText([
    { text: "Payload ถอดอ่านได้ ", options: { color: C.dark, bold: true } },
    { text: "— ความปลอดภัยอยู่ที่ลายเซ็น ไม่ใช่การปกปิด จึงไม่ใส่ข้อมูลลับ", options: { color: C.gray } },
  ], { x: G.col2X + 0.22, y: 3.16, w: G.colW - 0.44, h: 0.3, margin: 0, fontFace: F.th, fontSize: 10.5, valign: "middle" });

  // ── right: four fact cards ──
  const cards = [
    ["บทบาทผู้ใช้งาน (User Roles)", "role_patient  ·  role_doctor  ·  role_caregiver", C.blue],
    ["การตรวจสอบคำขอ 5 เงื่อนไข (Request Validation)", "ไม่มี token · ไม่มี sub · ลายเซ็นผิด · หมดอายุ · ผู้ใช้ถูกลบ", C.blue],
    ["มาตรการรักษาความปลอดภัย (Security Measures)", "bcrypt hash · constant-time login ป้องกัน user enumeration", C.blue],
    ["การหยุดทำงานเมื่อค่าตั้งไม่ครบ (Fail-closed)", "production บังคับกำหนด JWT_SECRET มิฉะนั้นระบบจะไม่เริ่มทำงาน", C.red],
  ];
  cards.forEach(([t1, t2, col], i) => {
    const y = 3.74 + i * 0.69;
    panel(s, G.col2X, y, G.colW, 0.62, C.card);
    s.addText([
      { text: t1, options: { bold: true, color: col, fontSize: 12, breakLine: true } },
      { text: t2, options: { color: C.gray, fontSize: 10.5 } },
    ], { x: G.col2X + 0.22, y, w: G.colW - 0.44, h: 0.62, margin: 0, fontFace: F.th, valign: "middle", lineSpacingMultiple: 1.18 });
  });

  s.addNotes(
    "ระบบยืนยันตัวตนด้วย JWT แบบ HS256 อายุ 24 ชั่วโมงครับ รหัสผ่านเก็บเป็น bcrypt hash ไม่ได้เก็บรหัสจริง\n\n" +
    "ทางขวาบนคือโครงสร้างของ JWT ครับ มี 3 ส่วนคั่นด้วยจุด จุดที่คนมักเข้าใจผิดคือส่วน Payload ตรงกลาง ซึ่งเข้ารหัสแค่ Base64 ใครก็ถอดอ่านได้ ความปลอดภัยจริง ๆ อยู่ที่ลายเซ็นส่วนที่สาม ถ้าใครแก้ Payload ลายเซ็นจะไม่ตรงทันที เราจึงไม่ใส่ข้อมูลลับลงใน token ครับ\n\n" +
    "ส่วนล่างของโค้ดคือ get_current_user ซึ่งทุก endpoint ที่ต้องล็อกอินจะผ่านฟังก์ชันนี้ครับ มีการตรวจ 5 ด่าน คือไม่มี token, token ไม่มีข้อมูลผู้ใช้, ลายเซ็นผิด, หมดอายุ และผู้ใช้ถูกลบไปแล้ว\n\n" +
    "จุดที่ออกแบบไว้คือทุกด่านคืน error ข้อความเดียวกันหมดครับ เพราะถ้าแยกข้อความ ผู้โจมตีจะใช้ความต่างนั้นไล่หาว่าบัญชีไหนมีอยู่จริง เรียกว่า user enumeration\n\n" +
    "และด่านที่ 5 คือตรวจกับฐานข้อมูลทุกครั้ง ไม่ได้เชื่อ token อย่างเดียว ทำให้ถ้าผู้ใช้ถูกลบ token เก่าจะใช้ไม่ได้ทันที\n\n" +
    "ส่วน RBAC ระบบไม่ได้คุมแค่ระดับบทบาทครับ แต่คุมถึงระดับข้อมูล — หมอที่ล็อกอินแล้วยังดูข้อมูลผู้ป่วยไม่ได้ ถ้าผู้ป่วยยังไม่กด grant ให้ ซึ่งจะอธิบายในสไลด์ถัดไป\n\n" +
    "และบน production ระบบบังคับให้ตั้ง JWT_SECRET ถ้าไม่ตั้งจะไม่ยอมสตาร์ตเลย เพื่อไม่ให้เผลอใช้กุญแจสำรองที่อยู่ในซอร์สโค้ดครับ"
  );
}

// ══════════════════════════════════════════════════════════════
// SLIDE A — PART 5.8  AI Orchestration & Runtime Guards
// (เลี่ยงการซ้ำกับ PART 4.1 Hybrid AI Engine — ไม่เล่าสถาปัตยกรรมโมเดลซ้ำ)
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  chrome(
    s,
    "PART 5.8",
    "AI Orchestration — Backend ทำอะไรรอบ AI Engine",
    "Backend ควบคุมลำดับงาน ตรวจความถูกต้องก่อนและหลังเรียกโมเดล และบันทึกผลแบบธุรกรรมเดียว",
    "PART 4 คือสมองที่วินิจฉัย — PART 5 คือระบบที่ทำให้สมองนั้นทำงานได้จริงอย่างปลอดภัย ตรวจสอบได้ และกู้คืนได้เมื่อผิดพลาด"
  );

  // ── left: orchestration sequence ──
  s.addText([
    { text: "ลำดับการควบคุมงาน (Orchestration Sequence)", options: { fontFace: F.th, fontSize: 13.5, bold: true, color: C.dark } },
    { text: "   inference_service.py", options: { fontFace: F.mono, fontSize: 10, color: C.gray } },
  ], {
    x: G.L, y: G.bodyTop - 0.06, w: G.colW, h: 0.28, margin: 0, valign: "middle",
  });

  const seq = [
    ["1", "เปลี่ยนสถานะ → processing", "ProcessingStatusService", C.gray, C.cardAlt],
    ["2", "โหลดแบบจำลอง (Singleton)", "โหลดครั้งเดียวตลอดอายุการทำงานของเซิร์ฟเวอร์", C.gray, C.cardAlt],
    ["3", "อ่านไฟล์สัญญาณและตรวจสอบ checksum", "StorageService", C.gray, C.cardAlt],
    ["4", "เรียกใช้ AI Engine  ×30 หน้าต่าง", "สถาปัตยกรรมแบบจำลอง → PART 4", C.blue, C.blueSoft],
    ["5", "บันทึกผลในธุรกรรมเดียว (~825 แถว)", "window · beat · ai_analysis · session_result", C.gray, C.cardAlt],
    ["6", "เปลี่ยนสถานะ → completed / refused", "พร้อมบันทึก audit ครบทุกขั้นตอน", C.gray, C.cardAlt],
  ];
  seq.forEach(([n, t1, t2, col, bg], i) => {
    const y = 2.26 + i * 0.63;
    panel(s, G.L, y, G.colW, 0.54, bg);
    s.addText(n, {
      x: G.L + 0.16, y, w: 0.3, h: 0.54, margin: 0,
      fontFace: F.mono, fontSize: 12, bold: true, color: col === C.blue ? C.blue : C.gray,
      align: "center", valign: "middle",
    });
    s.addText([
      { text: t1, options: { bold: true, color: col === C.blue ? C.blue : C.dark, fontSize: 11.5, breakLine: true } },
      { text: t2, options: { color: C.gray, fontSize: 10 } },
    ], { x: G.L + 0.54, y, w: G.colW - 0.72, h: 0.54, margin: 0, fontFace: F.th, valign: "middle", lineSpacingMultiple: 1.15 });
    if (i < 5) arrowDown(s, G.L + 0.31, y + 0.54, 0.09);
  });

  // failure path
  panel(s, G.L, 6.10, G.colW, 0.4, "FDECEC");
  s.addText([
    { text: "หากเกิดข้อผิดพลาดในขั้นตอนใดก็ตาม  →  ", options: { color: C.dark } },
    { text: "ย้อนกลับธุรกรรมและตั้งสถานะ failed", options: { color: C.red, bold: true } },
  ], { x: G.L + 0.2, y: 6.10, w: G.colW - 0.4, h: 0.4, margin: 0, fontFace: F.th, fontSize: 11, valign: "middle" });

  // ── right: runtime guards ──
  s.addText("กลไกตรวจสอบขณะประมวลผล (Runtime Validation)", {
    x: G.col2X, y: G.bodyTop - 0.06, w: G.colW, h: 0.28, margin: 0,
    fontFace: F.th, fontSize: 13.5, bold: true, color: C.dark,
  });

  panel(s, G.col2X, 2.26, G.colW, 1.98, C.codeBg);
  s.addText("Tensor Contract — ตรวจสอบก่อนป้อนเข้าแบบจำลองทุกหน้าต่าง", {
    x: G.col2X + 0.26, y: 2.38, w: G.colW - 0.5, h: 0.24, margin: 0,
    fontFace: F.th, fontSize: 11, color: C.codeMute,
  });
  const guardCode = [
    [{ t: "if ", c: C.codeBlue }, { t: "window.shape != (1000,):", c: C.codeText }, { t: "      raise", c: "F2B84B" }],
    [{ t: "if ", c: C.codeBlue }, { t: "window.dtype != float32:", c: C.codeText }, { t: "      raise", c: "F2B84B" }],
    [{ t: "if not ", c: C.codeBlue }, { t: "isfinite(window).all():", c: C.codeText }, { t: "   raise", c: "F2B84B" }],
    [{ t: "if ", c: C.codeBlue }, { t: "abs(mean(window)) > 1e-5:", c: C.codeText }, { t: "     raise", c: "F2B84B" }],
    [{ t: "if not ", c: C.codeBlue }, { t: "isclose(std(window), 1.0):", c: C.codeText }, { t: " raise", c: "F2B84B" }],
  ];
  guardCode.forEach((line, i) => {
    s.addText(line.map((r) => ({ text: r.t, options: { color: r.c } })), {
      x: G.col2X + 0.26, y: 2.72 + i * 0.24, w: G.colW - 0.44, h: 0.24, margin: 0,
      fontFace: F.mono, fontSize: 10,
    });
  });
  s.addText("สองเงื่อนไขท้ายเป็นการยืนยันว่าขั้นตอนเตรียมสัญญาณทำงานถูกต้องจริง มิใช่การอนุมาน", {
    x: G.col2X + 0.26, y: 3.94, w: G.colW - 0.5, h: 0.24, margin: 0,
    fontFace: F.th, fontSize: 10.5, color: C.codeMute,
  });

  const guards = [
    ["การตรวจสอบไฟล์สัญญา (Contract Validation)", "ตรวจสอบเงื่อนไขของ preprocessing configuration 20 ข้อ ก่อนเริ่มใช้งาน"],
    ["การตรวจสอบที่มาของแบบจำลอง (Provenance)", "ยืนยันลำดับคลาสและ checkpoint manifest ให้ตรงกับที่ใช้ฝึกฝน"],
    ["การอนุมานแบบกำหนดผลได้ (Deterministic Inference)", "โหลดพารามิเตอร์ด้วย strict=True และเรียก eval() ปิด Dropout / BatchNorm"],
    ["การหยุดทำงานเมื่อทรัพยากรไม่ครบ (Fail-closed)", "หากไม่พบไฟล์น้ำหนักแบบจำลอง ระบบหยุดทำงาน ไม่สร้างค่าทดแทน"],
  ];
  guards.forEach(([t1, t2], i) => {
    const y = 4.38 + i * 0.55;
    panel(s, G.col2X, y, G.colW, 0.50, C.cardAlt);
    s.addShape(pres.ShapeType.ellipse, {
      x: G.col2X + 0.18, y: y + 0.16, w: 0.18, h: 0.18,
      fill: { color: C.blue }, line: { type: "none" },
    });
    s.addText([
      { text: t1, options: { bold: true, color: C.dark, fontSize: 11, breakLine: true } },
      { text: t2, options: { color: C.gray, fontSize: 10 } },
    ], { x: G.col2X + 0.48, y, w: G.colW - 0.66, h: 0.50, margin: 0, fontFace: F.th, valign: "middle", lineSpacingMultiple: 1.18 });
  });

  s.addNotes(
    "PART 4 ที่เพิ่งดูไปคือสถาปัตยกรรมของโมเดลครับ สไลด์นี้เล่าว่า backend ทำอะไรรอบ ๆ โมเดลนั้น เพื่อให้มันทำงานได้จริงในระบบที่มีผู้ป่วยใช้งาน\n\n" +
    "ทางซ้ายคือลำดับการควบคุมงานครับ backend เปลี่ยนสถานะเป็น processing โหลดโมเดลแบบ Singleton คือโหลดครั้งเดียวทั้งเซิร์ฟเวอร์ เพราะการโหลดใช้เวลาประมาณ 4 วินาที ถ้าโหลดใหม่ทุกเคสจะช้ามาก\n\n" +
    "ขั้นที่ 4 คือจุดที่เรียก AI Engine ที่เพื่อนผมนำเสนอไปครับ backend มองมันเป็นกล่องเดียว วิเคราะห์ทีละหน้าต่างจนครบ 30 หน้าต่าง\n\n" +
    "จากนั้นบันทึกผลทั้งหมดประมาณ 825 แถวในธุรกรรมเดียว คือทำทั้งหมดหรือไม่ทำเลย ไม่มีสภาพครึ่ง ๆ กลาง ๆ และถ้าเกิดข้อผิดพลาดที่ขั้นใดก็ตาม ระบบจะ rollback แล้วตั้งสถานะเป็น failed ไม่ค้างอยู่ที่ processing ครับ\n\n" +
    "ทางขวาคือด่านตรวจที่ backend บังคับใช้ครับ อันที่ผมอยากเน้นคือ Tensor Contract — ก่อนป้อนข้อมูลเข้าโมเดลทุกหน้าต่าง ระบบตรวจ 5 อย่าง สองข้อสุดท้ายคือตรวจว่าค่าเฉลี่ยเป็นศูนย์และส่วนเบี่ยงเบนเป็นหนึ่งจริงไหม\n\n" +
    "นั่นแปลว่าเราไม่ได้เชื่อว่าขั้น preprocessing ทำงานถูก แต่ตรวจซ้ำที่ปากทางเข้าโมเดล ถ้ามีใครแก้ pipeline แล้วลืม normalize ระบบจะจับได้ทันที แทนที่จะให้ผลที่ผิดออกไปเงียบ ๆ ครับ"
  );
}

// ══════════════════════════════════════════════════════════════
// SLIDE B — PART 5.9  Contract-Driven Traceability
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  chrome(
    s,
    "PART 5.9",
    "Contract-Driven Traceability — การตรวจสอบย้อนกลับ",
    "ระบบแยกค่าเกณฑ์ตัดสินออกจากซอร์สโค้ดเป็นไฟล์สัญญา (Contract Artifact) และบันทึกลายนิ้วมือดิจิทัลกำกับผลการวิเคราะห์ทุกเซสชัน",
    "การแยกเกณฑ์ตัดสินเป็นไฟล์สัญญาพร้อมลายนิ้วมือดิจิทัล ทำให้ผลการวิเคราะห์ทุกรายการตรวจสอบย้อนกลับถึงเกณฑ์ที่ใช้ตัดสินได้"
  );

  // ── left: principle (formal prose) ──
  s.addText("หลักการ (Principle)", {
    x: G.L, y: G.bodyTop - 0.06, w: G.colW, h: 0.28, margin: 0,
    fontFace: F.th, fontSize: 13.5, bold: true, color: C.dark,
  });

  const paras = [
    "การตรวจสอบย้อนกลับ (Traceability) เป็นข้อกำหนดพื้นฐานของซอฟต์แวร์ที่ใช้ในบริบททางการแพทย์ กล่าวคือ ผลการประเมินแต่ละรายการต้องระบุได้ว่าถูกตัดสินด้วยเกณฑ์รุ่นใด",
    "งานนี้จึงแยกค่าเกณฑ์ตัดสินทั้งหมดออกจากซอร์สโค้ด ไปจัดเก็บเป็นไฟล์สัญญา (Contract Artifact) รูปแบบ JSON แล้วคำนวณค่าแฮช SHA-256 ของไฟล์ บันทึกกำกับไว้กับผลการวิเคราะห์ทุกเซสชัน",
    "เนื่องจากค่าแฮชจะเปลี่ยนทั้งหมดเมื่อไฟล์ถูกแก้ไขแม้เพียงอักขระเดียว ระบบจึงระบุได้ว่าผลลัพธ์ในอดีตถูกประเมินด้วยเกณฑ์ชุดเดียวกับที่ใช้อยู่ในปัจจุบันหรือไม่",
    "ทั้งนี้ ระบบยังตรวจสอบความสอดคล้องเชิงความหมายของไฟล์สัญญาทุกครั้งที่โหลด หากพบการแก้ไขที่ขัดกับข้อตกลงที่กำหนดไว้ ระบบจะปฏิเสธการทำงานทันที (Fail-closed)",
  ];
  s.addText(
    paras.map((t, i) => ({
      text: t,
      options: i < paras.length - 1 ? { breakLine: true, paraSpaceAfter: 11 } : {},
    })),
    {
      x: G.L, y: 2.20, w: G.colW, h: 2.78, margin: 0,
      fontFace: F.th, fontSize: 11.5, color: C.capt, valign: "top", lineSpacingMultiple: 1.3,
    }
  );

  // ── left bottom: audit record ──
  panel(s, G.L, 5.32, G.colW, 1.10, C.codeBg);
  s.addText("บันทึกกำกับในตาราง session_results", {
    x: G.L + 0.26, y: 5.41, w: G.colW - 0.5, h: 0.20, margin: 0,
    fontFace: F.th, fontSize: 10, color: C.codeMute,
  });
  const rec = [
    [{ t: "safety_gate_version", c: C.codeText }, { t: "       = ", c: C.codeMute }, { t: '"phase2g-notebook17-v1.0.0"', c: C.codeGreen }],
    [{ t: "decision_contract_version", c: C.codeText }, { t: " = ", c: C.codeMute }, { t: '"smartheart-decision-v1.0.0"', c: C.codeGreen }],
    [{ t: "decision_artifact_sha256", c: "F2B84B" }, { t: "  = ", c: C.codeMute }, { t: '"d60deb3fa849f1e0…"', c: "F2B84B" }],
  ];
  rec.forEach((line, i) => {
    s.addText(line.map((r) => ({ text: r.t, options: { color: r.c } })), {
      x: G.L + 0.26, y: 5.66 + i * 0.23, w: G.colW - 0.44, h: 0.23, margin: 0,
      fontFace: F.mono, fontSize: 9.5,
    });
  });

  // ── right: contract artifacts table ──
  s.addText("ไฟล์สัญญาที่ระบบใช้และบันทึกกำกับ", {
    x: G.col2X, y: G.bodyTop - 0.06, w: G.colW, h: 0.28, margin: 0,
    fontFace: F.th, fontSize: 13.5, bold: true, color: C.dark,
  });

  const hdr = (t) => ({ text: t, options: { bold: true, color: C.white, fontSize: 11, fontFace: F.th, fill: { color: C.blue } } });
  const cell = (t, o) => ({ text: t, options: Object.assign({ fontSize: 10.5, color: C.dark, fontFace: F.mono }, o || {}) });
  s.addTable(
    [
      [hdr("ขั้นตอนที่ควบคุม"), hdr("เวอร์ชันสัญญา"), hdr("SHA-256")],
      [cell("การเตรียมสัญญาณ", { fontFace: F.th }), cell("smartheart-preprocessing-v1.0.0", { color: C.gray, fontSize: 9.5 }), cell("7d4748a6…", { bold: true })],
      [cell("ด่านความปลอดภัย", { fontFace: F.th }), cell("phase2g-notebook17-v1.0.0", { color: C.gray, fontSize: 9.5 }), cell("bed0bf04…", { bold: true })],
      [cell("การตัดสินผล", { fontFace: F.th }), cell("smartheart-decision-v1.0.0", { color: C.gray, fontSize: 9.5 }), cell("d60deb3f…", { bold: true })],
    ],
    {
      x: G.col2X, y: 2.24, w: G.colW,
      colW: [1.62, 2.90, 1.35],
      rowH: [0.36, 0.36, 0.36, 0.36],
      border: { type: "solid", color: C.line, pt: 0.5 },
      fill: { color: C.white },
      valign: "middle",
      margin: [0, 0.1, 0, 0.1],
    }
  );
  s.addText("เกณฑ์ของด่านความปลอดภัยเป็นชุดเดียวกับที่ตรวจสอบไว้ใน PART 4.8", {
    x: G.col2X, y: 3.72, w: G.colW, h: 0.24, margin: 0,
    fontFace: F.th, fontSize: 10.5, color: C.gray,
  });

  // ── right: chain of evidence ──
  s.addText("ห่วงโซ่การตรวจสอบย้อนกลับ (Chain of Evidence)", {
    x: G.col2X, y: 4.10, w: G.colW, h: 0.28, margin: 0,
    fontFace: F.th, fontSize: 13.5, bold: true, color: C.dark,
  });

  const chain = [
    ["1", "Notebook 17", "การทดลองที่กำหนดค่าเกณฑ์"],
    ["2", "safety_gate.json", "ไฟล์สัญญาที่เก็บค่าเกณฑ์"],
    ["3", "SHA-256", "ลายนิ้วมือของไฟล์ ณ เวลาที่ใช้"],
    ["4", "session_results", "บันทึกกำกับผลทุกเซสชัน"],
  ];
  chain.forEach(([n, t1, t2], i) => {
    const y = 4.48 + i * 0.50;
    panel(s, G.col2X, y, G.colW, 0.42, i === 3 ? C.blueSoft : C.cardAlt);
    s.addShape(pres.ShapeType.ellipse, {
      x: G.col2X + 0.16, y: y + 0.09, w: 0.24, h: 0.24,
      fill: { color: i === 3 ? C.blue : C.gray }, line: { type: "none" },
    });
    s.addText(n, {
      x: G.col2X + 0.16, y: y + 0.09, w: 0.24, h: 0.24, margin: 0,
      fontFace: F.mono, fontSize: 9, bold: true, color: C.white, align: "center", valign: "middle",
    });
    s.addText([
      { text: t1 + "   ", options: { bold: true, color: i === 3 ? C.blue : C.dark, fontSize: 11, fontFace: i === 3 ? F.th : F.mono } },
      { text: t2, options: { color: C.gray, fontSize: 10.5, fontFace: F.th } },
    ], { x: G.col2X + 0.5, y, w: G.colW - 0.68, h: 0.42, margin: 0, valign: "middle" });
    if (i < 3) arrowDown(s, G.col2X + 0.28, y + 0.42, 0.08);
  });

  s.addNotes(
    "สไลด์นี้อธิบายหลักการตรวจสอบย้อนกลับของระบบครับ\n\n" +
    "ในซอฟต์แวร์ทางการแพทย์ ผลการประเมินแต่ละรายการต้องระบุได้ว่าถูกตัดสินด้วยเกณฑ์รุ่นใด ซึ่งถ้าเราฝังค่าเกณฑ์ไว้ในซอร์สโค้ดโดยตรง เมื่อมีการแก้ค่าในภายหลัง เราจะไม่มีทางทราบว่าเคสเก่าถูกประเมินด้วยค่าอะไร\n\n" +
    "งานนี้จึงแยกค่าเกณฑ์ทั้งหมดออกมาเป็นไฟล์สัญญาในรูปแบบ JSON แล้วคำนวณค่าแฮช SHA-256 ของไฟล์ บันทึกกำกับไว้กับผลการวิเคราะห์ทุกเซสชัน อย่างที่เห็นในบล็อกด้านล่างซ้ายครับ\n\n" +
    "คุณสมบัติของ SHA-256 คือถ้าไฟล์ถูกแก้ไขแม้เพียงอักขระเดียว ค่าแฮชจะเปลี่ยนทั้งหมด ดังนั้นเมื่อต้องการตรวจสอบย้อนหลัง เราเทียบค่าแฮชที่บันทึกไว้กับไฟล์ปัจจุบันได้ทันทีว่าเป็นเกณฑ์ชุดเดียวกันหรือไม่\n\n" +
    "ตารางด้านขวาแสดงไฟล์สัญญาสามชุดที่ระบบใช้ควบคุม คือขั้นการเตรียมสัญญาณ ด่านความปลอดภัย และการตัดสินผล โดยเกณฑ์ของด่านความปลอดภัยเป็นชุดเดียวกับที่ตรวจสอบไว้ใน PART 4.8 ครับ\n\n" +
    "และนอกจากการบันทึกแล้ว ระบบยังตรวจสอบความสอดคล้องเชิงความหมายของไฟล์สัญญาทุกครั้งที่โหลด หากพบการแก้ไขที่ขัดกับข้อตกลง ระบบจะปฏิเสธการทำงานทันที แทนการประมวลผลต่อด้วยค่าที่ไม่ผ่านการตรวจสอบครับ"
  );
}

// ══════════════════════════════════════════════════════════════
// SLIDE C — PART 5.18  Data Flow
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  chrome(
    s,
    "PART 5.18",
    "Data Flow — ลำดับการไหลของข้อมูลทั้งระบบ",
    "ภาพรวมการทำงานของทุกองค์ประกอบที่นำเสนอมา ตั้งแต่รับสัญญาณจนแสดงผลแก่แพทย์",
    "รับข้อมูลก่อนแล้วจึงวิเคราะห์  ·  ผลการวิเคราะห์ต้องผ่านด่านความปลอดภัยก่อนเผยแพร่  ·  และถูกกรองตามบทบาทของผู้เรียกดู"
  );

  const cw = 3.82, cgap = (G.W - cw * 3) / 2;
  const cols = [
    {
      n: "1", title: "การรับข้อมูล", time: "< 1 วินาที", accent: C.blue,
      steps: [
        ["รับคำขออัปโหลด", "POST /v1/sessions จากแอปพลิเคชัน"],
        ["ตรวจสอบตัวตน (JWT)", "กำหนด user_id จาก token เสมอ"],
        ["จัดเก็บไฟล์สัญญาณ", "พร้อมคำนวณ checksum แบบ SHA-256"],
        ["บันทึกลงฐานข้อมูล 3 ตาราง", "ธุรกรรมแบบ atomic หากล้มเหลวจะลบไฟล์"],
        ["ตอบกลับทันที", "สถานะ uploaded"],
      ],
      foot: "ผู้ใช้งานไม่ต้องรอผลการวิเคราะห์",
    },
    {
      n: "2", title: "การประมวลผลเบื้องหลัง", time: "ไม่กี่วินาที", accent: C.amber,
      steps: [
        ["โหลดแบบจำลอง (Singleton)", "โหลดครั้งเดียวตลอดอายุเซิร์ฟเวอร์"],
        ["เตรียมสัญญาณ 8 ขั้นตอน", "ปรับเป็น 100 Hz และแบ่ง 30 หน้าต่าง"],
        ["วิเคราะห์รายหน้าต่าง (×30)", "ส่งต่อ AI Engine จาก PART 4"],
        ["ด่านความปลอดภัยเชิงคลินิก", "ประเมิน 4 เงื่อนไข → PASSED / REFUSED"],
        ["ตัดสินผลและบันทึก audit", "สถานะ completed หรือ refused"],
      ],
      foot: "บันทึกประมาณ 825 แถวต่อการวัดหนึ่งครั้ง",
    },
    {
      n: "3", title: "การให้บริการผลลัพธ์", time: "เมื่อแพทย์เรียกดู", accent: C.green,
      steps: [
        ["รับคำขอจาก Dashboard", "GET /v1/analysis/{id}"],
        ["ตรวจสอบสิทธิ์การเข้าถึง", "ผู้ป่วยต้องให้ความยินยอมก่อน"],
        ["ประกอบผลลัพธ์ 3 ระดับ", "session → window → beat"],
        ["ตรวจสอบไฟล์สัญญา", "ต้องตรงกับที่บันทึกขณะประมวลผล"],
        ["กรองข้อมูลตามบทบาทผู้ใช้", "ส่งผลลัพธ์ให้ Dashboard"],
      ],
      foot: "ข้อมูลชุดเดียวกัน แสดงผลต่างกันตามบทบาท",
    },
  ];

  cols.forEach((col, ci) => {
    const x = G.L + ci * (cw + cgap);

    // header
    panel(s, x, G.bodyTop - 0.04, cw, 0.6, col.accent);
    s.addShape(pres.ShapeType.ellipse, {
      x: x + 0.16, y: G.bodyTop + 0.09, w: 0.34, h: 0.34,
      fill: { color: C.white }, line: { type: "none" },
    });
    s.addText(col.n, {
      x: x + 0.16, y: G.bodyTop + 0.09, w: 0.34, h: 0.34, margin: 0,
      fontFace: F.th, fontSize: 13, bold: true, color: col.accent, align: "center", valign: "middle",
    });
    s.addText([
      { text: col.title + "   ", options: { bold: true, fontSize: 14 } },
      { text: col.time, options: { fontSize: 11, color: "DDE8FB" } },
    ], { x: x + 0.62, y: G.bodyTop - 0.04, w: cw - 0.78, h: 0.6, margin: 0, fontFace: F.th, color: C.white, valign: "middle" });

    // steps
    col.steps.forEach((st, si) => {
      const y = 2.62 + si * 0.72;
      panel(s, x, y, cw, 0.62, si === 3 && ci === 1 ? C.blueSoft : C.cardAlt);
      s.addText([
        { text: st[0], options: { bold: true, color: C.dark, fontSize: 11.5, breakLine: true } },
        { text: st[1], options: { color: C.gray, fontSize: 10 } },
      ], { x: x + 0.2, y, w: cw - 0.4, h: 0.62, margin: 0, fontFace: F.th, valign: "middle", lineSpacingMultiple: 1.15 });
      if (si < 4) arrowDown(s, x + cw / 2, y + 0.62, 0.1);
    });

    // footer
    s.addText(col.foot, {
      x, y: 6.28, w: cw, h: 0.3, margin: 0,
      fontFace: F.th, fontSize: 11.5, bold: true, color: col.accent, align: "center", valign: "middle",
    });
  });

  s.addNotes(
    "สไลด์นี้สรุปทุกอย่างที่นำเสนอมาครับ\n\n" +
    "คอลัมน์แรก — แอปส่งสัญญาณมา ระบบตรวจตัวตน เขียนไฟล์ บันทึกฐานข้อมูลแบบ atomic แล้วตอบกลับทันทีภายในไม่ถึงวินาที ผู้ใช้ไม่ต้องรอ AI\n\n" +
    "คอลัมน์ที่สอง — AI ทำงานเบื้องหลัง ล้างสัญญาณ หั่นเป็น 30 หน้าต่าง วิเคราะห์ทีละหน้าต่างด้วยโมเดลสองมุมมอง แล้วต้องผ่านด่านความปลอดภัยก่อนถึงจะให้ผล พร้อมบันทึก audit ครบทุกขั้น ECG หนึ่งเส้นกลายเป็นข้อมูลประมาณ 825 แถวในฐานข้อมูลครับ\n\n" +
    "คอลัมน์ที่สาม — ตอนหมอเปิดดู ระบบตรวจสิทธิ์ ประกอบผล 3 ระดับ แล้วกรองตามบทบาทผู้ดู\n\n" +
    "และปลายทางของเส้นนี้คือหน้าจอที่หมอเห็นจริง ๆ ครับ — ผมขออนุญาตสาธิต Dashboard ให้ดูเลยครับ"
  );
}

pres.writeFile({ fileName: "SmartHeart-Backend-Slides.pptx" }).then((f) => console.log("wrote", f));
