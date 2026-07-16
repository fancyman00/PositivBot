from typing import Dict, List
import uuid
import os
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from broker import broadcast_command
from shared.companies.schemas import CompanyStat
from shared.users.crud import get_statistics
from tools import format_stats_message
from config import BASE_DIR, settings
from bot import bot
from shared.companies.models import Company
from shared.companies.crud import (
    add_company,
    add_doc,
    add_logo,
    delete_company,
    get_all_companies,
    get_companies_stats,
    get_company_by_name,
)
from states import AdminStates
from keyboards import admin_kb, admin_kb_reply, keys_management_kb, proxy_management_kb, privacy_management_kb
from shared.settings_manager import settings_manager
from base64 import urlsafe_b64encode
from image import overlay_images
admin_router = Router()
# admin_router.message.filter(F.from_user.id.in_(ADMINS))


# ==================== Основные команды ====================
@admin_router.message(Command("admin"))
async def admin_panel(message: types.Message):
    await message.answer("🔑 Админ-панель", reply_markup=admin_kb_reply())
    await message.answer("Выберите действие:", reply_markup=admin_kb())


# ==================== Прокси ====================
@admin_router.callback_query(F.data == "proxy")
async def proxy_menu(callback: types.CallbackQuery):
    await callback.message.answer(
        "🔧 Управление прокси\n\n"
        "📋 <b>Информация:</b>\n"
        "• Прокси автоматически выбирается при получении\n"
        "• Поддерживается только формат: http://user:pass@host:port\n"
        "• Пример: http://username:password@proxy.example.com:8080\n\n"
        "Выберите действие:",
        reply_markup=proxy_management_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.message(F.text == "📶 Прокси")
async def proxy_menu(message: types.Message):
    await message.answer(
        "🔧 Управление прокси\n\n"
        "📋 <b>Информация:</b>\n"
        "• Прокси автоматически\nвыбирается при получении\n"
        "• Прокси автоматически\nтестируется при запросе '📋 Список прокси'\n"
        "• Поддерживается только формат: http://user:pass@host:port\n"
        "• Пример: http://username:password@proxy.example.com:8080\n\n"
        "Выберите действие:",
        reply_markup=proxy_management_kb(),
        parse_mode="HTML"
    )


@admin_router.callback_query(F.data == "add_proxy")
async def add_proxy_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "➕ Добавление нового прокси\n\n"
        "📝 Введите прокси в формате:\n"
        "<code>http://username:password@proxy.example.com:8080</code>",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.ADD_PROXY)
    await callback.answer()


@admin_router.message(AdminStates.ADD_PROXY)
async def handle_add_proxy(message: types.Message, state: FSMContext):
    try:
        proxy = message.text.strip()
        
        # Валидируем формат прокси
        from shared.proxy_validator import ProxyValidator
        is_valid, message_text = ProxyValidator.validate_proxy_format(proxy)
        
        if not is_valid:
            await message.answer(f"❌ {message_text}")
            return
        
        # Тестируем прокси перед добавлением
        await message.answer("🧪 Тестирую прокси...")
        is_working, test_message = await ProxyValidator.test_proxy(proxy)
        
        # Добавляем прокси в список
        success = await settings_manager.add_proxy_to_list(proxy)
        
        if success:
            if is_working:
                # Если прокси работает, устанавливаем его как активный
                await settings_manager.set_proxy(proxy)
                await message.answer(
                    f"✅ Прокси успешно добавлен и активирован!\n\n"
                    f"🔗 <code>{proxy}</code>\n\n"
                    f"📊 {test_message}",
                    parse_mode="HTML"
                )
            else:
                await message.answer(
                    f"⚠️ Прокси добавлен в список, но не работает\n\n"
                    f"🔗 <code>{proxy}</code>\n\n"
                    f"📊 {test_message}\n\n"
                    f"💡 Используйте '📋 Список прокси' для отображения списка прокси",
                    parse_mode="HTML"
                )
        else:
            await message.answer("❌ Прокси уже существует в списке")
            
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")
    finally:
        await state.clear()


@admin_router.callback_query(F.data == "list_proxies")
async def list_proxies_handler(callback: types.CallbackQuery):
    try:
        proxy_list = await settings_manager.get_proxy_list()
        
        if not proxy_list:
            await callback.message.answer("📋 Список прокси пуст")
            return await callback.answer()
        
        await callback.message.answer("🔍 Проверяю работоспособность прокси...")
        
        # Тестируем все прокси для определения статуса
        from shared.proxy_validator import ProxyValidator
        results = await ProxyValidator.test_proxy_list(proxy_list)
        
        response = ["📋 <b>Список прокси:</b>\n"]
        
        for i, result in enumerate(results, 1):
            status = "✅ Рабочий" if result['working'] else "❌ Не работает"
            response.append(f"{i}. {status}\n   <code>{result['proxy']}</code>")
            if not result['working']:
                response.append(f"   {result['message']}")
        
        await callback.message.answer("\n".join(response), parse_mode="HTML")
        
    except Exception as e:
        await callback.message.answer(f"❌ Ошибка: {str(e)}")
    
    await callback.answer()





@admin_router.callback_query(F.data == "remove_invalid_proxies")
async def remove_invalid_proxies_handler(callback: types.CallbackQuery):
    try:
        proxy_list = await settings_manager.get_proxy_list()
        
        if not proxy_list:
            await callback.message.answer("📋 Нет прокси для проверки")
            return await callback.answer()
        
        await callback.message.answer("🔍 Проверяю прокси на работоспособность...")
        
        # Тестируем все прокси
        from shared.proxy_validator import ProxyValidator
        results = await ProxyValidator.test_proxy_list(proxy_list)
        
        # Удаляем недействительные прокси
        removed_count = 0
        for result in results:
            if not result['working']:
                await settings_manager.remove_proxy_from_list(result['proxy'])
                removed_count += 1
        
        if removed_count > 0:
            await callback.message.answer(
                f"✅ Удалено {removed_count} недействительных прокси\n\n"
                f"Осталось прокси: {len(proxy_list) - removed_count}"
            )
        else:
            await callback.message.answer("✅ Все прокси работают корректно")
        
    except Exception as e:
        await callback.message.answer(f"❌ Ошибка: {str(e)}")
    
    await callback.answer()


# ==================== Политика конфиденциальности ====================
@admin_router.callback_query(F.data == "privacy_policy")
async def privacy_policy_menu(callback: types.CallbackQuery):
    await callback.message.answer(
        "🔒 Управление политикой конфиденциальности\n\n"
        "Выберите действие:",
        reply_markup=privacy_management_kb()
    )
    await callback.answer()


@admin_router.message(F.text == "🔒 Политика конфиденциальности")
async def privacy_policy_menu(message: types.Message):
    await message.answer(
        "🔒 Управление политикой конфиденциальности\n\n"
        "Выберите действие:",
        reply_markup=privacy_management_kb()
    )


@admin_router.callback_query(F.data == "set_privacy_url")
async def set_privacy_url_handler(callback: types.CallbackQuery, state: FSMContext):
    current_url = await settings_manager.get_privacy_policy_url() or "Не установлена"
    await callback.message.answer(
        f"🔒 Управление ссылкой на политику конфиденциальности\n\n"
        f"Текущая ссылка: {current_url}\n\n"
        "Введите новую ссылку на политику конфиденциальности (например, https://example.com/privacy):"
    )
    await state.set_state(AdminStates.SET_PRIVACY_URL)
    await callback.answer()


@admin_router.message(AdminStates.SET_PRIVACY_URL)
async def handle_set_privacy_url(message: types.Message, state: FSMContext):
    privacy_url = message.text.strip()
    
    # Проверяем, что это валидная ссылка
    if not (privacy_url.startswith("https://") or privacy_url.startswith("http://")):
        await message.answer("❌ Пожалуйста, введите валидную ссылку, начинающуюся с http:// или https://")
        return
    
    try:
        # Обновляем ссылку через settings_manager
        success = await settings_manager.set_privacy_policy_url(privacy_url)
        if success:
            await message.answer(
                f"✅ Ссылка на политику конфиденциальности успешно обновлена:\n"
                f"🔗 {privacy_url}"
            )
        else:
            await message.answer("❌ Ошибка при сохранении ссылки")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")
    finally:
        await state.clear()


@admin_router.callback_query(F.data == "view_privacy_url")
async def view_privacy_url_handler(callback: types.CallbackQuery):
    current_url = await settings_manager.get_privacy_policy_url()
    if current_url and current_url.strip():
        await callback.message.answer(
            f"📄 <b>Текущая ссылка на политику конфиденциальности:</b>\n\n"
            f"🔗 {current_url}",
            parse_mode="HTML"
        )
    else:
        await callback.message.answer(
            "❌ Ссылка на политику конфиденциальности не установлена.\n\n"
            "Используйте кнопку '🔗 Установить ссылку' для настройки."
        )
    await callback.answer()


@admin_router.callback_query(F.data == "delete_privacy_url")
async def delete_privacy_url_handler(callback: types.CallbackQuery):
    try:
        success = await settings_manager.set_privacy_policy_url("")
        if success:
            await callback.message.answer(
                "✅ Ссылка на политику конфиденциальности удалена.\n\n"
                "Теперь пользователи будут видеть встроенную политику конфиденциальности."
            )
        else:
            await callback.message.answer("❌ Ошибка при удалении ссылки")
    except Exception as e:
        await callback.message.answer(f"❌ Ошибка: {str(e)}")
    await callback.answer()


# ==================== Управление ключами ====================
@admin_router.callback_query(F.data == "manage_keys")
async def manage_keys(callback: types.CallbackQuery):
    await callback.message.answer(
        "🔑 Выберите действие с ключами компаний", reply_markup=keys_management_kb()
    )


@admin_router.message(F.text == "⚙️ Управление ключами")
async def manage_keys(message: types.Message):
    await message.answer(
        "🔑 Выберите действие с ключами компаний", reply_markup=keys_management_kb()
    )


@admin_router.callback_query(F.data == "add_key")
async def add_key_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("📝 Введите название компании для добавления:")
    await state.set_state(AdminStates.ADD_COMPANY_KEY)
    await callback.answer()


@admin_router.callback_query(F.data == "delete_key")
async def delete_key_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✏️ Введите название компании для удаления:")
    await state.set_state(AdminStates.DELETE_COMPANY_KEY)
    await callback.answer()


@admin_router.callback_query(F.data == "list_keys")
async def list_keys_handler(callback: types.CallbackQuery):
    companies: List[Company] = await get_all_companies()

    if not companies:
        await callback.message.answer("ℹ️ Нет зарегистрированных компаний")
        return await callback.answer()

    response = ["📂 Список зарегистрированных компаний:"]
    companies_stats: Dict[str, CompanyStat] = await get_companies_stats()
    for company in companies:
        stat = companies_stats.get(company.name, None)
        status = (
            "🖼️ Логотип прикреплен" if company.image_path else "❌ Логотип отсутствует"
        )
        doc = (
            "📄 Документ прикреплен"
            if company.image_path
            else "❌ Документ отсутствует"
        )
        response.append(f"├ {company.name}\n└ {status}\n└ {doc}\n└ https://t.me/positiv_gift_bot?start={urlsafe_b64encode(company.name.encode("utf-8")).decode()}")
        if stat:
            response.append(f"└ Генерации: {stat.generation_count} Пользователи: {stat.users_count}\n")

    await callback.message.answer("\n".join(response))
    await callback.answer()


# ==================== Обработчики состояний ====================
@admin_router.message(AdminStates.ADD_COMPANY_KEY)
async def handle_add_company(message: types.Message, state: FSMContext):
    try:
        await add_company(message.text)
        await message.answer(
            f"✅ Компания '{message.text}' успешно добавлена!\n\nСсылка для запуска с ключом - https://t.me/positiv_gift_bot?start={message.text}"
        )
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")
    finally:
        await state.clear()


@admin_router.message(AdminStates.DELETE_COMPANY_KEY)
async def handle_delete_company(message: types.Message, state: FSMContext):
    company_name = message.text
    try:
        await delete_company(company_name)
        await message.answer(f"✅ Компания '{company_name}' успешно удалена!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")
    finally:
        await state.clear()


# ==================== Статистика ====================
@admin_router.callback_query(F.data == "stats")
async def show_statistics(callback: types.CallbackQuery):
    stats = await get_statistics()
    await callback.message.answer(text=format_stats_message(stats))


@admin_router.message(F.text == "📊 Статистика")
async def show_statistics(message: types.Message):
    stats = await get_statistics()
    await message.answer(text=format_stats_message(stats))


# ==================== Рассылка ====================
@admin_router.callback_query(F.data == "broadcast")
async def start_broadcast(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("📩 Введите сообщение для рассылки:")
    await state.set_state(AdminStates.SEND_MESSAGE)


@admin_router.message(F.text == "📢 Рассылка")
async def start_broadcast(message: types.Message, state: FSMContext):
    await message.answer("📩 Введите сообщение для рассылки:")
    await state.set_state(AdminStates.SEND_MESSAGE)


@admin_router.message(AdminStates.SEND_MESSAGE)
async def process_broadcast(message: types.Message, state: FSMContext):
    if message.text in ["⚙️ Управление ключами", "📊 Статистика", "📢 Рассылка"]:
        await message.answer("❌ Введите сообщение или отмените команду /cancel!")
        return
    await broadcast_command(message)
    await state.clear()


# ==================== Управление логотипами ====================
@admin_router.callback_query(F.data == "add_logo")
async def start_add_logo(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📤 Отправьте логотип компании как ДОКУМЕНТ (PNG с прозрачностью):\n\n"
        "❗ Важно: используйте 'Отправить как файл' при загрузке"
    )
    await state.set_state(AdminStates.ADD_LOGO_START)
    await callback.answer()


@admin_router.message(AdminStates.ADD_LOGO_START, F.document)
async def handle_logo_upload(message: types.Message, state: FSMContext):
    # Проверяем что это изображение
    if not message.document.mime_type.startswith('image/'):
        await message.answer("❌ Файл должен быть изображением (PNG/JPEG)")
        return
    
    # Проверяем формат для прозрачности
    if message.document.mime_type != "image/png":
        await message.answer("⚠ Для сохранения прозрачности используйте PNG!")
        return

    file_info = await message.bot.get_file(message.document.file_id)
    
    # Сохраняем информацию о файле
    await state.update_data(
        logo=message.document.file_id,
        file_unique_id=file_info.file_unique_id,
        file_size=message.document.file_size
    )
    
    await message.answer("🏢 Введите название компании для прикрепления логотипа:")
    await state.set_state(AdminStates.ADD_LOGO_NAME)


@admin_router.message(AdminStates.ADD_LOGO_NAME)
async def save_company_logo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    company_name = message.text

    try:
        company = await get_company_by_name(company_name)
        if not company:
            await message.answer("❌ Компания не найдена!")
            return
        file = await bot.get_file(data["logo"])
        ext = file.file_path.split(".")[-1] if file.file_path else "png"
        filename = f"{uuid.uuid4()}.{ext}"
        file_path = f"{settings.OTHER.LOGO_DIR}/{filename}"
        await bot.download_file(file.file_path, file_path)
        overlayed_image = f"{settings.OTHER.LOGO_DIR}/{uuid.uuid4()}.jpg"
        overlay_images(
            background_path="assets/background.jpg",
            overlay_path=file_path,
            output_path=overlayed_image,
            coordinates=(340, 470),
            overlay_size=(300, 300)
        )
        await add_logo(file_path=overlayed_image, company_name=company_name)
        await message.answer(
            f"✅ Логотип для компании '{company_name}' успешно обновлен!\n"
        )

    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")
    finally:
        os.remove(file_path)
        await state.clear()


# ==================== Управление документами ====================
@admin_router.callback_query(F.data == "add_doc")
async def start_add_doc(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("📤 Отправьте документ компании (файл):")
    await state.set_state(AdminStates.ADD_DOC_START)
    await callback.answer()


@admin_router.message(AdminStates.ADD_DOC_START, F.document)
async def handle_doc_upload(message: types.Message, state: FSMContext):
    await state.update_data(doc=message.document.file_id)
    await message.answer("🏢 Введите название компании для прикрепления документа:")
    await state.set_state(AdminStates.ADD_DOC_NAME)


@admin_router.message(AdminStates.ADD_DOC_NAME)
async def save_company_doc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    company_name = message.text

    try:
        company = await get_company_by_name(company_name)
        if not company:
            await message.answer("❌ Компания не найдена!")
            return
        file = await bot.get_file(data["doc"])
        ext = file.file_path.split(".")[-1] if file.file_path else ".pdf"
        filename = f"{uuid.uuid4()}.{ext}"
        file_path = f"{settings.OTHER.DOC_DIR}/{filename}"
        await bot.download_file(file.file_path, file_path)
        await add_doc(file_path=file_path, company_name=company_name)
        await message.answer(
            f"✅ Документ для компании '{company_name}' успешно обновлен!\n"
        )

    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")
    finally:
        await state.clear()


# ==================== Отмена действий ====================
@admin_router.message(AdminStates.ADD_LOGO_START)
async def cancel_logo_upload(message: types.Message, state: FSMContext):
    await message.answer("❌ Ожидалось изображение. Операция отменена.")
    await state.clear()


@admin_router.message(AdminStates.ADD_DOC_START)
async def cancel_logo_upload(message: types.Message, state: FSMContext):
    await message.answer("❌ Ожидалось изображение. Операция отменена.")
    await state.clear()


@admin_router.message(Command("cancel"))
async def cancel(message: types.Message, state: FSMContext):
    await message.answer("Команда отменена!", reply_markup=admin_kb_reply())
    await state.clear()


# ==================== Защита от неизвестных команд ====================
@admin_router.message()
async def admin_unknown_command(message: types.Message):
    await message.answer("⚠️ Неизвестная команда в админ-панели")
