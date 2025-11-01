from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from utils import db
from keyboards import inline, reply
from states.fsm import Checkout

router = Router()

# --- Обработка Reply-кнопок ---

@router.message(F.text == "🛍️ Каталог")
async def show_catalog(message: Message):
    """Показывает список категорий."""
    categories = await db.get_categories()
    if not categories:
        await message.answer("Категорий пока нет.")
        return
    
    await message.answer(
        "Выберите категорию:",
        reply_markup=inline.categories_keyboard(categories)
    )

@router.message(F.text == "👤 Личный кабинет")
async def show_profile(message: Message):
    """Показывает профиль пользователя."""
    user = await db.get_user(message.from_user.id)
    if not user:
        await message.answer("Не удалось найти ваш профиль. Попробуйте /start")
        return
        
    text = (
        f"👤 Ваш профиль:\n"
        f"ID: {user['user_id']}\n"
        f"Username: @{user['username']}\n"
        f"Баланс: {user['balance']:.2f} руб."
    )
    await message.answer(text, reply_markup=inline.profile_keyboard())

@router.message(F.text == "🛒 Корзина")
async def show_cart(message: Message):
    """Показывает содержимое корзины."""
    user_id = message.from_user.id
    cart_items = await db.get_cart(user_id)
    
    if not cart_items:
        await message.answer("Ваша корзина пуста.")
        return

    text = "🛒 Ваша корзина:\n\n"
    total_amount = 0
    
    for item in cart_items:
        product = await db.get_product_by_id(item['product_id'])
        if product:
            amount = product['price'] * item['quantity']
            text += f"🔹 {product['name']} (x{item['quantity']}) - {amount:.2f} руб.\n"
            total_amount += amount
            
    text += f"\n<b>Итого: {total_amount:.2f} руб.</b>"
    
    await message.answer(text, reply_markup=inline.cart_keyboard())

# --- Обработка Callback-запросов ---

@router.callback_query(inline.CategoryCallback.filter(F.action == 'view'))
async def process_category_view(callback: CallbackQuery, callback_data: inline.CategoryCallback):
    """Показывает товары в выбранной категории."""
    products = await db.get_products_by_category(callback_data.id)
    
    if not products:
        await callback.answer("В этой категории пока нет товаров.", show_alert=True)
        return
        
    await callback.message.edit_text(
        "Выберите товар:",
        reply_markup=inline.products_keyboard(products)
    )
    await callback.answer()

@router.callback_query(F.data == "back_to_categories")
async def back_to_categories(callback: CallbackQuery):
    """Возврат к списку категорий."""
    categories = await db.get_categories()
    await callback.message.edit_text(
        "Выберите категорию:",
        reply_markup=inline.categories_keyboard(categories)
    )
    await callback.answer()

@router.callback_query(inline.ProductCallback.filter(F.action == 'view'))
async def process_product_view(callback: CallbackQuery, callback_data: inline.ProductCallback):
    """Показывает детальную информацию о товаре."""
    product = await db.get_product_by_id(callback_data.id)
    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return
    
    text = (
        f"<b>{product['name']}</b>\n\n"
        f"{product['description']}\n\n"
        f"<b>Цена: {product['price']:.2f} руб.</b>"
    )
    
    await callback.message.answer_photo(
        photo=product['photo'],
        caption=text,
        reply_markup=inline.product_view_keyboard(product['id'])
    )
    # Удаляем предыдущее сообщение (список товаров)
    await callback.message.delete()
    await callback.answer()

@router.callback_query(F.data == "back_to_products")
async def back_to_products(callback: CallbackQuery, state: FSMContext):
    """Возврат к списку товаров (логика зависит от контекста)."""
    # Эта логика сложна без FSM, т.к. нужно помнить ID категории.
    # Для простоты, вернемся к главному меню каталога.
    # В идеале - сохранять ID категории в FSM или в callback.
    
    await callback.message.delete() # Удаляем фото
    await show_catalog(callback.message) # Показываем категории заново
    await callback.answer()


@router.callback_query(inline.ProductCallback.filter(F.action == 'add_to_cart'))
async def add_to_cart(callback: CallbackQuery, callback_data: inline.ProductCallback):
    """Добавляет товар в корзину."""
    await db.add_to_cart(callback.from_user.id, callback_data.id)
    await callback.answer("Товар добавлен в корзину!", show_alert=True)

# --- Логика корзины и оформления заказа ---

@router.callback_query(inline.CartCallback.filter(F.action == 'clear'))
async def process_cart_clear(callback: CallbackQuery):
    """Очистка корзины."""
    await db.clear_cart(callback.from_user.id)
    await callback.message.edit_text("Корзина очищена.")
    await callback.answer()

@router.callback_query(inline.CartCallback.filter(F.action == 'checkout'))
async def process_checkout_start(callback: CallbackQuery, state: FSMContext):
    """Начало оформления заказа."""
    await state.set_state(Checkout.address)
    await callback.message.answer("Пожалуйста, введите ваш адрес доставки:")
    await callback.answer()

@router.message(Checkout.address)
async def process_checkout_address(message: Message, state: FSMContext):
    """Обработка адреса и создание заказа."""
    address = message.text
    user_id = message.from_user.id
    
    cart_items = await db.get_cart(user_id)
    if not cart_items:
        await message.answer("Ваша корзина пуста. Нечего оформлять.")
        await state.clear()
        return

    # Расчет общей суммы
    total_amount = 0
    items_for_order = []
    for item in cart_items:
        product = await db.get_product_by_id(item['product_id'])
        if product:
            amount = product['price'] * item['quantity']
            total_amount += amount
            items_for_order.append({
                "name": product['name'],
                "quantity": item['quantity'],
                "price": product['price']
            })

    # Проверка баланса
    user = await db.get_user(user_id)
    if user['balance'] < total_amount:
        await message.answer(
            f"Недостаточно средств на балансе.\n"
            f"Ваш баланс: {user['balance']:.2f} руб.\n"
            f"Сумма заказа: {total_amount:.2f} руб.\n"
            f"Пожалуйста, пополните баланс в личном кабинете."
        )
        await state.clear()
        return

    # Списание средств
    await db.update_user_balance(user_id, -total_amount)
    
    # Создание заказа
    order = await db.create_order(user_id, address, items_for_order, total_amount)
    
    # Очистка корзины
    await db.clear_cart(user_id)
    
    await message.answer(
        f"✅ Заказ #{order['id']} успешно оформлен!\n"
        f"Сумма: {total_amount:.2f} руб.\n"
        f"Адрес: {address}\n"
        f"Статус: Ожидает обработки."
    )
    
    # (Опционально) Уведомление админу
    try:
        await message.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"🔥 Новый заказ #{order['id']} на сумму {total_amount:.2f} руб."
        )
    except Exception as e:
        print(f"Не удалось отправить уведомление админу: {e}")
        
    await state.clear()
