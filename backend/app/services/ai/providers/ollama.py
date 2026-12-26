from __future__ import annotations

import httpx
from pydantic import BaseModel

from ..base import AIProvider, ProviderError


class OllamaProvider(AIProvider):
    name = "ollama"

    def __init__(
        self,
        model: str = "llama3.1",
        base_url: str = "http://localhost:11434",
        timeout: float = 120.0,
        client: httpx.AsyncClient | None = None,
    ):
        self.model = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._custom_client = client

    async def _complete_json(self, prompt: str, schema: type[BaseModel], system: str | None, temperature: float) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": schema.model_json_schema(),  # Ollama constrains output to this schema
            "options": {"temperature": temperature},
        }
        try:
            if self._custom_client is not None:
                resp = await self._custom_client.post(f"{self._base_url}/api/chat", json=payload)
                resp.raise_for_status()
                return resp.json()["message"]["content"]
            else:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    resp = await client.post(f"{self._base_url}/api/chat", json=payload)
                    resp.raise_for_status()
                    return resp.json()["message"]["content"]
        except (httpx.HTTPError, KeyError) as exc:
            raise ProviderError(f"ollama call failed: {exc}") from exc
