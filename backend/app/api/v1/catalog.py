from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.schemas.catalog import (
    CatalogQuery,
    CatalogResponse,
    ProductDetail,
    ProductPage,
    ResponseMeta,
    Slug,
)
from app.services.core import catalog_service

router = APIRouter(prefix="/api/v1/catalog/products", tags=["Catalog"])


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {"code": code, "message": message},
            "meta": {"request_id": str(uuid4())},
        },
    )


Database = Annotated[Session | None, Depends(get_session)]


@router.get("", response_model=CatalogResponse[ProductPage], responses={400: {}, 503: {}})
def products(query: Annotated[CatalogQuery, Query()], db: Database):
    if db is not None:
        try:
            data = catalog_service.list_products(db, query)
            return CatalogResponse(data=data, meta=ResponseMeta(request_id=uuid4()))
        except catalog_service.InvalidCursor:
            return _error(400, "INVALID_CURSOR", "Invalid catalog cursor.")
        except SQLAlchemyError:
            pass
    return _error(503, "SERVICE_UNAVAILABLE", "Catalog unavailable.")


@router.get("/{slug}", response_model=CatalogResponse[ProductDetail], responses={404: {}, 503: {}})
def product(slug: Slug, db: Database):
    if db is not None:
        try:
            data = catalog_service.get_product(db, slug)
            if data is None:
                return _error(404, "NOT_FOUND", "Product not found.")
            return CatalogResponse(data=data, meta=ResponseMeta(request_id=uuid4()))
        except SQLAlchemyError:
            pass
    return _error(503, "SERVICE_UNAVAILABLE", "Catalog unavailable.")
