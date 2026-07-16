from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_restart_keyboard():
    """Клавиатура с кнопкой перезапуска"""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Перезапустить", callback_data="restart")
    return builder.as_markup()

def get_consent_keyboard():
    """Клавиатура для согласия на обработку персональных данных"""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Согласен(на)", callback_data="consent_agreed")
    return builder.as_markup()
