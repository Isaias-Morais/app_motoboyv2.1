"""Modelo ORM da entidade `Moto`."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

if TYPE_CHECKING:
    from backend.app.models.abastecimento_model import Abastecimento
    from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
    from backend.app.models.manutencao_model import Manutencao
    from backend.app.models.motoboy_model import Motoboy


class Moto(Base):
    """Representa uma moto pertencente a um motoboy."""

    __tablename__ = "motos"
    __table_args__ = (
        CheckConstraint("ano >= 1900 AND ano <= 2100", name="ck_motos_ano_valido"),
        CheckConstraint("quilometragem >= 0", name="ck_motos_quilometragem_nao_negativa"),
        CheckConstraint("consumo >= 0", name="ck_motos_consumo_nao_negativo"),
        Index("ix_motos_motoboy_id", "motoboy_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    marca: Mapped[str] = mapped_column(nullable=False)
    modelo: Mapped[str] = mapped_column(nullable=False)
    ano: Mapped[int] = mapped_column(nullable=False)
    quilometragem: Mapped[int] = mapped_column(nullable=False)
    consumo: Mapped[float] = mapped_column(nullable=False)
    motoboy_id: Mapped[int] = mapped_column(
        ForeignKey("motoboys.id", ondelete="CASCADE"),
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

    motoboy: Mapped["Motoboy"] = relationship(
        back_populates="motos",
        foreign_keys=[motoboy_id],
    )
    abastecimentos: Mapped[list["Abastecimento"]] = relationship(
        back_populates="moto",
        cascade="all, delete-orphan",
    )
    manutencoes: Mapped[list["Manutencao"]] = relationship(
        back_populates="moto",
        cascade="all, delete-orphan",
    )
    dias_trabalhados: Mapped[list["Dia_de_trabalho"]] = relationship(
        back_populates="moto",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        """Retorna representação técnica resumida da moto."""
        return f"<Moto id={self.id} motoboy_id={self.motoboy_id}>"
