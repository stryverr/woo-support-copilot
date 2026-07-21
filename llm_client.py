"""
LLM client that supports both Ollama (free, local) and Anthropic (paid, cloud).
Switch between them by setting LLM_PROVIDER in your .env file.
"""

import httpx
from config import settings


async def generate(system_prompt: str, user_prompt: str) -> str:
    """Send a prompt to the configured LLM and return the response text."""
    if settings.LLM_PROVIDER == "anthropic":
        return await _anthropic_generate(system_prompt, user_prompt)
    else:
        return await _ollama_generate(system_prompt, user_prompt)


async def _ollama_generate(system_prompt: str, user_prompt: str) -> str:
    """Generate a response using a local Ollama model."""
    url = f"{settings.OLLAMA_BASE_URL}/api/chat"
    payload = {
        "model": settings.OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 800,
        },
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["message"]["content"]
        except httpx.ConnectError:
            raise ConnectionError(
                "Cannot reach Ollama. Make sure it's running: `ollama serve`"
            )
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"Ollama returned an error: {e.response.text}")


async def _anthropic_generate(system_prompt: str, user_prompt: str) -> str:
    """Generate a response using the Anthropic API (Claude)."""
    if not settings.ANTHROPIC_API_KEY:
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. Add it to your .env file or switch to Ollama."
        )

    # Using httpx directly to keep dependencies minimal.
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": settings.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": settings.ANTHROPIC_MODEL,
        "max_tokens": 2048,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data["content"][0]["text"]
