import re
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

Slug = Annotated[str, Field(max_length=120, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Platform = Literal["shopee", "tokopedia"]


class CatalogModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, from_attributes=True)


class CatalogQuery(CatalogModel):
    category: str | None = Field(default=None, min_length=1, max_length=80)
    limit: int = Field(default=20, ge=1, le=100)
    cursor: str | None = Field(default=None, max_length=512)


class Image(CatalogModel):
    # Only locally served assets are approved for this phase.
    url: str = Field(
        pattern=r"^/assets/([a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.(png|jpg|jpeg|webp|avif)$"
    )
    alt_text: str = Field(min_length=1, max_length=255)
    position: int = Field(ge=0)


class MarketplaceLinkInput(CatalogModel):
    platform: Platform
    destination: Literal["listing", "storefront"]
    url: str = Field(max_length=2048)

    @model_validator(mode="after")
    def approved_destination(self) -> Self:
        host = {"shopee": r"shopee\.co\.id", "tokopedia": r"tokopedia\.com"}[self.platform]
        path = r"[A-Za-z0-9_][A-Za-z0-9_.-]*"
        if self.platform == "shopee" and self.destination == "storefront":
            if re.search(r"-i\.[0-9]+\.[0-9]+/?$", self.url, re.IGNORECASE):
                raise ValueError("A product listing cannot be a shared storefront")
        if self.destination == "listing":
            if self.platform == "shopee":
                path = r"(?:product/[0-9]+/[0-9]+|[A-Za-z0-9_-]+-i\.[0-9]+\.[0-9]+)"
            else:
                path += r"/[A-Za-z0-9_-]+"
        if not re.fullmatch(rf"https://(?:www\.)?{host}/{path}/?", self.url):
            raise ValueError("Expected a canonical marketplace URL without query or fragment")
        return self


class Link(MarketplaceLinkInput):
    id: UUID


class ProductSummary(CatalogModel):
    code: str = Field(min_length=1, max_length=64)
    slug: Slug
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    volume_ml: int | None = Field(gt=0)
    price_idr: int | None = Field(gt=0, le=9007199254740991)
    price_note: str | None
    cover: Image | None
    links: list[Link]


class ProductDetail(ProductSummary):
    description: str = Field(min_length=1)
    packaging: str | None
    storage: str | None
    highlights: list[str]
    target_audience: list[str]
    images: list[Image]


class ProductPage(CatalogModel):
    items: list[ProductSummary]
    next_cursor: str | None


class ResponseMeta(CatalogModel):
    request_id: UUID


class CatalogResponse[T](CatalogModel):
    data: T
    meta: ResponseMeta
