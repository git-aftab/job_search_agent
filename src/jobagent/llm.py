import json
import os

import requests


def complete(prompt: str) -> str:
    provider = os.getenv("LLM_PROVIDER", "fake")

    if provider == "fake":
        return _fake_complete(prompt)

    if provider == "openai":
        return _openai_complete(prompt)

    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")


def _fake_complete(prompt: str) -> str:
    if "score" in prompt.lower() and "authenticity" not in prompt.lower():
        return json.dumps({"score": 72, "reason": "Good match for fresher backend role with relevant stack"})
    if "authenticity" in prompt.lower() or "red flag" in prompt.lower():
        return json.dumps({"authenticity_score": 85, "red_flags": []})
    return "This is a fake LLM response for testing."


def _openai_complete(prompt: str) -> str:
    api_key = os.environ["LLM_API_KEY"]
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]
