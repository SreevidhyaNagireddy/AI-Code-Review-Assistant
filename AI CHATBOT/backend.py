import json
import os
import pathlib
import requests
from typing import List, Dict, Any

from prompts import build_system_prompt

DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_GEMINI_MODEL = "gemini-1.5-pro"
LOG_DIR = pathlib.Path("logs")
LOG_DIR.mkdir(exist_ok=True)


class LLMClient:
    def __init__(self, api_key: str = None, provider: str = None, model: str = None, temperature: float = 0.3, timeout: int = 20):
        self.provider = provider or os.getenv("LLM_PROVIDER", "openai").lower()
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("LLM_MODEL")
        self.temperature = temperature
        self.timeout = timeout

        if not self.api_key:
            raise ValueError("Missing API key. Set OPENAI_API_KEY or GEMINI_API_KEY in environment variables.")

        if self.provider == "openai":
            self.model = self.model or DEFAULT_OPENAI_MODEL
            self.api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com")
        elif self.provider == "gemini":
            self.model = self.model or DEFAULT_GEMINI_MODEL
            self.api_base = os.getenv("GEMINI_API_URL", "https://gemini.googleapis.com")
        else:
            raise ValueError(f"Unsupported LLM_PROVIDER '{self.provider}'. Use 'openai' or 'gemini'.")

    def chat(self, user_messages: List[Dict[str, str]]) -> Dict[str, Any]:
        if self.provider == "openai":
            return self._openai_chat(user_messages)
        return self._gemini_chat(user_messages)

    def _openai_chat(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        url = f"{self.api_base}/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": 512,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        response = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def _gemini_chat(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        url = f"{self.api_base}/v1/models/{self.model}:generate"
        prompt = "\n".join(message.get("content", "") for message in messages if message["role"] != "system")
        payload = {
            "temperature": self.temperature,
            "maxOutputTokens": 512,
            "prompt": {
                "messages": messages
            }
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        response = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        response.raise_for_status()
        return response.json()


def parse_response(api_response: Dict[str, Any], provider: str) -> str:
    if provider == "openai":
        choices = api_response.get("choices", [])
        if not choices:
            raise ValueError("No response choices returned by OpenAI API.")
        return choices[0].get("message", {}).get("content", "").strip()

    candidate = api_response.get("candidates")
    if candidate:
        return candidate[0].get("content", "").strip()
    output = api_response.get("output", {})
    if isinstance(output, dict):
        return output.get("content", "").strip()
    return ""


def save_conversation_log(messages: List[Dict[str, str]], model: str, provider: str, error: str = None) -> None:
    log_path = LOG_DIR / "conversation_logs.jsonl"
    record = {
        "timestamp": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        "provider": provider,
        "model": model,
        "messages": messages,
        "error": error,
    }
    with open(log_path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
