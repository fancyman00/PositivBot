import asyncio
import uuid
from typing import Optional
from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.filters.command import CommandObject

from shared.companies.models import Company
from task import video_task
from shared.users.models import User
from shared.users.crud import add_user, get_user
from shared.users.schemas import UserSchema
from shared.companies.crud import get_company_by_id, get_company_by_name
from shared.settings_manager import settings_manager
from tools import is_valid_age, validate_achievements
from keyboards import get_restart_keyboard, get_consent_keyboard
from states import Form
from config import settings
from bot import background_task_manager, bot
from base64 import urlsafe_b64decode
from loguru import logger
router = Router()

async def create_user_schema(message: Message, state_data: dict, image_path: str = None) -> UserSchema:
    """Создает схему пользователя из данных состояния"""
    # Получаем company_id по имени компании
    company = await get_company_by_name(state_data["valid_key"])
    company_id = company.id if company else None
    
    return UserSchema(
        telegram_id=str(message.from_user.id),
        chat_id=str(message.chat.id),
        username=message.from_user.username,
        # fio=state_data["fio"],
        child_name=state_data["voice_name"],
        child_age=int(state_data["child_age"]),
        child_ach=state_data.get("child_ach"),
        company_id=company_id,
        image_path=image_path,
        privacy_shown=True
    )

async def get_privacy_policy_url() -> str:
    """Получить ссылку на политику конфиденциальности из Redis"""
    try:
        # Получаем ссылку из Redis
        redis_url = await settings_manager.get_privacy_policy_url()
        return redis_url or "Используйте команду /privacy для просмотра"
    except Exception as e:
        logger.warning(f"Ошибка получения ссылки из Redis: {e}")
        return "Используйте команду /privacy для просмотра"

async def get_active_proxy() -> Optional[str]:
    """Получить активный прокси из Redis"""
    try:
        # Получаем прокси из Redis
        redis_proxy = await settings_manager.get_proxy()
        return redis_proxy
    except Exception as e:
        logger.warning(f"Ошибка получения прокси из Redis: {e}")
        return None

async def validate_company_and_key(state: FSMContext, user: User = None):
    """Проверяет валидность компании и возвращает обновленные данные"""
    data = await state.get_data()
    key = data.get("valid_key")
    if user and user.company_id:
        company = await get_company_by_id(user.company_id)
        if company:
            await state.update_data(valid_key=company.name)
            return company.name
        else:
            return None
    else:
        if await get_company_by_name(key):
            return key

@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, state: FSMContext):
    if background_task_manager.is_task_running(str(message.from_user.id)):
        await message.answer("Видео уже обрабатывается, пожалуйста, подождите.")
        return

    if command.args:
        # Сначала пробуем использовать ключ как есть
        user_key = command.args
        # Если ключ содержит специальные символы, которые могут быть base64, пробуем декодировать
        if any(char in command.args for char in ['+', '/', '=']):
            try:
                user_key = urlsafe_b64decode(command.args).decode("utf-8")
            except Exception as e:
                logger.warning(f"Ошибка декодирования base64 ключа пользователя {message.from_user.id}: {str(e)}")
                # Оставляем оригинальный ключ
                user_key = command.args
    else:
        user_key = None

    user = await get_user(str(message.from_user.id))
    valid_company = None

    if user and not user_key:
        valid_company = await validate_company_and_key(state, user)
        if not valid_company:
            await message.answer("🚫 Ваша компания недействительна. Используйте ссылку с ключом")
            return
    else:
        if not user_key:
            await message.answer("🚫 Для доступа используйте ссылку с ключом")
            return
        
        company = await get_company_by_name(name=user_key)
        if not company:
            await message.answer("❌ Неверный ключ доступа")
            return
            
        await state.update_data(valid_key=user_key)

    # Проверяем, показывалась ли уже политика конфиденциальности
    existing_user = await get_user(str(message.from_user.id))
    if existing_user and existing_user.privacy_shown:
        # Если пользователь уже видел политику, сразу переходим к вводу имени
        # Очищаем состояние перед началом нового процесса
        await state.clear()
        await state.set_state(Form.wait_voice_name)
        await message.answer("""🎅 Добро пожаловать в волшебный чат-бот видеопоздравлений от Дедушки Мороза и Снегурочки! 🎄✨

📽 С помощью этого бота вы сможете создать персональное поздравление для вашего ребёнка! Просто следуйте инструкциям и отвечайте на вопросы.

🔹 Как работает бот?

1️⃣ Напишите имя ребёнка для озвучки (обязательно через ё)🎤
2️⃣ Укажите возраст ребёнка (только число) 🧒
3️⃣ Перечислите успехи, сильные стороны и качества ребёнка через запятую🏆
4️⃣Прикрепите фото ребёнка  📸 (выберете наиболее подходящее фото, где ребёнка хорошо видно)

⏳ После ввода всех данных бот создаст для вас волшебное видеопоздравление! 🎥✨

🎁 Готовы начать? Вперёд к магии Нового года! 🎄🎉""")
        await message.answer("📝 Введите имя ребёнка (через ё):")
    else:
        # Если пользователь впервые, показываем политику конфиденциальности
        await state.set_state(Form.wait_consent)
        await message.answer("""🎅 Добро пожаловать в волшебный чат-бот видеопоздравлений от Дедушки Мороза и Снегурочки! 🎄✨

📽 С помощью этого бота вы сможете создать персональное поздравление для вашего ребёнка! Просто следуйте инструкции и отвечайте на вопросы.

🔹 Как работает бот?

1️⃣ Напишите имя ребёнка для озвучки (обязательно через ё)🎤
2️⃣ Укажите возраст ребёнка (только число) 🧒
3️⃣ Перечислите успехи, сильные стороны и качества ребёнка через запятую🏆
4️⃣Прикрепите фото ребёнка  📸 (выберете наиболее подходящее фото, где ребёнка хорошо видно)

⏳ После ввода всех данных бот создаст для вас волшебное видеопоздравление! 🎥✨

🎁 Готовы начать? Вперёд к магии Нового года! 🎄🎉""")
        
        privacy_url = await get_privacy_policy_url()
        privacy_message = f"""⚠️ Отправляя данные, вы соглашаетесь с их обработкой в соответствии с Политикой конфиденциальности. Данные используются только для создания видеопоздравления и не передаются третьим лицам.

❗️Перед началом, пожалуйста, подтвердите согласие на обработку данных.

📄 <b>Политика конфиденциальности</b>: {privacy_url}"""

        await message.answer(privacy_message, reply_markup=get_consent_keyboard(), parse_mode="HTML")

@router.callback_query(lambda c: c.data == "consent_agreed")
async def consent_agreed(callback: CallbackQuery, state: FSMContext):
    """Обработчик согласия на обработку персональных данных"""
    await callback.answer()
    
    # Обновляем поле privacy_shown для пользователя
    user = await get_user(str(callback.from_user.id))
    if user:
        # Обновляем пользователя, устанавливая privacy_shown = True
        from shared.users.crud import update_user_privacy_shown
        await update_user_privacy_shown(user.id)
    
    await state.set_state(Form.wait_voice_name)
    await callback.message.answer("📝 Введите имя ребёнка (через ё):")

@router.callback_query(Form.wait_consent)
async def handle_consent_state(callback: CallbackQuery, state: FSMContext):
    """Обработчик всех callback'ов в состоянии согласия (кроме согласия)"""
    await callback.answer("⚠️ Для продолжения необходимо согласиться с обработкой персональных данных")

@router.callback_query(lambda c: c.data == "restart")
async def restart_process(callback: CallbackQuery, state: FSMContext):
    """Обработчик перезапуска процесса"""
    try:
        if background_task_manager.is_task_running(str(callback.from_user.id)):
            await callback.message.answer("Видео уже обрабатывается, подождите.")
            return

        # ОЧИЩАЕМ СОСТОЯНИЕ перед началом нового процесса
        await state.clear()
        
        # ОЧИЩАЕМ ПОЛЯ ПОЛЬЗОВАТЕЛЯ В БАЗЕ ДАННЫХ
        from shared.users.crud import clear_user_fields
        await clear_user_fields(str(callback.from_user.id))
        
        user = await get_user(str(callback.from_user.id))
        valid_company = await validate_company_and_key(state, user)
        
        if not valid_company:
            await callback.message.answer("🚫 Ошибка перезапуска. Используйте /start с ключом.")
            return

        # Проверяем, показывалась ли уже политика конфиденциальности
        if user and user.privacy_shown:
            # Если пользователь уже видел политику, сразу переходим к вводу имени
            await state.set_state(Form.wait_voice_name)
            await callback.message.answer("📝 Введите имя ребёнка (через ё):")
        else:
            # Если пользователь впервые, показываем политику конфиденциальности
            await state.set_state(Form.wait_consent)
            privacy_url = await get_privacy_policy_url()
            privacy_message = f"""⚠️ Отправляя данные, вы соглашаетесь с их обработкой в соответствии с Политикой конфиденциальности. Данные используются только для создания видеопоздравления и не передаются третьим лицам.

❗️Перед началом, пожалуйста, подтвердите согласие на обработку данных.

📄 <b>Политика конфиденциальности</b>: {privacy_url}"""

            await callback.message.answer(privacy_message, reply_markup=get_consent_keyboard(), parse_mode="HTML")
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при перезапуске процесса пользователем {callback.from_user.id}: {str(e)}")
        await callback.message.answer("🚫 Произошла ошибка при перезапуске. Пожалуйста, попробуйте позже.")
        await callback.answer()

# @router.message(Form.wait_fio)
# async def process_fio(message: Message, state: FSMContext):
#     """Обработка ФИО и запрос имени для озвучки"""
#     if len(message.text.split()) < 3:
#         await message.answer("⚠️ Пожалуйста, введите полное ФИО (3 компонента)")
#         return

#     await state.update_data(fio=message.text)
#     await state.set_state(Form.wait_voice_name)
#     await message.answer(
#         "✅ ФИО принято!\n\n"
#         "🎤 Введите имя для озвучки видео:"
#     )

@router.message(Command("privacy"))
async def show_privacy_policy(message: Message, state: FSMContext):
    """Показать политику конфиденциальности"""
    try:
        # Получаем ссылку на политику
        privacy_url = await get_privacy_policy_url()
        
        # Если есть ссылка на политику, отправляем её
        if privacy_url and privacy_url != "Используйте команду /privacy для просмотра":
            await message.answer(
                f"📄 <b>Политика конфиденциальности</b>\n\n"
                f"Для ознакомления с полной политикой конфиденциальности перейдите по ссылке:\n"
                f"🔗 {privacy_url}",
                parse_mode="HTML"
            )
            return
        
        # Если ссылки нет, показываем встроенную политику
        privacy_text = """📄 <b>Политика конфиденциальности</b>

<b>1. Общие положения</b>
Настоящая Политика определяет порядок обработки персональных данных пользователей Telegram-бота для создания персонализированных видеопоздравлений.

<b>2. Сбор персональных данных</b>
Бот собирает следующие данные:
• Имя ребенка
• Возраст ребенка  
• Достижения и качества ребенка (опционально)
• Фотография ребенка
• Telegram ID пользователя

<b>3. Цель обработки данных</b>
Персональные данные используются исключительно для:
• Создания персонализированного видеопоздравления
• Озвучивания имени ребенка в видео
• Персонализации текста поздравления
• Интеграции фотографии ребенка в видео

<b>4. Передача данных третьим лицам</b>
Персональные данные НЕ передаются третьим лицам, за исключением:
• Сервиса ElevenLabs для генерации речи (только имя и возраст)
• Сервисов хостинга для технического обеспечения

<b>5. Безопасность данных</b>
Принимаются меры для защиты персональных данных:
• Шифрование данных при передаче
• Ограниченный доступ к данным
• Использование защищенных серверов

<b>6. Права пользователей</b>
Вы имеете право:
• Отозвать согласие на обработку данных
• Получить информацию о том, какие данные обрабатываются
• Требовать удаления своих данных

По вопросам обработки персональных данных обращайтесь к администратору бота."""
        
        await message.answer(privacy_text)
        
    except Exception as e:
        logger.error(f"Ошибка при показе политики конфиденциальности пользователю {message.from_user.id}: {str(e)}")
        await message.answer("📄 Политика конфиденциальности временно недоступна. Обратитесь к администратору.")

@router.message(Form.wait_consent)
async def handle_consent_message(message: Message, state: FSMContext):
    """Обработчик текстовых сообщений в состоянии согласия"""
    await message.answer("⚠️ Для продолжения необходимо согласиться с обработкой персональных данных, нажав кнопку '✅ Согласен(на)'")

@router.message(Form.wait_voice_name)
async def process_voice_name(message: Message, state: FSMContext):
    """Обработка имени для озвучки и запрос возраста"""
    if not message.text:
        await message.answer("⚠️ Пожалуйста, введите текстовое имя")
        return
    if len(message.text.strip().split()) != 1:
        await message.answer("⚠️ Имя должно быть одним словом, например: Саша")
        return
    await state.update_data(voice_name=str(message.text).lower().title())
    await state.set_state(Form.wait_child_age)
    await message.answer(
        "✅ Имя сохранено!\n\n"
        "🧒 Введите возраст ребенка (число):"
    )

@router.message(Form.wait_child_age)
async def process_child_age(message: Message, state: FSMContext):
    """Обработка возраста ребенка"""
    if not is_valid_age(message.text):
        await message.answer("⚠️ Введите корректный возраст (1-18)")
        return

    await state.update_data(child_age=message.text)
    await state.set_state(Form.wait_child_ach)
    await message.answer(
        "✅ Возраст сохранен!\n\n"
        "🏆 Введите успехи и качества ребёнка через запятую (Не более 6, до 30 символов каждое. /skip для пропуска):"
    )

@router.message(Command("skip"), Form.wait_child_ach)
async def skip_ach(message: Message, state: FSMContext):
    """Пропуск достижений"""
    await state.update_data(child_ach=None)
    await state.set_state(Form.wait_photo)
    await message.answer("📸 Отправьте ваше фото (/skip для пропуска):")

@router.message(Form.wait_child_ach)
async def process_child_ach(message: Message, state: FSMContext):
    """Обработка достижений ребенка"""
    if not message.text:
        await message.answer("❌ Пожалуйста, отправьте достижения текстом")
        return
    valid, error = validate_achievements(message.text) 
    if not valid:
        await message.answer(f"❌ {error}")
        return
    await state.update_data(child_ach=message.text)
    await state.set_state(Form.wait_photo)
    await message.answer(
        "✅ Достижения сохранены!\n\n"
        "📸 Отправьте ваше фото (/skip для пропуска):"
    )

async def finalize_registration(message: Message, state: FSMContext, image_path: str = None):
    """Финальная обработка данных и запуск задачи"""
    data = await state.get_data()
    logger.info(f"Финальная обработка данных для пользователя {message.from_user.id}: {data}")
    try:
        user_schema = await create_user_schema(message, data, image_path)
        logger.info(f"Создана схема пользователя: {user_schema}")
        user: User = await add_user(user_schema)
        logger.info(f"Пользователь сохранен/обновлен в БД: {user}")

        response_text = (
            f"📂 Данные сохранены{' с фото' if image_path else ''}:\n\n"
            f"🎤 Имя: {data['voice_name']}\n"
            f"🧒 Возраст: {data['child_age']}\n"
        )
        
        # Добавляем достижения только если они указаны
        if data.get('child_ach'):
            response_text += f"🏆 Достижения: {data['child_ach']}\n\n"
        else:
            response_text += "\n"
        response_text+="⏳ Видеопоздравление готовится..."        
        await message.answer(response_text, reply_markup=get_restart_keyboard())
        
        task = asyncio.create_task(
            video_task(
                company_name=data["valid_key"],
                telegram_id=user.telegram_id,
                id=user.id
            )
        )
        task.add_done_callback(
            lambda t: asyncio.create_task(
                task_callback(t, message, user)
            )
        )
    

    except Exception as e:
        logger.error(f"Ошибка при финализации регистрации пользователя {message.from_user.id}: {str(e)}")
        await message.answer(
            "❌ Произошла ошибка при сохранении данных. "
            "Пожалуйста, попробуйте еще раз или обратитесь к администратору."
        )
        await state.clear()

async def task_callback(task: asyncio.Task, message: Message, user: User):
    """Обработка исключений в задачах"""
    try:
        task.result()
        company: Company = await get_company_by_id(user.company_id) 
        if company and company.doc_path:
            try:
                        await bot.send_document(
            chat_id=user.telegram_id,
            document=FSInputFile(company.doc_path),
            caption="Приготовили для вас кое-что интересное! Загляни в файл, мой юный пользователь!"
        )
            except Exception as doc_error:
                logger.error(f"Ошибка отправки документа пользователю {user.telegram_id}: {doc_error}")
                # Не показываем пользователю ошибку отправки документа
    except Exception as e:
        logger.error(f"Ошибка при обработке видео для пользователя {user.telegram_id}: {str(e)}")
        await message.answer(
            "🚫 К сожалению, произошла ошибка при создании видеопоздравления. "
            "Пожалуйста, попробуйте позже или обратитесь к администратору."
        )

@router.message(Command("skip"), Form.wait_photo)
async def skip_photo(message: Message, state: FSMContext):
    """Пропуск загрузки фото"""
    await finalize_registration(message, state)

@router.message(Form.wait_photo)
async def process_photo(message: Message, state: FSMContext):
    """Обработка фотографии пользователя"""
    if not message.photo:
        await message.answer("⚠️ Отправьте фото или нажмите /skip")
        return

    try:
        file = await bot.get_file(message.photo[-1].file_id)
        ext = file.file_path.split(".")[-1] if file.file_path else "jpg"
        filename = f"{uuid.uuid4()}.{ext}"
        file_path = f"{settings.OTHER.LOGO_DIR}/{filename}"
        
        await bot.download_file(file.file_path, file_path)
        await finalize_registration(message, state, file_path)
        
    except Exception as e:
        logger.error(f"Ошибка загрузки фото пользователем {message.from_user.id}: {str(e)}")
        await message.answer(
            "❌ Произошла ошибка при загрузке фото. "
            "Пожалуйста, попробуйте еще раз или пропустите этот шаг."
        )
        await state.clear()