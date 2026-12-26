"""Modelo ORM da entidade `Manutencao`."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

if TYPE_CHECKING:
    from backend.app.models.moto_model import Moto


class Manutencao(Base):
    """Representa um registro de manutenção realizada em uma moto."""

    __tablename__ = "manutencao"
    __table_args__ = (
        CheckConstraint("valor > 0", name="ck_manutencao_valor_positivo"),
        CheckConstraint(
            "quilometragem_manutencao >= 0",
            name="ck_manutencao_km_nao_negativa",
        ),
        Index("ix_manutencao_moto_data", "moto_id", "data_manutencao"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    data_manutencao: Mapped[date] = mapped_column(Date, nullable=False)
    tipo: Mapped[str] = mapped_column(nullable=False)
    descricao: Mapped[str | None] = mapped_column(nullable=True)
    valor: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    quilometragem_manutencao: Mapped[int] = mapped_column(nullable=False)
    moto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("motos.id", ondelete="CASCADE"),
        nullable=False,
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

    moto: Mapped["Moto"] = relationship(back_populates="manutencoes")

    def __repr__(self) -> str:
        """Retorna representação técnica resumida da manutenção."""
        return f"<Manutencao id={self.id} moto_id={self.moto_id}>"
