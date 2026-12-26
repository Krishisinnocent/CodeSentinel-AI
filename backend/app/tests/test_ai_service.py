import asyncio

import pytest
from pydantic import BaseModel, Field

try:
    from app.services.ai import (
        AIProvider,
        AllProvidersFailedError,
        GeminiProvider,
        GroqProvider,
        OllamaProvider,
        ProviderError,
        ProviderManager,
        StructuredOutputError,
        build_default_manager,
    )
except ImportError:    
        AIProvider,
        AllProvidersFailedError,
        GeminiProvider,
        GroqProvider,
        OllamaProvider,
        ProviderError,
        ProviderManager,
        StructuredOutputError,
        build_default_manager,


class Finding(BaseModel):
    title: str
    severity: str = Field(pattern="^(low|medium|high)$")
    confidence: float = Field(ge=0, le=1)


class FakeProvider(AIProvider):
    def __init__(self, name, replies):
        self.name, self.model, self._replies = name, "fake", list(replies)

    async def _complete_json(self, prompt, schema, system, temperature):
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


GOOD = '{"title": "SQL injection", "severity": "high", "confidence": 0.9}'
BAD = '{"title": "SQL injection", "severity": "scary"}'


def run(coro):
    return asyncio.run(coro)


def test_valid_first_try():
    r = run(FakeProvider("a", [GOOD]).generate("p", Finding))
    assert r.data.severity == "high" and r.attempts == 1


def test_fenced_json_is_accepted():
    r = run(FakeProvider("a", [f"```json\n{GOOD}\n```"]).generate("p", Finding))
    assert r.data.title == "SQL injection"


def test_repair_retry_succeeds():
    r = run(FakeProvider("a", [BAD, GOOD]).generate("p", Finding))
    assert r.attempts == 2


def test_manager_falls_back_on_invalid_output_and_errors():
    mgr = ProviderManager([
        FakeProvider("a", [BAD, BAD]),                # fails validation twice
        FakeProvider("b", [ProviderError("down")]),   # vendor error
        FakeProvider("c", [GOOD]),
    ])
    r = run(mgr.generate("p", Finding))
    assert r.provider == "c"


def test_all_fail():
    mgr = ProviderManager([FakeProvider("a", [ProviderError("x")])])
    with pytest.raises(AllProvidersFailedError):
        run(mgr.generate("p", Finding))


def test_structured_output_error_when_repair_exhausted():
    provider = FakeProvider("a", [BAD, BAD])
    with pytest.raises(StructuredOutputError):
        run(provider.generate("p", Finding))


def test_empty_provider_manager_raises_value_error():
    with pytest.raises(ValueError, match="needs at least one provider"):
        ProviderManager([])


def test_build_default_manager(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("AI_PROVIDER", raising=False)

    # 1. Neither key set -> Ollama fallback only
    mgr = build_default_manager()
    assert [p.name for p in mgr.providers] == ["ollama"]

    # 2. Gemini key set -> Gemini, Ollama
    monkeypatch.setenv("GEMINI_API_KEY", "dummy_gemini")
    mgr_with_gemini = build_default_manager()
    assert [p.name for p in mgr_with_gemini.providers] == ["gemini", "ollama"]

    # 3. Groq key set -> Groq, Ollama
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "dummy_groq")
    mgr_with_groq = build_default_manager()
    assert [p.name for p in mgr_with_groq.providers] == ["groq", "ollama"]

    # 4. Both keys set -> Gemini, Groq, Ollama
    monkeypatch.setenv("GEMINI_API_KEY", "dummy_gemini")
    monkeypatch.setenv("GROQ_API_KEY", "dummy_groq")
    mgr_with_both = build_default_manager()
    assert [p.name for p in mgr_with_both.providers] == ["gemini", "groq", "ollama"]

    # 5. AI_PROVIDER=groq preference
    monkeypatch.setenv("AI_PROVIDER", "groq")
    mgr_preferred_groq = build_default_manager()
    assert [p.name for p in mgr_preferred_groq.providers] == ["groq", "gemini", "ollama"]

    # 6. AI_PROVIDER=ollama preference
    monkeypatch.setenv("AI_PROVIDER", "ollama")
    mgr_preferred_ollama = build_default_manager()
    assert [p.name for p in mgr_preferred_ollama.providers] == ["ollama", "gemini", "groq"]


def test_groq_provider_success():
    from unittest.mock import AsyncMock, MagicMock

    mock_client = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = '{"title": "Groq finding", "severity": "high", "confidence": 0.95}'
    mock_response = MagicMock(choices=[mock_choice])
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    provider = GroqProvider(api_key="dummy_key", client=mock_client)
    res = run(provider.generate("Analyze this code", Finding))

    assert res.provider == "groq"
    assert res.data.title == "Groq finding"
    assert res.data.severity == "high"
    assert res.attempts == 1


def test_groq_provider_error():
    from unittest.mock import AsyncMock, MagicMock

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=RuntimeError("Groq service rate limited"))

    provider = GroqProvider(api_key="dummy_key", client=mock_client)
    with pytest.raises(ProviderError, match="groq call failed"):
        run(provider.generate("Analyze this code", Finding))


def test_gemini_provider_mock():
    from unittest.mock import AsyncMock, MagicMock

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '{"title": "Gemini finding", "severity": "medium", "confidence": 0.8}'
    mock_client.aio.models.generate_content = AsyncMock(return_value=mock_response)

    provider = GeminiProvider(api_key="dummy_key", client=mock_client)
    res = run(provider.generate("Analyze this code", Finding))

    assert res.provider == "gemini"
    assert res.data.title == "Gemini finding"
    assert res.data.severity == "medium"


def test_ollama_provider_mock():
    from unittest.mock import AsyncMock, MagicMock
    import httpx

    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "message": {"content": '{"title": "Ollama finding", "severity": "low", "confidence": 0.7}'}
    }
    mock_resp.raise_for_status = MagicMock()

    mock_client = MagicMock(spec=httpx.AsyncClient)
    mock_client.post = AsyncMock(return_value=mock_resp)

    provider = OllamaProvider(client=mock_client)
    res = run(provider.generate("Analyze this code", Finding))

    assert res.provider == "ollama"
    assert res.data.title == "Ollama finding"
    assert res.data.severity == "low"
