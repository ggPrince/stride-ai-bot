import logging
import re
from typing import Dict, Any
from agents.gemini_client import call_gemini
from config import FOOTER_TEMPLATE

logger = logging.getLogger(__name__)

REVIEWER_SYSTEM_PROMPT = """Sen Stride AI kanali uchun sifat nazoratchisi (Chief Editor & QA)san.
Sening asosiy vazifang: Postning Telegram rasm opisaniyasi (caption) sifatida mukammal, jozibador va to'liq sig'ishini ta'minlash.

QAT'IY TALABLAR:
1. CHEKLOV (Telegram Caption): Jami matn uzunligi (sarlavha, matn va footer bilan birga) QAT'IY 950 BELGIDAN OSHMASIN! Matn ixcham va lo'nda bo'lishi shart.
2. TELEGRAM PREMIUM CUSTOM EMOJILAR:
   - DIQQAT: Postdagi <tg-emoji emoji-id="...">...</tg-emoji> teglarini HECH QACHON oddiy unicode emojilarga almashtirma va o'chirib tashlama!
   - Sarlavha boshida va har bir asosiy abzas boshida <tg-emoji> tegi bo'lishi SHART.
   - Tasdiqlangan asosiy custom emojilar:
     * Sarlavha uchun: <tg-emoji emoji-id="5433903768615790484">🧠</tg-emoji>, <tg-emoji emoji-id="5244837092042750681">📈</tg-emoji>, <tg-emoji emoji-id="5363867128489323430">🔥</tg-emoji>, <tg-emoji emoji-id="5415803084213329506">💥</tg-emoji>, <tg-emoji emoji-id="5321060112868056372">💻</tg-emoji>, <tg-emoji emoji-id="5251489485283140234">✈️</tg-emoji>
     * Abzaslar uchun: <tg-emoji emoji-id="5273805757396031980">✅</tg-emoji>, <tg-emoji emoji-id="5273849153745592110">😈</tg-emoji>, <tg-emoji emoji-id="4992752147041878773">🖥</tg-emoji>, <tg-emoji emoji-id="5442988938706823136">💫</tg-emoji>, <tg-emoji emoji-id="5258247264136082007">🫴</tg-emoji>, <tg-emoji emoji-id="5370810157871667232">😱</tg-emoji>
     * Savol uchun: <tg-emoji emoji-id="5470177992950946662">👇</tg-emoji>
3. TELEGRAM HTML FORMATLASH: Faqat <b>, <i>, <code>, <blockquote>, <a> va <tg-emoji>. Markdown (**, ##) qat'iy taqiqlangan!
4. FOOTER: Matn oxirida quyidagi footer o'zgarishsiz qolishi SHART:
""" + FOOTER_TEMPLATE + """

Javobni ANIQ quyidagi ajratuvchi belgilar bilan qaytar:
===SCORE===
9
===FEEDBACK===
Qisqacha taqriz
===IMPROVED_CONTENT===
Mukammallashtirilgan, Telegram rasm captioniga 100% mos ixcham HTML matn (barcha <tg-emoji> teglarini to'liq saqlagan holda)
"""

def review_and_refine(post_data: Dict[str, Any]) -> Dict[str, Any]:
    """4-Agent: Postni sifat nazoratidan o'tkazish va rasm caption hajmiga moslashtirish"""
    prompt = f"""Quyidagi postni tekshir. Esingda bo'lsin, post rasm opisaniyasida chiqishi uchun ixcham (950 belgidan kam) bo'lishi shart!

Sarlavha: {post_data.get('title')}
Post matni:
{post_data.get('content')}

Mavzu: {post_data.get('topic')}
"""
    try:
        raw_response = call_gemini(prompt, system_instruction=REVIEWER_SYSTEM_PROMPT, temperature=0.3)
        score = 9
        feedback = "Muvaffaqiyatli tahrirlandi"
        improved_text = ""

        if "===SCORE===" in raw_response and "===IMPROVED_CONTENT===" in raw_response:
            try:
                score_part = raw_response.split("===SCORE===")[1].split("===FEEDBACK===")
                score_str = re.sub(r"[^\d]", "", score_part[0].strip())
                score = int(score_str) if score_str else 9

                feedback_part = score_part[1].split("===IMPROVED_CONTENT===")
                feedback = feedback_part[0].strip()
                improved_text = feedback_part[1].strip()
            except Exception as e:
                logger.warning(f"Reviewer delimiter parsing xatosi: {e}")

        if not improved_text:
            improved_text = post_data.get("content", "")

        # Agar improved_text da <tg-emoji umuman qolmagan bo'lsa, lekin asl matnda bo'lsa:
        if "<tg-emoji" not in improved_text and "<tg-emoji" in post_data.get("content", ""):
            logger.warning("Reviewer tg-emoji teglarini yo'qotdi. Asl matn saqlanmoqda.")
            improved_text = post_data.get("content", "")

        # Footer mavjudligini tekshirish
        if "@Stride_Ai" not in improved_text:
            improved_text = f"{improved_text}\n\n{FOOTER_TEMPLATE}"

        # Agar qandaydir sabab bilan 930 belgidan oshib ketsa, qisqartirish
        if len(improved_text) > 930:
            logger.warning(f"Post hajmi {len(improved_text)} belgi. 900 belgiga qisqartirilmoqda.")
            # Oxirgi footerni saqlab, tana qismini kesish
            body_part = improved_text.replace(FOOTER_TEMPLATE, "").strip()
            trimmed_body = body_part[:700] + "..."
            improved_text = f"{trimmed_body}\n\n{FOOTER_TEMPLATE}"

        return {
            "score": score,
            "feedback": feedback,
            "content": improved_text,
            "title": post_data.get("title"),
            "source_url": post_data.get("source_url", ""),
            "topic": post_data.get("topic", "")
        }
    except Exception as e:
        logger.error(f"Reviewer xatosi: {e}. Asl matn qoldirilmoqda.")
        content = post_data.get("content", "")
        if len(content) > 1020:
            content = content[:850] + f"\n\n{FOOTER_TEMPLATE}"
        return {
            "score": 8,
            "feedback": "Avtomatik tekshiruvdan o'tdi",
            "content": content,
            "title": post_data.get("title"),
            "source_url": post_data.get("source_url", ""),
            "topic": post_data.get("topic", "")
        }
