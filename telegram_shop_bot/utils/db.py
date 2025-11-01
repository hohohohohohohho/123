import json
import asyncio
from typing import List, Dict, Any

# Пути к файлам
USERS_FILE = "data/users.json"
CATEGORIES_FILE = "data/categories.json"
PRODUCTS_FILE = "data/products.json"
CART_FILE = "data/cart.json"
ORDERS_FILE = "data/orders.json"

# Блокировка для асинхронного доступа к файлам
db_lock = asyncio.Lock()

# --- Вспомогательные функции ---

async def _read_json(file_path: str) -> Any:
    """Читает JSON-файл."""
    async with db_lock:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            if file_path == USERS_FILE:
                return {}
            elif file_path == CART_FILE:
                return {}
            return []

async def _write_json(file_path: str, data: Any):
    """Записывает данные в JSON-файл."""
    async with db_lock:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

async def _get_next_id(file_path: str) -> int:
    """Генерирует следующий ID для списков (категории, товары, заказы)."""
    data = await _read_json(file_path)
    if not data:
        return 1
    return max(item['id'] for item in data) + 1

# --- Инициализация ---

async def init_db():
    """Создает пустые файлы, если они не существуют."""
    await _write_json(USERS_FILE, await _read_json(USERS_FILE))
    await _write_json(CATEGORIES_FILE, await _read_json(CATEGORIES_FILE))
    await _write_json(PRODUCTS_FILE, await _read_json(PRODUCTS_FILE))
    await _write_json(CART_FILE, await _read_json(CART_FILE))
    await _write_json(ORDERS_FILE, await _read_json(ORDERS_FILE))

# --- Пользователи (Users) ---

async def add_user(user_id: int, username: str):
    """Добавляет нового пользователя."""
    users = await _read_json(USERS_FILE)
    user_id_str = str(user_id)
    if user_id_str not in users:
        users[user_id_str] = {
            "user_id": user_id,
            "username": username,
            "balance": 0.0
        }
        await _write_json(USERS_FILE, users)

async def get_user(user_id: int) -> Dict[str, Any] | None:
    """Получает данные пользователя."""
    users = await _read_json(USERS_FILE)
    return users.get(str(user_id))

async def update_user_balance(user_id: int, amount: float):
    """Обновляет баланс пользователя (может быть отрицательным для списания)."""
    users = await _read_json(USERS_FILE)
    user_id_str = str(user_id)
    if user_id_str in users:
        users[user_id_str]['balance'] += amount
        await _write_json(USERS_FILE, users)
        return True
    return False

async def get_all_users() -> List[Dict[str, Any]]:
    """Получает список всех пользователей."""
    users = await _read_json(USERS_FILE)
    return list(users.values())

# --- Категории (Categories) ---

async def add_category(name: str) -> bool:
    """Добавляет новую категорию."""
    categories = await _read_json(CATEGORIES_FILE)
    if any(c['name'] == name for c in categories):
        return False # Категория уже существует
    
    new_category = {
        "id": await _get_next_id(CATEGORIES_FILE),
        "name": name
    }
    categories.append(new_category)
    await _write_json(CATEGORIES_FILE, categories)
    return True

async def get_categories() -> List[Dict[str, Any]]:
    """Получает список всех категорий."""
    return await _read_json(CATEGORIES_FILE)

async def get_category_name(category_id: int) -> str | None:
    """Получает имя категории по ID."""
    categories = await get_categories()
    for c in categories:
        if c['id'] == category_id:
            return c['name']
    return None

# --- Товары (Products) ---

async def add_product(name: str, description: str, photo: str, price: float, category_id: int):
    """Добавляет новый товар."""
    products = await _read_json(PRODUCTS_FILE)
    new_product = {
        "id": await _get_next_id(PRODUCTS_FILE),
        "name": name,
        "description": description,
        "photo": photo,
        "price": price,
        "category_id": category_id
    }
    products.append(new_product)
    await _write_json(PRODUCTS_FILE, products)

async def get_products_by_category(category_id: int) -> List[Dict[str, Any]]:
    """Получает товары по ID категории."""
    products = await _read_json(PRODUCTS_FILE)
    return [p for p in products if p['category_id'] == category_id]

async def get_product_by_id(product_id: int) -> Dict[str, Any] | None:
    """Получает товар по ID."""
    products = await _read_json(PRODUCTS_FILE)
    for p in products:
        if p['id'] == product_id:
            return p
    return None

# --- Корзина (Cart) ---

async def add_to_cart(user_id: int, product_id: int):
    """Добавляет товар в корзину."""
    cart_data = await _read_json(CART_FILE)
    user_id_str = str(user_id)
    
    if user_id_str not in cart_data:
        cart_data[user_id_str] = []

    # Проверяем, есть ли уже такой товар
    found = False
    for item in cart_data[user_id_str]:
        if item['product_id'] == product_id:
            item['quantity'] += 1
            found = True
            break
    
    if not found:
        cart_data[user_id_str].append({"product_id": product_id, "quantity": 1})
        
    await _write_json(CART_FILE, cart_data)

async def get_cart(user_id: int) -> List[Dict[str, Any]]:
    """Получает корзину пользователя."""
    cart_data = await _read_json(CART_FILE)
    return cart_data.get(str(user_id), [])

async def clear_cart(user_id: int):
    """Очищает корзину пользователя."""
    cart_data = await _read_json(CART_FILE)
    user_id_str = str(user_id)
    if user_id_str in cart_data:
        cart_data[user_id_str] = []
        await _write_json(CART_FILE, cart_data)

# --- Заказы (Orders) ---

async def create_order(user_id: int, address: str, cart_items: List[Dict[str, Any]], total_amount: float):
    """Создает новый заказ."""
    orders = await _read_json(ORDERS_FILE)
    new_order = {
        "id": await _get_next_id(ORDERS_FILE),
        "user_id": user_id,
        "address": address,
        "items": cart_items,
        "total_amount": total_amount,
        "status": "pending" # Статусы: pending, processing, completed, cancelled
    }
    orders.append(new_order)
    await _write_json(ORDERS_FILE, orders)
    return new_order

async def get_orders(user_id: int = None) -> List[Dict[str, Any]]:
    """Получает все заказы (для админа) или заказы пользователя."""
    orders = await _read_json(ORDERS_FILE)
    if user_id:
        return [o for o in orders if o['user_id'] == user_id]
    return orders

async def update_order_status(order_id: int, status: str):
    """Обновляет статус заказа."""
    orders = await _read_json(ORDERS_FILE)
    for order in orders:
        if order['id'] == order_id:
            order['status'] = status
            await _write_json(ORDERS_FILE, orders)
            return True
    return False

async def get_order_by_id(order_id: int) -> Dict[str, Any] | None:
    """Получает заказ по ID."""
    orders = await _read_json(ORDERS_FILE)
    for o in orders:
        if o['id'] == order_id:
            return o
    return None
