"""Model selection for local Ollama and hosted OpenAI-compatible inference."""

import json
import os
import threading
import time
from types import SimpleNamespace


_request_lock = threading.Lock()
_last_request = 0.0


class HostedChatModel:
    def __init__(self, *, temperature: float, max_tokens: int, timeout: int, json_mode: bool):
        from openai import OpenAI

        self.client = OpenAI(
            api_key=os.environ.get("GROQ_API_KEY") or "missing-key",
            base_url=os.environ.get("AI_BASE_URL", "https://api.groq.com/openai/v1"),
            timeout=timeout,
            max_retries=4,
        )
        self.model = os.environ.get("AI_MODEL", "openai/gpt-oss-20b")
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.json_mode = json_mode

    def invoke(self, messages, **kwargs):
        if not os.environ.get("GROQ_API_KEY"):
            raise RuntimeError("GROQ_API_KEY is required when AI_PROVIDER=groq")

        converted = [
            {"role": "system" if message.type == "system" else "user", "content": message.content}
            for message in messages
        ]
        if kwargs.get("format"):
            converted.append({
                "role": "system",
                "content": "Return a JSON object matching this schema: " + json.dumps(kwargs["format"]),
            })

        # The free hosted tier has a request-per-minute cap. Serialize calls
        # across the agents so a five-bid review does not burst past it.
        global _last_request
        with _request_lock:
            interval = float(os.environ.get("AI_MIN_REQUEST_INTERVAL", "6.2"))
            wait = _last_request + interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            _last_request = time.monotonic()

        options = {
            "model": self.model,
            "messages": converted,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if self.json_mode or kwargs.get("format"):
            options["response_format"] = {"type": "json_object"}
        response = self.client.chat.completions.create(**options)
        return SimpleNamespace(content=response.choices[0].message.content or "")


def make_llm(*, temperature: float, num_predict: int = 1050, timeout: int = 120, json_mode: bool = False):
    if os.environ.get("AI_PROVIDER", "ollama").lower() == "groq":
        return HostedChatModel(
            temperature=temperature, max_tokens=num_predict,
            timeout=timeout, json_mode=json_mode,
        )

    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"),
        temperature=temperature,
        **({"format": "json"} if json_mode else {}),
        num_ctx=4096,
        num_predict=num_predict,
        client_kwargs={"timeout": timeout},
    )
