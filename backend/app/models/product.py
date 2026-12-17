from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CatalogRow:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Product(CatalogRow, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("volume_ml > 0", name="ck_products_volume"),
        CheckConstraint("price_idr BETWEEN 1 AND 9007199254740991", name="ck_products_price"),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="ck_products_slug").ddl_if(
            dialect="postgresql"
        ),
        Index(
            "ix_products_public", "published_at", "id", postgresql_where=text("archived_at IS NULL")
        ),
    )

    code: Mapped[str] = mapped_column(String(64), unique=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text)
    volume_ml: Mapped[int | None]
    packaging: Mapped[str | None]
    storage: Mapped[str | None]
    price_idr: Mapped[int | None] = mapped_column(BigInteger)
    price_note: Mapped[str | None]
    highlights: Mapped[list[str]] = mapped_column(
        ARRAY(Text).with_variant(JSON, "sqlite"), default=list, server_default="{}"
    )
    target_audience: Mapped[list[str]] = mapped_column(
        ARRAY(Text).with_variant(JSON, "sqlite"), default=list, server_default="{}"
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    images: Mapped[list["ProductImage"]] = relationship(
        order_by="ProductImage.position", cascade="all, delete-orphan", passive_deletes=True
    )


class ProductImage(CatalogRow, Base):
    __tablename__ = "product_images"
    __table_args__ = (
        UniqueConstraint("product_id", "position", name="uq_product_images_position"),
        CheckConstraint("position >= 0", name="ck_product_images_position"),
        CheckConstraint("length(trim(alt_text)) > 0", name="ck_product_images_alt"),
    )

    product_id: Mapped[UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(Text)
    alt_text: Mapped[str] = mapped_column(String(255))
    position: Mapped[int]


class MarketplaceLink(CatalogRow, Base):
    __tablename__ = "marketplace_links"
    __table_args__ = (
        CheckConstraint("platform IN ('shopee','tokopedia')", name="ck_links_platform"),
        Index(
            "uq_links_active_listing",
            "product_id",
            "platform",
            unique=True,
            postgresql_where=text("active AND product_id IS NOT NULL"),
            sqlite_where=text("active AND product_id IS NOT NULL"),
        ),
        Index(
            "uq_links_active_storefront",
            "platform",
            unique=True,
            postgresql_where=text("active AND product_id IS NULL"),
            sqlite_where=text("active AND product_id IS NULL"),
        ),
    )

    # NULL is reserved for a shared storefront. A deleted product must never
    # turn its listing into a store-wide fallback.
    product_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("products.id", ondelete="RESTRICT"), index=True
    )
    platform: Mapped[str] = mapped_column(String(24))
    url: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(default=False, server_default=false())
