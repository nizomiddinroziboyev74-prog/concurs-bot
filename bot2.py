import asyncio
import sqlite3
import random
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, CallbackQuery, KeyboardButton, ReplyKeyboardMarkup
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.client.default import DefaultBotProperties
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = "BOT_TOKEN"  # Bu yerga o'z bot tokeningizni yozing
CHANNELS = ["@kanal1", "@kanal2"]  # O'zgartiring

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()
dp.include_router(router)

conn = sqlite3.connect("users.db")
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    phone TEXT,
    code TEXT
)
""")
conn.commit()

# Obuna tekshirish funksiyasi
async def check_subscriptions(user_id: int) -> bool:
    for channel in CHANNELS:
        chat_member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
        if chat_member.status not in ("member", "administrator", "creator"):
            return False
    return True

# /start komandasi
@router.message(CommandStart())
async def cmd_start(message: Message):
    builder = InlineKeyboardBuilder()
    for ch in CHANNELS:
        builder.add(InlineKeyboardButton(text=f"Obuna bo‘lish: {ch}", url=f"https://t.me/{ch.strip('@')}"))
    builder.add(InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub"))
    await message.answer("🎉 Tanlovda qatnashish uchun quyidagi kanallarga obuna bo‘ling:", reply_markup=builder.as_markup())

# Obuna tekshiruvi
@router.callback_query(F.data == "check_sub")
async def check_subs(callback: CallbackQuery):
    is_subscribed = await check_subscriptions(callback.from_user.id)
    if is_subscribed:
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]],
            resize_keyboard=True, one_time_keyboard=True
        )
        await callback.message.answer("✅ Obuna tasdiqlandi.\n\n📲 Endi telefon raqamingizni yuboring:", reply_markup=kb)
    else:
        await callback.message.answer("❗️ Iltimos, barcha kanallarga obuna bo‘ling!")

# Telefon raqamini qabul qilish
@router.message(F.contact)
async def contact_handler(message: Message):
    user_id = message.from_user.id
    phone = message.contact.phone_number

    # Foydalanuvchi oldin ro'yxatdan o'tganmi?
    cursor.execute("SELECT code FROM users WHERE user_id=?", (user_id,))
    result = cursor.fetchone()
    if result:
        await message.answer(f"✅ Siz allaqachon ro‘yxatdan o‘tgansiz!\nSizning ishtirok raqamingiz: {result[0]}")
    else:
        # Yangi raqam berish
        cursor.execute("SELECT COUNT(*) FROM users")
        count = cursor.fetchone()[0] + 1
        code = f"#{str(count).zfill(4)}"
        cursor.execute("INSERT INTO users (user_id, phone, code) VALUES (?, ?, ?)", (user_id, phone, code))
        conn.commit()
        await message.answer(f"✅ Raqamingiz qabul qilindi.\nSizning ishtirok raqamingiz: <b>{code}</b>.\n\nG‘olib 10 kundan so‘ng e’lon qilinadi. Omad!")