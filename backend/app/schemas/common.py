"""Shared API envelope and error schemas.

Every AI endpoint returns the same envelope so the frontend can handle
success, fallback, and error states without endpoint-specific parsing.
"""

from enum import StrEnum
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class StrictModel(BaseModel):
    """Base model that rejects unknown fields and trims strings."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    GUARDRAIL_BLOCKED = "GUARDRAIL_BLOCKED"
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_QUOTA_EXCEEDED = "LLM_QUOTA_EXCEEDED"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    NOT_FOUND = "NOT_FOUND"
    UNAUTHORIZED = "UNAUTHORIZED"


class ResponseMeta(StrictModel):
    request_id: str | None = None
    latency_ms: float | None = Field(default=None, ge=0)
    fallback_used: bool = False
    model_version: str | None = None


class ApiResponse(StrictModel, Generic[T]):
    data: T
    meta: ResponseMeta = Field(default_factory=ResponseMeta)


class ErrorDetail(StrictModel):
    code: ErrorCode
    message: str = Field(min_length=1, max_length=500)
    field: str | None = None


class ErrorResponse(StrictModel):
    error: ErrorDetail
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
