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
import urllib.error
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


def _load_dotenv(path: str = ".env") -> None:
    """Read KEY=VALUE lines from ``.env`` into the environment (existing values win)."""
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class OpenAICompatibleProvider(LLMProvider):
    """Any OpenAI-compatible ``/chat/completions`` endpoint (vLLM, Ollama, ArvanCloud AI
    gateway, ...). Connection settings come from the environment (or ``.env``) so that keys
    never enter configs or results:

    * ``base_url_env`` / ``model`` / ``key_env`` name the variables (defaults
      ``NEUROFLIGHT_LLM_BASE_URL``, ``NEUROFLIGHT_LLM_MODEL``, ``NEUROFLIGHT_LLM_API_KEY``);
    * ``auth_scheme`` is the Authorization prefix ("Bearer"; ArvanCloud uses "apikey");
    * with ``schema`` and ``decoding="json_schema"`` (default) the request asks for
      JSON-schema-constrained output (``response_format: json_schema``); with
      ``decoding="json_object"``, or without a schema, it asks only for a JSON object.
      Some gateways drop optional nested fields under ``json_schema`` (experiment C2).

    Transient HTTP/network errors are retried with backoff; the retry count is recorded.
    """

    def __init__(self, temperature: float = 0.2, seed: int = 0, max_tokens: int = 700,
                 timeout_s: float = 120.0, *, model: str | None = None,
                 base_url_env: str = "NEUROFLIGHT_LLM_BASE_URL",
                 key_env: str = "NEUROFLIGHT_LLM_API_KEY", auth_scheme: str = "Bearer",
                 retries: int = 4, decoding: str = "json_schema"):
        if decoding not in ("json_schema", "json_object"):
            raise ValueError(f"unknown decoding: {decoding}")
        _load_dotenv()
        self.base = os.environ[base_url_env].rstrip("/")
        self.model = model or os.environ["NEUROFLIGHT_LLM_MODEL"]
        self.key = os.environ.get(key_env, "")
        self.auth_scheme, self.retries = auth_scheme, retries
        self.name = f"openai-compatible:{self.model}"
        self.settings = {"base_url": self.base, "model": self.model, "temperature": temperature,
                         "seed": seed, "max_tokens": max_tokens, "auth_scheme": auth_scheme,
                         "decoding": ("JSON-schema-constrained (response_format json_schema)"
                                      if decoding == "json_schema" else
                                      "JSON object (response_format json_object, no schema)")}
        self.decoding = decoding
        self.temperature, self.seed, self.max_tokens, self.timeout = temperature, seed, max_tokens, timeout_s
        self.retry_count = 0

    def chat(self, messages, schema=None):
        fmt = ({"type": "json_schema", "json_schema": {"name": "action", "schema": schema}}
               if schema is not None and self.decoding == "json_schema"
               else {"type": "json_object"})
        body = json.dumps({"model": self.model, "messages": messages,
                           "temperature": self.temperature, "seed": self.seed,
                           "max_tokens": self.max_tokens, "response_format": fmt}).encode()
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"{self.auth_scheme} {self.key}"
        t0 = time.monotonic()
        for attempt in range(self.retries + 1):
            try:
                req = urllib.request.Request(self.base + "/chat/completions", data=body,
                                             headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    out = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code not in (408, 409, 429, 500, 502, 503, 504) or attempt == self.retries:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == self.retries:
                    raise
            self.retry_count += 1
            time.sleep(2.0 * 2 ** attempt)
        u = out.get("usage", {})
        return LLMReply(out["choices"][0]["message"]["content"] or "",
                        u.get("prompt_tokens", 0), u.get("completion_tokens", 0),
                        time.monotonic() - t0)
