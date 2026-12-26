from __future__ import annotations

import json
from typing import Any
from pydantic import BaseModel

from ..base import AIProvider, ProviderError


class GroqProvider(AIProvider):
    name = "groq"

    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.3-70b-versatile",
        base_url: str | None = None,
        timeout: float = 60.0,
        client: Any = None,
    ):
        self.model = model
        if client is not None:
            self._client = client
        else:
            from groq import AsyncGroq  # pip install groq

            kwargs: dict[str, Any] = {"api_key": api_key, "timeout": timeout}
            if base_url:
                kwargs["base_url"] = base_url
            self._client = AsyncGroq(**kwargs)

    async def _complete_json(
        self, prompt: str, schema: type[BaseModel], system: str | None, temperature: float
    ) -> str:
        schema_json = json.dumps(schema.model_json_schema())
        schema_instruction = f"Output MUST be valid JSON adhering strictly to this JSON schema:\n{schema_json}"
        system_content = f"{system}\n\n{schema_instruction}" if system else schema_instruction

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": prompt},
        ]

        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"},
            )
        except Exception as exc:
            raise ProviderError(f"groq call failed: {exc}") from exc

        if not response.choices or not response.choices[0].message.content:
            raise ProviderError("groq returned an empty response")

        return response.choices[0].message.content
