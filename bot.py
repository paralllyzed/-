import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile
from aiogram.filters import Command

BOT_TOKEN = "9223003787:AAFLKZ777uLlTE0XkcHhxpQjESWcuFX3ETE"

# Фиксированное содержимое файла — пользователь его не меняет.
FIXED_CONTENT = b"FIXED CONTENT - USER CANNOT CHANGE THIS\nSecond line."

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
waiting = set()

@dp.message(Command("start"))
async def start(m: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📄 Создать файл", callback_data="create")]
    ])
    await m.answer("Нажмите кнопку:", reply_markup=kb)

@dp.callback_query(F.data == "create")
async def ask_name(c: CallbackQuery):
    waiting.add(c.from_user.id)
    await c.message.answer("Введите имя файла (например, report.txt):")
    await c.answer()

@dp.message(F.text)
async def make_file(m: Message):
    if m.from_user.id not in waiting:
        return
    waiting.discard(m.from_user.id)

    name = m.text.strip()
    if "." not in name:
        name += ".txt"

    await m.answer_document(
        BufferedInputFile(FIXED_CONTENT, filename=name),
        caption=f"Готово: {name}"
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
