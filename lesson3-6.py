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
dp = Dispatcher(storage=MemoryStorage)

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
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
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

async def get_application_courses(user_id: int, application_id: int):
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

def parse_application(message: Message):
    parts = (message.text or "").split(maxsplit=1)

    if len(parts) != 2 or not parts[1].isdigit():
        return None

    return int(parts[1])

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Команды бота:\n"
        "/apply — создать заявку\n"
        "/my _ список ваших заявок\n"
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
    await message.answer("Действия отменено.")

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