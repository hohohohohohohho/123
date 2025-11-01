from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData
from typing import List, Dict, Any

# --- CallbackData Factories ---

class CategoryCallback(CallbackData, prefix="category"):
    id: int
    action: str # 'view'

class ProductCallback(CallbackData, prefix="product"):
    id: int
    action: str # 'view' | 'add_to_cart'

class CartCallback(CallbackData, prefix="cart"):
    action: str # 'view' | 'clear' | 'checkout'

class PaymentCallback(CallbackData, prefix="payment"):
    action: str # 'deposit' | 'check'
    invoice_id: str = None

class AdminCallback(CallbackData, prefix="admin"):
    action: str # 'menu' | 'add_cat' | 'add_prod' | 'view_orders' | 'view_users' | 'back'

class AdminOrderCallback(CallbackData, prefix="admin_order"):
    id: int
    action: str # 'view' | 'set_status_processing' | 'set_status_completed' | 'set_status_cancelled'

# --- Клавиатуры ---

def main_admin_keyboard() -> InlineKeyboardMarkup:
    """Главное меню админ-панели."""
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить категорию", callback_data=AdminCallback(action="add_cat").pack())
    builder.button(text="➕ Добавить товар", callback_data=AdminCallback(action="add_prod").pack())
    builder.button(text="📦 Просмотр заказов", callback_data=AdminCallback(action="view_orders").pack())
    builder.button(text="👥 Пользователи", callback_data=AdminCallback(action="view_users").pack())
    builder.adjust(1)
    return builder.as_markup()

def categories_keyboard(categories: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Клавиатура для выбора категории."""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=cat['name'],
            callback_data=CategoryCallback(id=cat['id'], action='view').pack()
        )
    builder.adjust(2)
    return builder.as_markup()

def products_keyboard(products: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Клавиатура для списка товаров в категории."""
    builder = InlineKeyboardBuilder()
    for prod in products:
        builder.button(
            text=f"{prod['name']} - {prod['price']} руб.",
            callback_data=ProductCallback(id=prod['id'], action='view').pack()
        )
    builder.button(text="⬅️ Назад к категориям", callback_data="back_to_categories")
    builder.adjust(1)
    return builder.as_markup()

def product_view_keyboard(product_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для просмотра товара."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="➕ Добавить в корзину",
        callback_data=ProductCallback(id=product_id, action='add_to_cart').pack()
    )
    builder.button(text="⬅️ Назад к товарам", callback_data="back_to_products")
    builder.adjust(1)
    return builder.as_markup()

def cart_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура корзины."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🗑️ Очистить корзину", callback_data=CartCallback(action='clear').pack())
    builder.button(text="✅ Оформить заказ", callback_data=CartCallback(action='checkout').pack())
    builder.adjust(1)
    return builder.as_markup()

def profile_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура личного кабинета."""
    builder = InlineKeyboardBuilder()
    builder.button(text="💰 Пополнить баланс", callback_data=PaymentCallback(action='deposit').pack())
    # Можно добавить кнопку "Мои заказы"
    return builder.as_markup()

def payment_keyboard(invoice_id: str, pay_url: str) -> InlineKeyboardMarkup:
    """Клавиатура для оплаты."""
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Оплатить", url=pay_url)
    builder.button(
        text="🔄 Проверить платеж",
        callback_data=PaymentCallback(action='check', invoice_id=invoice_id).pack()
    )
    return builder.as_markup()

def admin_orders_keyboard(orders: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Клавиатура для управления заказами."""
    builder = InlineKeyboardBuilder()
    for order in orders:
        if order['status'] == 'pending':
            text = f"Заказ #{order['id']} (Ожидает)"
            builder.button(text=text, callback_data=AdminOrderCallback(id=order['id'], action='view').pack())
    
    builder.button(text="⬅️ Назад в админ-меню", callback_data=AdminCallback(action='back').pack())
    builder.adjust(1)
    return builder.as_markup()

def admin_order_view_keyboard(order_id: int) -> InlineKeyboardMarkup:
    """Кнопки управления конкретным заказом."""
    builder = InlineKeyboardBuilder()
    builder.button(text="В обработку", callback_data=AdminOrderCallback(id=order_id, action='set_status_processing').pack())
    builder.button(text="Выполнен", callback_data=AdminOrderCallback(id=order_id, action='set_status_completed').pack())
    builder.button(text="Отменен", callback_data=AdminOrderCallback(id=order_id, action='set_status_cancelled').pack())
    builder.button(text="⬅️ Назад к заказам", callback_data=AdminCallback(action='view_orders').pack())
    builder.adjust(3)
    return builder.as_markup()

def back_to_categories_keyboard() -> InlineKeyboardMarkup:
    """Кнопка "Назад к категориям"."""
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Назад к категориям", callback_data="back_to_categories")
    return builder.as_markup()
