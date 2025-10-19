import os
import telebot
import requests
import json
import random
import threading

# ==================== TOKEN VA API ====================
# To'g'ridan-to'g'ri yozish yoki Render Environment variables ishlatish mumkin
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN") or "8290284488:AAGi9qwk6zbvS0KNsWCAFgCNohnFaDJ-VKY"
AI_API_KEY = os.environ.get("AI_API_KEY") or "AIzaSyBvmnPOP4OTYTijUocpran0amSiGK0XiaU"

if not TELEGRAM_BOT_TOKEN or not AI_API_KEY:
    raise ValueError("TELEGRAM_BOT_TOKEN yoki AI_API_KEY o'rnatilmagan!")

bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)

# ==================== FLASK ====================
import importlib
import importlib.util

_flask_spec = importlib.util.find_spec("flask")
if _flask_spec is not None:
    flask = importlib.import_module("flask")
    Flask = getattr(flask, "Flask")
    app = Flask(__name__)
else:
    Flask = None
    app = None  # Flask bo'lmasa ishlamaydi, lekin bot ishlaydi

# ==================== FOYDALANUVCHI KONTEXT ====================
user_context = {}

# ==================== /start ====================
@bot.message_handler(commands=['start'])
def start_cmd(message):
    name = getattr(message.from_user, "first_name", None) or "foydalanuvchi"
    bot.reply_to(message, f"👋 Salom, {name}! Qanday yordam bera olaman?")

# ==================== /help ====================
@bot.message_handler(commands=['help'])
def help_cmd(message):
    text = (
        "📘 Yordam:\n"
        "/start - Botni ishga tushirish\n"
        "/help - Yordam olish\n"
        "/about - Bot haqida\n"
        "/clear - Chatni tozalash\n"
        "/mood - AI kayfiyatini bilish\n"
        "/quote - Motivatsion so‘z aytish\n\n"
        "Savolingizni yozing — men sun’iy intellekt yordamchisi sifatida javob beraman 🤖"
    )
    bot.reply_to(message, text)

# ==================== /about ====================
@bot.message_handler(commands=['about'])
def about_cmd(message):
    bot.reply_to(
        message,
        "🤖 Bu bot AI Studio tomonidan yaratilgan sun’iy intellekt yordamchisi.\n"
        "Yaratuvchi: Mahmudjonov\n"
        "Versiya: 2.0"
    )

# ==================== /clear ====================
@bot.message_handler(commands=['clear'])
def clear_cmd(message):
    user_id = message.from_user.id
    user_context[user_id] = []
    bot.reply_to(message, "🧹 Chat tozalandi! Yangi savolingizni yozing.")

# ==================== /mood ====================
@bot.message_handler(commands=['mood'])
def mood_cmd(message):
    moods = ["😊 Juda yaxshi kayfiyatda!", "🤖 Ishlayapman!", "🙃 Yengil holatda!", "😎 Ajoyib kun!", "💭 O‘ylayapman..."]
    bot.reply_to(message, f"Bugungi AI kayfiyati: {random.choice(moods)}")

# ==================== /quote ====================
@bot.message_handler(commands=['quote'])
def quote_cmd(message):
    quotes = [
        "“Hech qachon taslim bo‘lma!” 💪",
        "“Harakat qilgan inson — g‘olib.” 🚀",
        "“Orzular — bu kelajakni yaratadi.” 🌟",
        "“Muvaffaqiyat — qat’iyatli insonlarga nasib etadi.” 🔥"
    ]
    bot.reply_to(message, random.choice(quotes))

# ==================== AI CHAT ====================
@bot.message_handler(func=lambda message: True)
def ai_chat(message):
    user_id = message.from_user.id
    user_text = message.text or ""

    if user_id not in user_context:
        user_context[user_id] = []

    user_context[user_id].append({"role": "user", "content": user_text})
    bot.send_chat_action(message.chat.id, 'typing')

    ai_text = "Kechirasiz, AI javob bera olmadi 😔"
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {AI_API_KEY}"
        }

        data = {
            "model": "gemini-2.0-flash",
            "messages": [
                {"role": "system", "content": "Siz foydalanuvchiga o‘zbek tilida aniq, qisqa va do‘stona tarzda javob beradigan yordamchisiz."},
                *user_context[user_id][-5:]
            ]
        }

        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={AI_API_KEY}",
            headers=headers,
            json=data,
            timeout=15
        )

        # Parse successful response
        if response.status_code == 200:
            try:
                resp_json = response.json()
                # Try common structure, fallback to full json string
                ai_text = (
                    resp_json.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("text", "")
                ) or json.dumps(resp_json, ensure_ascii=False)
            except ValueError:
                ai_text = response.text or ai_text
        else:
            ai_text = f"AI server xatosi: {response.status_code} {response.reason}"

    except requests.exceptions.RequestException as e:
        ai_text = f"So'rov yuborilayotganda xato: {e}"
    except Exception as e:
        ai_text = f"AI bilan ishlashda xatolik: {e}"
    finally:
        # always save assistant reply and send it back
        user_context[user_id].append({"role": "assistant", "content": ai_text})
        bot.reply_to(message, ai_text)