# Stride AI — Bepul 24/7 Bulutga (Render.com) O'rnatish Qo'llanmasi

Ushbu qo'llanma orqali siz botni noutbukingiz o'chiq tursa ham internetda 24 soat to'xtovsiz ishlaydigan qilib **Render.com** platformasiga 100% BEPUL joylashtirishingiz mumkin.

---

### 1-Qadam: GitHub'ga yuklash
1. [github.com](https://github.com) ga kiring va yangi shaxsiy (Private yoki Public) repozitoriy oching (masalan: `stride-ai-bot`).
2. Kompyuteringizdagi `Stride Ai` papkasini GitHub repozitoriyingizga push qiling:
   ```bash
   git init
   git add .
   git commit -m "Stride AI bot"
   git branch -M main
   git remote add origin https://github.com/USERNAME/stride-ai-bot.git
   git push -u origin main
   ```

---

### 2-Qadam: Render.com da bepul ishga tushirish
1. [render.com](https://render.com) saytiga kiring va GitHub profilingiz orqali ro'yxatdan o'ting (kredit karta talab qilinmaydi).
2. **New +** tugmasini bosing va **Background Worker** (yoki Web Service) ni tanlang.
3. GitHub repozitoriyingizni (`stride-ai-bot`) tanlang.
4. Quyidagi sozlamalarni kiriting:
   * **Name**: `stride-ai-bot`
   * **Region**: `Frankfurt (EU Central)` yoki `Oregon (US West)`
   * **Branch**: `main`
   * **Runtime**: `Python 3`
   * **Build Command**: `pip install -r requirements.txt`
   * **Start Command**: `python main.py`
   * **Instance Type**: **Free** ($0/month)
5. **Environment Variables** (Sozlamalar) bo'limiga `.env` dagi parametrlarni kiriting:
   * `TELEGRAM_BOT_TOKEN` = `your_telegram_bot_token_here`
   * `CHANNEL_ID` = `@Stride_Ai`
   * `BOT_USERNAME` = `@StrideAiiBot`
   * `ADMIN_CHAT_ID` = `your_numeric_admin_id_here`
   * `GEMINI_API_KEY` = `your_gemini_api_key_here`
   * `GEMINI_MODEL` = `gemini-3.6-flash`
   * `SCHEDULE_HOURS` = `09:00,12:30,15:30,18:30,21:30`
6. **Create Worker** tugmasini bosing!

---

### 3-Qadam: Natija
* Render 1-2 daqiqa ichida barcha kutubxonalarni o'rnatib, botni ishga tushiradi.
* Shaxsiy Telegramingizga: *"🤖 Stride AI avtomatlashtirish boti muvaffaqiyatli ishga tushdi!"* degan xabar keladi.
* Endi noutbukingizni bemalol o'chirib qo'ysangiz ham, bot bulutda 24/7 ishlab, belgilangan soatlarda yangi postlarni Telegramingizga yuborib turadi!
