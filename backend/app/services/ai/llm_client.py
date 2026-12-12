"""Lightweight Gemini REST API client for RAG generation."""

import os
from dataclasses import dataclass

import httpx

DEFAULT_LLM_MODEL = "gemini-2.5-flash"


class LLMClientError(Exception):
    """Base error raised by the LLM client."""


class LLMQuotaExceededError(LLMClientError):
    """Raised when the upstream LLM API returns HTTP 429 or quota exhaustion."""


class LLMTimeoutError(LLMClientError):
    """Raised when the upstream LLM API request times out."""


class LLMServiceUnavailableError(LLMClientError):
    """Raised when the upstream LLM API is unconfigured or unreachable."""


@dataclass(frozen=True)
class LLMGenerationResult:
    text: str
    model_version: str


class LLMClient:
    """Calls Gemini generateContent over httpx with explicit timeout & error mapping."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        timeout_seconds: float = 15.0,
    ) -> None:
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
        self.model_name = (
            model_name or os.getenv("LLM_MODEL_NAME") or DEFAULT_LLM_MODEL
        ).strip()
        self.timeout_seconds = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def generate(self, system_prompt: str, user_prompt: str) -> LLMGenerationResult:
        """Generate an Indonesian response from the configured LLM."""
        if not self.api_key:
            raise LLMServiceUnavailableError("GEMINI_API_KEY is not configured.")

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 650,
            },
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(
                    url,
                    params={"key": self.api_key},
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("Upstream LLM request timed out.") from exc
        except httpx.HTTPError as exc:
            raise LLMServiceUnavailableError(
                "Failed to reach upstream LLM service."
            ) from exc

        if response.status_code == 429:
            raise LLMQuotaExceededError("LLM API quota or rate limit exceeded.")
        if response.status_code >= 500:
            raise LLMServiceUnavailableError(
                f"Upstream LLM returned HTTP {response.status_code}."
            )
        if response.status_code >= 400:
            raise LLMServiceUnavailableError(
                f"Upstream LLM rejected request with HTTP {response.status_code}."
            )

        data = response.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMServiceUnavailableError("LLM returned no candidates.")

        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(part.get("text", "") for part in parts).strip()
        if not text:
            raise LLMServiceUnavailableError("LLM returned an empty response.")

        return LLMGenerationResult(text=text, model_version=self.model_name)

