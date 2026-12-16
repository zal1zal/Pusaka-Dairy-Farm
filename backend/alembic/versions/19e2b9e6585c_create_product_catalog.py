"""create product catalog

Revision ID: 19e2b9e6585c
Revises: base
Create Date: 2026-12-16 16:19:16.007393
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "19e2b9e6585c"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("volume_ml", sa.Integer(), nullable=True),
        sa.Column("packaging", sa.String(), nullable=True),
        sa.Column("storage", sa.String(), nullable=True),
        sa.Column("price_idr", sa.BigInteger(), nullable=True),
        sa.Column("price_note", sa.String(), nullable=True),
        sa.Column(
            "highlights",
            postgresql.ARRAY(sa.Text()).with_variant(sa.JSON(), "sqlite"),
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "target_audience",
            postgresql.ARRAY(sa.Text()).with_variant(sa.JSON(), "sqlite"),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="ck_products_slug"),
        sa.CheckConstraint("price_idr BETWEEN 1 AND 9007199254740991", name="ck_products_price"),
        sa.CheckConstraint("volume_ml > 0", name="ck_products_volume"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(
        "ix_products_public",
        "products",
        ["published_at", "id"],
        unique=False,
        postgresql_where=sa.text("archived_at IS NULL"),
    )
    op.create_table(
        "marketplace_links",
        sa.Column("product_id", sa.Uuid(), nullable=True),
        sa.Column("platform", sa.String(length=24), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("platform IN ('shopee','tokopedia')", name="ck_links_platform"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_marketplace_links_product_id"), "marketplace_links", ["product_id"], unique=False
    )
    op.create_index(
        "uq_links_active_listing",
        "marketplace_links",
        ["product_id", "platform"],
        unique=True,
        postgresql_where=sa.text("active AND product_id IS NOT NULL"),
        sqlite_where=sa.text("active AND product_id IS NOT NULL"),
    )
    op.create_index(
        "uq_links_active_storefront",
        "marketplace_links",
        ["platform"],
        unique=True,
        postgresql_where=sa.text("active AND product_id IS NULL"),
        sqlite_where=sa.text("active AND product_id IS NULL"),
    )
    op.create_table(
        "product_images",
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("alt_text", sa.String(length=255), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("length(trim(alt_text)) > 0", name="ck_product_images_alt"),
        sa.CheckConstraint("position >= 0", name="ck_product_images_position"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "position", name="uq_product_images_position"),
    )


def downgrade() -> None:
    op.drop_table("product_images")
    op.drop_table("marketplace_links")
    op.drop_table("products")
