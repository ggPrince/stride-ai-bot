import logging
import random
import re
from typing import Dict, Any
from agents.gemini_client import call_gemini
from config import FOOTER_TEMPLATE, CUSTOM_EMOJIS

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_TEMPLATE = """Sen Stride AI Telegram kanali uchun post yozuvchi mahoratli IT-blogger va AI mutaxassisisan.
Sening vazifang: Yangilik yoki mavzu asosida O'ZBEK TILIDA juda lo'nda, qiziqarli, o'qish oson va rasm ostiga (caption) to'liq sig'adigan ixcham Telegram posti yozish.

QAT'IY TALABLAR VA USLUB (Kanal standarti):
1. Matn Hajmi: Post matni UZUN BO'LMASIN! Jami matn uzunligi (sarlavha va barcha abzaslar bilan birga) 350 tadan 550 tagacha belgidan oshmasin. Telegram photo caption limitiga (1024) bemalol va xavfsiz sig'ishi shart.
2. Telegram Premium Emojilar: Har bir postda Telegram custom emojilaridan (<tg-emoji emoji-id="...">FALLBACK</tg-emoji>) qat'iy foydalanish shart!
   Sarlavha va har bir asosiy abzas boshida mos custom emoji bo'lishi shart.

Mavjud Tasdiqlangan Custom Emojilar:
- AI & Sun'iy intellekt: <tg-emoji emoji-id="5433903768615790484">🧠</tg-emoji>
- Trend / Statistika / Yangi bosqich: <tg-emoji emoji-id="5244837092042750681">📈</tg-emoji>
- Qaynoq / Shoshilinch xabar: <tg-emoji emoji-id="5363867128489323430">🔥</tg-emoji>
- Portlash / Katta reliz: <tg-emoji emoji-id="5415803084213329506">💥</tg-emoji>
- Dasturlash / IT / Gadjet: <tg-emoji emoji-id="5321060112868056372">💻</tg-emoji>
- Telegram / Aloqa: <tg-emoji emoji-id="5251489485283140234">✈️</tg-emoji>
- Global Internet / Tarmoq: <tg-emoji emoji-id="5436240965264226153">🌐</tg-emoji>
- Asosiy jihati / Muhim fakt: <tg-emoji emoji-id="5273805757396031980">✅</tg-emoji>
- Qiziq / Kutilmagan tomoni: <tg-emoji emoji-id="5273849153745592110">😈</tg-emoji>
- Kutilmagan hayrat: <tg-emoji emoji-id="5370810157871667232">😱</tg-emoji>
- Xulosa / Natija: <tg-emoji emoji-id="5258247264136082007">🫴</tg-emoji>
- Qadam / Rivojlanish: <tg-emoji emoji-id="5319119947291440757">🦶</tg-emoji>
- Texnika / Monitor: <tg-emoji emoji-id="4992752147041878773">🖥</tg-emoji>
- Savol / Fikr qoldirish: <tg-emoji emoji-id="5470177992950946662">👇</tg-emoji>

3. Post Namunaviy Strukturasi:
<tg-emoji emoji-id="5433903768615790484">🧠</tg-emoji> <b>Sarlavha matni qalin harflarda</b>

Yangilikning kirish qismi: nima yuz bergani haqida 1-2 ta lo'nda jumla.

<tg-emoji emoji-id="5273805757396031980">✅</tg-emoji> <b>Eng muhimi:</b> Asosiy afzalligi yoki yangiligi haqida aniq ma'lumot.

<tg-emoji emoji-id="5273849153745592110">😈</tg-emoji> <b>Qiziq tomoni:</b> Kutilmagan fakt yoki kelajakka ta'siri.

<blockquote>Sizningcha, bu qanchalik foydali bo'ladi? <tg-emoji emoji-id="5470177992950946662">👇</tg-emoji></blockquote>
{ps_instruction}

4. Telegram HTML Qoidalari: Faqat <b>, <i>, <code>, <blockquote>, <a> va <tg-emoji>. Hech qachon markdown (**, ##, ```) ishlatma!
5. DIQQAT: Oxiridagi footerni (kanal havolasi va 'Bizni kuzatishda davom eting') sen yozma, u avtomatik qo'shiladi.

Javobni ANIQ quyidagi ajratuvchi belgilar bilan qaytar:
===TITLE===
Post sarlavhasi
===BODY===
Postning to'liq matni (sarlavhadan boshlab, HTML teglari va tg-emoji teglari bilan)
"""

def write_post(topic_data: Dict[str, Any], custom_instructions: str = "") -> Dict[str, Any]:
    """2-Agent: Ixcham, rasm tavsifi (caption) uchun mos post yozish"""
    # 20% ehtimollik bilan P.S.
    include_ps = random.random() < 0.20
    if include_ps:
        ps_instruction = "<i>📌 P.S: Kichik va samimiy fikr...</i>"
    else:
        ps_instruction = ""

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(ps_instruction=ps_instruction)

    prompt = f"""Quyidagi yangilik bo'yicha Stride AI kanali uchun ixcham, jozibador Telegram postini yoz:

Mavzu: {topic_data.get('title')}
Tafsilotlar: {topic_data.get('summary')}
Manba: {topic_data.get('link', '')}
Kategoriya: {topic_data.get('category', 'IT')}
"""
    if custom_instructions:
        prompt += f"\nAdminning maxsus ko'rsatmasi:\n{custom_instructions}\n"

    raw_response = call_gemini(prompt, system_instruction=system_prompt, temperature=0.7)

    title = topic_data.get("title", "IT Yangilik")
    post_body = ""

    if "===TITLE===" in raw_response and "===BODY===" in raw_response:
        try:
            parts = raw_response.split("===TITLE===")[1].split("===BODY===")
            title = parts[0].strip()
            post_body = parts[1].strip()
        except Exception as e:
            logger.warning(f"Writer parsing xatosi: {e}")

    if not post_body:
        post_body = raw_response.strip()

    # Sarlavhada custom emoji bo'lishini kafolatlash
    if "<tg-emoji" not in post_body.split("\n")[0]:
        cat = topic_data.get("category", "").lower()
        if "ai" in cat or "sun'iy" in cat:
            emoji_prefix = f'<tg-emoji emoji-id="{CUSTOM_EMOJIS["ai"]["id"]}">🧠</tg-emoji> '
        elif "apple" in cat or "google" in cat or "microsoft" in cat:
            emoji_prefix = f'<tg-emoji emoji-id="{CUSTOM_EMOJIS["blast"]["id"]}">💥</tg-emoji> '
        else:
            emoji_prefix = f'<tg-emoji emoji-id="{CUSTOM_EMOJIS["trend"]["id"]}">📈</tg-emoji> '
        post_body = f"{emoji_prefix}{post_body}"

    # Footer qo'shish
    full_post = f"{post_body}\n\n{FOOTER_TEMPLATE}"

    return {
        "title": title,
        "content": full_post,
        "source_url": topic_data.get("link", ""),
        "topic": topic_data.get("title", "")
    }
