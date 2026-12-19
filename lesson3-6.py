import asyncio
import os

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message
from dotenv import load_dotenv


load_dotenv()

DB_PATH = "applications.db"
dp = Dispatcher(storage=MemoryStorage())


class ApplicationForm(StatesGroup):
    name = State()
    age = State()
    course = State()


class EditCourseForm(StatesGroup):
    course = State()


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                course TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.commit()


async def create_application(user_id: int, name: str, age: int, course: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO applications (user_id, name, age, course)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, name, age, course),
        )
        await db.commit()
        return cursor.lastrowid


async def get_user_applications(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id, name, age, course, created_at
            FROM applications
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        )
        return await cursor.fetchall()


async def get_application(user_id: int, application_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id, name, age, course, created_at
            FROM applications
            WHERE id = ? AND user_id = ?
            """,
            (application_id, user_id),
        )
        return await cursor.fetchone()


async def update_course(user_id: int, application_id: int, course: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            UPDATE applications
            SET course = ?
            WHERE id = ? AND user_id = ?
            """,
            (course, application_id, user_id),
        )
        await db.commit()
        return cursor.rowcount


async def delete_application(user_id: int, application_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            DELETE FROM applications
            WHERE id = ? AND user_id = ?
            """,
            (application_id, user_id),
        )
        await db.commit()
        return cursor.rowcount


def parse_application_id(message: Message):
    parts = (message.text or "").split(maxsplit=1)

    if len(parts) != 2 or not parts[1].isdigit():
        return None

    return int(parts[1])


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Команды бота:\n"
        "/apply — создать заявку\n"
        "/my — список ваших заявок\n"
        "/get ID — посмотреть заявку\n"
        "/edit ID — изменить курс\n"
        "/delete ID — удалить заявку\n"
        "/cancel — отменить текущий ввод"
    )


@dp.message(Command("apply"))
async def start_application(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(ApplicationForm.name)
    await message.answer("Как вас зовут?")


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нет активного действия.")
        return

    await state.clear()
    await message.answer("Действие отменено.")


@dp.message(ApplicationForm.name, F.text)
async def process_name(message: Message, state: FSMContext):
    name = message.text.strip()

    if len(name) < 2:
        await message.answer("Имя должно содержать не менее 2 символов.")
        return

    await state.update_data(name=name)
    await state.set_state(ApplicationForm.age)
    await message.answer("Сколько вам лет?")


@dp.message(ApplicationForm.age, F.text)
async def process_age(message: Message, state: FSMContext):
    age_text = message.text.strip()

    if not age_text.isdigit() or not 10 <= int(age_text) <= 100:
        await message.answer("Введите возраст числом от 10 до 100.")
        return

    await state.update_data(age=int(age_text))
    await state.set_state(ApplicationForm.course)
    await message.answer("Какой курс вас интересует?")


@dp.message(ApplicationForm.course, F.text)
async def process_course(message: Message, state: FSMContext):
    course = message.text.strip()

    if len(course) < 2:
        await message.answer("Название курса должно быть не короче 2 символов.")
        return

    data = await state.get_data()
    application_id = await create_application(
        user_id=message.from_user.id,
        name=data["name"],
        age=data["age"],
        course=course,
    )

    await state.clear()
    await message.answer(
        f"Заявка №{application_id} сохранена.\n"
        f"Имя: {data['name']}\n"
        f"Возраст: {data['age']}\n"
        f"Курс: {course}"
    )


@dp.message(Command("my"))
async def show_my_applications(message: Message):
    rows = await get_user_applications(message.from_user.id)

    if not rows:
        await message.answer("У вас пока нет заявок. Создать: /apply")
        return

    lines = ["Ваши заявки:"]

    for application_id, name, age, course, created_at in rows:
        lines.append(
            f"№{application_id}: {name}, {age} лет — {course} ({created_at})"
        )

    await message.answer("\n".join(lines))


@dp.message(Command("get"))
async def show_application(message: Message):
    application_id = parse_application_id(message)

    if application_id is None:
        await message.answer("Укажите ID заявки: /get 7")
        return

    row = await get_application(message.from_user.id, application_id)

    if row is None:
        await message.answer("Заявка не найдена.")
        return

    _, name, age, course, created_at = row

    await message.answer(
        f"Заявка №{application_id}\n"
        f"Имя: {name}\n"
        f"Возраст: {age}\n"
        f"Курс: {course}\n"
        f"Создана: {created_at}"
    )


@dp.message(Command("edit"))
async def start_edit_course(message: Message, state: FSMContext):
    application_id = parse_application_id(message)

    if application_id is None:
        await message.answer("Укажите ID заявки: /edit 7")
        return

    row = await get_application(message.from_user.id, application_id)

    if row is None:
        await message.answer("Заявка не найдена.")
        return

    await state.clear()
    await state.update_data(application_id=application_id)
    await state.set_state(EditCourseForm.course)
    await message.answer("Введите новое название курса. Для отмены отправьте /cancel.")


@dp.message(EditCourseForm.course, F.text)
async def save_new_course(message: Message, state: FSMContext):
    course = message.text.strip()

    if len(course) < 2:
        await message.answer("Название курса должно быть не короче 2 символов.")
        return

    data = await state.get_data()

    await update_course(
        user_id=message.from_user.id,
        application_id=data["application_id"],
        course=course,
    )

    await state.clear()
    await message.answer("Курс в заявке обновлён.")


@dp.message(Command("delete"))
async def remove_application(message: Message):
    application_id = parse_application_id(message)

    if application_id is None:
        await message.answer("Укажите ID заявки: /delete 7")
        return

    deleted = await delete_application(message.from_user.id, application_id)

    if deleted == 0:
        await message.answer("Заявка не найдена.")
        return

    await message.answer(f"Заявка №{application_id} удалена.")


async def main():
    token = os.getenv("BOT_TOKEN")

    if not token:
        raise RuntimeError("BOT_TOKEN не найден. Проверьте файл .env.")

    await init_db()

    bot = Bot(token=token)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())