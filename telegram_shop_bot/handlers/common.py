from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command

from config import ADMIN_ID
from utils import db
from keyboards.reply import main_menu_keyboard
from keyboards.inline import main_admin_keyboard

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start."""
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    # Добавляем пользователя в "базу"
    await db.add_user(user_id, username)
    
    # Проверяем, админ ли
    is_admin = user_id == ADMIN_ID
    
    await message.answer(
        f"Добро пожаловать, {username}!",
        reply_markup=main_menu_keyboard(is_admin)
    )

@router.message(F.text == "⚙️ Админ-панель")
@router.message(Command("admin"))
async def cmd_admin_panel(message: Message):
    """Обработчик входа в админ-панель."""
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав доступа.")
        return
    
    await message.answer(
        "Добро пожаловать в админ-панель!",
        reply_markup=main_admin_keyboard()
    )
