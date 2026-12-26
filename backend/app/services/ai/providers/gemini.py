from __future__ import annotations

from typing import Any
from pydantic import BaseModel

from ..base import AIProvider, ProviderError


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash", client: Any = None):
        self.model = model
        if client is not None:
            self._client = client
        else:
            from google import genai  # pip install google-genai

            self._client = genai.Client(api_key=api_key)

    async def _complete_json(self, prompt: str, schema: type[BaseModel], system: str | None, temperature: float) -> str:
        from google.genai import types

        try:
            response = await self._client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=temperature,
                    response_mime_type="application/json",
                    response_schema=schema,  # Gemini enforces the schema natively
                ),
            )
        except Exception as exc:  # SDK raises several exception types
            raise ProviderError(f"gemini call failed: {exc}") from exc

        if not response.text:
            raise ProviderError("gemini returned an empty response")
        return response.text
