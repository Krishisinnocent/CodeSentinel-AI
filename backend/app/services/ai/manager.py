"""ProviderManager: ordered fallback chain over AIProvider instances."""
from __future__ import annotations

import logging
import os
from typing import TypeVar

from pydantic import BaseModel

from .base import AIProvider, AllProvidersFailedError, GenerationResult, ProviderError

log = logging.getLogger("codesentinel.ai")
T = TypeVar("T", bound=BaseModel)


class ProviderManager:
    def __init__(self, providers: list[AIProvider]):
        if not providers:
            raise ValueError("ProviderManager needs at least one provider")
        self.providers = providers

    async def generate(
        self,
        prompt: str,
        schema: type[T],
        *,
        system: str | None = None,
        temperature: float = 0.2,
    ) -> GenerationResult[T]:
        errors: dict[str, Exception] = {}
        for provider in self.providers:
            try:
                result = await provider.generate(
                    prompt, schema, system=system, temperature=temperature
                )
                if errors:
                    log.warning("fell back to %s after: %s", provider.name, list(errors))
                return result
            except ProviderError as exc:  # includes StructuredOutputError
                log.warning("provider %s failed: %s", provider.name, exc)
                errors[provider.name] = exc
        raise AllProvidersFailedError(errors)


def build_default_manager() -> ProviderManager:
    """Order = preference. Cloud providers (Gemini, Groq) first if keys exist, Ollama as local fallback."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    from .providers import GeminiProvider, GroqProvider, OllamaProvider

    providers: list[AIProvider] = []
    gemini_key = os.getenv("GEMINI_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")

    gemini_prov = (
        GeminiProvider(api_key=gemini_key, model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
        if gemini_key
        else None
    )
    groq_prov = (
        GroqProvider(api_key=groq_key, model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))
        if groq_key
        else None
    )
    ollama_prov = OllamaProvider(
        model=os.getenv("OLLAMA_MODEL", "llama3.1"),
        base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
    )

    primary = (os.getenv("AI_PROVIDER") or "").strip().lower()

    if primary == "groq":
        if groq_prov:
            providers.append(groq_prov)
        if gemini_prov:
            providers.append(gemini_prov)
        providers.append(ollama_prov)
    elif primary == "ollama":
        providers.append(ollama_prov)
        if gemini_prov:
            providers.append(gemini_prov)
        if groq_prov:
            providers.append(groq_prov)
    else:
        if gemini_prov:
            providers.append(gemini_prov)
        if groq_prov:
            providers.append(groq_prov)
        providers.append(ollama_prov)

    return ProviderManager(providers)
