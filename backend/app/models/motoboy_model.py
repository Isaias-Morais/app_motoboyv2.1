from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.base import Base

class Motoboy(Base):
    __tablename__ = 'motoboys'

    id : Mapped[int] = mapped_column(primary_key=True)
    nome : Mapped[str] = mapped_column(nullable=False)
    idade : Mapped[int] = mapped_column(nullable=False)
    email : Mapped[str] = mapped_column(nullable=False,unique=True)
    senha : Mapped[str] = mapped_column(nullable=False)
    moto_ativa : Mapped[int] = mapped_column(nullable=True)
    token_version: Mapped[int] = mapped_column(nullable=False, default=0, server_default="0")

    motos: Mapped[list["Moto"]] = relationship(back_populates="motoboy",cascade="all, delete-orphan")

    def __repr__(self):
        return f'|ID-{self.id}|nome-{self.nome}|idade-{self.idade}|email-{self.email}|moto_ativa-{self.moto_ativa}'

