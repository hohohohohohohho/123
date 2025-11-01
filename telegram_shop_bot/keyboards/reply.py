from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

def main_menu_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """Создает клавиатуру главного меню."""
    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text="🛍️ Каталог"),
        KeyboardButton(text="🛒 Корзина"),
        KeyboardButton(text="👤 Личный кабинет")
    )
    if is_admin:
        builder.add(KeyboardButton(text="⚙️ Админ-панель"))
    
    # Выравниваем кнопки (2 в первом ряду, 1-2 во втором)
    builder.adjust(2, 2 if is_admin else 1)
    return builder.as_markup(resize_keyboard=True)
