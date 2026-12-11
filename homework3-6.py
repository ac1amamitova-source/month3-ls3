import asyncio
import html
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher(storage=MemoryStorage())

LINUX_COMMANDS = {
    "ls": "показать содержимое каталога (ls -la — со скрытыми файлами и деталями)",
    "cd": "перейти в каталог (cd .. — на уровень выше)",
    "pwd": "показать текущий каталог",
    "cp": "копировать файлы (cp -r — каталоги)",
    "mv": "переместить или переименовать файл",
    "rm": "удалить файл (rm -r — каталог; осторожно!)",
    "mkdir": "создать каталог",
    "cat": "вывести содержимое файла",
    "grep": "искать текст в файлах (grep -r 'text' .)",
    "find": "искать файлы (find . -name '*.py')",
    "chmod": "изменить права доступа (chmod +x script.sh)",
    "ps": "список процессов (ps aux)",
    "kill": "завершить процесс по PID",
    "df": "свободное место на дисках (df -h)",
    "du": "размер каталога (du -sh .)",
    "top": "монитор процессов в реальном времени",
    "tail": "последние строки файла (tail -f — следить за логом)",
    "man": "справка по команде (man ls)",
}


class SearchForm(StatesGroup):
    query = State()


def menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Команды Linux", callback_data="commands")],
            [InlineKeyboardButton(text="О боте", callback_data="about")],
        ]
    )


def commands_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Поиск команды", callback_data="search")],
            [InlineKeyboardButton(text="Назад", callback_data="menu")],
        ]
    )


def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Назад", callback_data="menu")]]
    )


def format_commands(items: dict[str, str]) -> str:
    return "\n".join(f"<code>{html.escape(n)}</code> — {html.escape(d)}" for n, d in items.items())


MENU_TEXT = "Выберите раздел:"


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я показываю полезные команды Linux.\n"
        "Отмена ввода поиска — /cancel."
    )
    await message.answer(MENU_TEXT, reply_markup=menu_kb())


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нет активного действия.")
        return

    await state.clear()
    await message.answer("Поиск отменён.", reply_markup=menu_kb())


@dp.callback_query(F.data == "menu")
async def show_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(MENU_TEXT, reply_markup=menu_kb())
    await callback.answer()


@dp.callback_query(F.data == "commands")
async def show_commands(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "<b>Команды Linux</b>\n\n" + format_commands(LINUX_COMMANDS),
        reply_markup=commands_kb(),
    )
    await callback.answer()


@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "<b>О боте</b>\n\n"
        "Учебный бот на aiogram 3: справочник по базовым командам Linux "
        "с поиском по названию.",
        reply_markup=back_kb(),
    )
    await callback.answer()


@dp.callback_query(F.data == "search")
async def start_search(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SearchForm.query)
    await callback.message.edit_text(
        "Введите название команды (например, grep).\n"
        "Для отмены — /cancel.",
        reply_markup=back_kb(),
    )
    await callback.answer()


@dp.message(SearchForm.query, F.text, ~F.text.startswith("/"))
async def process_search(message: Message, state: FSMContext):
    query = message.text.strip().lower()
    found = {n: d for n, d in LINUX_COMMANDS.items() if query in n}

    if not found:
        await message.answer(
            f"Команда «{html.escape(query)}» не найдена. Попробуйте другое название или /cancel."
        )
        return

    await state.clear()
    await message.answer(format_commands(found), reply_markup=menu_kb())


@dp.message(SearchForm.query)
async def search_wrong_input(message: Message):
    await message.answer("Отправьте название команды текстом или /cancel для отмены.")


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте BOT_TOKEN в файле .env")

    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
