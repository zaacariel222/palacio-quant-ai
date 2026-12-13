"""Clientes de LLM plugáveis.

- SimulatedLLMClient: determinístico, sem rede e sem custo. Produz texto
  estruturado a partir dos dados recebidos (nunca inventa números: apenas
  organiza os fatos fornecidos pelo chamador). Usado por padrão e em testes.
- GrokLLMClient: chama a API compatível com OpenAI da xAI quando
  XAI_API_KEY está definida. Sem a chave, levanta erro explícito.

Cálculos matemáticos nunca passam por LLM: ficam em src/quantitative/.
"""
from __future__ import annotations

import os
from typing import Optional, Protocol


class LLMClient(Protocol):
    name: str

    def complete(self, system_prompt: str, user_prompt: str) -> str:  # pragma: no cover
        ...


class SimulatedLLMClient:
    name = "simulated"

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        # Eco estruturado e determinístico: resume o pedido sem inventar dados.
        lines = [ln.strip() for ln in user_prompt.splitlines() if ln.strip()]
        digest = " | ".join(lines[:6])
        return (
            "[simulado] Análise estruturada a partir dos dados fornecidos: "
            f"{digest}. Nenhum dado externo foi consultado; conclusões limitadas às evidências do ciclo."
        )


class GrokLLMClient:
    name = "grok"

    def __init__(self, api_key: Optional[str] = None, model: str = "grok-4", base_url: str = "https://api.x.ai/v1") -> None:
        self.api_key = api_key or os.environ.get("XAI_API_KEY")
        self.model = model
        self.base_url = base_url.rstrip("/")

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError("XAI_API_KEY não definida; cliente Grok indisponível.")
        import httpx

        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
            },
            timeout=60.0,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def build_llm_client(kind: str) -> LLMClient:
    if kind == "grok":
        return GrokLLMClient()
    return SimulatedLLMClient()
