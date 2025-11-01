from aiogram.fsm.state import StatesGroup, State

class AddCategory(StatesGroup):
    """Состояния для добавления категории."""
    name = State()

class AddProduct(StatesGroup):
    """Состояния для добавления товара."""
    category = State()
    name = State()
    description = State()
    photo = State()
    price = State()

class Checkout(StatesGroup):
    """Состояния для оформления заказа."""
    address = State()

class Deposit(StatesGroup):
    """Состояние для пополнения баланса."""
    amount = State()
