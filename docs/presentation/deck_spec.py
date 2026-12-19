# -*- coding: utf-8 -*-
"""
Layout spec for the 4 concept-only replacement slides
(PART 5.6 / 5.7 / 5.9 / 5.13) of the SmartHeart Care final-project deck.

Coordinate space = the original PDF's space: 1440 x 810 pt.
Font sizes are given in *deck pt* (the original PDF is a 1.5x export,
so PDF pt size / 1.5 = deck pt).

Two renderers consume this spec:
  render_pptx.py  -> PowerPoint (1 pt here = 1/108 inch)
  render_png.py   -> PNG preview for visual QA (1 pt here = 1 px, fonts x1.5)
"""

W, H = 1440.0, 810.0
SCALE_FONT = 1.5          # deck pt -> px in this 1440x810 space
LINE = 1.33               # Leelawadee UI's natural line height (hhea) in em;
                          # PowerPoint uses this for single spacing, so budget for it


def lh(size):
    """Height of one line of `size` (deck pt) inside this 1440x810 space."""
    return size * SCALE_FONT * LINE


# ---- palette (lifted from the original deck) -------------------------------
BLUE      = "2563EB"
INK       = "0F172A"
SLATE7    = "334155"
SLATE5    = "64748B"
CARD      = "F1F5F9"
CARDLINE  = "D8DFEA"
PANEL     = "0F1B2E"
PANEL_BOX = "1B2A45"
PANEL_LN  = "2B3B58"
PANEL_TINT= "132339"
WHITE     = "FFFFFF"

P_HEAD    = "93C5FD"
P_TITLE   = "E2E8F0"
P_BODY    = "CBD5E1"
P_MUTED   = "94A3B8"
P_GREEN   = "6EE7B7"
P_RED     = "FCA5A5"
P_BLUE    = "60A5FA"

ST = {
    "uploaded":   (CARD,     CARDLINE, SLATE7),
    "processing": ("DBEAFE", BLUE,     "1E40AF"),
    "completed":  ("D1FAE5", "059669", "065F46"),
    "refused":    ("FEF3C7", "D97706", "92400E"),
    "failed":     ("FEE2E2", "DC2626", "991B1B"),
}

TH   = "Leelawadee UI"     # Thai + Latin, ships with every Windows
DISP = "Tahoma"            # titles / eyebrow
MONO = "Consolas"

# ---- grid ------------------------------------------------------------------
ML, MR = 64.0, 1373.3
BODY_T, BODY_B = 199.0, 709.0
LP_W = 634.0
RC_X, RC_W = 740.0, 633.0
PAD = 28.0                 # left-panel inner padding

# Cropped Docker Desktop container list for 5.13. Crop to just the two
# container rows + the status column, then point this at the file.
DOCKER_SHOT = "assets/docker-desktop-dev.png"


def rrect(x, y, w, h, fill=None, line=None, r=10, lw=1.0):
    return dict(t="rrect", x=x, y=y, w=w, h=h, fill=fill, line=line, r=r, lw=lw)


def image(x, y, w, h, path, label=""):
    """Fits inside the box preserving aspect ratio. If `path` is missing the
    renderers draw a labelled frame instead, so the deck still builds."""
    return dict(t="image", x=x, y=y, w=w, h=h, path=path, label=label)


def text(x, y, w, h, runs, size=13.5, color=SLATE5, font=TH, bold=False,
         align="l", valign="t", space=0.0):
    if isinstance(runs, str):
        runs = [(runs, {})]
    return dict(t="text", x=x, y=y, w=w, h=h, runs=runs, size=size, color=color,
                font=font, bold=bold, align=align, valign=valign,
                line_spacing=LINE, space=space)


def line_box(x, y, w, size, n=1, **kw):
    """Text box sized to exactly n lines of `size`."""
    return dict(x=x, y=y, w=w, h=lh(size) * n, size=size, **kw)


def chrome(part, title, subtitle, takeaway):
    return [
        text(900, 30, MR - 900, lh(11), "SMARTHEART CARE  ·  Final Project",
             size=11, bold=True, color=BLUE, font=DISP, align="r", space=1.6),
        text(ML, 66, 1290, 50,
             [(part, {}), ("   " + title, {"color": INK})],
             size=22, bold=True, color=BLUE, font=DISP, valign="m"),
        text(ML, 138, 1290, 40, subtitle, size=15, color=SLATE5, valign="m"),
        text(ML, 734, MR - ML, 48, takeaway, size=16, bold=True, color=INK,
             align="c", valign="m"),
    ]


def panel(x=ML, y=BODY_T, w=LP_W, h=BODY_B - BODY_T):
    return rrect(x, y, w, h, fill=PANEL, r=12)


def panel_head(label):
    return text(ML + PAD, BODY_T + 20, LP_W - 2 * PAD, lh(14.5), label,
                size=14.5, bold=True, color=P_HEAD)


def card(y, h, heading, sub, x=RC_X, w=RC_W, sub_size=13.5, head_size=16,
         head_lines=1, sub_lines=2, gap=7.0):
    """Light card in the right column: rounded box + heading + sub-lines."""
    ipad = 24.0
    hh, sh = lh(head_size) * head_lines, lh(sub_size) * sub_lines
    top = y + (h - (hh + gap + sh)) / 2
    return [
        rrect(x, y, w, h, fill=CARD, line=CARDLINE, r=10),
        text(x + ipad, top, w - 2 * ipad, hh, heading, size=head_size,
             bold=True, color=INK),
        text(x + ipad, top + hh + gap, w - 2 * ipad, sh, sub, size=sub_size,
             color=SLATE5),
    ]


# ===========================================================================
# SLIDE — PART 5.5  Authentication & Authorization (JWT + RBAC)
# ===========================================================================
def slide_55():
    s = chrome(
        "PART 5.5", "Authentication & Authorization (JWT + RBAC)",
        "ระบบยืนยันตัวตนด้วย JSON Web Token (JWT) และควบคุมสิทธิ์การเข้าถึงตามบทบาทของผู้ใช้งาน (RBAC)",
        "ความปลอดภัยอยู่ที่ลายเซ็นของโทเคน ไม่ใช่การปกปิดข้อมูล และทุกคำขอถูกตรวจก่อนเข้าถึงข้อมูล")
    s += [panel(), panel_head("การยืนยันตัวตนแบบไม่เก็บสถานะ (Stateless)")]

    # two ways to remember who is logged in
    for y, ln, col, label, body in [
        (254, PANEL_LN, P_RED, "ถ้าเซิร์ฟเวอร์ต้องจำเองว่าใครล็อกอินอยู่",
         "ทุกคำขอต้องไปค้นตารางเซสชันก่อน และถ้าเพิ่มเซิร์ฟเวอร์ ต้องทำให้ทุกเครื่องเห็นตารางนั้นตรงกัน"),
        (382, "1E5E4B", P_GREEN, "ระบบนี้: ผู้ใช้ถือโทเคนที่มีลายเซ็นไว้เอง",
         "เซิร์ฟเวอร์ไม่ต้องจำอะไรเลย แค่ตรวจว่าลายเซ็นถูกต้องและยังไม่หมดอายุ จึงเพิ่มเครื่องได้ง่าย"),
    ]:
        s += [rrect(ML + PAD, y, LP_W - 2 * PAD, 116, fill=PANEL_BOX, line=ln,
                    r=9, lw=1.4),
              text(ML + 48, y + 18, LP_W - 96, lh(13), label, size=13,
                   bold=True, color=col),
              text(ML + 48, y + 48, LP_W - 96, lh(12) * 3, body, size=12,
                   color=P_MUTED)]

    s += [rrect(ML + PAD, 512, LP_W - 2 * PAD, 96, fill=PANEL_TINT, r=9),
          text(ML + 48, 528, LP_W - 96, lh(13),
               "ด่านตรวจทุกคำขอ — ผ่านครบทั้ง 5 ข้อเท่านั้นจึงเข้าถึงข้อมูลได้",
               size=13, bold=True, color=P_HEAD),
          text(ML + 48, 556, LP_W - 96, lh(12.5) * 2,
               "ไม่มีโทเคน · โทเคนไม่ระบุผู้ถือ · ลายเซ็นไม่ตรง · โทเคนหมดอายุ · ผู้ใช้ถูกลบไปแล้ว",
               size=12.5, color=P_BODY)]

    s += [text(ML + PAD, 626, LP_W - 2 * PAD, lh(12.5) * 2,
               [("Fail-closed  —  ", {"bold": True, "color": P_BLUE}),
                ("ถ้าไม่กำหนดกุญแจลับไว้ตอนนำขึ้นใช้งานจริง ระบบจะไม่เริ่มทำงานเลย",
                 {"color": P_BODY})],
               size=12.5)]

    # ---- JWT anatomy
    s += [text(RC_X, 203, RC_W, lh(13.5), "โครงสร้างโทเคน ประกอบด้วย 3 ส่วน",
               size=13.5, bold=True, color=INK)]
    for i, (nm, sub, col) in enumerate([
        ("Header", "ระบุอัลกอริทึมที่ใช้เซ็น", BLUE),
        ("Payload", "ผู้ถือโทเคน และเวลาหมดอายุ", "059669"),
        ("Signature", "ตรวจความถูกต้องด้วยกุญแจลับ", "D97706"),
    ]):
        x = RC_X + i * 219
        s += [rrect(x, 232, 195, 98, fill=CARD, line=col, r=9, lw=1.4),
              text(x, 244, 195, lh(11), ["eyJhbGci…", "eyJzdWIi…", "4pcPyMD…"][i],
                   size=11, color=SLATE5, font=MONO, align="c"),
              text(x, 268, 195, lh(12.5), nm, size=12.5, bold=True, color=INK,
                   align="c"),
              text(x + 10, 292, 175, lh(10.5) * 2, sub, size=10.5,
                   color=SLATE5, align="c")]
        if i < 2:
            s += [text(x + 195, 232, 24, 98, "·", size=15, bold=True,
                       color=SLATE5, align="c", valign="m")]

    s += [text(RC_X, 336, RC_W, lh(11.5) * 2,
               [("ส่วน Payload ถอดอ่านได้  —  ", {"bold": True, "color": INK}),
                ("ความปลอดภัยอยู่ที่ลายเซ็น ไม่ใช่การปกปิด จึงไม่ใส่ข้อมูลลับไว้ในโทเคน",
                 {})],
               size=11.5, color=SLATE5)]

    cards = [
        ("สามบทบาทในระบบ (Roles)",
         "role_patient · role_doctor · role_caregiver — บทบาทถูกกำหนดตอนสมัคร และติดไปกับโทเคน"),
        ("การเก็บรหัสผ่าน (bcrypt)",
         "เก็บเป็นค่าที่ย้อนกลับไม่ได้ ไม่ได้เก็บรหัสผ่านจริง แม้ฐานข้อมูลรั่วก็ไม่ได้รหัสผ่านไป"),
        ("เทียบด้วยเวลาคงที่ (Constant-time)",
         "ตอบผิดพลาดด้วยเวลาเท่ากันทุกกรณี ผู้โจมตีจึงเดาไม่ได้ว่าอีเมลนั้นมีอยู่ในระบบหรือไม่"),
    ]
    y = 390.0
    for head, sub in cards:
        s += card(y, 97, head, sub, head_size=14.5, sub_size=12)
        y += 111
    return s


# ===========================================================================
# SLIDE — PART 5.8  AI Orchestration
# ===========================================================================
def slide_58():
    s = chrome(
        "PART 5.8", "AI Orchestration",
        "Backend ควบคุมลำดับงาน ตรวจความถูกต้องก่อนและหลังเรียกแบบจำลอง และบันทึกผลเป็นธุรกรรมเดียว",
        "PART 4 คือสมองที่วินิจฉัย — PART 5 คือระบบที่ทำให้สมองนั้นทำงานได้จริงและตรวจสอบได้")

    # ---- left: the sequence the backend drives
    s += [text(ML, 203, LP_W, lh(15), "ลำดับการควบคุมงาน (Orchestration Sequence)",
               size=15, bold=True, color=INK)]
    steps = [
        ("1", "เปลี่ยนสถานะเป็น processing", "บันทึกว่างานเริ่มแล้ว เพื่อให้ฝั่งแอปติดตามได้"),
        ("2", "โหลดแบบจำลองครั้งเดียว (Singleton)", "โหลดตอนเริ่มเซิร์ฟเวอร์ ไม่โหลดซ้ำทุกคำขอ"),
        ("3", "อ่านไฟล์สัญญาณและตรวจค่าตรวจสอบ", "ยืนยันว่าไฟล์ยังตรงกับที่บันทึกไว้ตอนอัปโหลด"),
        ("4", "เรียกใช้ AI Engine ทั้ง 30 หน้าต่าง", "สถาปัตยกรรมของแบบจำลองอยู่ใน PART 4"),
        ("5", "บันทึกผลเป็นธุรกรรมเดียว", "หน้าต่าง · ราย beat · ผลวิเคราะห์ · ผลสรุปเซสชัน"),
        ("6", "เปลี่ยนสถานะเป็น completed หรือ refused",
         "พร้อมบันทึกร่องรอยการทำงานครบทุกขั้นตอน"),
    ]
    y = 240.0
    for num, head, sub in steps:
        hot = num == "4"
        s += [rrect(ML, y, LP_W, 58, fill="EFF6FF" if hot else CARD,
                    line=BLUE if hot else CARDLINE, r=9, lw=1.4 if hot else 1.0),
              rrect(ML + 18, y + 16, 26, 26, fill=BLUE if hot else SLATE5, r=7),
              text(ML + 18, y + 16, 26, 26, num, size=11.5, bold=True,
                   color=WHITE, font=MONO, align="c", valign="m"),
              text(ML + 58, y + 9, LP_W - 76, lh(13), head, size=13, bold=True,
                   color="1E40AF" if hot else INK),
              text(ML + 58, y + 34, LP_W - 76, lh(11), sub, size=11,
                   color=SLATE5)]
        y += 60

    s += [rrect(ML, 608, LP_W, 92, fill="FEF2F2", line="FECACA", r=9, lw=1.2),
          text(ML + 24, 624, LP_W - 48, lh(13),
               "หากเกิดข้อผิดพลาดในขั้นตอนใดก็ตาม", size=13, bold=True,
               color="991B1B"),
          text(ML + 24, 652, LP_W - 48, lh(12) * 2,
               "ย้อนกลับธุรกรรมทั้งหมด และตั้งสถานะเป็น failed — ไม่มีผลวิเคราะห์ค้างครึ่งทางในฐานข้อมูล",
               size=12, color="B91C1C")]

    # ---- right: what is checked while it runs
    s += [text(RC_X, 203, RC_W, lh(15), "กลไกตรวจสอบขณะประมวลผล (Runtime Validation)",
               size=15, bold=True, color=INK)]
    s += [rrect(RC_X, 240, RC_W, 238, fill=PANEL, r=12),
          text(RC_X + 26, 256, RC_W - 52, lh(13.5),
               "สัญญาข้อมูลก่อนเข้าแบบจำลอง (Tensor Contract)", size=13.5,
               bold=True, color=P_HEAD)]
    checks = [
        "รูปร่างข้อมูลถูกต้อง — 1000 จุดต่อหนึ่งหน้าต่าง",
        "ชนิดข้อมูลถูกต้อง — ทศนิยม 32 บิต",
        "ไม่มีค่าผิดปกติ — ไม่มี NaN และไม่มีค่าอนันต์",
        "ค่าเฉลี่ยของสัญญาณเท่ากับศูนย์",
        "ส่วนเบี่ยงเบนมาตรฐานเท่ากับหนึ่ง",
    ]
    y = 288.0
    for c in checks:
        s += [rrect(RC_X + 28, y + 7, 8, 8, fill=P_GREEN, r=4),
              text(RC_X + 48, y, RC_W - 76, lh(12), c, size=12, color=P_BODY)]
        y += 25

    s += [text(RC_X + 26, 418, RC_W - 52, lh(11.5) * 2,
               "สองข้อท้ายเป็นการยืนยันว่าขั้นเตรียมสัญญาณทำงานถูกต้องจริง ไม่ใช่การอนุมานว่าน่าจะถูก",
               size=11.5, color=P_MUTED)]

    cards = [
        ("ตรงกับตอนฝึกแบบจำลอง (Consistency Check)",
         "เทียบค่าเตรียมสัญญาณ ลำดับคลาส และไฟล์น้ำหนัก ให้ตรงชุดที่ทดสอบไว้"),
        ("ให้ผลเดิมทุกครั้ง (Deterministic Inference)",
         "ปิดกลไกสุ่มระหว่างอนุมาน ข้อมูลเดียวกันจึงได้ผลเดียวกันเสมอ"),
        ("หยุดเมื่อทรัพยากรไม่ครบ (Fail-closed)",
         "ถ้าไม่พบไฟล์น้ำหนักแบบจำลอง ระบบหยุดทำงาน ไม่สร้างค่าทดแทนขึ้นมาเอง"),
    ]
    y = 492.0
    for head, sub in cards:
        s += card(y, 64, head, sub, head_size=13, sub_size=11, gap=4)
        y += 76
    return s


# ===========================================================================
# SLIDE 1 — PART 5.6  Access Control & Consent Model
# ===========================================================================
def slide_56():
    s = chrome(
        "PART 5.6", "Access Control & Consent Model",
        "ผู้ป่วยเป็นเจ้าของข้อมูลและเป็นผู้ให้ความยินยอมในการเข้าถึง โดยระบบตรวจสอบสิทธิ์ก่อนการเข้าถึงข้อมูลทุกครั้ง",
        "ค่าเริ่มต้นคือปฏิเสธ  ·  ผู้ป่วยเป็นผู้ให้ความยินยอม  ·  ทุกการเข้าถึงถูกตรวจและบันทึกไว้")
    s += [panel(), panel_head("ลำดับการตรวจสิทธิ์  (Authorization Ladder)")]

    gates = [
        ("1", BLUE, "ผู้ขอดู คือเจ้าของข้อมูลเองหรือไม่",
         "ผู้ป่วยเห็นข้อมูลของตนเองได้เสมอ ไม่ต้องขออนุญาตจากใคร"),
        ("2", BLUE, "ผู้ป่วยเคยให้ความยินยอมไว้หรือไม่",
         "ตรวจตารางสิทธิ์ว่ามีคู่ (เจ้าของข้อมูล, ผู้ขอดู) ที่ผู้ป่วยอนุญาตไว้จริง"),
        ("3", "DC2626", "ไม่เข้าเงื่อนไขทั้งสองข้อ",
         "ปฏิเสธคำขอ (403 Forbidden) และบันทึกเหตุการณ์ลง audit log"),
    ]
    y = 260.0
    for num, col, head, sub in gates:
        s += [
            rrect(ML + PAD, y, LP_W - 2 * PAD, 108, fill=PANEL_BOX,
                  line=PANEL_LN, r=9),
            rrect(ML + 48, y + 20, 34, 34, fill=col, r=8),
            text(ML + 48, y + 20, 34, 34, num, size=13, bold=True, color=WHITE,
                 font=MONO, align="c", valign="m"),
            text(ML + 96, y + 16, LP_W - 132, lh(14.5), head, size=14.5,
                 bold=True, color=P_TITLE),
            text(ML + 96, y + 48, LP_W - 132, lh(12.5) * 2, sub, size=12.5,
                 color=P_MUTED),
        ]
        y += 126

    s += [
        rrect(ML + PAD, 634, LP_W - 2 * PAD, 58, fill=PANEL_TINT, r=9),
        text(ML + 48, 634, LP_W - 96, 58,
             [("Fail-safe defaults  —  ", {"bold": True, "color": P_BLUE}),
              ("ค่าเริ่มต้นของระบบคือ “ปฏิเสธ” การเข้าถึงเกิดขึ้นได้เมื่อได้รับอนุญาตอย่างชัดแจ้งเท่านั้น",
               {"color": P_BODY})],
             size=12.5, valign="m"),
    ]

    cards = [
        ("ผู้ป่วยเป็นเจ้าของข้อมูล (Data Ownership)",
         "แพทย์และผู้ดูแลไม่มีสิทธิ์เห็นข้อมูลโดยกำเนิด เจ้าของข้อมูลเป็นผู้ตัดสินใจเท่านั้น"),
        ("การให้และเพิกถอนความยินยอม (Consent)",
         "ผู้ป่วยให้สิทธิ์ด้วยอีเมลหรือเบอร์โทร และเพิกถอนคืนได้ทุกเมื่อ — สิทธิ์จึงไม่ถาวร"),
        ("ขอบเขตสิทธิ์ตามบทบาท (RBAC Scope)",
         "แพทย์ = clinical_monitoring · ผู้ดูแล = personal_care — ได้สิทธิ์แล้วก็ยังเห็นไม่เท่ากัน"),
        ("ตรวจทุกครั้งที่เข้าถึง (Complete Mediation)",
         "ทุกคำขออ่านข้อมูลถูกตรวจสิทธิ์และบันทึกไว้ ไม่มีเส้นทางใดข้ามการตรวจนี้ได้"),
    ]
    y = 211.3
    for head, sub in cards:
        s += card(y, 109, head, sub)
        y += 125.3
    return s


# ===========================================================================
# SLIDE 2 — PART 5.7  ECG Session Management + AI Integration
# ===========================================================================
def slide_57():
    s = chrome(
        "PART 5.7", "ECG Session Management + AI Integration",
        "ระบบแยกจังหวะการรับข้อมูลออกจากการวิเคราะห์ (Asynchronous Processing) เพื่อให้ผู้ใช้ได้รับการตอบสนองทันที",
        "รับข้อมูลก่อน แล้วจึงวิเคราะห์เบื้องหลัง — ผู้ใช้ได้คำตอบทันที และไม่มีคำขอค้างรอ")
    s += [panel(), panel_head("เปรียบเทียบสองรูปแบบการตอบสนอง")]

    def seg(x, y, w, h, label, fill, col, size=12.5, font=TH, bold=False):
        return [rrect(x, y, w, h, fill=fill, r=7),
                text(x + 6, y, w - 12, h, label, size=size, color=col,
                     font=font, bold=bold, align="c", valign="m")]

    # --- (A) synchronous / blocking
    s += [rrect(ML + PAD, 258, LP_W - 2 * PAD, 144, fill=PANEL_BOX,
                line=PANEL_LN, r=9),
          text(ML + 48, 272, LP_W - 96, lh(13),
               "แบบซิงโครนัส (Blocking) — ถ้าให้ผู้ใช้รอผลในคำขอเดียว",
               size=13, bold=True, color=P_RED)]
    s += seg(ML + 48, 306, 140, 40, "รับ upload", SLATE7, P_BODY)
    s += seg(ML + 196, 306, 250, 40, "วิเคราะห์ AI × 30 หน้าต่าง", "7F1D1D", "FECACA")
    s += seg(ML + 454, 306, 130, 40, "ตอบกลับ", SLATE7, P_BODY)
    s += [text(ML + 48, 354, LP_W - 96, lh(12) * 2,
               "ผู้ใช้ต้องรอทั้งเส้น — แอปดูเหมือนค้าง และเสี่ยงคำขอหมดเวลา (timeout)",
               size=12, color=P_MUTED)]

    # --- (B) asynchronous / non-blocking
    s += [rrect(ML + PAD, 416, LP_W - 2 * PAD, 204, fill=PANEL_BOX,
                line=PANEL_LN, r=9),
          text(ML + 48, 430, LP_W - 96, lh(13),
               "แบบอะซิงโครนัส (Non-blocking) — รูปแบบที่ระบบนี้ใช้",
               size=13, bold=True, color=P_GREEN)]
    s += seg(ML + 48, 464, 196, 38, "รับ upload + บันทึก", SLATE7, P_BODY)
    s += seg(ML + 252, 464, 208, 38, "ตอบกลับ 201 uploaded", "065F46", "D1FAE5")
    s += [text(ML + 468, 464, 116, 38, "< 1 วินาที", size=12, bold=True,
               color=P_GREEN, valign="m")]
    s += seg(ML + 78, 514, 430, 38,
             "งานเบื้องหลัง: วิเคราะห์ AI แล้วเขียนผลลงฐานข้อมูล", "1E3A8A", "DBEAFE")
    s += seg(ML + 48, 564, 210, 38, "แอปถามสถานะเป็นระยะ", SLATE7, P_BODY)
    s += seg(ML + 266, 564, 274, 38, "อ่านผลเมื่อสถานะ completed", SLATE7, P_BODY)

    s += [text(ML + PAD, 636, LP_W - 2 * PAD, lh(12.5) * 2,
               [("หลักการ Decoupling  —  ", {"bold": True, "color": P_BLUE}),
                ("งานสองอย่างที่ใช้เวลาต่างกันมาก ไม่ควรถูกผูกไว้ในคำขอเดียวกัน",
                 {"color": P_BODY})],
               size=12.5)]

    cards = [
        ("แยกการรับข้อมูลออกจากการประมวลผล",
         "การอัปโหลดใช้เวลาไม่ถึงหนึ่งวินาที แต่การวิเคราะห์ใช้เวลาหลายวินาที "
         "ระบบจึงยืนยันการรับข้อมูลก่อน แล้วส่งงานวิเคราะห์ไปทำต่อเบื้องหลัง"),
        ("การติดตามผลด้วยการถามสถานะ (Polling)",
         "แอปได้รับหมายเลขเซสชันทันทีหลังอัปโหลด แล้วถามสถานะเป็นระยะ "
         "จนเปลี่ยนเป็น completed หรือ refused จึงไปอ่านผลวิเคราะห์"),
        ("ข้อแลกเปลี่ยนที่ยอมรับ (Trade-off)",
         "ผลวิเคราะห์ไม่พร้อมทันทีที่อัปโหลดเสร็จ แลกกับการที่แอปไม่ค้าง "
         "ไม่เกิดคำขอหมดเวลา และเซิร์ฟเวอร์รับผู้ใช้พร้อมกันได้มากขึ้น"),
    ]
    y = 211.3
    for head, sub in cards:
        s += card(y, 151, head, sub, sub_lines=3)
        y += 167.2
    return s


# ===========================================================================
# SLIDE 3 — PART 5.9  ECG Signal Storage & Session State Machine
# ===========================================================================
def slide_59():
    s = chrome(
        "PART 5.9", "ECG Signal Storage & Session State Machine",
        "ระบบจัดเก็บสัญญาณโดยรักษาความคงสภาพของข้อมูล (Data Integrity) และควบคุมสถานะของแต่ละเซสชันอย่างเป็นระบบ",
        "เก็บไฟล์และฐานข้อมูลให้สำเร็จพร้อมกัน และให้ทุกเซสชันมีสถานะที่ตรวจสอบได้ตลอดเวลา")
    s += [panel(), panel_head("ปัญหาสองที่จัดเก็บ  (Two-Store Problem)")]

    for x, name, sub in [
        (ML + PAD, "ไฟล์สัญญาณ  .bin", "เก็บบนดิสก์ของเซิร์ฟเวอร์"),
        (ML + 328, "แถวข้อมูลใน PostgreSQL", "เก็บรายละเอียดและที่อยู่ของไฟล์"),
    ]:
        s += [rrect(x, 252, 278, 92, fill=PANEL_BOX, line=PANEL_LN, r=9),
              text(x + 18, 268, 242, lh(14), name, size=14, bold=True,
                   color=P_TITLE),
              text(x + 18, 298, 242, lh(12), sub, size=12, color=P_MUTED)]

    s += [text(ML + PAD, 354, LP_W - 2 * PAD, lh(13),
               "ทั้งสองที่ต้องสำเร็จพร้อมกัน — หากอย่างใดล้มเหลว ต้องไม่เหลือร่องรอยค้างไว้",
               size=13, color=P_BODY, align="c")]

    steps = [
        ("1", "เขียนไฟล์สัญญาณ พร้อมคำนวณค่าตรวจสอบ SHA-256"),
        ("2", "บันทึกข้อมูลลงฐานข้อมูลเป็นธุรกรรมเดียว (commit)"),
        ("3", "ถ้า commit ล้มเหลว ระบบลบไฟล์ที่เพิ่งเขียนทิ้ง (Compensating Action)"),
    ]
    y = 386.0
    for num, label in steps:
        s += [rrect(ML + PAD, y + 12, 28, 28, fill=BLUE, r=7),
              text(ML + PAD, y + 12, 28, 28, num, size=12, bold=True,
                   color=WHITE, font=MONO, align="c", valign="m"),
              text(ML + 68, y, LP_W - 108, 52, label, size=13, color=P_BODY,
                   valign="m")]
        y += 52

    s += [rrect(ML + PAD, 550, LP_W - 2 * PAD, 156, fill=PANEL_TINT, r=9),
          text(ML + 48, 566, LP_W - 96, lh(13),
               "ผลลัพธ์: ความคงสภาพของข้อมูลเป็นจริงทั้งสองที่",
               size=13, bold=True, color=P_GREEN),
          text(ML + 48, 596, LP_W - 96, lh(12.5) * 2,
               "ไม่มีไฟล์กำพร้า (orphan file) ค้างบนดิสก์ และไม่มีแถวข้อมูลที่ชี้ไปยังไฟล์ที่ไม่มีอยู่จริง",
               size=12.5, color=P_BODY),
          text(ML + 48, 648, LP_W - 96, lh(12.5) * 2,
               "ก่อนนำไฟล์ไปใช้ ระบบตรวจค่าตรวจสอบซ้ำว่าตรงกับที่บันทึกไว้ตอนอัปโหลด มิฉะนั้นถือว่าไฟล์เสียหาย",
               size=12.5, color=P_BODY)]

    # ---- state machine
    s += [text(RC_X, 203, RC_W, lh(16), "Session State Machine", size=16,
               bold=True, color=BLUE)]

    def state(x, y, w, h, key):
        fill, ln, col = ST[key]
        return [rrect(x, y, w, h, fill=fill, line=ln, r=9, lw=1.6),
                text(x, y, w, h, key, size=13.5, bold=True, color=col,
                     font=MONO, align="c", valign="m")]

    def arrow(x, y, w, h, ch, col):
        # Tahoma carries U+2192 / U+2193; Leelawadee UI does not.
        return [text(x, y, w, h, ch, size=15, bold=True, color=col, font=DISP,
                     align="c", valign="m")]

    s += state(767, 244, 170, 54, "uploaded")
    s += arrow(937, 244, 34, 54, "→", SLATE5)
    s += state(971, 244, 170, 54, "processing")
    s += arrow(1141, 244, 34, 54, "→", SLATE5)
    s += state(1175, 244, 170, 54, "completed")
    # branch trunk: processing splits into refused / failed
    s += [rrect(1055, 298, 2, 12, fill=SLATE5, r=0),
          rrect(1055, 308, 206, 2, fill=SLATE5, r=0)]
    s += arrow(1041, 310, 30, 30, "↓", "D97706")
    s += arrow(1245, 310, 30, 30, "↓", "DC2626")
    s += state(971, 342, 170, 54, "refused")
    s += state(1175, 342, 170, 54, "failed")

    s += [text(RC_X, 402, RC_W, lh(12.5),
               "ทุกเซสชันอยู่ในสถานะใดสถานะหนึ่งเท่านั้น และเปลี่ยนตามเส้นทางที่กำหนดไว้ล่วงหน้า",
               size=12.5, color=SLATE5, align="c")]

    cards = [
        ("refused ไม่เท่ากับ failed",
         "refused คือสัญญาณไม่ผ่านด่านความปลอดภัยเชิงคลินิก ผู้ใช้วัดใหม่ได้เอง "
         "ส่วน failed คือระบบขัดข้อง ต้องแก้ที่ระบบก่อน สองกรณีนี้จึงต้องแยกออกจากกัน"),
        ("จัดเก็บแบ่งตามเวลา (Time-partitioned)",
         "storage/YYYY/MM/DD/{session_id}.bin — แยกโฟลเดอร์ตามวันที่ "
         "ทำให้ค้นย้อนหลังและสำรองข้อมูลเป็นช่วงเวลาได้"),
    ]
    y = 434.0
    for head, sub in cards:
        s += card(y, 132, head, sub, head_size=14.5, sub_lines=3)
        y += 147
    return s


# ===========================================================================
# SLIDE 4 — PART 5.13  Deployment : Containerization
# ===========================================================================
def slide_513():
    s = chrome(
        "PART 5.13", "Deployment : Containerization ด้วย Docker",
        "ระบบถูกแพ็กเป็นคอนเทนเนอร์พร้อมส่วนประกอบทั้งหมด จึงทำงานเหมือนกันตั้งแต่เครื่องพัฒนาจนถึงเซิร์ฟเวอร์จริง",
        "แพ็กครั้งเดียว รันเหมือนกันทุกที่  ·  ประกาศทั้งระบบไว้ในไฟล์เดียว  ·  แยกส่วนและย้อนรุ่นได้")
    s += [panel(), panel_head("โครงสร้างการทำงานของคอนเทนเนอร์")]

    for x, ln, nm, l1, l2 in [
        (ML + PAD, "3B82F6", "api", "FastAPI · Uvicorn · พอร์ต 8000",
         "โค้ดของระบบ + Python + ไลบรารีทั้งหมด"),
        (ML + 328, "34D399", "db", "TimescaleDB · พอร์ต 5432",
         "PostgreSQL 15 + ส่วนขยายด้านอนุกรมเวลา"),
    ]:
        s += [rrect(x, 252, 278, 124, fill=PANEL_BOX, line=ln, r=9, lw=1.6),
              text(x + 18, 264, 242, lh(15), nm, size=15, bold=True, color=ln,
                   font=MONO),
              text(x + 18, 296, 242, lh(12), l1, size=12, color=P_BODY),
              text(x + 18, 324, 242, lh(11.5) * 2, l2, size=11.5, color=P_MUTED)]

    # the production stack adds Nginx — say so here, or 5.15 reads as a contradiction
    s += [text(ML + PAD, 380, LP_W - 2 * PAD, lh(11.5) * 2,
               "ชุดสำหรับเครื่องพัฒนา — บนเซิร์ฟเวอร์จริงเพิ่ม Nginx อีกหนึ่งตัว · หน้า 5.15",
               size=11.5, color=P_HEAD, align="c")]

    for y, nm, sub in [
        (432, "Docker Engine", "แชร์เคอร์เนลกับเครื่องแม่"),
        (490, "Ubuntu 22.04 LTS  (Host OS)", "เครื่องเสมือนบน Google Cloud"),
    ]:
        s += [rrect(ML + PAD, y, LP_W - 2 * PAD, 52, fill=PANEL_BOX,
                    line=PANEL_LN, r=9),
              text(ML + 48, y, 292, 52, nm, size=13.5, bold=True, color=P_TITLE,
                   valign="m"),
              text(ML + 340, y, 266, 52, sub, size=11.5, color=P_MUTED,
                   align="r", valign="m")]

    s += [rrect(ML + PAD, 550, LP_W - 2 * PAD, 50, fill=PANEL_TINT, r=9),
          text(ML + 48, 550, LP_W - 96, 50,
               [("volume: db_data", {"bold": True, "color": P_GREEN, "font": MONO}),
                ("   ข้อมูลถูกเก็บไว้นอกคอนเทนเนอร์ จึงคงอยู่แม้สร้างคอนเทนเนอร์ใหม่",
                 {"color": P_BODY})],
               size=12.5, valign="m")]

    s += [text(ML + PAD, 612, LP_W - 2 * PAD, lh(12.5) * 3,
               [("คอนเทนเนอร์ ≠ Virtual Machine  —  ", {"bold": True, "color": P_BLUE}),
                ("ไม่ต้องบูตระบบปฏิบัติการใหม่ จึงเริ่มทำงานเร็วและใช้ทรัพยากรน้อยกว่า "
                 "แต่ยังแยกสภาพแวดล้อมออกจากกันได้", {"color": P_BODY})],
               size=12.5)]

    # evidence strip: the dev machine's own two containers, shown small but readable
    s += [text(RC_X, 205, RC_W, lh(11.5),
               [("หลักฐานบนเครื่องพัฒนา  —  ", {"bold": True, "color": BLUE}),
                ("Docker Desktop · สองคอนเทนเนอร์ที่กำลังทำงาน", {"color": SLATE5})],
               size=11.5),
          image(RC_X, 232, RC_W, 120, DOCKER_SHOT,
                "ภาพ Docker Desktop (ครอปเหลือแถวคอนเทนเนอร์)")]

    cards = [
        ("แก้ปัญหา “บนเครื่องผมรันได้” (Environment Drift)",
         "โค้ดและไลบรารีถูกแพ็กไว้ในอิมเมจเดียวกัน เวอร์ชันบนเครื่องพัฒนาและบนเซิร์ฟเวอร์จึงตรงกัน"),
        ("ประกาศทั้งระบบไว้ในไฟล์เดียว (Declarative)",
         "ระบุบริการ พอร์ต และตัวแปรสภาพแวดล้อมไว้ล่วงหน้า แล้วเริ่มทั้งระบบด้วยคำสั่งเดียว"),
        ("อิมเมจไม่เปลี่ยนแปลง และแยกส่วนจากเครื่องแม่",
         "Immutable · Isolation — สร้างอิมเมจครั้งเดียวแล้วใช้ตัวเดิมทุกที่ จึงย้อนรุ่นได้ "
         "และแต่ละคอนเทนเนอร์มีไลบรารีของตัวเอง"),
    ]
    y = 370.0
    for head, sub in cards:
        s += card(y, 103, head, sub, head_size=14.5, sub_size=12.5)
        y += 118
    return s


NOTES = {
"5.5": """PART 5.5 — Authentication & Authorization (JWT + RBAC)

สไลด์นี้ตอบคำถามว่าระบบรู้ได้อย่างไรว่าใครเป็นใคร

ทางซ้ายเปรียบเทียบสองวิธี
วิธีแรก ให้เซิร์ฟเวอร์จำเองว่าใครล็อกอินอยู่
ข้อเสียคือทุกคำขอต้องไปค้นตารางเซสชันก่อน
และถ้าเพิ่มเซิร์ฟเวอร์ ต้องทำให้ทุกเครื่องเห็นตารางนั้นตรงกัน

วิธีที่สองคือที่ระบบนี้ใช้ ผู้ใช้ถือโทเคนที่มีลายเซ็นไว้เอง
เซิร์ฟเวอร์ไม่ต้องจำอะไรเลย แค่ตรวจว่าลายเซ็นถูกต้องและยังไม่หมดอายุ
เรียกว่าการยืนยันตัวตนแบบไม่เก็บสถานะ ข้อดีคือเพิ่มเครื่องได้ง่าย

ทางขวาบนคือโครงสร้างของโทเคน มีสามส่วนคั่นด้วยจุด
ส่วนหัวบอกอัลกอริทึม ส่วนกลางบอกผู้ถือและเวลาหมดอายุ ส่วนท้ายคือลายเซ็น

จุดที่อยากให้จำคือ ส่วนกลางถอดอ่านได้ ไม่ได้เข้ารหัส
ความปลอดภัยจึงอยู่ที่ลายเซ็น ไม่ใช่การปกปิด
เราจึงไม่ใส่ข้อมูลลับไว้ในโทเคน

ใต้ลงมาคือมาตรการสามข้อ
บทบาทสามแบบที่ติดไปกับโทเคน
การเก็บรหัสผ่านเป็นค่าที่ย้อนกลับไม่ได้ แม้ฐานข้อมูลรั่วก็ไม่ได้รหัสผ่านไป
และการตอบผิดพลาดด้วยเวลาเท่ากันทุกกรณี เพื่อไม่ให้ผู้โจมตีเดาได้ว่าอีเมลนั้นมีอยู่ในระบบหรือไม่

ปิดท้ายที่แถบล่างซ้าย ถ้าไม่กำหนดกุญแจลับตอนนำขึ้นใช้งานจริง ระบบจะไม่เริ่มทำงานเลย
เป็นการเลือกให้ระบบหยุด ดีกว่าเดินต่อแบบไม่ปลอดภัย""",

"5.8": """PART 5.8 — AI Orchestration

หน้านี้อธิบายว่า backend ทำอะไรรอบ ๆ ตัวแบบจำลอง
PART 4 คือสมองที่วินิจฉัย ส่วน PART 5 คือระบบที่ทำให้สมองนั้นทำงานได้จริง

ทางซ้ายคือลำดับงานหกขั้น
เปลี่ยนสถานะเป็น processing เพื่อให้ฝั่งแอปติดตามได้
โหลดแบบจำลองครั้งเดียวตอนเริ่มเซิร์ฟเวอร์ ไม่โหลดซ้ำทุกคำขอ
อ่านไฟล์สัญญาณและตรวจค่าตรวจสอบว่าไฟล์ยังไม่เสียหาย
เรียกใช้ AI Engine ทั้งสามสิบหน้าต่าง ซึ่งเป็นขั้นที่ต่อกับ PART 4
บันทึกผลทั้งหมดเป็นธุรกรรมเดียว
แล้วเปลี่ยนสถานะเป็น completed หรือ refused

กล่องแดงด้านล่างคือเงื่อนไขสำคัญ
ถ้าผิดพลาดขั้นใดก็ตาม ระบบย้อนกลับธุรกรรมทั้งหมดและตั้งสถานะเป็น failed
เพื่อไม่ให้มีผลวิเคราะห์ค้างครึ่งทางอยู่ในฐานข้อมูล

ทางขวาคือกลไกตรวจสอบขณะประมวลผล
ก่อนป้อนข้อมูลเข้าแบบจำลองทุกหน้าต่าง ระบบตรวจห้าข้อ
รูปร่างข้อมูล ชนิดข้อมูล ค่าผิดปกติ ค่าเฉลี่ย และส่วนเบี่ยงเบนมาตรฐาน

สองข้อท้ายสำคัญเป็นพิเศษ
เพราะเป็นการยืนยันว่าขั้นเตรียมสัญญาณทำงานถูกต้องจริง ไม่ใช่การอนุมานว่าน่าจะถูก
เราวัดผลลัพธ์ของขั้นก่อนหน้า ไม่ได้เชื่อว่ามันทำงานถูก

ใต้ลงมาคือหลักสามข้อ
ตรวจว่าค่าที่ใช้ตอนอนุมานตรงกับตอนฝึกแบบจำลอง
ปิดกลไกสุ่มเพื่อให้ข้อมูลเดียวกันได้ผลเดียวกันเสมอ
และถ้าไม่พบไฟล์น้ำหนักแบบจำลอง ระบบหยุดทำงาน ไม่สร้างค่าทดแทนขึ้นมาเอง

ข้อสุดท้ายเป็นหลักเดียวกับที่ใช้กับกุญแจลับในหน้า 5.5
คือเลือกให้ระบบหยุด ดีกว่าเดินต่อโดยที่ผลลัพธ์เชื่อถือไม่ได้""",

"5.6": """PART 5.6 — Access Control & Consent Model

สไลด์นี้ตอบคำถามว่า "ใครมีสิทธิ์เห็นข้อมูล ECG ของผู้ป่วย"
หลักคิดคือข้อมูลสุขภาพเป็นของผู้ป่วย ไม่ใช่ของโรงพยาบาลและไม่ใช่ของระบบ
ดังนั้นแพทย์และผู้ดูแลจึงไม่มีสิทธิ์เห็นข้อมูลโดยกำเนิด ต้องได้รับความยินยอมก่อน

ทางซ้ายคือลำดับการตรวจสิทธิ์ ทำงานเป็นชั้นจากบนลงล่าง
ด่านแรก ถ้าผู้ที่ขอดูคือเจ้าของข้อมูลเอง ผ่านทันที
ด่านที่สอง ถ้าไม่ใช่เจ้าของ ระบบจะไปดูตารางสิทธิ์ว่าผู้ป่วยเคยอนุญาตคนนี้ไว้หรือไม่
ด่านที่สาม ถ้าไม่เข้าเงื่อนไขทั้งสองข้อ ระบบปฏิเสธและบันทึกลง audit log

จุดสำคัญคือลำดับนี้ไม่มีทางออกอื่น ค่าเริ่มต้นของระบบคือปฏิเสธ
ซึ่งตรงกับหลัก fail-safe defaults ในการออกแบบระบบที่ปลอดภัย

ทางขวาคือคุณสมบัติสี่ข้อของกลไกนี้
หนึ่ง ผู้ป่วยเป็นเจ้าของข้อมูล
สอง ความยินยอมให้และเพิกถอนคืนได้ สิทธิ์ไม่ถาวร
สาม ได้สิทธิ์แล้วก็ยังเห็นไม่เท่ากัน เพราะขอบเขตต่างกันตามบทบาท
สี่ ทุกคำขอถูกตรวจและบันทึก ไม่มีทางลัด ซึ่งคือหลัก complete mediation""",

"5.7": """PART 5.7 — ECG Session Management + AI Integration

สไลด์นี้อธิบายว่าทำไมการอัปโหลดกับการวิเคราะห์ต้องแยกจังหวะกัน

ดูแถบด้านบนซ้ายก่อน ถ้าออกแบบแบบซิงโครนัส คือให้ผู้ใช้รอผลในคำขอเดียว
ลำดับจะเป็น รับไฟล์ แล้วต้องวิเคราะห์สามสิบหน้าต่างให้จบ แล้วจึงตอบกลับ
ผู้ใช้ต้องรอทั้งเส้น แอปจะดูเหมือนค้าง และเสี่ยงที่คำขอจะหมดเวลาไปก่อน

แถบด้านล่างคือรูปแบบที่ระบบนี้ใช้ คือแบบอะซิงโครนัส
เมื่อรับไฟล์และบันทึกเสร็จ ระบบตอบกลับสถานะ uploaded ทันทีในเวลาไม่ถึงหนึ่งวินาที
งานวิเคราะห์ถูกส่งไปทำต่อเบื้องหลังแล้วเขียนผลลงฐานข้อมูล
ฝั่งแอปจะถามสถานะเป็นระยะ และไปอ่านผลเมื่อสถานะเปลี่ยนเป็น completed

หลักการเบื้องหลังคือ decoupling
งานสองอย่างที่ใช้เวลาต่างกันมาก ไม่ควรถูกผูกไว้ในคำขอเดียวกัน

และขอชี้ข้อแลกเปลี่ยนตามการ์ดใบที่สามด้วยครับ
เราไม่ได้ได้ทุกอย่างฟรี ผลไม่พร้อมทันทีที่อัปโหลดเสร็จ
แต่แลกกับการที่แอปไม่ค้าง ไม่มีคำขอหมดเวลา และเซิร์ฟเวอร์รับผู้ใช้พร้อมกันได้มากขึ้น""",

"5.9": """PART 5.9 — ECG Signal Storage & Session State Machine

สไลด์นี้มีสองเรื่อง เรื่องแรกคือความคงสภาพของข้อมูล เรื่องที่สองคือสถานะของเซสชัน

เรื่องแรกอยู่ทางซ้าย ปัญหาคือข้อมูลหนึ่งครั้งวัดถูกเก็บไว้สองที่
สัญญาณดิบเป็นไฟล์บนดิสก์ และรายละเอียดกับที่อยู่ของไฟล์อยู่ในฐานข้อมูล
สองที่นี้ต้องสำเร็จพร้อมกัน ถ้าอย่างใดล้มเหลวต้องไม่เหลือร่องรอยค้างไว้

ลำดับการทำงานเป็นสามขั้น
เขียนไฟล์พร้อมคำนวณค่าตรวจสอบ SHA-256
บันทึกลงฐานข้อมูลเป็นธุรกรรมเดียว
และถ้า commit ล้มเหลว ระบบจะย้อนกลับด้วยการลบไฟล์ที่เพิ่งเขียนทิ้ง

ขั้นที่สามคือหัวใจ ทางทฤษฎีเรียกว่า compensating action
เพราะไฟล์บนดิสก์ไม่ได้อยู่ในธุรกรรมของฐานข้อมูล เราจึงต้องเขียนการชดเชยไว้เอง
ผลลัพธ์คือไม่มีไฟล์กำพร้า และไม่มีแถวข้อมูลที่ชี้ไปยังไฟล์ที่ไม่มีอยู่
และก่อนนำไฟล์ไปใช้ ระบบจะตรวจค่าตรวจสอบซ้ำอีกครั้งว่าไฟล์ยังไม่เสียหาย

เรื่องที่สองอยู่ทางขวา ทุกเซสชันมีสถานะชัดเจนเพียงหนึ่งสถานะ
เริ่มจาก uploaded เข้าสู่ processing แล้วแยกเป็นสามทาง
completed คือวิเคราะห์สำเร็จ
refused คือสัญญาณไม่ผ่านด่านความปลอดภัยเชิงคลินิก ผู้ใช้วัดใหม่ได้
failed คือระบบขัดข้อง ต้องแก้ที่ระบบ

การแยก refused กับ failed สำคัญ เพราะสองอย่างนี้ต้องรับมือต่างกันคนละแบบ""",

"5.13": """PART 5.13 — Deployment : Containerization ด้วย Docker

สไลด์นี้อธิบายว่าคอนเทนเนอร์คืออะไร และแก้ปัญหาอะไรให้เรา

ดูแผนภาพซ้าย อ่านจากล่างขึ้นบน
ชั้นล่างสุดคือเครื่องเสมือน Ubuntu บน Google Compute Engine
ชั้นถัดมาคือ Docker Engine ซึ่งใช้เคอร์เนลร่วมกับเครื่องแม่ ไม่มีระบบปฏิบัติการซ้อนอีกชั้น
ชั้นบนคือคอนเทนเนอร์สองตัว แยกกันตามหน้าที่
api บรรจุโค้ดของระบบ Python และไลบรารีทั้งหมดไว้ด้วยกัน
db บรรจุเอนจินฐานข้อมูลพร้อมส่วนขยายด้านอนุกรมเวลา

ข้อมูลจริงไม่ได้อยู่ในคอนเทนเนอร์ แต่อยู่ใน volume ชื่อ db_data
จึงคงอยู่แม้เราลบและสร้างคอนเทนเนอร์ใหม่

ตรงนี้ขอย้ำความต่างจาก virtual machine
คอนเทนเนอร์ไม่ต้องบูตระบบปฏิบัติการใหม่ จึงเริ่มทำงานเร็วและใช้ทรัพยากรน้อยกว่า
แต่ยังแยกสภาพแวดล้อมออกจากกันได้

ผังนี้เป็นชุดสำหรับเครื่องพัฒนา มีสองคอนเทนเนอร์
บนเซิร์ฟเวอร์จริงมี Nginx เพิ่มอีกหนึ่งตัว ซึ่งจะพูดถึงในหน้า 5.15
ขอบอกไว้ตรงนี้ก่อน เพื่อไม่ให้สับสนว่าทำไมสองหน้านับจำนวนคอนเทนเนอร์ไม่เท่ากัน

ด้านขวาบนคือภาพจาก Docker Desktop บนเครื่องพัฒนา
เห็นสองคอนเทนเนอร์กำลังทำงานอยู่จริง ตรงกับผังทางซ้าย
ให้ชี้ที่ภาพนี้ตอนพูดคำว่า ชุดสำหรับเครื่องพัฒนา

ใต้ภาพคือประโยชน์สามข้อ
ข้อแรกคือแก้ปัญหาคลาสสิกที่ว่า บนเครื่องผมรันได้ เพราะเวอร์ชันถูกตรึงไว้ในอิมเมจ
ข้อสองคือประกาศทั้งระบบไว้ในไฟล์เดียว เริ่มทั้งระบบด้วยคำสั่งเดียว
ข้อสามรวมสองเรื่อง อิมเมจไม่เปลี่ยนแปลงและการแยกส่วน
เราไม่แก้ไขระบบที่รันอยู่ แต่สร้างอิมเมจใหม่แล้วสลับไปใช้ ถ้ารุ่นใหม่มีปัญหาจึงย้อนกลับได้
และแต่ละคอนเทนเนอร์มีไลบรารีของตัวเอง ติดตั้งซอฟต์แวร์อื่นบนเครื่องแม่ก็ไม่กระทบกัน

ส่วนเรื่องการตรวจสุขภาพ การกู้คืนอัตโนมัติ และสถานะบนเซิร์ฟเวอร์จริง
อยู่ในหน้า 5.15 ที่มีรายการ 3 คอนเทนเนอร์และสถานะ healthy ให้ดู
จึงไม่พูดซ้ำที่หน้านี้""",
}

# deck order, so these drop straight into the master deck
IDS = ["5.5", "5.6", "5.7", "5.8", "5.9", "5.13"]
SLIDES = [slide_55(), slide_56(), slide_57(), slide_58(), slide_59(),
          slide_513()]
TITLES = ["PART 5.5 Authentication & Authorization (JWT + RBAC)",
          "PART 5.6 Access Control & Consent Model",
          "PART 5.7 ECG Session Management + AI Integration",
          "PART 5.8 AI Orchestration",
          "PART 5.9 ECG Signal Storage & Session State Machine",
          "PART 5.13 Deployment : Containerization"]
NOTES_LIST = [NOTES[i] for i in IDS]
