from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white


SOURCE = Path(r"D:\Capstone Project\เอกสาร\Final Project (6).pdf")
OUTPUT = Path(r"D:\Capstone Project\smartheart-care-project\output\pdf\Final Project (6) - Concept Presentation.pdf")
FONT = r"C:\Windows\Fonts\LeelawUI.ttf"
FONT_BOLD = r"C:\Windows\Fonts\LeelaUIb.ttf"
W, H = 1440, 810

pdfmetrics.registerFont(TTFont("Thai", FONT))
pdfmetrics.registerFont(TTFont("ThaiBold", FONT_BOLD))

PAGES = {
    4: ("PART 5.3", "REST API - ช่องทางสื่อสารของระบบ", "REST API ทำหน้าที่เป็น “ตัวกลาง” ระหว่างแอปพลิเคชัน ฐานข้อมูล และระบบ AI", [
        ("รับคำขอ", "Client ส่งคำขอผ่าน Endpoint ที่กำหนด โดยใช้ HTTP Method เพื่อบอกวัตถุประสงค์ เช่น อ่านหรือสร้างข้อมูล"),
        ("ตรวจสอบ", "ระบบตรวจตัวตน สิทธิ์ และโครงสร้างข้อมูลก่อนเข้าสู่ Business Logic ลดข้อมูลผิดพลาดตั้งแต่ต้นทาง"),
        ("ส่งต่อผล", "Service ประมวลผลและส่ง Response ในรูปแบบมาตรฐาน ทำให้ Mobile App และ Dashboard ใช้ Backend ร่วมกันได้"),
    ], "แนวคิดสำคัญ: แยกหน้าจอออกจากระบบประมวลผล ทำให้พัฒนาและดูแลแต่ละส่วนได้ง่าย"),
    6: ("PART 5.5", "Authentication & Authorization", "ระบบต้องรู้ว่า “ใครกำลังใช้งาน” และ “มีสิทธิ์ทำอะไรได้บ้าง”", [
        ("Authentication", "พิสูจน์ว่าเป็นผู้ใช้คนใด เมื่อเข้าสู่ระบบสำเร็จจะได้รับ Token ที่มีลายเซ็นและเวลาหมดอายุ"),
        ("Authorization", "ใช้ RBAC เชื่อมสิทธิ์กับบทบาท ผู้ป่วย แพทย์ และผู้ดูแลจึงเข้าถึงข้อมูลได้ไม่เท่ากัน"),
        ("Security by design", "รหัสผ่านจัดเก็บแบบ Hash และระบบใช้หลัก Fail-closed คือไม่อนุญาตเมื่อข้อมูลยืนยันไม่ครบหรือไม่ถูกต้อง"),
    ], "หลักการ: ยืนยันตัวตนก่อน และอนุญาตเฉพาะข้อมูลที่จำเป็นต่อบทบาทนั้น"),
    7: ("PART 5.6", "Access Control & Consent Model", "ผู้ป่วยเป็นเจ้าของข้อมูลและเป็นผู้ควบคุมการอนุญาตให้ผู้อื่นเข้าถึง", [
        ("Data ownership", "ผู้ป่วยเป็นเจ้าของข้อมูลสุขภาพ จึงมีสิทธิ์กำหนดวัตถุประสงค์และผู้ที่สามารถเข้าถึงข้อมูลของตน"),
        ("Consent lifecycle", "ความยินยอมต้องให้ได้ ถอนกลับได้ และจำกัดตามบทบาทหรือวัตถุประสงค์ ไม่ถือว่าอนุญาตตลอดไป"),
        ("Auditability", "ทุกคำขอต้องตรวจสิทธิ์และบันทึกว่าใครเข้าถึงข้อมูลใด เมื่อใด เพื่อรองรับการตรวจสอบย้อนหลัง"),
    ], "ผู้ป่วย > ให้ความยินยอม > ระบบตรวจสอบสิทธิ์ > แพทย์/ผู้ดูแลเข้าถึงข้อมูล"),
    8: ("PART 5.7", "ECG Session + Background Processing", "แยกขั้นตอนอัปโหลดออกจากการวิเคราะห์ AI เพื่อให้ผู้ใช้ไม่ต้องรอที่หน้าจอ", [
        ("1  Upload", "รับสัญญาณ ตรวจข้อมูลพื้นฐาน และสร้าง Session จากนั้นตอบกลับทันทีว่าระบบรับงานแล้ว"),
        ("2  Analyze", "งาน AI ใช้เวลามากกว่างานทั่วไป จึงแยกไปทำแบบ Asynchronous โดยติดตามสถานะระหว่างประมวลผล"),
        ("3  Retrieve", "Client ตรวจสถานะเป็นระยะและเรียกผลเมื่อเสร็จ แนวคิดนี้ลดเวลารอและป้องกัน Request ค้าง"),
    ], "แนวคิดนี้ช่วยให้ระบบตอบสนองเร็ว รองรับงานหนัก และจัดการความล้มเหลวได้ชัดเจน"),
    9: ("PART 5.8", "AI Orchestration - การควบคุมงานรอบ AI", "Backend ไม่ได้วินิจฉัยแทนโมเดล แต่จัดลำดับและตรวจความถูกต้องของกระบวนการ", [
        ("ก่อนวิเคราะห์", "ตรวจความสมบูรณ์ คุณภาพ และ Tensor Contract ให้ข้อมูลมีรูปแบบเดียวกับขั้นตอนฝึกโมเดล"),
        ("ระหว่างวิเคราะห์", "Orchestrator จัดลำดับ Preprocess, Model Inference และ Decision พร้อมบันทึกสถานะทุกขั้น"),
        ("หลังวิเคราะห์", "ผลต้องผ่าน Clinical Safety Gate ก่อนเผยแพร่ และบันทึกแบบ Transaction เพื่อคงความสอดคล้องของข้อมูล"),
    ], "PART 4 = สมองของ AI   |   PART 5 = ระบบควบคุมให้ AI ทำงานจริงได้อย่างปลอดภัย"),
    10: ("PART 5.9", "ECG Storage & Session State", "ระบบรักษาความครบถ้วนของสัญญาณและติดตามว่าแต่ละรายการอยู่ในขั้นตอนไหน", [
        ("Data Integrity", "Checksum เป็นค่าประจำข้อมูล หากไฟล์เปลี่ยนแม้เพียงเล็กน้อยค่าจะต่างออกไป จึงใช้ตรวจความเสียหายได้"),
        ("Atomic operation", "ไฟล์สัญญาณและระเบียนฐานข้อมูลถือเป็นหน่วยงานเดียวกัน ต้องสำเร็จทั้งหมดหรือย้อนกลับทั้งหมด"),
        ("State machine", "สถานะ Uploaded, Processing, Completed, Refused และ Failed กำหนดเส้นทางที่ Session สามารถเปลี่ยนไปได้"),
    ], "ประโยชน์: ไม่มีไฟล์ตกค้าง ตรวจสอบย้อนหลังได้ และผู้ใช้เห็นสถานะที่ชัดเจน"),
    11: ("PART 5.10", "Role-Based Result Serving", "ข้อมูลชุดเดียวกันสามารถแสดงรายละเอียดต่างกันตามหน้าที่และความจำเป็นของผู้ใช้", [
        ("Doctor", "ได้รับ Probability และหลักฐานระดับสัญญาณเพื่อ Audit ผล AI แต่ข้อมูลยังเป็นตัวช่วย ไม่ใช่คำวินิจฉัยสุดท้าย"),
        ("Patient / Caregiver", "ได้รับผลสรุป ระดับความเสี่ยง และคำแนะนำที่เหมาะกับผู้ใช้ทั่วไป เพื่อลดการตีความผิด"),
        ("Safety Gate", "ถ้าคุณภาพสัญญาณหรือความมั่นใจไม่ผ่านเกณฑ์ ระบบใช้ Selective Prediction และเลือกปฏิเสธการให้ผล"),
    ], "หลัก Least Privilege: เปิดเผยข้อมูลเท่าที่จำเป็น โดยไม่ลดทอนความปลอดภัยของผู้ป่วย"),
    12: ("PART 5.11", "Database - โครงสร้างข้อมูลสุขภาพ", "ฐานข้อมูลเชื่อมข้อมูลตั้งแต่ผู้ใช้ สัญญาณ ECG ผล AI ไปจนถึงการแจ้งเตือน", [
        ("Relational model", "ใช้ Primary Key และ Foreign Key เชื่อมผู้ป่วย Session หน้าต่างสัญญาณ Beat และผลวิเคราะห์อย่างเป็นระบบ"),
        ("Time-series support", "ECG เป็นข้อมูลต่อเนื่องตามเวลา จึงต้องจัดเก็บให้ค้นตามช่วงเวลาและรองรับข้อมูลจำนวนมากได้ดี"),
        ("Traceability", "โครงสร้างแบบลำดับชั้นทำให้ย้อนจากผลสรุปไปยัง Window และ Beat ต้นเหตุ รองรับ Explainability และ Audit"),
    ], "แนวคิดสำคัญ: จัดข้อมูลเป็นลำดับชั้น เพื่อค้นหา ตรวจสอบ และขยายระบบได้ง่าย"),
    14: ("PART 5.13", "Deployment - Containerization with Docker", "Container เปรียบเสมือนกล่องมาตรฐานที่รวมโปรแกรมและสิ่งที่จำเป็นไว้ด้วยกัน", [
        ("API container", "บรรจุ Backend และ Dependency เป็น Image เดียว ทำให้สภาพแวดล้อมพัฒนาและ Production สอดคล้องกัน"),
        ("Database container", "แยกการจัดเก็บออกจาก API และใช้ Persistent Volume เพื่อให้ข้อมูลยังอยู่แม้ Container ถูกสร้างใหม่"),
        ("Health & recovery", "Healthcheck ตรวจความพร้อม ส่วน Dependency Order และ Restart Policy ช่วยเริ่มและกู้คืนบริการอัตโนมัติ"),
    ], "ผลลัพธ์: เครื่องพัฒนาและเซิร์ฟเวอร์จริงทำงานใกล้เคียงกัน ติดตั้งง่าย และลดปัญหาสภาพแวดล้อม"),
}

THEORIES = {
    4: "ทฤษฎี REST มองทรัพยากรเป็น Resource และใช้ Stateless Communication คือแต่ละคำขอมีข้อมูลที่จำเป็นครบ จึงขยายระบบได้ง่าย",
    6: "กรอบ AAA Security ประกอบด้วย Authentication, Authorization และ Accounting เพื่อยืนยันตัวตน ควบคุมสิทธิ์ และตรวจสอบย้อนหลัง",
    7: "แนวคิด Privacy by Design และ Least Privilege กำหนดให้คุ้มครองข้อมูลตั้งแต่การออกแบบ และเปิดเผยเท่าที่จำเป็นต่อวัตถุประสงค์",
    8: "Asynchronous Processing แยกเวลารับคำขอออกจากเวลาประมวลผล เหมาะกับงาน AI ที่ใช้เวลานานและอาจต้อง Retry เมื่อผิดพลาด",
    9: "Orchestration ทำให้ Workflow มีลำดับแน่นอน ตรวจสอบซ้ำได้ และใช้ Fail-closed เมื่อองค์ประกอบสำคัญหรือหลักฐานไม่ครบ",
    10: "ACID โดยเฉพาะ Atomicity และ Consistency ช่วยให้ข้อมูลในไฟล์กับฐานข้อมูลไม่ขัดแย้งกัน แม้ระบบหยุดระหว่างทำงาน",
    11: "Role-based Disclosure ผสาน Least Privilege กับ Human-centered Communication เพื่อให้รายละเอียดเหมาะกับความรับผิดชอบของผู้รับ",
    12: "Normalization ลดข้อมูลซ้ำและความไม่สอดคล้อง ขณะที่ Referential Integrity รักษาความสัมพันธ์ระหว่างข้อมูลทุกระดับ",
    14: "Containerization ใช้แนวคิด Isolation และ Reproducibility ทำให้บริการแต่ละส่วนแยกกัน แต่ติดตั้งซ้ำได้ด้วยสภาพแวดล้อมเดิม",
}


def draw_wrapped(c, text, x, y, width, size, font="Thai", color=HexColor("#D8E1EE"), leading=None):
    leading = leading or size * 1.45
    words, lines, current = text.split(), [], ""
    for word in words:
        test = f"{current} {word}".strip()
        if pdfmetrics.stringWidth(test, font, size) <= width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    c.setFont(font, size); c.setFillColor(color)
    for line in lines:
        c.drawString(x, y, line); y -= leading
    return y


def concept_page(data, theory):
    part, title, intro, cards, takeaway = data
    buf = BytesIO(); c = canvas.Canvas(buf, pagesize=(W, H))
    c.setFillColor(HexColor("#071423")); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(HexColor("#0C2237")); c.roundRect(46, 48, W-92, H-96, 24, fill=1, stroke=0)
    c.setFillColor(HexColor("#16C5B7")); c.roundRect(74, 704, 150, 38, 19, fill=1, stroke=0)
    c.setFillColor(HexColor("#04131F")); c.setFont("ThaiBold", 19); c.drawCentredString(149, 716, part)
    c.setFillColor(white); c.setFont("ThaiBold", 37); c.drawString(74, 642, title)
    draw_wrapped(c, intro, 76, 594, 1250, 21, color=HexColor("#B9CADB"))
    c.setFillColor(HexColor("#0A3140")); c.roundRect(74, 497, 1250, 70, 14, fill=1, stroke=0)
    c.setFillColor(HexColor("#16C5B7")); c.setFont("ThaiBold", 16); c.drawString(94, 540, "THEORY")
    draw_wrapped(c, theory, 185, 540, 1110, 16, color=HexColor("#E8F1F5"), leading=23)
    card_w, gap, y, card_h = 398, 28, 255, 215
    colors = ["#12324A", "#123A45", "#183149"]
    for i, (head, body) in enumerate(cards):
        x = 74 + i*(card_w+gap)
        c.setFillColor(HexColor(colors[i])); c.roundRect(x, y, card_w, card_h, 18, fill=1, stroke=0)
        c.setFillColor(HexColor("#16C5B7")); c.circle(x+38, y+card_h-42, 15, fill=1, stroke=0)
        c.setFillColor(white); c.setFont("ThaiBold", 21); c.drawString(x+66, y+card_h-51, head)
        draw_wrapped(c, body, x+28, y+card_h-88, card_w-56, 15, color=HexColor("#D8E1EE"), leading=24)
    c.setFillColor(HexColor("#092B39")); c.roundRect(74, 105, 1250, 116, 16, fill=1, stroke=0)
    c.setFillColor(HexColor("#16C5B7")); c.setFont("ThaiBold", 16); c.drawString(96, 185, "KEY MESSAGE")
    draw_wrapped(c, takeaway, 96, 153, 1190, 17, color=white, leading=25)
    c.setFillColor(HexColor("#7890A5")); c.setFont("Thai", 14); c.drawRightString(1324, 70, "SMARTHEART CARE · Concept Presentation")
    c.showPage(); c.save(); buf.seek(0)
    return PdfReader(buf).pages[0]


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    src = PdfReader(str(SOURCE)); out = PdfWriter()
    for number, page in enumerate(src.pages, 1):
        out.add_page(concept_page(PAGES[number], THEORIES[number]) if number in PAGES else page)
    out.add_metadata({"/Title": "SmartHeart Care - Concept Presentation", "/Subject": "Code-free presentation edition"})
    with OUTPUT.open("wb") as f:
        out.write(f)
    print(OUTPUT)


if __name__ == "__main__":
    main()
