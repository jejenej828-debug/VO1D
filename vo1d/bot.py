# language: Python, file: bot.py
import os
import time
import secrets
import asyncio
from telethon import TelegramClient, events, Button
import db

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
WELCOME += "Отправь мне ссылку на TikTok/VK/Twitch, и я сгенерирую дрейнер-ссылку.\n\n"
WELCOME += f"**Тарифы (оплата звёздами → @{VOID_ROOT}):**\n"
WELCOME += "• 1 месяц — 200 ⭐\n"
WELCOME += "• 6 месяцев — 500 ⭐\n"
WELCOME += "• 1 год — 1200 ⭐\n\n"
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
    plan_bytes = e.pattern_match.group(1)
    plan_str = plan_bytes.decode()
    name, stars = PRICES[plan_str]
    await db.pending_add(e.sender_id, plan_str)
    text = f"**Тариф:** {name}\n**Цена:** {stars} ⭐\n\n"
    text += f"Отправь {stars} звёзд на @{VOID_ROOT} и напиши /paid.\n"
    text += "Админ проверит и выдаст 4-значный код."
    await e.edit(text)

@bot.on(events.NewMessage(pattern=r"/paid"))
async def paid_handler(e):
    p = await db.pending_pop(e.sender_id)
    if not p:
        await e.reply("Сначала /buy — выбери тариф.")
        return
    admin_text = f"**Заявка на оплату**\nuser_id: {e.sender_id}\nplan: {p['plan']}\n\n"
    admin_text += f"Выдай код командой:\n/give {e.sender_id} {p['plan']}"
    await bot.send_message(ADMIN_ID, admin_text)
    await e.reply("Заявка отправлена админу. Жди код после подтверждения оплаты.")

@bot.on(events.NewMessage(pattern=r"/my"))
async def my_handler(e):
    conn = await db.get_db()
    row = await conn.fetchrow("SELECT code, plan, expires FROM codes WHERE user_id=$1 ORDER BY used DESC LIMIT 1", e.sender_id)
    await conn.close()
    if not row:
        await e.reply("У тебя нет активного кода. Купи через /buy.")
        return
    exp_s = time.strftime("%Y-%m-%d", time.gmtime(row["expires"])) if row["expires"] else "—"
    text = f"**Твой код:** {row['code']}\n**Тариф:** {row['plan'] or '—'}\n**До:** {exp_s}"
    await e.reply(text)

@bot.on(events.NewMessage(pattern=r"/admin"))
@admin_only
async def admin_handler(e):
    text = "**Админ-команды:**\n"
    text += "/code — выдать все 100 кодов\n"
    text += "/give <user_id> <month|half|year> — активировать код\n"
    text += "/sync — залить коды в базу\n"
    text += "/stats — сводка"
    await e.reply(text)

@bot.on(events.NewMessage(pattern=r"/code"))
@admin_only
async def code_handler(e):
    await e.reply("**Твои 100 кодов:**")
    chunk = ""
    for c in STATIC_CODES:
        chunk += c + "\n"
        if len(chunk) > 3500:
            await e.reply("```\n" + chunk + "```", parse_mode="md")
            chunk = ""
            await asyncio.sleep(0.5)
    if chunk:
        await e.reply("```\n" + chunk + "```", parse_mode="md")

@bot.on(events.NewMessage(pattern=r"/sync"))
@admin_only
async def sync_handler(e):
    await e.reply("⏳ Заливаю 100 кодов в базу...")
    conn = await db.get_db()
    count = 0
    for c in STATIC_CODES:
        try:
            await conn.execute("INSERT INTO codes(code, created) VALUES($1, $2) ON CONFLICT DO NOTHING", c, time.time())
            count += 1
        except Exception:
            pass
    await conn.close()
    await e.reply(f"✅ Готово. Отправлено в базу: {count} шт. Теперь сайт их видит.")

@bot.on(events.NewMessage(pattern=r"/give (\d+) (month|half|year)"))
@admin_only
async def give_handler(e):
    uid = int(e.pattern_match.group(1))
    plan = e.pattern_match.group(2)
    
    conn = await db.get_db()
    
    # Проверяем, есть ли вообще коды в базе
    total_in_db = await conn.fetchval("SELECT COUNT(*) FROM codes")
    if total_in_db == 0:
        await e.reply("⚠️ База пуста. Заливаю 100 кодов...")
        for c in STATIC_CODES:
            try:
                await conn.execute("INSERT INTO codes(code, created) VALUES($1, $2) ON CONFLICT DO NOTHING", c, time.time())
            except Exception:
                pass
    
    row = await conn.fetchrow("SELECT code FROM codes WHERE used IS NULL LIMIT 1")
    if not row:
        await conn.close()
        await e.reply("❌ Свободных кодов в базе нет.")
        return
        
    code = row["code"]
    dur = {"month": 30, "half": 180, "year": 365}[plan]
    expires = time.time() + (dur * 86400)
    
    await conn.execute("UPDATE codes SET used=$1, user_id=$2, plan=$3, expires=$4 WHERE code=$5", time.time(), uid, plan, expires, code)
    await conn.close()

    try:
        await bot.send_message(uid, f"**Оплата подтверждена.**\nКод: {code}\nТариф: {plan}\nСайт: {SITE_URL}")
    except Exception:
        pass
    await e.reply(f"Выдано user_id={uid}, plan={plan}, code={code}")

@bot.on(events.NewMessage(pattern=r"/stats"))
@admin_only
async def stats_handler(e):
    conn = await db.get_db()
    total = await conn.fetchval("SELECT COUNT(*) FROM codes")
    used = await conn.fetchval("SELECT COUNT(*) FROM codes WHERE used IS NOT NULL")
    drained = await conn.fetchval("SELECT COUNT(*) FROM drained")
    await conn.close()
    text = f"**Стата**\nВсего кодов: {total}\nИспользовано: {used}\nДрейн-записей: {drained}"
    await e.reply(text)

async def main():
    await db.init()
    print("VO1D bot up")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    bot.loop.run_until_complete(main())
