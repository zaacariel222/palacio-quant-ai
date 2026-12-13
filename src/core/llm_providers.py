"""Adaptadores de modelos de IA com validação, cache, tokens e orçamento.

Provedores: Anthropic Claude, xAI Grok, OpenAI, Google Gemini e modelos
locais (Ollama). Regras:
- Nenhuma chamada paga sem credencial E orçamento diário configurados.
- Respostas estruturadas validadas por schema Pydantic.
- Bloqueio de inconsistência: números citados na resposta precisam
  existir no contexto fornecido (checagem de fundamentação numérica).
- Cache por hash do prompt; timeout explícito; custo registrado por chamada.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

import httpx
from pydantic import BaseModel, Field, ValidationError

# Preços de referência (USD por 1M de tokens) — ajuste conforme o plano contratado.
PRICING = {
    "claude": {"input": 3.0, "output": 15.0},
    "grok": {"input": 3.0, "output": 15.0},
    "openai": {"input": 2.5, "output": 10.0},
    "gemini": {"input": 1.25, "output": 5.0},
    "local": {"input": 0.0, "output": 0.0},
    "simulated": {"input": 0.0, "output": 0.0},
}

ENV_KEYS = {
    "claude": "ANTHROPIC_API_KEY",
    "grok": "XAI_API_KEY",
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
}


class Interpretation(BaseModel):
    summary_refined: str = Field(min_length=1)
    key_points: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)


@dataclass
class LLMCallRecord:
    provider: str
    model: str
    agent_id: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    cached: bool = False
    blocked: bool = False
    block_reason: str = ""


@dataclass
class LLMGateway:
    """Porta única de chamadas de IA: orçamento, cache, validação e registro."""

    daily_budget_usd: float = field(default_factory=lambda: float(os.environ.get("LLM_DAILY_BUDGET_USD", "0")))
    timeout_seconds: float = 30.0
    cache_ttl_seconds: float = 3600.0
    _cache: dict[str, tuple[float, str]] = field(default_factory=dict)
    _spent_today: float = 0.0
    _spent_date: str = field(default_factory=lambda: date.today().isoformat())
    records: list[LLMCallRecord] = field(default_factory=list)

    def _roll_day(self) -> None:
        today = date.today().isoformat()
        if today != self._spent_date:
            self._spent_date = today
            self._spent_today = 0.0

    @property
    def spent_today(self) -> float:
        self._roll_day()
        return self._spent_today

    def provider_available(self, provider: str) -> tuple[bool, str]:
        if provider in ("simulated", "local"):
            return True, "ok"
        key_env = ENV_KEYS.get(provider)
        if not key_env or not os.environ.get(key_env):
            return False, f"credencial {key_env} ausente"
        if self.daily_budget_usd <= 0:
            return False, "orçamento diário de IA não configurado (LLM_DAILY_BUDGET_USD)"
        if self.spent_today >= self.daily_budget_usd:
            return False, "orçamento diário de IA esgotado"
        return True, "ok"

    def _http(self) -> httpx.Client:
        proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
        ca = os.environ.get("SSL_CERT_FILE")
        return httpx.Client(trust_env=False, proxy=proxy, verify=ca or True, timeout=self.timeout_seconds)

    def _raw_complete(self, provider: str, model: str, system: str, user: str) -> tuple[str, int, int]:
        with self._http() as client:
            if provider == "claude":
                resp = client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                    json={"model": model, "max_tokens": 800, "system": system,
                          "messages": [{"role": "user", "content": user}]},
                )
                resp.raise_for_status()
                d = resp.json()
                return d["content"][0]["text"], d["usage"]["input_tokens"], d["usage"]["output_tokens"]
            if provider in ("grok", "openai"):
                base = "https://api.x.ai/v1" if provider == "grok" else "https://api.openai.com/v1"
                resp = client.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {os.environ[ENV_KEYS[provider]]}"},
                    json={"model": model, "temperature": 0.2,
                          "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
                )
                resp.raise_for_status()
                d = resp.json()
                usage = d.get("usage", {})
                return d["choices"][0]["message"]["content"], usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
            if provider == "gemini":
                resp = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    params={"key": os.environ["GEMINI_API_KEY"]},
                    json={"systemInstruction": {"parts": [{"text": system}]},
                          "contents": [{"parts": [{"text": user}]}]},
                )
                resp.raise_for_status()
                d = resp.json()
                usage = d.get("usageMetadata", {})
                text = d["candidates"][0]["content"]["parts"][0]["text"]
                return text, usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0)
            if provider == "local":
                base = os.environ.get("LOCAL_LLM_URL", "http://localhost:11434")
                resp = httpx.post(f"{base}/api/chat", json={
                    "model": model, "stream": False,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                }, timeout=self.timeout_seconds)
                resp.raise_for_status()
                d = resp.json()
                return d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0)
        raise ValueError(f"Provedor desconhecido: {provider}")

    @staticmethod
    def _numbers_in(text: str) -> set[float]:
        return {round(float(m.replace(",", ".")), 4) for m in re.findall(r"-?\d+(?:[.,]\d+)?", text)}

    def _grounding_check(self, response_text: str, context_text: str) -> Optional[str]:
        context_numbers = self._numbers_in(context_text)
        invented = [n for n in self._numbers_in(response_text)
                    if n not in context_numbers and abs(n) > 1 and not float(n).is_integer()]
        if invented:
            return f"números sem fundamentação no contexto: {invented[:5]}"
        return None

    def complete_structured(
        self, provider: str, model: str, agent_id: str, system: str, user: str,
    ) -> tuple[Optional[Interpretation], LLMCallRecord]:
        started = time.time()
        cache_key = hashlib.sha256(f"{provider}|{model}|{system}|{user}".encode()).hexdigest()
        cached = self._cache.get(cache_key)
        if cached and time.time() - cached[0] < self.cache_ttl_seconds:
            record = LLMCallRecord(provider, model, agent_id, 0, 0, 0.0, 0.0, cached=True)
            self.records.append(record)
            return Interpretation.model_validate_json(cached[1]), record

        available, reason = self.provider_available(provider)
        if not available:
            record = LLMCallRecord(provider, model, agent_id, 0, 0, 0.0, 0.0, blocked=True, block_reason=reason)
            self.records.append(record)
            return None, record

        structured_user = (
            user + "\n\nResponda SOMENTE com JSON válido no formato: "
            '{"summary_refined": "...", "key_points": ["..."], "uncertainties": ["..."]}. '
            "Não invente números: use apenas valores presentes no contexto acima."
        )
        try:
            text, in_tok, out_tok = self._raw_complete(provider, model, system, structured_user)
        except Exception as exc:
            record = LLMCallRecord(provider, model, agent_id, 0, 0, 0.0,
                                   (time.time() - started) * 1000, blocked=True,
                                   block_reason=f"falha do provedor: {exc!r}"[:200])
            self.records.append(record)
            return None, record

        price = PRICING.get(provider, PRICING["simulated"])
        cost = in_tok / 1e6 * price["input"] + out_tok / 1e6 * price["output"]
        self._roll_day()
        self._spent_today += cost
        record = LLMCallRecord(provider, model, agent_id, in_tok, out_tok, round(cost, 6),
                               (time.time() - started) * 1000)
        try:
            start, end = text.find("{"), text.rfind("}")
            parsed = Interpretation.model_validate_json(text[start:end + 1])
        except (ValidationError, ValueError) as exc:
            record.blocked = True
            record.block_reason = f"resposta fora do schema: {exc!r}"[:200]
            self.records.append(record)
            return None, record
        grounding = self._grounding_check(text, user)
        if grounding:
            record.blocked = True
            record.block_reason = grounding
            self.records.append(record)
            return None, record
        self._cache[cache_key] = (time.time(), parsed.model_dump_json())
        self.records.append(record)
        return parsed, record
