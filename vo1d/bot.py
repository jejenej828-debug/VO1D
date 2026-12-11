# language: Python, file: bot.py
import os, time, asyncio
from telethon import TelegramClient, events, Button

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6658790377"))
VOID_ROOT = os.environ.get("VOID_ROOT", "vo1droot")
SITE_URL = os.environ.get("SITE_URL", "https://vo1d-production.up.railway.app")

STATIC_CODES = [
    "1042", "2189", "3721", "4856", "5910", "6034", "7145", "8290", "9312", "0457",
    "1563", "2648", "3789", "4821", "5934", "6056", "7182", "8231", "9345", "0412",
    "1678", "2754", "3890", "4912", "5043", "6178", "7290", "8345", "9456", "0523",
    "1789", "2865", "3901", "5034", "6145", "7256", "8367", "9478", "0589", "1690",
    "2801", "3912", "5023", "6134", "7245", "8356", "9467", "0578", "1689", "2790",
    "3801", "4912", "5023", "6134", "7245", "8356", "9467", "0578", "1689", "2790",
    "3901", "4012", "5123", "6234", "7345", "8456", "9567", "0678", "1789", "2890",
    "3911", "4022", "5133", "6244", "7355", "8466", "9577", "0688", "1799", "2800",
    "3912", "4023", "5134", "6245", "7356", "8467", "9578", "0689", "1790", "2801",
    "3913", "4024", "5135", "6246", "7357", "8468", "9579", "0690", "1791", "2802"
]

PRICES = {"month": ("1 месяц", 200), "half": ("6 месяцев", 500), "year": ("1 год", 1200)}
bot = TelegramClient("vo1d_bot", API_ID, API_HASH).start(bot_token=BOT_TOKEN)

WELCOME = "**VO1D** — access protocol\n\n"
WELCOME += f"**Тарифы (оплата звёздами → @{VOID_ROOT}):**\n• 1 месяц — 200 ⭐\n• 6 месяцев — 500 ⭐\n• 1 год — 1200 ⭐\n\n"
WELCOME += "Команды:\n/start — меню\n/buy — выбрать тариф\n/my — мой код и срок\n/admin — админка"

def admin_only(fn):
    async def wrapper(e):
        if e.sender_id != ADMIN_ID:
            return
        return await fn(e)
    return wrapper

@bot.on(events.NewMessage(pattern=r"/start"))
async def start_handler(e):
    await e.reply(WELCOME, parse_mode="md")

@bot.on(events.NewMessage(pattern=r"/buy"))
async def buy_handler(e):
    buttons = [
        [Button.inline("1 месяц — 200 ⭐", b"plan:month")],
        [Button.inline("6 месяцев — 500 ⭐", b"plan:half")],
        [Button.inline("1 год — 1200 ⭐", b"plan:year")],
    ]
    await e.reply("Выбери тариф:", buttons=buttons)

@bot.on(events.CallbackQuery(pattern=b"plan:(.+)"))
async def plan_callback(e):
    plan_str = e.pattern_match.group(1).decode()
    name, stars = PRICES[plan_str]
    text = f"**Тариф:** {name}\n**Цена:** {stars} ⭐\n\nОтправь {stars} звёзд на @{VOID_ROOT} и напиши /paid."
    await e.edit(text)

@bot.on(events.NewMessage(pattern=r"/paid"))
async def paid_handler(e):
    await bot.send_message(ADMIN_ID, f"**Заявка на оплату**\nuser_id: {e.sender_id}")
    await e.reply("Заявка отправлена админу. Жди код.")

@bot.on(events.NewMessage(pattern=r"/my"))
async def my_handler(e):
    await e.reply("Коды выдаются админом.")

@bot.on(events.NewMessage(pattern=r"/admin"))
@admin_only
async def admin_handler(e):
    text = "**Админ-команды:**\n/code — выдать все 100 кодов\n/give <user_id> — отправить код юзеру"
    await e.reply(text)

@bot.on(events.NewMessage(pattern=r"/code"))
@admin_only
async def code_handler(e):
    await e.reply("**Твои 100 кодов:**")
    chunk = ""
    for c in STATIC_CODES:
        chunk += c + "\n"
        if len(chunk) > 3000:
            await e.reply("```\n" + chunk + "```", parse_mode="md")
            chunk = ""
            await asyncio.sleep(0.5)
    if chunk:
        await e.reply("```\n" + chunk + "```", parse_mode="md")

@bot.on(events.NewMessage(pattern=r"/give (\d+)"))
@admin_only
async def give_handler(e):
    uid = int(e.pattern_match.group(1))
    # Берем случайный код из списка
    code = STATIC_CODES[int(time.time()) % len(STATIC_CODES)]
    try:
        await bot.send_message(uid, f"**Оплата подтверждена.**\nКод: {code}\nСайт: {SITE_URL}")
    except Exception:
        pass
    await e.reply(f"Выдано user_id={uid}, code={code}")

async def main():
    print("VO1D bot up")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    bot.loop.run_until_complete(main())
