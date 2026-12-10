import os
import logging
from typing import Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    ContextTypes,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters
)

from config import ADMIN_CHAT_ID, CHANNEL_ID, BOT_USERNAME
from database import (
    get_post_by_id,
    update_post_status,
    update_post_content,
    update_post_admin_message,
    get_recent_posts
)
from agents.pipeline import generate_full_post_pipeline
from agents.writer import write_post
from agents.reviewer import review_and_refine

logger = logging.getLogger(__name__)

# Admin edit state: {admin_chat_id: post_id}
PENDING_EDITS = {}

def get_post_keyboard(post_id: int) -> InlineKeyboardMarkup:
    """Post ostidagi 3 ta boshqaruv tugmasi"""
    keyboard = [
        [
            InlineKeyboardButton("🟢 Tasdiqlash", callback_data=f"approve_{post_id}"),
            InlineKeyboardButton("✏️ O'zgartirish", callback_data=f"edit_{post_id}"),
            InlineKeyboardButton("🔴 Bekor qilish", callback_data=f"reject_{post_id}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def sanitize_caption(text: str) -> str:
    """Telegram caption uzunligi 1024 belgidan oshmasligini kafolatlash"""
    if len(text) <= 1024:
        return text
    from config import FOOTER_TEMPLATE
    body = text.replace(FOOTER_TEMPLATE, "").strip()
    allowed_body_len = 1020 - len(FOOTER_TEMPLATE) - 5
    trimmed = body[:allowed_body_len] + "..."
    return f"{trimmed}\n\n{FOOTER_TEMPLATE}"

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start komandasi"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    if chat_id != ADMIN_CHAT_ID:
        await update.message.reply_text(
            f"Salom, {user.first_name}! Bu @Stride_Ai kanalining rasmiy boshqaruv boti.\n"
            f"Kanalimizga obuna bo'ling: {CHANNEL_ID}"
        )
        return
        
    welcome_text = (
        f"👑 <b>Assalomu alaykum, Admin!</b>\n\n"
        f"<b>Stride AI</b> avtomatlashtirish tizimi tayyor holatda!\n\n"
        f"📌 <b>Asosiy buyruqlar:</b>\n"
        f"🚀 /newpost — Yangi post va rasmiy surat topish (avtomatik rejim)\n"
        f"💡 /newpost [mavzu] — Aniq belgilangan mavzuda post tayyorlash\n"
        f"📊 /status — Tizim statistikasi va rejalarni ko'rish\n"
        f"❓ /help — Qo'llanma\n\n"
        f"Kanal: <b>{CHANNEL_ID}</b>\n"
        f"Suratlar: Internetdagi rasmiy manbalardan 100% mos olinadi va post rasm opisaniyasida chiqadi."
    )
    await update.message.reply_text(welcome_text, parse_mode=ParseMode.HTML)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/help komandasi"""
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return
        
    help_text = (
        "📖 <b>Stride AI Bot Qo'llanmasi:</b>\n\n"
        "1. <b>Rasm va Postlar</b>: Har bir post internetdan 100% mos rasmiy fotosurat bilan birga tayyorlanadi va matn rasm opisaniyasida (caption) bo'ladi.\n\n"
        "2. <b>Tugmalar vazifasi</b>:\n"
        "• 🟢 <b>Tasdiqlash</b> — Postni rasm va matni bilan birga darhol kanalga chiqaradi.\n"
        "• ✏️ <b>O'zgartirish</b> — Postga qo'shimcha ko'rsatma berish yoki qayta yozdirish.\n"
        "• 🔴 <b>Bekor qilish</b> — Postni bekor qilish.\n\n"
        "3. <b>Tezkor buyruqlar</b>:\n"
        "• <code>/newpost</code> — Yangi trend post yaratish.\n"
        "• <code>/newpost Gemini 2.0 yangiliklari</code> — Aniq mavzuda tayyorlash."
    )
    await update.message.reply_text(help_text, parse_mode=ParseMode.HTML)

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/status komandasi: tizim statistikasi"""
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return
        
    recent = get_recent_posts(limit=5)
    from config import SCHEDULE_TIMES
    
    status_text = (
        f"📊 <b>Stride AI Tizim Holati:</b>\n\n"
        f"🤖 Bot: @{BOT_USERNAME.lstrip('@')}\n"
        f"📢 Kanal: {CHANNEL_ID}\n"
        f"⏰ Rejalashtirilgan vaqtlar: <code>{', '.join(SCHEDULE_TIMES)}</code>\n\n"
        f"📝 <b>So'nggi postlar:</b>\n"
    )
    
    if not recent:
        status_text += "<i>Hozircha postlar mavjud emas.</i>"
    else:
        for p in recent:
            st_icon = "🟢" if p['status'] == 'published' else ("⏳" if p['status'] == 'pending' else "🔴")
            status_text += f"• [{st_icon} #{p['id']}] {p['title'][:35]}... (<i>{p['status']}</i>)\n"
            
    await update.message.reply_text(status_text, parse_mode=ParseMode.HTML)

async def newpost_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/newpost komandasi: Yangi post generatsiyasi"""
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return
        
    custom_instructions = " ".join(context.args) if context.args else ""
    
    status_msg = await update.message.reply_text(
        "⏳ <b>Agentlar ishga tushdi:</b>\n"
        "• Trend IT/AI yangilik tanlanmoqda...\n"
        "• Rasmiy manbadan 100% mos rasm olinmoqda...\n"
        "• Rasm tavsifiga mos ixcham post yozilmoqda...",
        parse_mode=ParseMode.HTML
    )
    
    try:
        post = generate_full_post_pipeline(custom_instructions=custom_instructions)
        await status_msg.delete()
        await send_post_for_approval(context.bot, post["post_id"])
    except Exception as e:
        logger.error(f"Yangi post yaratishda xatolik: {e}")
        await status_msg.edit_text(f"❌ Xatolik yuz berdi: {e}")

async def send_post_for_approval(bot, post_id: int):
    """Tayyor postni adminga QAT'IY RASM OPISANIYASIDA (caption) yuborish"""
    post = get_post_by_id(post_id)
    if not post:
        logger.error(f"Post topilmadi: {post_id}")
        return

    content = sanitize_caption(post["content"])
    local_image = post.get("local_image_path")
    reply_markup = get_post_keyboard(post_id)
    
    msg = None
    if local_image and os.path.exists(local_image):
        with open(local_image, "rb") as photo:
            msg = await bot.send_photo(
                chat_id=ADMIN_CHAT_ID,
                photo=photo,
                caption=content,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup
            )
    elif post.get("image_url"):
        msg = await bot.send_photo(
            chat_id=ADMIN_CHAT_ID,
            photo=post["image_url"],
            caption=content,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup
        )
    else:
        # Failsafe: faqat rasm topilmasa matn
        msg = await bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=content,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup
        )

    if msg:
        update_post_admin_message(post_id, msg.message_id)

async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin tugmalarini qayta ishlash"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    action, post_id_str = data.split("_", 1)
    post_id = int(post_id_str)
    
    post = get_post_by_id(post_id)
    if not post:
        await query.edit_message_caption("❌ Post bazadan topilmadi.")
        return

    if action == "approve":
        # Kanalga 100% RASM OPISANIYASIDA chiqarish
        try:
            local_image = post.get("local_image_path")
            content = sanitize_caption(post["content"])
            
            channel_msg = None
            if local_image and os.path.exists(local_image):
                with open(local_image, "rb") as photo:
                    channel_msg = await context.bot.send_photo(
                        chat_id=CHANNEL_ID,
                        photo=photo,
                        caption=content,
                        parse_mode=ParseMode.HTML
                    )
            elif post.get("image_url"):
                channel_msg = await context.bot.send_photo(
                    chat_id=CHANNEL_ID,
                    photo=post["image_url"],
                    caption=content,
                    parse_mode=ParseMode.HTML
                )
            else:
                channel_msg = await context.bot.send_message(
                    chat_id=CHANNEL_ID,
                    text=content,
                    parse_mode=ParseMode.HTML
                )
                
            update_post_status(post_id, "published", channel_message_id=channel_msg.message_id)
            
            success_caption = (
                f"✅ <b>KANALGA CHIQARILDI!</b>\n\n"
                f"{content}"
            )
            success_caption = sanitize_caption(success_caption)
            try:
                if query.message.caption:
                    await query.edit_message_caption(caption=success_caption, parse_mode=ParseMode.HTML)
                else:
                    await query.edit_message_text(text=success_caption, parse_mode=ParseMode.HTML)
            except Exception:
                await query.message.reply_text(f"✅ Kanalga chiqarildi! (ID: #{channel_msg.message_id})")
                
        except Exception as e:
            logger.error(f"Kanalga chiqarishda xatolik: {e}")
            await query.message.reply_text(f"❌ Kanalga nashr qilishda xatolik: {e}")

    elif action == "reject":
        update_post_status(post_id, "rejected")
        rejected_caption = f"🔴 <b>POST BEKOR QILINDI (ID: #{post_id})</b>"
        try:
            if query.message.caption:
                await query.edit_message_caption(caption=rejected_caption, parse_mode=ParseMode.HTML)
            else:
                await query.edit_message_text(text=rejected_caption, parse_mode=ParseMode.HTML)
        except Exception:
            await query.message.reply_text(f"🔴 Post #{post_id} bekor qilindi.")

    elif action == "edit":
        PENDING_EDITS[update.effective_chat.id] = post_id
        await query.message.reply_text(
            f"✏️ <b>Postni o'zgartirish (ID: #{post_id})</b>\n\n"
            f"Iltimos, postga qanday o'zgartirish kiritmoqchi ekanligingizni yozib yuboring (masalan: 'Yana ham qisqartir', 'Boshqacha sarlavha qo'y'):",
            parse_mode=ParseMode.HTML
        )

async def emojis_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/emojis komandasi: Saqlangan Telegram Premium emojilarni ko'rish va qo'shish"""
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return
        
    from database import get_all_custom_emojis
    emojis = get_all_custom_emojis()
    
    msg = (
        "✨ <b>Telegram Premium Emojilar Boshqaruvi:</b>\n\n"
        "Bot postlarda siz yoqtirgan Telegram Premium emojilardan foydalanishi mumkin.\n\n"
        "💡 <b>Yangi premium emoji qo'shish:</b>\n"
        "Shunchaki botga o'zingiz yoqtirgan Premium emojilarni xabar qilib yuboring! Bot ularni avtomatik saqlaydi.\n\n"
        "📋 <b>Hozirda saqlangan Premium Emojilar:</b>\n"
    )
    
    if not emojis:
        msg += "<i>Hozircha saqlangan maxsus emojilar yo'q. Istalgan premium emojini yuborishingiz mumkin!</i>"
    else:
        for idx, e in enumerate(emojis, 1):
            msg += f"{idx}. <tg-emoji emoji-id=\"{e['emoji_id']}\">✨</tg-emoji> (ID: <code>{e['emoji_id']}</code>)\n"
            
    try:
        await update.message.reply_text(msg, parse_mode=ParseMode.HTML)
    except Exception as e:
        logger.warning(f"HTML formatida emojis yuborishda xato: {e}. Oddiy matnda yuborilmoqda.")
        # Failsafe: oddiy matn
        plain_msg = f"✨ Saqlangan Premium Emojilar soni: {len(emojis)} ta.\nYangi emoji qo'shish uchun botga premium emoji yuboring."
        await update.message.reply_text(plain_msg)

async def admin_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Adminning xabarlari (tahrirlash yoki Premium Emojilarni qabul qilish)"""
    chat_id = update.effective_chat.id
    if chat_id != ADMIN_CHAT_ID:
        return
        
    # 1. Premium Custom Emoji larni avtomatik aniqlash va saqlash
    if update.message and update.message.entities:
        from database import save_custom_emoji
        from telegram.constants import MessageEntityType
        
        custom_emoji_entities = [
            e for e in update.message.entities if e.type == MessageEntityType.CUSTOM_EMOJI
        ]
        
        if custom_emoji_entities:
            saved_count = 0
            for ent in custom_emoji_entities:
                emoji_id = ent.custom_emoji_id
                save_custom_emoji(emoji_id=emoji_id, fallback_char="✨")
                saved_count += 1
                
            await update.message.reply_text(
                f"✨ <b>{saved_count} ta Telegram Premium Emoji muvaffaqiyatli saqlandi!</b>\n\n"
                f"Endi Agent 2 (Writer) ushbu emojilardan postlarda foydalanadi.",
                parse_mode=ParseMode.HTML
            )
            return

    # 2. Tahrirlash jarayoni
    if chat_id in PENDING_EDITS:
        post_id = PENDING_EDITS.pop(chat_id)
        admin_instruction = update.message.text
        
        status_msg = await update.message.reply_text(
            f"🔄 <b>Post #{post_id} sizning ko'rsatmangiz bo'yicha qayta ishlanmoqda...</b>",
            parse_mode=ParseMode.HTML
        )
        
        try:
            post = get_post_by_id(post_id)
            topic_data = {
                "title": post.get("title", ""),
                "summary": post.get("topic", "") or post.get("title", ""),
                "link": post.get("source_url", ""),
                "category": "IT"
            }
            draft = write_post(topic_data, custom_instructions=admin_instruction)
            reviewed = review_and_refine(draft)
            
            update_post_content(post_id, reviewed["content"])
            await status_msg.delete()
            await send_post_for_approval(context.bot, post_id)
        except Exception as e:
            logger.error(f"Qayta ishlashda xatolik: {e}")
            await status_msg.edit_text(f"❌ Qayta ishlashda xatolik: {e}")

def register_handlers(app):
    """Bot handlerlarini ro'yxatdan o'tkazish"""
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("newpost", newpost_command))
    app.add_handler(CommandHandler("emojis", emojis_command))
    app.add_handler(CallbackQueryHandler(button_callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, admin_message_handler))
