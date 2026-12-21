from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)



QUESTIONS = [
    {"text": "Какой тип у значения 3.14?",
     "options": ["int", "float", "str", "bool"], "correct": 1},
    {"text": "Что вернёт len([1, 2, 3])?",
     "options": ["2", "3", "4", "6"], "correct": 1},
    {"text": "Какая структура данных неизменяемая?",
     "options": ["list", "dict", "tuple", "set"], "correct": 2},
    {"text": "Каким словом объявляют функцию?",
     "options": ["func", "function", "def", "lambda"], "correct": 2},
    {"text": "Что вернёт 7 // 2?",
     "options": ["3.5", "3", "4", "1"], "correct": 1},
    {"text": "Что вернёт 'python'[0]?",
     "options": ["'p'", "'y'", "'n'", "Ошибку"], "correct": 0},
    {"text": "Какой метод добавляет элемент в конец списка?",
     "options": ["add()", "push()", "insert()", "append()"], "correct": 3},
    {"text": "Что вернёт list(range(3))?",
     "options": ["[1, 2, 3]", "[0, 1, 2]", "[0, 1, 2, 3]", "[3]"], "correct": 1},
    {"text": "Каким блоком перехватывают исключения?",
     "options": ["if / else", "for / else", "try / except", "with / as"], "correct": 2},
    {"text": "Как получить значение словаря d без ошибки, если ключа нет?",
     "options": ["d['key']", "d.get('key')", "d.key", "d.find('key')"], "correct": 1},
]


class Quiz(StatesGroup):
    answering = State()  # пользователь проходит тест


class Answer(CallbackData, prefix="ans"):
    question: int  # номер вопроса
    option: int    # номер выбранного варианта


def question_kb(number: int, options: list[str]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=text,
            callback_data=Answer(question=number, option=i).pack(),
        )]
        for i, text in enumerate(options)
    ])


restart_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🔄 Начать заново", callback_data="restart")]
])


router = Router()


def question_text(number: int) -> str:
    return f"Вопрос {number + 1} из {len(QUESTIONS)}\n\n{QUESTIONS[number]['text']}"


async def start_quiz(message: Message, state: FSMContext) -> None:
    """Обнуляет счёт и отправляет первый вопрос."""
    sent = await message.answer(
        question_text(0),
        reply_markup=question_kb(0, QUESTIONS[0]["options"]),
    )
    await state.set_state(Quiz.answering)
    await state.set_data({"number": 0, "score": 0, "message_id": sent.message_id})


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await start_quiz(message, state)


@router.message(Command("cancel"), StateFilter(Quiz.answering))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Тест прерван.", reply_markup=restart_kb)


@router.message(Command("cancel"))
async def cmd_cancel_no_quiz(message: Message) -> None:
    await message.answer("Сейчас тест не идёт. Начать: /start")


@router.callback_query(F.data == "restart")
async def restart(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await start_quiz(callback.message, state)


@router.callback_query(StateFilter(Quiz.answering), Answer.filter())
async def check_answer(
    callback: CallbackQuery, callback_data: Answer, state: FSMContext
) -> None:
    data = await state.get_data()
    number = data["number"]

    # защита от нажатий на старые кнопки
    if (callback.message.message_id != data["message_id"]
            or callback_data.question != number):
        await callback.answer("Эта кнопка уже неактивна")
        return

    question = QUESTIONS[number]
    score = data["score"]

    if callback_data.option == question["correct"]:
        score += 1
        await callback.answer("✅ Верно!")
    else:
        right = question["options"][question["correct"]]
        await callback.answer(f"❌ Неверно. Правильно: {right}")

    number += 1

    if number == len(QUESTIONS):
        await state.clear()
        await callback.message.edit_text(
            f"Тест завершён!\nПравильных ответов: {score} из {len(QUESTIONS)}",
            reply_markup=restart_kb,
        )
        return

    await state.update_data(number=number, score=score)
    await callback.message.edit_text(
        question_text(number),
        reply_markup=question_kb(number, QUESTIONS[number]["options"]),
    )


@router.callback_query(Answer.filter())
async def inactive_answer(callback: CallbackQuery) -> None:
    
    await callback.answer("Тест не идёт. Нажмите /start")
