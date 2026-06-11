import json
import os
import time
from typing import Any, Dict, List

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utils import get_api_key, get_default_model, parse_api_error


class LLMHandler:
    def __init__(
        self,
        provider: str = None,
        model: str = None,
        temperature: float = 0.3,
        max_tokens: int = 512,
        timeout: int = 20,
        retries: int = 3,
    ):
        self.provider = (provider or os.getenv("LLM_PROVIDER", "openai")).lower()
        self.api_key = get_api_key(self.provider)
        self.model = model or get_default_model(self.provider)
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.session = self._build_retry_session(retries)

        if not self.api_key:
            raise ValueError(
                "Missing API key. Set OPENAI_API_KEY or GEMINI_API_KEY in your environment variables."
            )

        if self.provider == "openai":
            self.api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com")
        elif self.provider == "gemini":
            self.api_base = os.getenv("GEMINI_API_URL", "https://gemini.googleapis.com")
        else:
            raise ValueError("Unsupported provider. Use 'openai' or 'gemini'.")

    def _build_retry_session(self, retries: int) -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["POST"],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _openai_payload(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        return {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

    def _gemini_payload(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        return {
            "model": self.model,
            "temperature": self.temperature,
            "maxOutputTokens": self.max_tokens,
            "prompt": {"messages": messages},
        }

    def _openai_url(self) -> str:
        return f"{self.api_base}/v1/chat/completions"

    def _gemini_url(self) -> str:
        return f"{self.api_base}/v1/models/{self.model}:generate"

    def _parse_openai_response(self, api_response: Dict[str, Any]) -> str:
        choices = api_response.get("choices") or []
        if not choices:
            raise ValueError("OpenAI response did not include any choices.")
        return choices[0].get("message", {}).get("content", "").strip()

    def _parse_gemini_response(self, api_response: Dict[str, Any]) -> str:
        if "candidates" in api_response and api_response["candidates"]:
            return api_response["candidates"][0].get("content", "").strip()

        output = api_response.get("output")
        if isinstance(output, dict):
            return output.get("content", "").strip()

        return api_response.get("content", "").strip()

    def _request(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            response = self.session.post(
                url,
                headers=self._headers(),
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as err:
            raise RuntimeError(parse_api_error(err)) from err

    def generate_reply(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        if self.provider == "openai":
            url = self._openai_url()
            payload = self._openai_payload(messages)
        else:
            url = self._gemini_url()
            payload = self._gemini_payload(messages)

        start = time.monotonic()
        api_response = self._request(url, payload)
        latency = round(time.monotonic() - start, 3)

        if self.provider == "openai":
            text = self._parse_openai_response(api_response)
        else:
            text = self._parse_gemini_response(api_response)

        return {
            "text": text,
            "raw_response": api_response,
            "latency": latency,
            "provider": self.provider,
            "model": self.model,
        }
