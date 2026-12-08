import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

PYTHON_LEVELS = {"начинающий", "средний", "продвинутый"}


class ApplicationForm(StatesGroup):
    name = State()
    age = State()
    course = State()
    python_level = State()
    study_format = State()


dp = Dispatcher(storage=MemoryStorage())


# ВАЖНО: команды (/start, /apply, /cancel, /restart) регистрируются ПЕРЕД
# обработчиками шагов. aiogram проверяет обработчики по порядку, поэтому
# команда всегда срабатывает раньше, чем F.text-обработчик текущего шага.
# Именно поэтому /cancel и /restart работают на любом шаге.

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Добрый вечер! Чтобы подать заявку на курс, отправьте команду /apply.\n"
        "В любой момент заполнения можно отменить командой /cancel "
        "или начать заново командой /restart."
    )


@dp.message(Command("apply"))
async def start_application(message: Message, state: FSMContext):
    await state.clear()  # на случай, если заявка уже была начата
    await state.set_state(ApplicationForm.name)
    await message.answer("Как вас зовут?")


@dp.message(Command("cancel"))
async def cancel_application(message: Message, state: FSMContext):
    current_state = await state.get_state()

    if current_state is None:
        await message.answer("Сейчас нечего отменять.")
        return

    await state.clear()
    await message.answer("Заполнение отменено. Чтобы снова начать, отправьте /apply.")


@dp.message(Command("restart"))
async def restart_application(message: Message, state: FSMContext):
    await state.clear()  # стираем и состояние, и все сохранённые ответы
    await state.set_state(ApplicationForm.name)
    await message.answer("Начинаем заново.\nКак вас зовут?")


@dp.message(ApplicationForm.name, F.text)
async def process_name(message: Message, state: FSMContext):
    name = message.text.strip()

    if len(name) < 2:
        await message.answer("Имя короткое. Введите имя ещё раз.")
        return

    await state.update_data(name=name)
    await state.set_state(ApplicationForm.age)
    await message.answer("Сколько вам лет?")


@dp.message(ApplicationForm.age, F.text)
async def process_age(message: Message, state: FSMContext):
    age_text = message.text.strip()

    if not age_text.isdigit():
        await message.answer("Введите возраст числом, например: 22")
        return

    age = int(age_text)

    if not 10 <= age <= 100:
        await message.answer("Введите возраст от 10 до 100.")
        return

    await state.update_data(age=age)
    await state.set_state(ApplicationForm.course)
    await message.answer(
        "Какой курс вас интересует? "
        "Например: DevOps, SQL, Backend, Mobile или Телеграм-боты."
    )


@dp.message(ApplicationForm.course, F.text)
async def process_course(message: Message, state: FSMContext):
    course = message.text.strip()

    if len(course) < 2:
        await message.answer("Название курса слишком короткое. Попробуйте ещё раз.")
        return

    await state.update_data(course=course)
    await state.set_state(ApplicationForm.python_level)
    await message.answer(
        "Какой у вас уровень Python: начинающий, средний или продвинутый?"
    )


@dp.message(ApplicationForm.python_level, F.text)
async def process_python_level(message: Message, state: FSMContext):
    python_level = message.text.strip().lower()

    if python_level not in PYTHON_LEVELS:
        await message.answer(
            "Ответьте одним из вариантов: начинающий, средний или продвинутый."
        )
        return

    await state.update_data(python_level=python_level)
    await state.set_state(ApplicationForm.study_format)
    await message.answer("Какой формат обучения вам подходит: онлайн или офлайн?")


@dp.message(ApplicationForm.study_format, F.text)
async def process_format(message: Message, state: FSMContext):
    study_format = message.text.strip().lower()

    if study_format not in {"онлайн", "офлайн"}:
        await message.answer("Введите «онлайн» или «офлайн».")
        return

    await state.update_data(study_format=study_format)
    data = await state.get_data()

    await message.answer(
        "Заявка принята!\n\n"
        f"Имя: {data['name']}\n"
        f"Возраст: {data['age']}\n"
        f"Курс: {data['course']}\n"
        f"Уровень Python: {data['python_level']}\n"
        f"Формат: {data['study_format']}\n\n"
        "Спасибо за вашу заявку!"
    )

    await state.clear()


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
