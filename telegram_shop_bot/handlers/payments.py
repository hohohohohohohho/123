from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiocryptopay import AioCryptoPay, Networks

from config import CRYPTO_BOT_TOKEN
from states.fsm import Deposit
from keyboards.inline import PaymentCallback, payment_keyboard
from utils import db

router = Router()

# Валюта для пополнения (можно выбрать USDT, TON, BTC и т.д.)
DEPOSIT_ASSET = "USDT" 
# Минимальная сумма пополнения (в DEPOSIT_ASSET)
MIN_DEPOSIT_AMOUNT = 10

# Создаем клиент CryptoBot один раз при запуске
# ВАЖНО: Убедитесь, что ваш токен в config.py ПРАВИЛЬНЫЙ
cryptopay = AioCryptoPay(token=CRYPTO_BOT_TOKEN, network=Networks.MAIN_NET)


@router.callback_query(PaymentCallback.filter(F.action == 'deposit'))
async def start_deposit(callback: CallbackQuery, state: FSMContext):
    """Начинает процесс пополнения."""
    await state.set_state(Deposit.amount)
    await callback.message.answer(
        f"Введите сумму пополнения в {DEPOSIT_ASSET} "
        f"(минимум {MIN_DEPOSIT_AMOUNT} {DEPOSIT_ASSET}):"
    )
    await callback.answer()

@router.message(Deposit.amount)
async def process_deposit_amount(message: Message, state: FSMContext):
    """Обрабатывает введенную сумму и создает счет."""
    try:
        amount = float(message.text.replace(',', '.'))
        if amount < MIN_DEPOSIT_AMOUNT:
            await message.answer(f"Минимальная сумма пополнения: {MIN_DEPOSIT_AMOUNT} {DEPOSIT_ASSET}")
            return
    except ValueError:
        await message.answer("Неверный формат суммы. Введите число (например: 10)")
        return

    await state.clear()

    try:
        invoice = await cryptopay.create_invoice(
            asset=DEPOSIT_ASSET,
            amount=amount
        )
        
        if invoice and invoice.invoice_id:
            invoice_id = str(invoice.invoice_id)
            pay_url = invoice.bot_invoice_url 
            
            await message.answer(
                f"Счет на {amount} {DEPOSIT_ASSET} создан.\n"
                f"Нажмите 'Оплатить' и следуйте инструкциям.",
                reply_markup=payment_keyboard(invoice_id, pay_url)
            )
        else:
            await message.answer("Не удалось создать счет. Попробуйте позже.")
            
    except Exception as e:
        print(f"CryptoBot API error: {e}")
        await message.answer("Ошибка при создании счета. Попробуйте позже.")

@router.callback_query(PaymentCallback.filter(F.action == 'check'))
async def check_payment(callback: CallbackQuery, callback_data: PaymentCallback):
    """Проверяет статус платежа."""
    invoice_id = int(callback_data.invoice_id)
    user_id = callback.from_user.id

    try:
        # Получаем информацию о счете
        invoices = await cryptopay.get_invoices(invoice_ids=[invoice_id])
        
        if not invoices or not invoices.items:
            await callback.answer("Счет не найден.", show_alert=True)
            return

        invoice = invoices.items[0]

        if invoice.status == 'paid':
            # --- ЗАГЛУШКА (1 USDT = 90 RUB) ---
            # В реальном проекте используйте API биржи
            usdt_amount = float(invoice.amount)
            rub_rate = 90.0 
            rub_amount = usdt_amount * rub_rate
            # --- КОНЕЦ ЗАГЛУШКИ ---
            
            # (!!!) ВАЖНО: Нужна проверка, что этот платеж не зачислялся ранее
            # (В реальном проекте сохраняйте ID оплаченных счетов в базу)

            # Зачисляем на баланс
            await db.update_user_balance(user_id, rub_amount)
            
            await callback.message.edit_text(
                f"✅ Платеж успешно зачислен!\n"
                f"Ваш баланс пополнен на {rub_amount:.2f} руб."
            )
            await callback.answer()

        elif invoice.status == 'waiting':
            await callback.answer("Платеж еще не поступил. Попробуйте через минуту.", show_alert=True)
        else:
            await callback.answer(f"Статус счета: {invoice.status}", show_alert=True)

    except Exception as e:
        print(f"CryptoBot check error: {e}")
        await callback.answer("Ошибка при проверке платежа.", show_alert=True)


