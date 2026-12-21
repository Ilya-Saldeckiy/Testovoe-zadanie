"""initial

Revision ID: 44b5869fa4ab
Revises:
Create Date: 2026-12-21 09:35:03.498658

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "44b5869fa4ab"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("inn", sa.String(length=12), nullable=False),
        sa.Column("kpp", sa.String(length=9), nullable=False),
        sa.Column("address", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.Column("is_fictional", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "orders",
        sa.Column("number", sa.String(length=32), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("payment_status", sa.String(), nullable=False),
        sa.Column("public_demo", sa.Boolean(), nullable=False),
        sa.CheckConstraint("currency = 'RUB'"),
        sa.CheckConstraint("payment_status in ('unpaid','not_applicable')"),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.id"],
        ),
        sa.PrimaryKeyConstraint("number"),
    )
    op.create_index(
        op.f("ix_orders_customer_id"), "orders", ["customer_id"], unique=False
    )
    op.create_table(
        "invoices",
        sa.Column("order_number", sa.String(length=32), nullable=False),
        sa.Column("number", sa.String(), nullable=False),
        sa.Column("filename", sa.String(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.Column("is_training", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["order_number"],
            ["orders.number"],
        ),
        sa.PrimaryKeyConstraint("order_number"),
        sa.UniqueConstraint("number"),
    )
    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_number", sa.String(length=32), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("client_name", sa.String(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit", sa.String(), nullable=False),
        sa.CheckConstraint("quantity > 0 AND position > 0"),
        sa.ForeignKeyConstraint(
            ["order_number"],
            ["orders.number"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_number", "position"),
    )
    op.create_table(
        "order_status_history",
        sa.Column("order_number", sa.String(length=32), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("stage", sa.String(), nullable=False),
        sa.CheckConstraint("stage in ('received','current','review','approved')"),
        sa.CheckConstraint("sequence > 0"),
        sa.ForeignKeyConstraint(
            ["order_number"],
            ["orders.number"],
        ),
        sa.PrimaryKeyConstraint("order_number", "sequence"),
        sa.UniqueConstraint("order_number", "stage"),
    )
    op.create_table(
        "product_offers",
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("supplier_name", sa.String(), nullable=False),
        sa.Column("sku", sa.String(), nullable=True),
        sa.Column("price", sa.Numeric(precision=16, scale=2), nullable=False),
        sa.Column("eta", sa.String(), nullable=True),
        sa.CheckConstraint("price >= 0"),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["order_items.id"],
        ),
        sa.PrimaryKeyConstraint("item_id"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("product_offers")
    op.drop_table("order_status_history")
    op.drop_table("order_items")
    op.drop_table("invoices")
    op.drop_index(op.f("ix_orders_customer_id"), table_name="orders")
    op.drop_table("orders")
    op.drop_table("customers")
