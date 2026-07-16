from typing import List
from shared.users.models import User
from shared.users.schemas import IsReceivedUpdate, UserFilters, UserSchema
from shared.users.dao import UserDAO
from shared.dao.session_maker import session_manager
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from aiocache import cached, Cache

@session_manager.connection(commit=False)
async def get_user(telegram_id: str, session: AsyncSession) -> List[User]:
    return await UserDAO.find_one_or_none(session=session, filters={'telegram_id': telegram_id})

@session_manager.connection(commit=False)
async def get_user_by_id(id: int, session: AsyncSession) -> List[User]:
    return await UserDAO.find_one_or_none(session=session, filters={'id': id})

@session_manager.connection(commit=False)
async def get_all_users(session: AsyncSession) -> List[User]:
    return await UserDAO.find_all(session=session)

@session_manager.connection(commit=True)
async def add_user(user: UserSchema, session: AsyncSession):
    # Проверяем, существует ли пользователь с таким telegram_id
    existing_user = await UserDAO.find_one_or_none(session=session, filters={'telegram_id': user.telegram_id})
    if existing_user:
        # Обновляем существующего пользователя
        await UserDAO.update(
            session=session, 
            filters={'telegram_id': user.telegram_id}, 
            values=user
        )
        # Возвращаем обновленного пользователя
        return await UserDAO.find_one_or_none(session=session, filters={'telegram_id': user.telegram_id})
    else:
        # Создаем нового пользователя
        return await UserDAO.add(session=session, values=user)

@session_manager.connection(commit=True)
async def set_received(id: int, session: AsyncSession):
    return await UserDAO.update(session=session, filters={"id": id}, values=IsReceivedUpdate(is_received=True))

@session_manager.connection(commit=True)
async def update_user_privacy_shown(id: int, session: AsyncSession):
    """Обновляет поле privacy_shown для пользователя"""
    from shared.users.schemas import PrivacyShownUpdate
    return await UserDAO.update(
        session=session, 
        filters={"id": id}, 
        values=PrivacyShownUpdate(privacy_shown=True)
    )

@session_manager.connection(commit=True)
async def clear_user_fields(telegram_id: str, session: AsyncSession):
    """Очищает поля пользователя при перезапуске процесса"""
    from shared.users.schemas import UserClearFields
    return await UserDAO.update(
        session=session,
        filters={"telegram_id": telegram_id},
        values=UserClearFields()
    )

@session_manager.connection(commit=False)
async def get_unique_users(session: AsyncSession):
    return await UserDAO.find_unique(session=session)

@session_manager.connection(commit=False)
async def get_statistics(session: AsyncSession) -> dict:
    now = datetime.now()
    week_ago = now - timedelta(days=7)
    start_of_month = datetime(now.year, now.month, 1)

    # Общее количество пользователей (без фильтров)
    total_users = await UserDAO.count_unique_with_conditions(session)

    # Пользователи за неделю
    users_week = await UserDAO.count_unique_with_conditions(
        session, 
        [User.created_at >= week_ago]
    )

    # Пользователи за месяц
    users_month = await UserDAO.count_unique_with_conditions(
        session,
        [User.created_at >= start_of_month]
    )

    # Общее количество генераций
    total_generations = await UserDAO.count(
        session, 
        UserFilters(is_received=True)
    )

    # Генерации за месяц
    generations_month = await UserDAO.count_with_conditions(
        session,
        [
            User.is_received == True,
            User.created_at >= start_of_month
        ]
    )

    # Генерации за неделю
    generations_week = await UserDAO.count_with_conditions(
        session,
        [
            User.is_received == True,
            User.created_at >= week_ago
        ]
    )

    return {
        "total_users": total_users,
        "users_week": users_week,
        "users_month": users_month,
        "total_generations": total_generations,
        "generations_month": generations_month,
        "generations_week": generations_week
    }