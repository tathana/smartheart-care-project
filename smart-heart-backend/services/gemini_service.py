import os
import logging
import requests
from typing import Dict, Any

logger = logging.getLogger(__name__)

class GeminiService:
    """
    Service for integrating Google Gemini LLM API using standard HTTP REST.
    Provides medical explanation generation with built-in safety prompts and PDPA compliance.
    """

    @staticmethod
    def generate_clinical_explanation(
        age: int,
        gender: str,
        predicted_label: str,
        confidence: float,
        p_abn_max: float,
        qrs_abn_ratio: float,
        t_abn_max: float,
        avg_hr: float
    ) -> str:
        """
        Calls Gemini API to explain the clinical ECG findings in patient-friendly Thai.
        """
        # Read Configurations
        enable_llm = os.getenv("ENABLE_LLM_EXPLANATION", "false").lower() == "true"
        api_key = os.getenv("GEMINI_API_KEY", "").strip()

        if not enable_llm:
            logger.info("[GeminiService] LLM Explanation is disabled (ENABLE_LLM_EXPLANATION=false).")
            return ""

        if not api_key:
            logger.warning("[GeminiService] LLM is enabled but GEMINI_API_KEY is not configured.")
            return ""

        logger.info(f"[GeminiService] Generating explanation for {predicted_label} ({confidence:.2%})...")

        # Format age & gender text
        age_str = f"{age} ปี" if age else "ไม่ระบุอายุ"
        gender_str = "ชาย" if gender.lower() == "male" else ("หญิง" if gender.lower() == "female" else "ไม่ระบุเพศ")

        # Prepare the Prompt (Strict clinical constraints and PDPA check)
        prompt = (
            f"คุณเป็นผู้เชี่ยวชาญการอ่านคลื่นหัวใจไฟฟ้า (ECG) หน้าที่ของคุณคือการอธิบายผลวิเคราะห์ AI ต่อไปนี้ให้ผู้ป่วยเข้าใจง่ายเป็นภาษาไทย\n\n"
            f"ข้อมูลผู้ป่วย (ไม่ระบุตัวตน): อายุ {age_str}, เพศ {gender_str}\n"
            f"ผลลัพธ์ของโมเดล AI:\n"
            f"- ผลการวินิจฉัยหลัก: {predicted_label} (ความน่าเชื่อถือ {confidence * 100:.1f}%)\n"
            f"- อัตราการเต้นของหัวใจเฉลี่ย: {avg_hr:.1f} bpm\n"
            f"- ดัชนีความผิดปกติของคลื่น R-peak (QRS ratio): {qrs_abn_ratio * 100:.1f}%\n"
            f"- ดัชนีความผิดปกติของคลื่น P (P-abn max): {p_abn_max * 100:.1f}%\n"
            f"- ดัชนีความผิดปกติของคลื่น T (T-abn max): {t_abn_max * 100:.1f}%\n\n"
            f"กฎเหล็กในการตอบข้อความ:\n"
            f"1. เขียนเป็นภาษาไทย อธิบายใน 3-4 ประโยคสั้น ๆ ด้วยคำศัพท์ที่ผู้ป่วยทั่วไปเข้าใจได้ทันที (ลดความเป็นศัพท์แพทย์เทคนิคที่เข้าใจยากลง)\n"
            f"2. อธิบายว่าตัวเลขเหล่านั้นหมายความว่าอย่างไรเบื้องต้น เช่น การเต้นหัวใจเร็วหรือช้า คลื่นหัวใจปกติหรือไม่\n"
            f"3. ห้ามทำตัวเป็นผู้จ่ายยา หรือแนะนำยารักษาโรคโดยเด็ดขาด\n"
            f"4. ปิดท้ายข้อความด้วยคำเตือนทางการแพทย์ว่า 'คำแนะนำนี้เป็นการวิเคราะห์ผลเบื้องต้นจาก AI โปรดปรึกษาแพทย์ผู้เชี่ยวชาญเพื่อทำการตรวจวินิจฉัยโดยละเอียด'\n"
            f"5. ไม่ต้องระบุรหัสหรือชื่อตัวแปรระบบ ตอบเฉพาะข้อความเนื้อหาอธิบายเท่านั้น\n"
        )

        # Call Gemini API via REST
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }],
            "generationConfig": {
                "temperature": 0.3,  # Keep it clinical and factual
                "maxOutputTokens": 350
            }
        }

        try:
            # 5-second timeout to prevent stalling the main server
            response = requests.post(url, json=payload, headers=headers, timeout=5.0)
            response.raise_for_status()
            data = response.json()
            
            explanation = data['candidates'][0]['content']['parts'][0]['text'].strip()
            logger.info("[GeminiService] Successfully generated clinical explanation.")
            return explanation

        except Exception as e:
            logger.error(f"[GeminiService] API Call failed: {e}")
            # Raise exception to let the caller handle the fallback
            raise RuntimeError(f"Gemini API failure: {e}")
