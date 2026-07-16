from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def admin_kb_reply():
    keyboard = [
        [KeyboardButton(text="⚙️ Управление ключами")],
        [KeyboardButton(text="📊 Статистика")],
        [KeyboardButton(text="📢 Рассылка")],
        [KeyboardButton(text="📶 Прокси")],
        [KeyboardButton(text="🔒 Политика конфиденциальности")],
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

# ==================== Inline клавиатуры ====================
def admin_kb():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="⚙️ Управление ключами", callback_data="manage_keys"),
        InlineKeyboardButton(text="📊 Статистика", callback_data="stats"),
        InlineKeyboardButton(text="📢 Рассылка", callback_data="broadcast"),
        InlineKeyboardButton(text="📶 Прокси", callback_data="proxy"),
        InlineKeyboardButton(text="🔒 Политика конфиденциальности", callback_data="privacy_policy"),
        width=1
    )
    return builder.as_markup()

def keys_management_kb():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="➕ Добавить ключ", 
            callback_data="add_key"
        ),
        InlineKeyboardButton(
            text="➖ Удалить ключ", 
            callback_data="delete_key"
        ),
        InlineKeyboardButton(
            text="📋 Список ключей", 
            callback_data="list_keys"
        ),
        InlineKeyboardButton(
            text="🖼️ Добавить логотип", 
            callback_data="add_logo"
        ),
        InlineKeyboardButton(
            text="📄 Добавить документ", 
            callback_data="add_doc"
        )
    )
    builder.adjust(1, 1, 1, 1, 1)  # Одна кнопка в ряд
    return builder.as_markup()

def proxy_management_kb():
    """Клавиатура для управления прокси"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="➕ Добавить прокси", 
            callback_data="add_proxy"
        ),
        InlineKeyboardButton(
            text="📋 Список прокси", 
            callback_data="list_proxies"
        ),
        InlineKeyboardButton(
            text="🗑️ Удалить недействительные", 
            callback_data="remove_invalid_proxies"
        )
    )
    builder.adjust(1, 1, 1)  # Одна кнопка в ряд
    return builder.as_markup()

def privacy_management_kb():
    """Клавиатура для управления политикой конфиденциальности"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🔗 Установить ссылку", 
            callback_data="set_privacy_url"
        ),
        InlineKeyboardButton(
            text="📄 Просмотреть текущую", 
            callback_data="view_privacy_url"
        ),
        InlineKeyboardButton(
            text="❌ Удалить ссылку", 
            callback_data="delete_privacy_url"
        )
    )
    builder.adjust(1, 1, 1)  # Одна кнопка в ряд
    return builder.as_markup()

