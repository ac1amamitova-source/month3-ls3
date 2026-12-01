import asyncio
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

def get_bot_token() -> str:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не найден BOT_TOKEN. Проверяем файл .env")
    return token.strip()

dp = Dispatcher()
commands_router = Router(name="commands")
feedback_router = Router(name="feedback")
messages_router = Router(name="messages")


@commands_router.message(CommandStart())
async def start_handler(message: Message) -> None:
    await message.answer("Hi! Я бот для изучения Router and Filters.")

@commands_router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "Команды:\n/start — старт\n/help — помощь\n/about — о боте"
    )

@commands_router.message(Command("about"))
async def about_handler(message: Message) -> None:
    await message.answer("Это бот на Aiogram 3.")

 

@feedback_router.message (F.text.regexp(r"(?i)^\s*отзыв:"))
async def feedback_handler(message: Message) -> None:
    feedback_text = message.text.split(":", 1)[1].strip()
    if not feedback_text:
        await message.answer("Отзыв пустой. Напиши так: отзыв: текст")
        return
    await message.answer(f"Спасибо, отзыв принят!\nТвой отзыв: {feedback_text}")


@feedback_router.message(F.text.regexp(r"(?i)спасибо"))
async def thanks_handler(message: Message) -> None:
    await message.answer("Всегда пожалуйста!")



@messages_router.message(F.text == "Привет")
async def greeting_handler(message: Message) -> None:
    await message.answer("И тебе не хворать!")

@messages_router.message(F.text)
async def text_handler(message: Message) -> None:
    await message.answer(f"Друг, ты написал: {message.text}")

async def main() -> None:
    dp.include_router(commands_router)
    dp.include_router(feedback_router)
    dp.include_router(messages_router)

    bot = Bot(token=get_bot_token())
    async with bot:
        await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())