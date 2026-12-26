"""Explicit live provider smoke test; never substitutes mocks for live calls."""
import asyncio
import os
from pydantic import BaseModel
from app.services.ai.providers import GeminiProvider, GroqProvider, OllamaProvider

class Reply(BaseModel):
    answer: str

async def main():
    providers = []
    if os.getenv('GEMINI_API_KEY'):
        providers.append(GeminiProvider(os.environ['GEMINI_API_KEY'], model=os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')))
    if os.getenv('GROQ_API_KEY'):
        providers.append(GroqProvider(os.environ['GROQ_API_KEY'], model=os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')))
    if os.getenv('OLLAMA_URL'):
        providers.append(OllamaProvider(model=os.getenv('OLLAMA_MODEL', 'llama3.1'), base_url=os.environ['OLLAMA_URL']))
    if not providers:
        raise SystemExit('No live provider configured; verification cannot pass.')
    for provider in providers:
        result = await provider.generate('Return a JSON object with answer equal to OK.', Reply, temperature=0)
        assert result.data.answer.strip().upper() == 'OK', provider.name
        print(f'{provider.name}: live structured response passed')

if __name__ == '__main__':
    asyncio.run(main())
