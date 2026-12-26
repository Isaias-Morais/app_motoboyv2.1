"""Modelo ORM da entidade `Abastecimento`."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

if TYPE_CHECKING:
    from backend.app.models.moto_model import Moto


class Abastecimento(Base):
    """Representa um registro de abastecimento de uma moto."""

    __tablename__ = "abastecimentos"
    __table_args__ = (
        UniqueConstraint(
            "moto_id",
            "quilometragem_abastecimento",
            name="uq_abastecimento_moto_km",
        ),
        CheckConstraint("litros > 0", name="ck_abastecimentos_litros_positivos"),
        CheckConstraint("valor > 0", name="ck_abastecimentos_valor_positivo"),
        CheckConstraint(
            "quilometragem_abastecimento >= 0",
            name="ck_abastecimentos_km_nao_negativa",
        ),
        Index("ix_abastecimentos_moto_data", "moto_id", "data_abastecimento"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    data_abastecimento: Mapped[date] = mapped_column(Date, nullable=False)
    posto: Mapped[str] = mapped_column(nullable=False)
    litros: Mapped[float] = mapped_column(nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    tanque_completo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    quilometragem_abastecimento: Mapped[int] = mapped_column(nullable=False)
    moto_id: Mapped[int] = mapped_column(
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

    moto: Mapped["Moto"] = relationship(back_populates="abastecimentos")

    def __repr__(self) -> str:
        """Retorna representação técnica resumida do abastecimento."""
        return f"<Abastecimento id={self.id} moto_id={self.moto_id}>"

    @property
    def preco_litro(self) -> Decimal:
        """Calcula o preço médio por litro abastecido."""
        if self.litros <= 0:
            raise ValueError("litro deve ser maior que zero")
        return self.valor / Decimal(str(self.litros))
