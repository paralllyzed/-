import os
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile
from aiogram.filters import Command

BOT_TOKEN = os.getenv("BOT_TOKEN")

# ============================================================
# МЕСТО ДЛЯ ВСТАВКИ ВАШЕГО СОДЕРЖИМОГО
# Замените строку ниже на свои данные (текст, JSON, конфиг и т.п.)
# ============================================================
FIXED_CONTENT = b"FIXED CONTENT - USER CANNOT CHANGE THIS\nSecond line."

MAX_TG_SIZE = 50 * 1024 * 1024  # 50 МБ — лимит локальной загрузки Bot API

dp = Dispatcher()
user_state = {}

def parse_size(s: str) -> int:
    s = s.strip().upper().replace(" ", "")
    try:
        if s.endswith("KB"):
            return int(float(s[:-2]) * 1024)
        if s.endswith("MB"):
            return int(float(s[:-2]) * 1024 * 1024)
        if s.endswith("GB"):
            return int(float(s[:-2]) * 1024 * 1024 * 1024)
        return int(float(s))
    except ValueError:
        return 0

def pad_content(content: bytes, target_bytes: int) -> bytes:
    if len(content) >= target_bytes:
        return content
    return content + b"\x00" * (target_bytes - len(content))

@dp.message(Command("start"))
async def cmd_start(m: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 APK", callback_data="fmt:apk"),
         InlineKeyboardButton(text="💻 EXE", callback_data="fmt:exe")]
    ])
    await m.answer("Выберите формат файла:", reply_markup=kb)

@dp.callback_query(F.data.startswith("fmt:"))
async def on_format(c: CallbackQuery):
    fmt = c.data.split(":")[1]
    user_state[c.from_user.id] = {"format": fmt, "step": "wait_name"}
    await c.message.answer(f"Формат: {fmt.upper()}\nВведите имя файла (без расширения):")
    await c.answer()

@dp.message(F.text)
async def on_text(m: Message):
    state = user_state.get(m.from_user.id)
    if not state:
        return

    if state["step"] == "wait_name":
        state["name"] = m.text.strip()
        state["step"] = "wait_size"
        await m.answer("Введите вес файла (например, 25MB):")

    elif state["step"] == "wait_size":
        size_str = m.text.strip().upper()
        target = parse_size(size_str)
        if target == 0:
            await m.answer("Не понял вес. Введите, например: 25MB")
            return
        if target > MAX_TG_SIZE:
            await m.answer("Максимум 50MB через Bot API. Введите меньше.")
            return
        state["size"] = size_str
        state["target_bytes"] = target
        state["step"] = "confirm"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
        ])
        await m.answer(
            f"Имя: {state['name']}.{state['format']}\nВес: {state['size']}\nПодтвердить?",
            reply_markup=kb
        )

@dp.callback_query(F.data == "confirm")
async def on_confirm(c: CallbackQuery):
    state = user_state.get(c.from_user.id)
    if not state:
        await c.answer("Сессия истекла")
        return

    filename = f"{state['name']}.{state['format']}"
    content = pad_content(FIXED_CONTENT, state["target_bytes"])

    await c.message.answer_document(
        BufferedInputFile(content, filename=filename),
        caption=f"Файл: {filename}\nВес: {state['size']}"
    )
    await c.answer("Готово")
    user_state.pop(c.from_user.id, None)

@dp.callback_query(F.data == "cancel")
async def on_cancel(c: CallbackQuery):
    user_state.pop(c.from_user.id, None)
    await c.message.answer("Отменено.")
    await c.answer()

async def main():
    await dp.start_polling(Bot(token=BOT_TOKEN))

if __name__ == "__main__":
    asyncio.run(main())
