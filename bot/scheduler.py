import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from config import SCHEDULE_TIMES
from agents.pipeline import generate_full_post_pipeline
from bot.handlers import send_post_for_approval

logger = logging.getLogger(__name__)

async def scheduled_post_job(bot):
    """Rejalashtirilgan vaqtda yangi post yaratib, adminga yuborish vazifasi"""
    logger.info("⏰ Rejali vaqt keldi: Yangi post avtomatik generatsiya qilinmoqda...")
    try:
        post = generate_full_post_pipeline()
        post_id = post["post_id"]
        logger.info(f"Post tayyorlandi (ID: #{post_id}). Adminga yuborilmoqda...")
        await send_post_for_approval(bot, post_id)
    except Exception as e:
        logger.error(f"Rejali post generatsiyasida xatolik: {e}", exc_info=True)

def setup_scheduler(bot) -> AsyncIOScheduler:
    """Kuniga 5 ta vaqt bo'yicha cron triggerlarni sozlash"""
    scheduler = AsyncIOScheduler(timezone="Asia/Tashkent")
    
    for time_str in SCHEDULE_TIMES:
        try:
            hour, minute = time_str.split(":")
            trigger = CronTrigger(hour=int(hour), minute=int(minute), timezone="Asia/Tashkent")
            scheduler.add_job(
                scheduled_post_job,
                trigger=trigger,
                args=[bot],
                name=f"Post_Job_{time_str}",
                misfire_grace_time=300
            )
            logger.info(f"📅 Reja qo'shildi: {time_str} (Asia/Tashkent)")
        except Exception as e:
            logger.error(f"Vaqtni qo'shishda xato ({time_str}): {e}")
            
    scheduler.start()
    return scheduler
