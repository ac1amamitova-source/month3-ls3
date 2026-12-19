import asyncio
import html
import os

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "purchases.db"
dp = Dispatcher(storage=MemoryStorage())


class AddPurchase(StatesGroup):
    title = State()
    quantity = State()




async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.commit()


async def add_purchase(user_id: int, title: str, quantity: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO purchases (user_id, title, quantity) VALUES (?, ?, ?)",
            (user_id, title, quantity),
        )
        await db.commit()


async def get_purchases(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id, title, quantity
            FROM purchases
            WHERE user_id = ?
            ORDER BY id
            """,
            (user_id,),
        )
        return await cursor.fetchall()


async def delete_purchase(user_id: int, purchase_id: int):
    # user_id в условии: удалить можно только свою покупку
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM purchases WHERE id = ? AND user_id = ?",
            (purchase_id, user_id),
        )
        await db.commit()
        return cursor.rowcount


async def render_list(user_id: int):
    """Возвращает текст списка и клавиатуру с кнопками «Удалить»."""
    purchases = await get_purchases(user_id)

    if not purchases:
        return "Список пуст. Добавьте покупку командой /add.", None

    lines = []
    rows = []
    for i, (purchase_id, title, quantity) in enumerate(purchases, start=1):
        lines.append(f"{i}. {html.escape(title)} — {quantity} шт.")
        short = title if len(title) <= 25 else title[:24] + "…"
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"Удалить: {i}. {short}",
                    callback_data=f"del:{purchase_id}",
                )
            ]
        )

    text = "<b>Ваши покупки:</b>\n" + "\n".join(lines)
    return text, InlineKeyboardMarkup(inline_keyboard=rows)




@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я помогаю записывать покупки.\n\n"
        "/add — добавить покупку\n"
        "/list — показать список\n"
        "/cancel — отменить ввод"
    )


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нет активного действия.")
        return

    await state.clear()
    await message.answer("Добавление отменено.")


@dp.message(Command("add"))
async def start_add(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(AddPurchase.title)
    await message.answer("Что нужно купить? Введите название товара.")


@dp.message(AddPurchase.title, F.text, ~F.text.startswith("/"))
async def process_title(message: Message, state: FSMContext):
    title = message.text.strip()

    if len(title) < 2:
        await message.answer("Название должно содержать не менее 2 символов.")
        return

    await state.update_data(title=title)
    await state.set_state(AddPurchase.quantity)
    await message.answer("Сколько штук?")


@dp.message(AddPurchase.quantity, F.text, ~F.text.startswith("/"))
async def process_quantity(message: Message, state: FSMContext):
    text = message.text.strip()

    if not text.isdigit() or not 1 <= int(text) <= 1000:
        await message.answer("Введите количество целым числом от 1 до 1000.")
        return

    data = await state.get_data()
    await add_purchase(message.from_user.id, data["title"], int(text))
    await state.clear()
    await message.answer(f"Добавлено: {html.escape(data['title'])} — {text} шт.")


@dp.message(AddPurchase.title)
@dp.message(AddPurchase.quantity)
async def wrong_input(message: Message):
    await message.answer("Отправьте ответ текстом или /cancel для отмены.")


@dp.message(Command("list"))
async def show_list(message: Message, state: FSMContext):
    await state.clear()
    text, keyboard = await render_list(message.from_user.id)
    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("del:"))
async def delete_callback(callback: CallbackQuery):
    raw_id = callback.data.split(":", maxsplit=1)[1]
    if not raw_id.isdigit():
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return

    deleted = await delete_purchase(callback.from_user.id, int(raw_id))
    await callback.answer("Покупка удалена." if deleted else "Эта покупка уже удалена.")


    text, keyboard = await render_list(callback.from_user.id)
    try:
        await callback.message.edit_text(text, reply_markup=keyboard)
    except TelegramBadRequest:
        pass  


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте BOT_TOKEN в файле .env")

    await init_db()
    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
