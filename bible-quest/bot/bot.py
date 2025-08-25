import os, asyncio
from aiogram import Bot, Dispatcher
from aiogram.types import Message, WebAppInfo, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")
WEBAPP_URL = os.getenv("WEBAPP_URL")

ADMINS = set()  # заполните своими tg_id (int), например: {123456789}

bot = Bot(BOT_TOKEN, parse_mode="HTML")
dp = Dispatcher()

@dp.message(Command("start"))
async def start(m: Message):
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Открыть игру ▶️", web_app=WebAppInfo(url=WEBAPP_URL))]],
        resize_keyboard=True
    )
    await m.answer("Добро пожаловать в Bible Quest! Нажми кнопку, чтобы открыть мини‑игру.", reply_markup=kb)

@dp.message(Command("post_today"))
async def post_today(m: Message):
    if m.from_user.id not in ADMINS:
        return
    me = await bot.me()
    await bot.send_message(
        chat_id=int(CHANNEL_ID),
        text=f"📖 Bible Quest: вопросы дня и мини‑игра — заходите к боту и жмите «Открыть игру»: @{me.username}"
    )
    await m.answer("Отправлено.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
