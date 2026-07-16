from pydantic import BaseModel


class AddCompanySchema(BaseModel):
    name: str

class AddLogoSchema(BaseModel):
    image_path: str

class AddDocSchema(BaseModel):
    doc_path: str

class CompanyStat(BaseModel):
    generation_count: int
    users_count: int