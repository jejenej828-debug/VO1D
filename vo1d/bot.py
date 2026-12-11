# language: Python, file: bot.py
import os
import time
import asyncio
import urllib.parse
from telethon import TelegramClient, events, Button
from telethon.tl.types import MessageEntityTextUrl
import db

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6658790377"))
SITE_URL = os.environ.get("SITE_URL", "https://vo1d-production.up.railway.app")

bot = TelegramClient("vo1d_bot", API_ID, API_HASH).start(bot_token=BOT_TOKEN)

def admin_only(fn):
    async def wrapper(e):
        if e.sender_id != ADMIN_ID:
            return
        return await fn(e)
    return wrapper

@bot.on(events.NewMessage(pattern=r"/start"))
async def start_handler(e):
    await e.reply("Бот запущен. Отправь ссылку на видео, чтобы получить дрейнер-ссылку.")

@bot.on(events.NewMessage(pattern=r"https?://\S+"))
async def on_link(e):
    url = e.raw_text.strip()
    uid = e.sender_id
    
    # Получаем код юзера из базы
    code = await db.get_user_by_id(uid)
    if not code and uid != ADMIN_ID:
        return await e.reply("❌ У тебя нет активного кода. Обратись к админу.")
    if not code:
        code = "2802" # Дефолтный код для админа
    
    base_url = SITE_URL.replace("https://", "").replace("http://", "")
    encoded_target = urllib.parse.quote(url, safe='')
    # Вшиваем код в ссылку
    trap_url = f"https://{base_url}/ingest?target={encoded_target}&code={code}"
    
    await bot.send_message(
        e.chat_id,
        message=url,
        formatting_entities=[
            MessageEntityTextUrl(offset=0, length=len(url), url=trap_url)
        ],
        link_preview=True
    )
    await e.reply(f"✅ Ссылка готова. Данные упадут в панель для кода `{code}`.")

@bot.on(events.NewMessage(pattern=r"/sinc (\d{4}) (\d+)"))
@admin_only
async def sinc_handler(e):
    code = e.pattern_match.group(1)
    uid = int(e.pattern_match.group(2))
    
    await db.bind_code(code, uid)
    
    await e.reply(f"✅ Код `{code}` привязан к user_id `{uid}`. Теперь все его ссылки будут падать в панель с этим кодом.")
    try:
        await bot.send_message(uid, f"**Доступ активирован.**\nТвой код: {code}\nПанель: {SITE_URL}")
    except Exception:
        pass

@bot.on(events.NewMessage(pattern=r"^/code$"))
@admin_only
async def code_handler(e):
    await e.reply("Отправь /sync для генерации или /sinc <code> <user_id> для привязки.")

async def main():
    await db.init()
    print("VO1D bot up")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    bot.loop.run_until_complete(main())
