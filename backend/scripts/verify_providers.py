"""Verification script for AI Providers (Gemini, Groq, Ollama) and Fallback Chain.

Usage examples:
    # Verify all configured providers:
    python -m scripts.verify_providers

    # Verify an individual provider:
    python -m scripts.verify_providers --provider groq
    python -m scripts.verify_providers --provider gemini
    python -m scripts.verify_providers --provider ollama

    # Verify the fallback manager chain:
    python -m scripts.verify_providers --provider manager
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

load_dotenv()

from app.services.ai import (
    GeminiProvider,
    GroqProvider,
    OllamaProvider,
    ProviderManager,
    build_default_manager,
)
from app.services.ai.base import AIProvider, AllProvidersFailedError, ProviderError


class HealthOutput(BaseModel):
    status: str = Field(description="Must be 'healthy', 'warning', or 'error'")
    message: str = Field(description="A short confirmation message")
    detected_model: str = Field(description="The model name responding")


PROMPT_CHECK = (
    "Perform a quick health check of your structured JSON output capabilities. "
    "Respond with status 'healthy', a message confirming you can output structured JSON, "
    "and your model identifier."
)


async def check_single_provider(provider: AIProvider) -> bool:
    print(f"\n{'=' * 60}")
    print(f"Testing Provider: [{provider.name.upper()}] (Model: {provider.model})")
    print(f"{'=' * 60}")

    try:
        result = await provider.generate(PROMPT_CHECK, HealthOutput, temperature=0.1)
        print("  Status:      SUCCESS [OK]")
        print(f"  Provider:    {result.provider}")
        print(f"  Model:       {result.model}")
        print(f"  Latency:     {result.latency_ms} ms")
        print(f"  Attempts:    {result.attempts}")
        print(f"  Parsed Data: {result.data.model_dump_json(indent=2)}")
        return True
    except ProviderError as err:
        print(f"  Status:      FAILED [ERR]")
        print(f"  Error:       {err}")
        _print_troubleshooting(provider.name)
        return False
    except Exception as err:
        print(f"  Status:      UNEXPECTED ERROR")
        print(f"  Error:       {err}")
        return False


async def check_manager() -> bool:
    print(f"\n{'=' * 60}")
    print("Testing Full Fallback Chain (ProviderManager)")
    print(f"{'=' * 60}")

    manager = build_default_manager()
    print("Configured fallback order:")
    for idx, p in enumerate(manager.providers, start=1):
        print(f"  {idx}. {p.name} ({p.model})")

    try:
        result = await manager.generate(PROMPT_CHECK, HealthOutput, temperature=0.1)
        print("\n  Manager Result:")
        print("  Status:      SUCCESS [OK]")
        print(f"  Answered By: {result.provider} ({result.model})")
        print(f"  Latency:     {result.latency_ms} ms")
        print(f"  Attempts:    {result.attempts}")
        print(f"  Parsed Data: {result.data.model_dump_json(indent=2)}")
        return True
    except AllProvidersFailedError as err:
        print("\n  Manager Result: ALL PROVIDERS FAILED")
        print(f"  Details: {err}")
        return False


def _print_troubleshooting(provider_name: str):
    print("\n  Troubleshooting Tips:")
    if provider_name == "gemini":
        print("  - Ensure GEMINI_API_KEY is set in your .env or environment.")
        print("  - Check that the model name (e.g. gemini-2.5-flash) is valid for your API key.")
    elif provider_name == "groq":
        print("  - Ensure GROQ_API_KEY is set in your .env or environment.")
        print("  - Check that the model name (e.g. llama-3.3-70b-versatile or llama-3.1-8b-instant) is available.")
    elif provider_name == "ollama":
        print("  - Ensure Ollama daemon is running locally (e.g. `ollama serve`).")
        print("  - Verify model is pulled: `ollama run llama3.1` (or your configured OLLAMA_MODEL).")
        print("  - Default base URL is http://localhost:11434. Set OLLAMA_URL if using a different port or host.")


async def main():
    parser = argparse.ArgumentParser(description="Test and Verify CodeSentinel AI Providers")
    parser.add_argument(
        "--provider",
        choices=["gemini", "groq", "ollama", "manager", "all"],
        default="all",
        help="Provider to test (default: all configured providers)",
    )
    args = parser.parse_args()

    gemini_key = os.getenv("GEMINI_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1")

    if args.provider == "manager":
        await check_manager()
        return

    providers_to_test: list[AIProvider] = []

    if args.provider in ("gemini", "all"):
        if gemini_key:
            providers_to_test.append(
                GeminiProvider(
                    api_key=gemini_key,
                    model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                )
            )
        else:
            if args.provider == "gemini":
                print("[!] GEMINI_API_KEY not found in environment or .env file.")
                _print_troubleshooting("gemini")
            else:
                print("[-] Skipping Gemini (GEMINI_API_KEY not configured)")

    if args.provider in ("groq", "all"):
        if groq_key:
            providers_to_test.append(
                GroqProvider(
                    api_key=groq_key,
                    model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                )
            )
        else:
            if args.provider == "groq":
                print("[!] GROQ_API_KEY not found in environment or .env file.")
                _print_troubleshooting("groq")
            else:
                print("[-] Skipping Groq (GROQ_API_KEY not configured)")

    if args.provider in ("ollama", "all"):
        providers_to_test.append(
            OllamaProvider(
                model=ollama_model,
                base_url=ollama_url,
            )
        )

    for p in providers_to_test:
        await check_single_provider(p)

    if args.provider == "all" and (gemini_key or groq_key):
        await check_manager()


if __name__ == "__main__":
    asyncio.run(main())
