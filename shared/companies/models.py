from sqlalchemy.orm import Mapped, mapped_column, relationship
from shared.users.models import User
from shared.dao.database import Base

class Company(Base):
    name: Mapped[str] = mapped_column(unique=True)
    image_path: Mapped[str] = mapped_column(default=None, nullable=True)
    doc_path: Mapped[str] = mapped_column(default=None, nullable=True)

    users: Mapped[list["User"]] = relationship("User", back_populates="company")
    
    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.id})"
