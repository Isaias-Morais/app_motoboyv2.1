"""Schema inicial com constraints, índices, timestamps e token_version.

Revision ID: 20261226_0001
Revises:
Create Date: 2026-12-26 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261226_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria as tabelas, constraints, índices e FK circular de moto ativa."""
    op.create_table(
        "motoboys",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(), nullable=False),
        sa.Column("idade", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("senha", sa.String(), nullable=False),
        sa.Column("moto_ativa", sa.Integer(), nullable=True),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("email", name="uq_motoboys_email"),
        sa.CheckConstraint("idade >= 18", name="ck_motoboys_idade_minima"),
    )

    op.create_table(
        "motos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("marca", sa.String(), nullable=False),
        sa.Column("modelo", sa.String(), nullable=False),
        sa.Column("ano", sa.Integer(), nullable=False),
        sa.Column("quilometragem", sa.Integer(), nullable=False),
        sa.Column("consumo", sa.Float(), nullable=False),
        sa.Column("motoboy_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["motoboy_id"], ["motoboys.id"], ondelete="CASCADE"),
        sa.CheckConstraint("ano >= 1900 AND ano <= 2100", name="ck_motos_ano_valido"),
        sa.CheckConstraint("quilometragem >= 0", name="ck_motos_quilometragem_nao_negativa"),
        sa.CheckConstraint("consumo >= 0", name="ck_motos_consumo_nao_negativo"),
    )
    op.create_index("ix_motos_motoboy_id", "motos", ["motoboy_id"])

    with op.batch_alter_table("motoboys") as batch_op:
        batch_op.create_foreign_key(
            "fk_motoboys_moto_ativa_motos",
            "motos",
            ["moto_ativa"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "abastecimentos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("data_abastecimento", sa.Date(), nullable=False),
        sa.Column("posto", sa.String(), nullable=False),
        sa.Column("litros", sa.Float(), nullable=False),
        sa.Column("valor", sa.Numeric(10, 2), nullable=False),
        sa.Column(
            "tanque_completo",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("quilometragem_abastecimento", sa.Integer(), nullable=False),
        sa.Column("moto_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["moto_id"], ["motos.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "moto_id",
            "quilometragem_abastecimento",
            name="uq_abastecimento_moto_km",
        ),
        sa.CheckConstraint("litros > 0", name="ck_abastecimentos_litros_positivos"),
        sa.CheckConstraint("valor > 0", name="ck_abastecimentos_valor_positivo"),
        sa.CheckConstraint(
            "quilometragem_abastecimento >= 0",
            name="ck_abastecimentos_km_nao_negativa",
        ),
    )
    op.create_index(
        "ix_abastecimentos_moto_data",
        "abastecimentos",
        ["moto_id", "data_abastecimento"],
    )

    op.create_table(
        "manutencao",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("data_manutencao", sa.Date(), nullable=False),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("descricao", sa.String(), nullable=True),
        sa.Column("valor", sa.Numeric(10, 2), nullable=False),
        sa.Column("quilometragem_manutencao", sa.Integer(), nullable=False),
        sa.Column("moto_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["moto_id"], ["motos.id"], ondelete="CASCADE"),
        sa.CheckConstraint("valor > 0", name="ck_manutencao_valor_positivo"),
        sa.CheckConstraint(
            "quilometragem_manutencao >= 0",
            name="ck_manutencao_km_nao_negativa",
        ),
    )
    op.create_index(
        "ix_manutencao_moto_data",
        "manutencao",
        ["moto_id", "data_manutencao"],
    )

    op.create_table(
        "dia_de_trabalho",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("data_trabalhada", sa.Date(), nullable=False),
        sa.Column("quilometragem_inicial", sa.Integer(), nullable=False),
        sa.Column("quilometragem_final", sa.Integer(), nullable=False),
        sa.Column("ganho_bruto", sa.Numeric(10, 2), nullable=False),
        sa.Column("moto_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["moto_id"], ["motos.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "moto_id",
            "data_trabalhada",
            name="uq_dia_de_trabalho_moto_data",
        ),
        sa.CheckConstraint(
            "quilometragem_inicial >= 0",
            name="ck_dia_de_trabalho_km_inicial_nao_negativa",
        ),
        sa.CheckConstraint(
            "quilometragem_final >= quilometragem_inicial",
            name="ck_dia_de_trabalho_km_final_gte_inicial",
        ),
        sa.CheckConstraint(
            "ganho_bruto >= 0",
            name="ck_dia_de_trabalho_ganho_nao_negativo",
        ),
    )
    op.create_index(
        "ix_dia_de_trabalho_moto_data",
        "dia_de_trabalho",
        ["moto_id", "data_trabalhada"],
    )


def downgrade() -> None:
    """Remove as tabelas e constraints criadas na revisão inicial."""
    op.drop_index("ix_dia_de_trabalho_moto_data", table_name="dia_de_trabalho")
    op.drop_table("dia_de_trabalho")

    op.drop_index("ix_manutencao_moto_data", table_name="manutencao")
    op.drop_table("manutencao")

    op.drop_index("ix_abastecimentos_moto_data", table_name="abastecimentos")
    op.drop_table("abastecimentos")

    with op.batch_alter_table("motoboys") as batch_op:
        batch_op.drop_constraint("fk_motoboys_moto_ativa_motos", type_="foreignkey")

    op.drop_index("ix_motos_motoboy_id", table_name="motos")
    op.drop_table("motos")
    op.drop_table("motoboys")
