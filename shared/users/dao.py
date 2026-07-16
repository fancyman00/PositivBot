from typing import List
from loguru import logger
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.future import select
from shared.companies.models import Company
from shared.dao.base import BaseDAO
from shared.users.models import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from sqlalchemy import event, func
from sqlalchemy.engine import Engine


class UserDAO(BaseDAO):
    model = User

    @classmethod
    async def find_one_or_none(cls, session: AsyncSession, filters: dict):
        logger.info(f"Поиск одной записи {cls.model.__name__} по фильтрам: {filters}")
        try:
            query = (
                select(cls.model)
                .filter_by(**filters)
                .order_by(cls.model.created_at.desc())  # Исправлено здесь
                .limit(1)
            )
            result = await session.execute(query)
            record = result.scalars().first()
            if record:
                logger.info(f"Запись найдена по фильтрам: {filters}")
            else:
                logger.info(f"Запись не найдена по фильтрам: {filters}")
            return record
        except SQLAlchemyError as e:
            logger.error(f"Ошибка при поиске записи по фильтрам {filters}: {e}")
            raise

    @classmethod
    async def find_unique(cls, session: AsyncSession, filters: list = [], order=None) -> List[User]:
        logger.info(f"Поиск уникальных записей {cls.model.__name__} по фильтрам: {filters}")
        try:
            subquery = (
                select(
                    User,
                    func.row_number().over(
                        partition_by=User.telegram_id,
                        order_by=User.id.desc()  
                    ).label('row_num')
                )
                .filter(*filters)
                .subquery()
            )
            user_alias = aliased(User, subquery)
            stmt = select(user_alias).where(subquery.c.row_num == 1)
            if order is not None:
                stmt = stmt.order_by(order)
            result = await session.execute(stmt)
            records = result.scalars().all()
            
            logger.info(f"Найдено {len(records)} уникальных записей.")
            return records

        except SQLAlchemyError as e:
            logger.error(f"Ошибка при поиске уникальных записей: {e}")
            raise

    @classmethod
    async def count_with_conditions(cls, session: AsyncSession, conditions: list):
        """Кастомный метод для подсчёта с произвольными условиями"""
        try:
            query = select(func.count(cls.model.id)).filter(*conditions)
            result = await session.execute(query)
            return result.scalar() or 0
        except SQLAlchemyError as e:
            logger.error(f"Ошибка подсчёта с условиями: {e}")
            raise

    @classmethod
    async def count_unique_with_conditions(cls, session: AsyncSession, conditions: list=[]):
        """Кастомный метод для подсчёта с произвольными условиями"""
        try:
            query = select(func.count(func.distinct(User.telegram_id))).filter(*conditions)
            result = await session.execute(query)
            return result.scalar() or 0
        except SQLAlchemyError as e:
            logger.error(f"Ошибка подсчёта с условиями: {e}")
            raise

    @classmethod
    async def add(cls, session: AsyncSession, values: BaseModel):
        values_dict = values.model_dump(exclude_unset=True)
        logger.info(f"Добавление записи {cls.model.__name__} с параметрами: {values_dict}")

        # Special handling for User model
        if cls.model.__name__ == "User":
            # Extract company_name from input values
            company_name = values_dict.pop("company_name", None)
            if not company_name:
                raise ValueError("company_name is required for User")

            # Find or create the Company
            result = await session.execute(
                select(Company).where(Company.name == company_name)
            )
            company = result.scalar_one_or_none()
            
            if not company:
                company = Company(name=company_name)
                session.add(company)
                await session.flush()  # Generate company.id
            
            # Link via foreign key (not relationship)
            values_dict["company_id"] = company.id

        new_instance = cls.model(**values_dict)
        session.add(new_instance)
        
        try:
            await session.flush()
            logger.info(f"Запись {cls.model.__name__} успешно добавлена.")
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Ошибка при добавлении записи: {e}")
            raise e
        
        return new_instance