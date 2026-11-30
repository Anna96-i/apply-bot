import asyncio
import html
import json
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, WebAppInfo

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"].strip())
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://comforting-cendol-b14b99.netlify.app").strip()
CONTACT = os.environ.get("CONTACT", "@anya_t2").strip()

bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

LABELS = [
    ("name", "Имя"),
    ("dest", "Направление"),
    ("dates", "Даты вылета"),
    ("nights", "Ночей"),
    ("from", "Город вылета"),
    ("people", "Состав"),
    ("budget", "Бюджет"),
    ("wish", "Пожелания"),
    ("contact", "Связь"),
    ("consent", "Согласие на обработку ПД"),
]


def kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Подобрать тур", web_app=WebAppInfo(url=WEBAPP_URL))]],
        resize_keyboard=True,
    )


@dp.message(CommandStart())
async def start(m: Message):
    await m.answer(
        "Привет! Я помогу подобрать тур.\n\n"
        "Нажмите кнопку «Подобрать тур» внизу, заполните короткую форму, "
        "и я пришлю варианты с ценами.\n\n"
        "Отправляя форму, вы соглашаетесь на обработку персональных данных "
        "(имя, контакты, параметры поездки) для подбора тура. "
        f"Отозвать согласие можно, написав {CONTACT}.",
        reply_markup=kb(),
    )


@dp.message(F.web_app_data)
async def on_form(m: Message):
    try:
        data = json.loads(m.web_app_data.data)
        if not isinstance(data, dict):
            raise ValueError("not a dict")
    except Exception as e:
        logging.error("bad form data: %s", e)
        await m.answer(f"Не получилось прочитать заявку. Напишите мне напрямую: {CONTACT}", reply_markup=kb())
        return

    lines = []
    for key, label in LABELS:
        val = str(data.get(key, "")).strip()[:400]
        if val:
            lines.append(f"<b>{label}:</b> {html.escape(val)}")

    u = m.from_user
    who = f"@{u.username}" if u.username else f'<a href="tg://user?id={u.id}">{html.escape(u.full_name)}</a>'
    text = "🆕 <b>Новая заявка на тур</b>\n\n" + "\n".join(lines) + f"\n\n<b>Telegram клиента:</b> {who}"
    try:
        await bot.send_message(ADMIN_CHAT_ID, text)
    except Exception as e:
        logging.error("cannot notify admin: %s", e)
    await m.answer(
        "Спасибо! Заявка получена. Скоро пришлю варианты с ценами.\n"
        f"Если что-то срочное, пишите: {CONTACT}",
        reply_markup=kb(),
    )


@dp.message()
async def other(m: Message):
    await m.answer(
        f"Нажмите кнопку «Подобрать тур» внизу или напишите мне: {CONTACT}",
        reply_markup=kb(),
    )


async def main():
    await bot.delete_webhook(drop_pending_updates=False)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
