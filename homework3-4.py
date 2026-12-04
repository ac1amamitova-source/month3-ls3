import asyncio
import os


from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv


load_dotenv()

dp = Dispatcher()


COURSES = {
    "python": {
        "title": "🐍 Python",
        "text": "🐍 Курс Python: основы языка и практика.",
    },
    "sql": {
        "title": "📂 SQL",
        "text": "📂 Курс SQL: запросы, фильтрация и работа с таблицами.",
    },
    "git": {
        "title": "🌿 Git",
        "text": "🌿 Курс Git: коммиты, ветки, слияния и работа с GitHub.",
    },
    "web": {
        "title": "🌐 Веб-основы",
        "text": "🌐 Курс «Веб-основы»: HTTP, API, JSON и основы backend-разработки.",
    },
}


def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📚 Каталог", callback_data="catalog")
    builder.button(text="🗓 Расписание", callback_data="schedule")
    builder.button(text="👨‍🏫 Преподаватели", callback_data="teachers")
    builder.button(text="📞 Контакты", callback_data="contacts")
    builder.button(text="ℹ️ О боте", callback_data="about")
    builder.adjust(1)
    return builder.as_markup()


def catalog_menu():
    builder = InlineKeyboardBuilder()
    for key, course in COURSES.items():
        builder.button(text=course["title"], callback_data=f"course:{key}")
    builder.button(text="⬅️ В меню", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()


def home_button():
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ В меню", callback_data="home")
    return builder.as_markup()


def back_to_courses():
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ К курсам", callback_data="catalog")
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


@dp.callback_query(F.data == "schedule")
async def show_schedule(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "🗓 Расписание:\n"
        "Ср, Сб — Python (18:00)\n"
        "Вт — SQL (14:00)\n"
        "Чт — Git и веб-основы (19:00)",
        reply_markup=home_button(),
    )


@dp.callback_query(F.data == "teachers")
async def show_teachers(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "👨‍🏫 Преподаватели:\n"
        "Нурсултан Жанышбеков — Python\n"
        "Алишер Болотбеков — SQL и Git\n"
        "Эркинбаев — веб-основы",
        reply_markup=home_button(),
    )


@dp.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery):
    # Одним вызовом answer() и закрываем «часики» на кнопке, и показываем окно.
    # Сообщение не редактируем: меню остаётся на месте.
    await callback.answer(
        "Напишите нам: support@example.com",
        show_alert=True,
    )


@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Я учебный бот. Здесь можно посмотреть доступные курсы.",
        reply_markup=home_button(),
    )


@dp.callback_query(F.data.startswith("course:"))
async def show_course(callback: CallbackQuery):
    course_key = callback.data.split(":", maxsplit=1)[1]
    course = COURSES.get(course_key)

    if course is None:
        await callback.answer("Курс не найден.", show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(
        course["text"],
        reply_markup=back_to_courses(),
    )


@dp.callback_query()
async def unknown_callback(callback: CallbackQuery):
    await callback.answer("Действие не найдено", show_alert=True)


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
