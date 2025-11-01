from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from config import ADMIN_ID
from utils import db
from states.fsm import AddCategory, AddProduct
from keyboards import inline
from keyboards.inline import AdminCallback, AdminOrderCallback

router = Router()
router.message.filter(F.from_user.id == ADMIN_ID)
router.callback_query.filter(F.from_user.id == ADMIN_ID)

# --- Обработка главного меню админки ---

@router.callback_query(AdminCallback.filter(F.action == 'back'))
async def admin_menu_back(callback: CallbackQuery):
    """Возврат в главное меню админки."""
    await callback.message.edit_text(
        "Добро пожаловать в админ-панель!",
        reply_markup=inline.main_admin_keyboard()
    )
    await callback.answer()

# --- Управление категориями ---

@router.callback_query(AdminCallback.filter(F.action == 'add_cat'))
async def start_add_category(callback: CallbackQuery, state: FSMContext):
    """Начало добавления категории."""
    await state.set_state(AddCategory.name)
    await callback.message.edit_text("Введите название новой категории:")
    await callback.answer()

@router.message(AddCategory.name)
async def process_add_category_name(message: Message, state: FSMContext):
    """Обработка названия категории."""
    category_name = message.text
    success = await db.add_category(category_name)
    
    if success:
        await message.answer(f"Категория '{category_name}' успешно добавлена.")
    else:
        await message.answer("Категория с таким именем уже существует.")
        
    await state.clear()
    await callback.message.answer(
        "Админ-панель:",
        reply_markup=inline.main_admin_keyboard()
    )


# --- Управление товарами ---

@router.callback_query(AdminCallback.filter(F.action == 'add_prod'))
async def start_add_product(callback: CallbackQuery, state: FSMContext):
    """Начало добавления товара (шаг 1: выбор категории)."""
    categories = await db.get_categories()
    if not categories:
        await callback.answer("Сначала добавьте хотя бы одну категорию.", show_alert=True)
        return
        
    await state.set_state(AddProduct.category)
    await callback.message.edit_text(
        "Выберите категорию для нового товара:",
        reply_markup=inline.categories_keyboard(categories)
    )
    await callback.answer()

@router.callback_query(AddProduct.category, inline.CategoryCallback.filter(F.action == 'view'))
async def process_add_product_category(callback: CallbackQuery, callback_data: inline.CategoryCallback, state: FSMContext):
    """Шаг 2: Получили категорию, запрашиваем название."""
    await state.update_data(category_id=callback_data.id)
    await state.set_state(AddProduct.name)
    await callback.message.edit_text("Введите название товара:")
    await callback.answer()

@router.message(AddProduct.name)
async def process_add_product_name(message: Message, state: FSMContext):
    """Шаг 3: Получили название, запрашиваем описание."""
    await state.update_data(name=message.text)
    await state.set_state(AddProduct.description)
    await message.answer("Введите описание товара:")

@router.message(AddProduct.description)
async def process_add_product_description(message: Message, state: FSMContext):
    """Шаг 4: Получили описание, запрашиваем фото."""
    await state.update_data(description=message.text)
    await state.set_state(AddProduct.photo)
    await message.answer("Отправьте фотографию товара:")

@router.message(AddProduct.photo, F.photo)
async def process_add_product_photo(message: Message, state: FSMContext):
    """Шаг 5: Получили фото, запрашиваем цену."""
    photo_file_id = message.photo[-1].file_id
    await state.update_data(photo=photo_file_id)
    await state.set_state(AddProduct.price)
    await message.answer("Введите цену товара (число, например: 199.99):")

@router.message(AddProduct.photo, ~F.photo)
async def process_add_product_no_photo(message: Message, state: FSMContext):
    """Если прислали не фото."""
    await message.answer("Пожалуйста, отправьте фотографию.")

@router.message(AddProduct.price)
async def process_add_product_price(message: Message, state: FSMContext):
    """Шаг 6: Получили цену, создаем товар."""
    try:
        price = float(message.text.replace(',', '.'))
    except ValueError:
        await message.answer("Неверный формат цены. Введите число.")
        return

    data = await state.get_data()
    
    await db.add_product(
        name=data['name'],
        description=data['description'],
        photo=data['photo'],
        price=price,
        category_id=data['category_id']
    )
    
    await message.answer(f"Товар '{data['name']}' успешно добавлен.")
    await state.clear()
    
    await message.answer(
        "Админ-панель:",
        reply_markup=inline.main_admin_keyboard()
    )

# --- Управление пользователями ---

@router.callback_query(AdminCallback.filter(F.action == 'view_users'))
async def view_all_users(callback: CallbackQuery):
    """Просмотр списка пользователей."""
    users = await db.get_all_users()
    if not users:
        await callback.message.edit_text("Пользователей нет.")
        return

    text = "👥 Список пользователей:\n\n"
    for user in users:
        text += (
            f"ID: {user['user_id']} | @{user['username']}\n"
            f"Баланс: {user['balance']:.2f} руб.\n\n"
        )
    
    # (Опционально) Можно добавить пагинацию, если пользователей много
    await callback.message.edit_text(text, reply_markup=inline.InlineKeyboardMarkup(
        inline_keyboard=[[inline.InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]]
    ))
    await callback.answer()


# --- Управление заказами ---

@router.callback_query(AdminCallback.filter(F.action == 'view_orders'))
async def view_all_orders(callback: CallbackQuery):
    """Просмотр списка заказов (показываем только 'pending')."""
    orders = await db.get_orders()
    pending_orders = [o for o in orders if o['status'] == 'pending']
    
    if not pending_orders:
        await callback.message.edit_text(
            "Нет активных заказов.",
            reply_markup=inline.InlineKeyboardMarkup(
                inline_keyboard=[[inline.InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]]
            )
        )
        return
        
    await callback.message.edit_text(
        "📦 Активные заказы (в ожидании):",
        reply_markup=inline.admin_orders_keyboard(pending_orders)
    )
    await callback.answer()

@router.callback_query(AdminOrderCallback.filter(F.action == 'view'))
async def view_order_details(callback: CallbackQuery, callback_data: AdminOrderCallback):
    """Подробный просмотр заказа."""
    order = await db.get_order_by_id(callback_data.id)
    if not order:
        await callback.answer("Заказ не найден.", show_alert=True)
        return
        
    user = await db.get_user(order['user_id'])
    
    items_text = ""
    for item in order['items']:
        items_text += f" - {item['name']} (x{item['quantity']}) - {item['price']:.2f} руб.\n"
        
    text = (
        f"<b>Заказ #{order['id']}</b>\n"
        f"Статус: {order['status']}\n\n"
        f"<b>Пользователь:</b> @{user['username']} (ID: {user['user_id']})\n"
        f"<b>Адрес:</b> {order['address']}\n\n"
        f"<b>Состав заказа:</b>\n{items_text}\n"
        f"<b>Итого: {order['total_amount']:.2f} руб.</b>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=inline.admin_order_view_keyboard(order['id'])
    )
    await callback.answer()

@router.callback_query(AdminOrderCallback.filter(F.action.startswith('set_status_')))
async def set_order_status(callback: CallbackQuery, callback_data: AdminOrderCallback):
    """Установка статуса заказа."""
    new_status = callback_data.action.split('_')[-1] # 'processing', 'completed', 'cancelled'
    
    await db.update_order_status(callback_data.id, new_status)
    
    await callback.answer(f"Статус заказа #{callback_data.id} изменен на '{new_status}'.", show_alert=True)
    
    # (Опционально) Отправить уведомление пользователю
    try:
        order = await db.get_order_by_id(callback_data.id)
        user_id = order['user_id']
        await callback.bot.send_message(
            user_id,
            f"Статус вашего заказа #{order['id']} изменен на: <b>{new_status}</b>"
        )
    except Exception as e:
        print(f"Не удалось уведомить пользователя {user_id}: {e}")
        
    # Возвращаемся к списку заказов
    await view_all_orders(callback)
