from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class UserFilters(BaseModel):
    is_received: bool | None = None
    created_at: datetime | None = None
    company_id: int | None = None
    
class UserSchema(BaseModel):
    telegram_id: str
    chat_id: str
    username: Optional[str] = None
    fio: Optional[str] = None
    company_id: Optional[int] = None
    child_name: str
    child_age: int
    child_ach: Optional[str] = None
    image_path: Optional[str] = None
    is_received: bool = False
    privacy_shown: bool = False

class IsReceivedUpdate(BaseModel):
    is_received: bool = True

class PrivacyShownUpdate(BaseModel):
    privacy_shown: bool = True

class UserClearFields(BaseModel):
    """Схема для очистки полей пользователя при перезапуске"""
    child_name: str | None = None
    child_age: int | None = None
    child_ach: str | None = None
    image_path: str | None = None
    is_received: bool = False 