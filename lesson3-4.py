
import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher()

def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📚 Каталог", callback_data="catalog")
    builder.button(text="ℹ️ О боте", callback_data="about")
    builder.adjust(1)
    return builder.as_markup()

def catalog_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🐍 Python", callback_data="course:python")
    builder.button(text="📂 SQL", callback_data="course:sql")
    builder.button(text="⬅️ В меню", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()

def back_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Назад", callback_data="catalog")
    return builder.as_markup()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Выберите раздел:",
        reply_markup=main_menu(),
    )

@dp.callback_query(F.data == "home")
async def show_home(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Главное меню:",
        reply_markup=main_menu(),
    )

@dp.callback_query(F.data == "catalog")
async def show_catalog(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Выберите курс:",
        reply_markup=catalog_menu(),
    )

@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Я учебный бот. Здесь можно посмотреть доступные курсы."
    )

@dp.callback_query(F.data.startswith("course:"))
async def show_course(callback: CallbackQuery):
    await callback.answer()

    course_name = callback.data.split(":", maxsplit=1)[1]

    courses = {
        "python": "🐍 Курс Python: основы языка и практика.",
        "sql": "📂 Курс SQL: запросы, фильтрация и работа с таблицами.",
    }

    text = courses.get(course_name, "Курс не найден.")

    await callback.message.edit_text(
        text,
        reply_markup=back_menu(),
    )

async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())