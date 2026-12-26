"""AIProvider abstraction: generate(prompt, schema) -> validated structured output.

Subclasses only implement `_complete_json` (call the vendor, return raw JSON text).
Validation and the "repair" retry live here so every provider behaves identically.
"""
from __future__ import annotations

import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class ProviderError(Exception):
    """Vendor call failed (network, auth, rate limit, timeout...)."""


class StructuredOutputError(ProviderError):
    """Model replied, but never with JSON matching the schema."""


class AllProvidersFailedError(Exception):
    """Every provider in the fallback chain failed."""

    def __init__(self, errors: dict[str, Exception]):
        self.errors = errors
        detail = "; ".join(f"{name}: {err}" for name, err in errors.items())
        super().__init__(f"All providers failed -> {detail}")


@dataclass
class GenerationResult(Generic[T]):
    data: T            # validated Pydantic instance
    provider: str      # which provider actually answered (useful after fallback)
    model: str
    latency_ms: int
    attempts: int      # 1 = clean first try, 2+ = needed repair


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _strip_fences(raw: str) -> str:
    return _FENCE.sub("", raw.strip()).strip()


def _repair_prompt(original: str, bad_output: str, error: ValidationError) -> str:
    return (
        f"{original}\n\n"
        "Your previous reply was not valid for the required JSON schema.\n"
        f"Previous reply:\n{bad_output}\n\n"
        f"Validation errors:\n{error}\n\n"
        "Reply again with ONLY corrected JSON. No prose, no code fences."
    )


class AIProvider(ABC):
    name: str = "base"
    model: str = ""
    max_repair_attempts: int = 1  # extra tries after the first if validation fails

    @abstractmethod
    async def _complete_json(
        self,
        prompt: str,
        schema: type[BaseModel],
        system: str | None,
        temperature: float,
    ) -> str:
        """Call the vendor and return the raw JSON string. Raise ProviderError on failure."""

    async def generate(
        self,
        prompt: str,
        schema: type[T],
        *,
        system: str | None = None,
        temperature: float = 0.2,
    ) -> GenerationResult[T]:
        start = time.perf_counter()
        current_prompt = prompt
        last_error: ValidationError | None = None

        for attempt in range(1, self.max_repair_attempts + 2):
            raw = await self._complete_json(current_prompt, schema, system, temperature)
            try:
                data = schema.model_validate_json(_strip_fences(raw))
            except ValidationError as exc:
                last_error = exc
                current_prompt = _repair_prompt(prompt, raw, exc)
                continue
            return GenerationResult(
                data=data,
                provider=self.name,
                model=self.model,
                latency_ms=int((time.perf_counter() - start) * 1000),
                attempts=attempt,
            )

        raise StructuredOutputError(
            f"{self.name} could not produce valid {schema.__name__} "
            f"after {self.max_repair_attempts + 1} attempts: {last_error}"
        )
