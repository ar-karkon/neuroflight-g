"""Swappable LLM providers (``LLMProvider``).

* ``LocalLlamaProvider`` — Qwen GGUF weights in-process via llama-cpp-python.
* ``OpenAICompatibleProvider`` — any OpenAI-compatible endpoint (vLLM,
  llama.cpp server, DashScope ...); configured only from environment
  variables NEUROFLIGHT_LLM_BASE_URL / _MODEL / _API_KEY. No raw human data
  is ever sent: agents only see research-store summaries.
* ``ScriptedProvider`` — deterministic replies for tests.

Each call returns ``LLMReply(text, prompt_tokens, completion_tokens, latency_s)``.
The model is asked for a single JSON object per turn (see agents.loop); the
provider requests JSON output where the backend supports it.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
from dataclasses import dataclass, field


@dataclass
class LLMReply:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0


class LLMProvider:
    name = "base"
    settings: dict = {}

    def chat(self, messages: list[dict], schema: dict | None = None) -> LLMReply:
        """``schema``: optional JSON Schema; backends that support it constrain
        decoding to it (llama.cpp grammar), others ignore it."""
        raise NotImplementedError


@dataclass
class ScriptedProvider(LLMProvider):
    replies: list[str]
    name: str = "scripted"
    settings: dict = field(default_factory=dict)
    i: int = 0

    def chat(self, messages, schema=None):
        text = self.replies[min(self.i, len(self.replies) - 1)]
        self.i += 1
        return LLMReply(text, sum(len(m["content"]) // 4 for m in messages), len(text) // 4, 0.0)


class LocalLlamaProvider(LLMProvider):
    def __init__(self, model_path: str, *, n_ctx: int = 8192, temperature: float = 0.2,
                 seed: int = 0, max_tokens: int = 400, n_threads: int | None = None):
        from llama_cpp import Llama

        self.name = f"llama.cpp:{os.path.basename(model_path)}"
        self.settings = {"model_path": model_path, "n_ctx": n_ctx, "temperature": temperature,
                         "seed": seed, "max_tokens": max_tokens,
                         "decoding": "JSON-schema-constrained (llama.cpp grammar)"}
        self.llm = Llama(model_path=model_path, n_ctx=n_ctx, seed=seed, verbose=False,
                         n_threads=n_threads or os.cpu_count())
        self.temperature, self.max_tokens, self.seed = temperature, max_tokens, seed

    def chat(self, messages, schema=None):
        t0 = time.monotonic()
        fmt = {"type": "json_object", **({"schema": schema} if schema else {})}
        out = self.llm.create_chat_completion(
            messages=messages, temperature=self.temperature, max_tokens=self.max_tokens,
            seed=self.seed, response_format=fmt)
        u = out.get("usage", {})
        return LLMReply(out["choices"][0]["message"]["content"] or "",
                        u.get("prompt_tokens", 0), u.get("completion_tokens", 0),
                        time.monotonic() - t0)


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, temperature: float = 0.2, seed: int = 0, max_tokens: int = 700,
                 timeout_s: float = 120.0):
        self.base = os.environ["NEUROFLIGHT_LLM_BASE_URL"].rstrip("/")
        self.model = os.environ["NEUROFLIGHT_LLM_MODEL"]
        self.key = os.environ.get("NEUROFLIGHT_LLM_API_KEY", "")
        self.name = f"openai-compatible:{self.model}"
        self.settings = {"base_url": self.base, "model": self.model, "temperature": temperature,
                         "seed": seed, "max_tokens": max_tokens}
        self.temperature, self.seed, self.max_tokens, self.timeout = temperature, seed, max_tokens, timeout_s

    def chat(self, messages, schema=None):
        body = json.dumps({"model": self.model, "messages": messages,
                           "temperature": self.temperature, "seed": self.seed,
                           "max_tokens": self.max_tokens,
                           "response_format": {"type": "json_object"}}).encode()
        req = urllib.request.Request(self.base + "/chat/completions", data=body, headers={
            "Content-Type": "application/json", **({"Authorization": f"Bearer {self.key}"} if self.key else {})})
        t0 = time.monotonic()
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            out = json.loads(r.read())
        u = out.get("usage", {})
        return LLMReply(out["choices"][0]["message"]["content"] or "",
                        u.get("prompt_tokens", 0), u.get("completion_tokens", 0),
                        time.monotonic() - t0)
