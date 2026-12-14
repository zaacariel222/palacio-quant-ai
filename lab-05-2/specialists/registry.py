"""Registro EXPERIMENTAL dos 8 especialistas (25–32) — Quant Research Lab.

ATENÇÃO — este registro é APENAS do laboratório:
- NÃO altera o registry.py oficial (``AgentConfig`` limita ``number``
  a 1–24). Os números 25–32 existem SOMENTE aqui, em
  ``lab/specialists/``, e nunca no sistema oficial.
- Nenhum especialista deste registro é carregado pelo pipeline oficial,
  não executa ordens reais e não altera limites de risco.
- Os 8 YAMLs ``config/agents/25_*.yaml`` … ``32_*.yaml`` NÃO existem no
  repositório oficial (404 confirmados em 13/12/2026, AGENT_AUDIT.md §6.1).

Uso: ``EXPERIMENTAL_SPECIALISTS[25]`` -> metadados do SHERLOCK, etc.
``resolve(25)`` importa o módulo correspondente (quando executado a
partir de ``lab/`` ou com ``lab/specialists`` no ``sys.path``).
"""
from __future__ import annotations

import importlib

EXPERIMENTAL_SPECIALISTS = {
    25: {"number": 25, "codename": "SHERLOCK", "module": "sherlock",
         "entrypoint": "investigate",
         "department": "auditoria",
         "role": "Investigação de prejuízos",
         "mission": "Atribuir causa a cada perda simulada, com evidência."},
    26: {"number": 26, "codename": "DARWIN", "module": "darwin",
         "entrypoint": "evolve",
         "department": "quant",
         "role": "Evolução de estratégias",
         "mission": "Evoluir estratégias por seleção fora da amostra."},
    27: {"number": 27, "codename": "ARGUS", "module": "argus",
         "entrypoint": "audit_candles",
         "department": "dados",
         "role": "Integridade de dados",
         "mission": "Auditar gaps, duplicados, outliers e atrasos."},
    28: {"number": 28, "codename": "TEMPEST", "module": "tempest",
         "entrypoint": "stress_test",
         "department": "risco",
         "role": "Testes extremos",
         "mission": "Cenários de crash, gap, iliquidez, latência e falha."},
    29: {"number": 29, "codename": "REGIME", "module": "regime",
         "entrypoint": "classify",
         "department": "mercado",
         "role": "Comportamentos de mercado",
         "mission": "Classificar o regime com confiança e transições."},
    30: {"number": 30, "codename": "VALIDATOR", "module": "validator",
         "entrypoint": "validate",
         "department": "validação",
         "role": "Validação estatística",
         "mission": "Veredito independente antes de qualquer promoção."},
    31: {"number": 31, "codename": "COST", "module": "cost",
         "entrypoint": "cost_per_trade",
         "department": "custos",
         "role": "Custos",
         "mission": "Custo total por decisão, agente e estratégia."},
    32: {"number": 32, "codename": "JUDGE", "module": "judge",
         "entrypoint": "score_agent",
         "department": "avaliação",
         "role": "Avaliação de agentes",
         "mission": "Pontuar agentes com ablação, sem conflito de interesses."},
}

OFFICIAL_LIMIT = 24  # registry.py oficial: number 1–24. Não alterar.


def get(number: int) -> dict:
    """Metadados do especialista experimental ``number`` (25–32)."""
    if not isinstance(number, int) or number not in EXPERIMENTAL_SPECIALISTS:
        raise ValueError(
            f"especialista experimental {number!r} inexistente; "
            "válidos: 25–32 (o registro oficial vai só até 24).")
    return dict(EXPERIMENTAL_SPECIALISTS[number])


def list_all() -> list[dict]:
    """Todos os 8 especialistas, ordenados por número."""
    return [dict(EXPERIMENTAL_SPECIALISTS[n])
            for n in sorted(EXPERIMENTAL_SPECIALISTS)]


def resolve(number: int):
    """Importa o módulo do especialista e devolve (módulo, entrypoint).

    Tenta o import como pacote (``lab.specialists.<mod>``) e como
    módulo solto (``<mod>``), para funcionar tanto a partir da raiz do
    laboratório como de ``lab/specialists/``.
    """
    meta = get(number)
    for dotted in (f"lab.specialists.{meta['module']}",
                   f"specialists.{meta['module']}", meta["module"]):
        try:
            module = importlib.import_module(dotted)
            return module, getattr(module, meta["entrypoint"])
        except (ImportError, AttributeError):
            continue
    raise ImportError(
        f"não foi possível importar o especialista {number} "
        f"({meta['codename']}); execute a partir de lab/ ou com "
        "lab/specialists no sys.path.")
