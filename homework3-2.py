import asyncio
import os


from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv


def load_token() -> str:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не найден Токен бота, добавьте в .env")
    return token.strip()

dp = Dispatcher()

@dp.message(CommandStart())
async def start_handler(message: Message) -> None:
    name = message.from_user.first_name if message.from_user else "друг"
    await message.answer(
        f"Привет, {name}! Я учебный бот на aiogram.\n"
        "Напишите любое сообщение — я отвечу. Команда /help покажет подсказку."
    )

@dp.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer("Доступные команды:\n/start — начать\n/help — помощь\n/about — о боте\n/contact — контакт")

@dp.message(Command("about"))
async def about_handler(message: Message) -> None:
    await message.answer(
        "Я учебный бот на aiogram 3.\n"
        "Создан на курсе backend-разработки, умею отвечать на команды и повторять текст."
    )

@dp.message(Command("contact"))
async def contact_handler(message: Message) -> None:
    await message.answer(
        "Связаться с автором: @асia07\n"
        "Почта: example@mail.com"
    )

@dp.message()
async def echo_handler(message: Message) -> None:
    if message.text:
        await message.answer(f"Получил текст: {message.text}")
    else:
        await message.answer("Пока на чилле, на расслабоне, умею отвечать только текстовые сообщения.")

async def main() -> None:
    bot = Bot(token=load_token())
    async with bot:
        await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main()) 