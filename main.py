import os
import sys
import logging
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram.ext import ApplicationBuilder
from config import TELEGRAM_BOT_TOKEN, ADMIN_CHAT_ID, CHANNEL_ID, BOT_USERNAME
from bot.handlers import register_handlers
from bot.scheduler import setup_scheduler
from database import init_db

# Render Web Service uchun yengil HTTP server (PORT ni band qilish va Free planda ishlash uchun)
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Stride AI Bot is running 24/7!")

    def log_message(self, format, *args):
        pass  # Shovqinli loglarni o'chirish

def start_health_server():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()

# Logging sozlash
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("StrideAI")

async def post_init(application):
    """Bot ishga tushganda bajariladigan funksiya"""
    logger.info("Database tekshirilmoqda...")
    init_db()
    
    logger.info("Jadval (Scheduler) ishga tushirilmoqda...")
    setup_scheduler(application.bot)
    
    # Adminga bot ishga tushgani haqida bildirishnoma
    if ADMIN_CHAT_ID:
        try:
            await application.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=(
                    "🤖 <b>Stride AI avtomatlashtirish boti muvaffaqiyatli ishga tushdi!</b>\n\n"
                    f"📢 Kanal: <b>{CHANNEL_ID}</b>\n"
                    "⚙️ 5 ta agent to'liq tayyor holatda.\n"
                    "🚀 Sinab ko'rish uchun <code>/newpost</code> buyrug'ini bosing!"
                ),
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Adminga start xabari yuborilmadi: {e}")

async def error_handler(update: object, context):
    """Global xatoliklarni ushlab qolish va loglash"""
    logger.error(f"Xatolik yuz berdi: {context.error}", exc_info=context.error)
    if update and hasattr(update, 'effective_message') and update.effective_message:
        try:
            await update.effective_message.reply_text(
                f"⚠️ Xatolik yuz berdi: {context.error}"
            )
        except Exception:
            pass

def main():
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN topilmadi! Iltimos, .env faylini tekshiring.")
        sys.exit(1)
        
    logger.info(f"Stride AI Bot ishga tushmoqda... (Kanal: {CHANNEL_ID})")
    
    app = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .build()
    )
    
    register_handlers(app)
    app.add_error_handler(error_handler)
    
    # Render uchun HTTP health serverni alohida oqimda (thread) ishga tushirish
    threading.Thread(target=start_health_server, daemon=True).start()
    logger.info("Health server ishga tushdi.")
    
    logger.info("Bot polling rejimida ishlamoqda...")
    app.run_polling(drop_pending_updates=False)

if __name__ == "__main__":
    main()
