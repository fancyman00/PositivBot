from shared.dao.base import BaseDAO
from shared.companies.models import Company

class CompanyDAO(BaseDAO):
    model = Company
