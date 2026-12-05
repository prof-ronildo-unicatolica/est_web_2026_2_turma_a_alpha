"""Cria as tabelas de comodidades e sua associacao com hoteis."""

import sqlalchemy as sa

from alembic import op

revision = "153b92d48c07"
down_revision = "2035703ed604"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "comodidades",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.UniqueConstraint("nome"),
    )

    op.create_table(
        "hotel_comodidades",
        sa.Column("hotel_id", sa.Uuid(), nullable=False),
        sa.Column("comodidade_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["hotel_id"],
            ["hoteis.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["comodidade_id"],
            ["comodidades.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("hotel_id", "comodidade_id"),
    )


def downgrade() -> None:
    op.drop_table("hotel_comodidades")
    op.drop_table("comodidades")