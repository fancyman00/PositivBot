from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from shared.dao.database import Base

class User(Base):
    telegram_id: Mapped[str] = mapped_column(unique=True, nullable=False)
    chat_id: Mapped[str] = mapped_column(nullable=False)
    username: Mapped[str | None] = mapped_column(default=None, nullable=True)
    fio: Mapped[str | None] = mapped_column(default=None, nullable=True)
    child_name: Mapped[str] = mapped_column(nullable=False)
    child_age: Mapped[int] = mapped_column(nullable=False)
    child_ach: Mapped[str | None] = mapped_column(default=None, nullable=True)
    image_path: Mapped[str | None] = mapped_column(default=None, nullable=True)
    is_received: Mapped[bool] = mapped_column(default=False, nullable=False)
    privacy_shown: Mapped[bool] = mapped_column(default=False, nullable=False)
    company_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "companys.id", 
            ondelete="SET NULL"  # Автоматически установит company_id = NULL при удалении компании
        ),
        nullable=True  # Поле может быть NULL
    )
    company: Mapped["Company | None"] = relationship("Company", back_populates="users")

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.id})"
