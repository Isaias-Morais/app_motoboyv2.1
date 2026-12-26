"""Modelo ORM da entidade `Dia_de_trabalho`."""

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
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

if TYPE_CHECKING:
    from backend.app.models.moto_model import Moto


class Dia_de_trabalho(Base):
    """Representa um dia de trabalho registrado para uma moto."""

    __tablename__ = "dia_de_trabalho"
    __table_args__ = (
        UniqueConstraint(
            "moto_id",
            "data_trabalhada",
            name="uq_dia_de_trabalho_moto_data",
        ),
        CheckConstraint(
            "quilometragem_inicial >= 0",
            name="ck_dia_de_trabalho_km_inicial_nao_negativa",
        ),
        CheckConstraint(
            "quilometragem_final >= quilometragem_inicial",
            name="ck_dia_de_trabalho_km_final_gte_inicial",
        ),
        CheckConstraint(
            "ganho_bruto >= 0",
            name="ck_dia_de_trabalho_ganho_nao_negativo",
        ),
        Index("ix_dia_de_trabalho_moto_data", "moto_id", "data_trabalhada"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    data_trabalhada: Mapped[date] = mapped_column(Date, nullable=False)
    quilometragem_inicial: Mapped[int] = mapped_column(nullable=False)
    quilometragem_final: Mapped[int] = mapped_column(nullable=False)
    ganho_bruto: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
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

    moto: Mapped["Moto"] = relationship(back_populates="dias_trabalhados")

    def __repr__(self) -> str:
        """Retorna representação técnica resumida do dia de trabalho."""
        return f"<Dia_de_trabalho id={self.id} moto_id={self.moto_id}>"
