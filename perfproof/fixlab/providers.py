import json
import httpx
import frappe


class AIProvider:
    def complete_json(self, system: str, user: str) -> dict:
        raise NotImplementedError


class AnthropicProvider(AIProvider):
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        self.api_key = api_key
        self.model = model

    def complete_json(self, system: str, user: str) -> dict:
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 4000,
            "system": system + "\nOutput strictly valid JSON matching the requested schema. No markdown fences.",
            "messages": [{"role": "user", "content": user}],
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["content"][0]["text"].strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.endswith("```"):
                text = text[:-3]
            return json.loads(text.strip())


class OpenAICompatibleProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1", model: str = "gpt-4o"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def complete_json(self, system: str, user: str) -> dict:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return json.loads(data["choices"][0]["message"]["content"])


class OllamaProvider(AIProvider):
    def __init__(self, host: str = "http://localhost:11434", model: str = "codellama"):
        self.host = host.rstrip("/")
        self.model = model

    def complete_json(self, system: str, user: str) -> dict:
        url = f"{self.host}/api/generate"
        payload = {
            "model": self.model,
            "system": system,
            "prompt": user,
            "format": "json",
            "stream": False,
        }
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return json.loads(data["response"])


def get_ai_provider() -> AIProvider | None:
    """Return the configured AI provider from PerfProof Settings, or None if disabled."""
    settings = frappe.get_single("PerfProof Settings")
    if not settings.send_code_to_ai:
        return None

    provider_name = settings.ai_provider or "Anthropic"
    api_key = settings.ai_api_key or ""
    model = settings.ai_model or ""

    if provider_name == "Anthropic" and api_key:
        return AnthropicProvider(api_key=api_key, model=model or "claude-3-5-sonnet-20241022")
    elif provider_name == "OpenAI" and api_key:
        base_url = settings.ai_base_url or "https://api.openai.com/v1"
        return OpenAICompatibleProvider(api_key=api_key, base_url=base_url, model=model or "gpt-4o")
    elif provider_name == "Ollama":
        host = settings.ai_base_url or "http://localhost:11434"
        return OllamaProvider(host=host, model=model or "codellama")

    return None

