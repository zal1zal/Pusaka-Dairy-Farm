from base64 import b64decode, urlsafe_b64encode
from datetime import datetime, timezone
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import func, or_, select, tuple_
from sqlalchemy.orm import Session, selectinload

from app.models.product import MarketplaceLink, Product
from app.schemas.catalog import (
    CatalogQuery,
    Image,
    Link,
    ProductDetail,
    ProductPage,
    ProductSummary,
)


class InvalidCursor(ValueError):
    pass


def _cursor(stamp: datetime, key: UUID) -> str:
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    value = f"{stamp.astimezone(timezone.utc).isoformat()}|{key}"
    return urlsafe_b64encode(value.encode()).decode()


def _boundary(cursor: str) -> tuple[datetime, UUID]:
    try:
        stamp, key = b64decode(cursor, altchars=b"-_", validate=True).decode().split("|")
        date = datetime.fromisoformat(stamp)
        product_id = UUID(key)
        if _cursor(date, product_id) != cursor:
            raise InvalidCursor
        return date, product_id
    except (ValueError, OverflowError):
        raise InvalidCursor from None


def _public_products():
    return (
        select(Product)
        .where(Product.published_at <= func.now(), Product.archived_at.is_(None))
        .options(selectinload(Product.images))
    )


def _links(db: Session, products: list[Product]) -> dict[UUID, list[Link]]:
    """Batch-load approved destinations. Never fall back across platforms."""
    if not products:
        return {}
    ids = [p.id for p in products]
    rows = db.scalars(
        select(MarketplaceLink).where(
            MarketplaceLink.active.is_(True),
            or_(MarketplaceLink.product_id.is_(None), MarketplaceLink.product_id.in_(ids)),
        )
    )
    by_scope: dict[UUID | None, dict[str, Link]] = {None: {}}
    for row in rows:
        try:
            link = Link(
                id=row.id,
                platform=row.platform,
                url=row.url,
                destination="listing" if row.product_id else "storefront",
            )
        except ValidationError:
            # A malformed imported link must not reach the browser or mask a valid fallback.
            continue
        by_scope.setdefault(row.product_id, {})[row.platform] = link
    result = {}
    for key in ids:
        destinations = by_scope[None] | by_scope.get(key, {})
        result[key] = [destinations[p] for p in sorted(destinations)]
    return result


def _images(product: Product) -> list[Image]:
    images = []
    for row in product.images:
        try:
            images.append(Image.model_validate(row))
        except ValidationError:
            continue
    return images


def _summary(product: Product, links: list[Link], images: list[Image]) -> ProductSummary:
    return ProductSummary(
        code=product.code,
        slug=product.slug,
        category=product.category,
        name=product.name,
        price_idr=product.price_idr,
        price_note=product.price_note,
        volume_ml=product.volume_ml,
        cover=images[0] if images else None,
        links=links,
    )


def list_products(db: Session, query: CatalogQuery) -> ProductPage:
    stmt = _public_products()
    if query.category:
        stmt = stmt.where(Product.category == query.category)
    if query.cursor is not None:
        stmt = stmt.where(tuple_(Product.published_at, Product.id) < _boundary(query.cursor))
    rows = db.scalars(
        stmt.order_by(Product.published_at.desc(), Product.id.desc()).limit(query.limit + 1)
    ).all()
    products = list(rows[: query.limit])
    links = _links(db, products)
    return ProductPage(
        items=[_summary(p, links[p.id], _images(p)) for p in products],
        next_cursor=_cursor(products[-1].published_at, products[-1].id)
        if len(rows) > query.limit
        else None,
    )


def get_product(db: Session, slug: str) -> ProductDetail | None:
    product = db.scalar(_public_products().where(Product.slug == slug))
    if product is None:
        return None
    images = _images(product)
    summary = _summary(product, _links(db, [product])[product.id], images)
    return ProductDetail(
        **summary.model_dump(),
        description=product.description,
        packaging=product.packaging,
        storage=product.storage,
        highlights=product.highlights,
        target_audience=product.target_audience,
        images=images,
    )
