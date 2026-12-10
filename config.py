import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@Stride_Ai")
BOT_USERNAME = os.getenv("BOT_USERNAME", "@StrideAiiBot")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
raw_keys = os.getenv("GEMINI_API_KEYS", GEMINI_API_KEY)
GEMINI_API_KEYS = [k.strip() for k in raw_keys.split(",") if k.strip()]
if not GEMINI_API_KEYS and GEMINI_API_KEY:
    GEMINI_API_KEYS = [GEMINI_API_KEY]
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "stride_ai.db")

# Parse schedule times
SCHEDULE_TIMES = [t.strip() for t in os.getenv("SCHEDULE_HOURS", "09:00,12:30,15:30,18:30,21:30").split(",") if t.strip()]

# Verified Telegram Premium Custom Emojis from @Stride_Ai
CUSTOM_EMOJIS = {
    # Headers / Sarlavhalar
    "ai": {"id": "5433903768615790484", "char": "🧠"},
    "trend": {"id": "5244837092042750681", "char": "📈"},
    "fire": {"id": "5363867128489323430", "char": "🔥"},
    "blast": {"id": "5415803084213329506", "char": "💥"},
    "code": {"id": "5321060112868056372", "char": "💻"},
    "telegram": {"id": "5251489485283140234", "char": "✈️"},
    "web": {"id": "5436240965264226153", "char": "🌐"},
    # Bullets & Paragraphs
    "check": {"id": "5273805757396031980", "char": "✅"},
    "green_check": {"id": "5316653334688446735", "char": "✅"},
    "devil": {"id": "5273849153745592110", "char": "😈"},
    "desktop": {"id": "4992752147041878773", "char": "🖥"},
    "star": {"id": "5442988938706823136", "char": "💫"},
    "money": {"id": "5379932110062629707", "char": "💸"},
    "shock": {"id": "5370810157871667232", "char": "😱"},
    "takeaway": {"id": "5258247264136082007", "char": "🫴"},
    "step": {"id": "5319119947291440757", "char": "🦶"},
    "down": {"id": "5470177992950946662", "char": "👇"},
    # Footer & Channel signature
    "skull": {"id": "5359760504099182963", "char": "💀"},
    "verified": {"id": "5273805757396031980", "char": "✅"}
}

# Post Footer Template with Premium Custom Emojis (identical to channel style)
FOOTER_TEMPLATE = f"""Bizni kuzatishda davom eting <tg-emoji emoji-id="{CUSTOM_EMOJIS['skull']['id']}">💀</tg-emoji>

- - - - - - - - - - - - - - - - - - - - - - - -

<tg-emoji emoji-id="{CUSTOM_EMOJIS['verified']['id']}">✅</tg-emoji> {CHANNEL_ID}
🤖 {BOT_USERNAME}"""
