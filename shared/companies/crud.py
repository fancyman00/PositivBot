from typing import Dict, List
from shared.companies.models import Company
from shared.companies.schemas import AddCompanySchema, AddDocSchema, AddLogoSchema, CompanyStat
from shared.companies.dao import CompanyDAO
from shared.dao.session_maker import session_manager
from sqlalchemy.ext.asyncio import AsyncSession
from aiocache import cached, Cache

from shared.users.dao import UserDAO
from shared.users.models import User
from shared.users.schemas import UserFilters


@session_manager.connection(commit=False)
async def get_all_companies(session: AsyncSession) -> List[Company]:
    return await CompanyDAO.find_all(session=session)


@cached(ttl=300, cache=Cache.MEMORY)
@session_manager.connection(commit=False)
async def get_company_by_name(name: str, session: AsyncSession):
    return await CompanyDAO.find_one_or_none(session=session, filters={"name": name})


@cached(ttl=300, cache=Cache.MEMORY)
@session_manager.connection(commit=False)
async def get_company_by_id(id: int, session: AsyncSession):
    return await CompanyDAO.find_one_or_none(session=session, filters={"id": id})


@session_manager.connection(commit=True)
async def add_company(name: str, session: AsyncSession):
    if await get_company_by_name(name):
        raise Exception(f"Компания '{name}' уже добавлена.")
    return await CompanyDAO.add(session=session, values=AddCompanySchema(name=name))


@session_manager.connection(commit=True)
async def delete_company(name: str, session: AsyncSession):
    if not await get_company_by_name(name):
        raise Exception(f"Компания '{name}' не найдена.")
    return await CompanyDAO.delete(session=session, filters=AddCompanySchema(name=name))


@session_manager.connection(commit=True)
async def add_logo(file_path: str, company_name: str, session: AsyncSession):
    if not await get_company_by_name(company_name):
        raise Exception(f"Компания '{company_name}' не найдена.")
    return await CompanyDAO.update(
        session=session,
        filters={"name": company_name},
        values=AddLogoSchema(image_path=file_path),
    )


@session_manager.connection(commit=True)
async def add_doc(file_path: str, company_name: str, session: AsyncSession):
    if not await get_company_by_name(company_name):
        raise Exception(f"Компания '{company_name}' не найдена.")
    return await CompanyDAO.update(
        session=session,
        filters={"name": company_name},
        values=AddDocSchema(doc_path=file_path),
    )


@cached(ttl=300, cache=Cache.MEMORY)
@session_manager.connection(commit=False)
async def get_companies_stats(session: AsyncSession) -> Dict[str, CompanyStat]:
    res = {}
    companies: List[Company] = await get_all_companies()
    for company in companies:
        generation_count = await UserDAO.count(
            session=session, filters=UserFilters(is_received=True, company_id=company.id)
        )
        user_count = await UserDAO.count_unique_with_conditions(session, conditions=[User.company_id==company.id])
        res[company.name] = CompanyStat(generation_count=generation_count, users_count=user_count)
    return res