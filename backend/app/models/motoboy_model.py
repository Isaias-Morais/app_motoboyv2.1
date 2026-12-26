"""Modelo ORM da entidade `Motoboy`."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

if TYPE_CHECKING:
    from backend.app.models.moto_model import Moto


class Motoboy(Base):
    """Representa o usuário motoboy autenticado e sua moto ativa."""

    __tablename__ = "motoboys"
    __table_args__ = (
        CheckConstraint("idade >= 18", name="ck_motoboys_idade_minima"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(nullable=False)
    idade: Mapped[int] = mapped_column(nullable=False)
    email: Mapped[str] = mapped_column(nullable=False, unique=True)
    senha: Mapped[str] = mapped_column(nullable=False)
    moto_ativa: Mapped[int | None] = mapped_column(
        ForeignKey(
            "motos.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_motoboys_moto_ativa_motos",
        ),
        nullable=True,
    )
    token_version: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
        server_default="0",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    motos: Mapped[list["Moto"]] = relationship(
        back_populates="motoboy",
        cascade="all, delete-orphan",
        foreign_keys="Moto.motoboy_id",
    )

    def __repr__(self) -> str:
        """Retorna apenas identificadores técnicos sem expor PII."""
        return f"<Motoboy id={self.id}>"
