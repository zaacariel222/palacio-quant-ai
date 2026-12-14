"""Memoria permanente experimental — Quant Research Lab, Fase 05.2 (W5).

Implementa o desenho de ``LOSS_INVESTIGATION.md`` §7 (memoria
experimental), em ficheiro JSONL, sem banco externo, sem rede, sem
credenciais, sem dinheiro real, sem tocar no backend oficial nem no
``Store`` oficial. Codigo novo, autoral, do laboratorio, Python puro
(stdlib).

Um registo por decisao, com:
- identificacao (``experiment_id``, ``decision_id``, ``at``, simbolo,
  intervalo, acao, preco/quantidade, modo, modelo);
- informacoes disponiveis NAQUELE MOMENTO (snapshot congelado — ver
  regra anti-lookahead abaixo);
- agentes favoraveis / contrarios / ausentes;
- aprovacao e razoes de risco;
- fill (se executado);
- resultado posterior (registado DEPOIS, com ``outcome_at`` proprio);
- causa provavel do erro (hipotese H1–H26, evidencia, confianca
  declarada, o que a falsificaria);
- condicoes de mercado (regime, volatilidade, volume, contexto);
- licoes (licao, mudanca proposta, estado).

Regra anti-lookahead: o snapshot de informacoes e congelado no momento
da decisao. O resultado posterior so entra por ``record_outcome``,
noutra seccao e com timestamp distinto, e nunca e copiado para o
snapshot. Um registo em que o resultado apareca como "informacao
disponivel" e invalido.

GUARDA (LOSS §7.8): nenhuma alteracao automatica de estrategia e
promovida. ``request_promotion`` RECUSA SEMPRE a promocao automatica e
devolve o checklist de criterios nao cumpridos; nao existe neste modulo
nenhum caminho que escreva no sistema oficial. A promocao exige
validacao independente, revisao humana e aprovacao do proprietario
(Isaac Ariel), fora deste codigo.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

ACTIONS = {"BUY", "SELL", "CLOSE", "HOLD", "WAIT", "HALT"}
MODES = {"ia", "regras", "observado"}
REGIMES = {"alta", "baixa", "range", "desconhecido"}
LESSON_STATES = {"proposta", "em teste", "validada", "refutada",
                 "promovida (com aprovacao)"}

# Criterios minimos de promocao (LOSS §7.8, cumulativos). A guarda
# recusa sempre; esta lista existe para documentar o que falta e para
# os testes verificarem que nenhum criterio e dado como cumprido
# automaticamente.
PROMOTION_CRITERIA = [
    "expectativa liquida positiva fora da amostra",
    "sinais/trades julgados >= 30 por agente/estrategia",
    "robustez a walk-forward em mais de um regime",
    "custos incluidos (taxa + slippage + spread)",
    "revisao humana registada",
    "aprovacao do proprietario (Isaac Ariel)",
]


class PromotionRefused(Exception):
    """Promocao automatica recusada pela guarda (LOSS §7.8)."""


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_all(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _atomic_rewrite(path: Path, records: list[dict]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(r, sort_keys=True) + "\n"
                           for r in records), encoding="utf-8")
    os.replace(tmp, path)


def _append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def _validate_decision(decision: dict) -> None:
    if decision.get("action") not in ACTIONS:
        raise ValueError("action invalida: %r (esperado um de %s)"
                         % (decision.get("action"), sorted(ACTIONS)))
    if decision.get("mode") not in MODES:
        raise ValueError("mode invalido: %r (esperado um de %s)"
                         % (decision.get("mode"), sorted(MODES)))
    if "info_snapshot" not in decision or not isinstance(
            decision["info_snapshot"], dict):
        raise ValueError("info_snapshot obrigatorio (dict, mesmo que vazio)")
    market = decision.get("market_conditions") or {}
    if market.get("regime", "desconhecido") not in REGIMES:
        raise ValueError("regime invalido: %r"
                         % (market.get("regime"),))


class MemoryStore:
    """Memoria experimental persistente em ficheiro JSONL."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record_decision(self, decision: dict,
                        experiment_id: Optional[str] = None,
                        at: Optional[str] = None) -> dict:
        """Regista uma decisao com o snapshot do momento. O resultado
        posterior NAO pode vir aqui — usa ``record_outcome`` depois."""
        _validate_decision(decision)
        if "outcome" in decision or "result" in decision:
            raise ValueError(
                "resultado posterior nao pode ser registado no momento da "
                "decisao (anti-lookahead, LOSS §7.1): use record_outcome()")
        record = {
            "experiment_id": experiment_id or str(uuid.uuid4()),
            "decision_id": decision.get("decision_id"),
            "at": at or utcnow_iso(),
            "symbol": decision.get("symbol"),
            "interval": decision.get("interval"),
            "action": decision["action"],
            "price_decision": decision.get("price_decision"),
            "quantity": decision.get("quantity"),
            "mode": decision["mode"],
            "model": decision.get("model"),
            "info_snapshot": decision["info_snapshot"],
            "agents_for": list(decision.get("agents_for", [])),
            "agents_against": list(decision.get("agents_against", [])),
            "agents_absent": list(decision.get("agents_absent", [])),
            "risk_approved": decision.get("risk_approved"),
            "risk_reasons": list(decision.get("risk_reasons", [])),
            "fill": decision.get("fill"),
            "market_conditions": decision.get("market_conditions", {}),
            "outcome": None,
            "probable_cause": None,
            "lessons": None,
        }
        _append(self.path, record)
        return record

    def record_outcome(self, experiment_id: str, outcome: dict,
                       probable_cause: Optional[dict] = None,
                       lessons: Optional[dict] = None,
                       outcome_at: Optional[str] = None) -> dict:
        """Regista o resultado posterior, com timestamp proprio, sem
        tocar no snapshot. ``outcome`` deve trazer, no minimo, o tipo
        de resultado (ex.: ``signal_24h`` e/ou ``trade``)."""
        records = _read_all(self.path)
        for record in records:
            if record["experiment_id"] == experiment_id:
                if record.get("outcome") is not None:
                    raise ValueError(
                        "resultado ja registado para %s; a memoria nao "
                        "reescreve o passado" % experiment_id)
                record["outcome"] = dict(outcome)
                record["outcome_at"] = outcome_at or utcnow_iso()
                if probable_cause is not None:
                    record["probable_cause"] = dict(probable_cause)
                if lessons is not None:
                    state = lessons.get("state", "proposta")
                    if state not in LESSON_STATES:
                        raise ValueError("estado de licao invalido: %r"
                                         % (state,))
                    record["lessons"] = dict(lessons)
                _atomic_rewrite(self.path, records)
                return record
        raise KeyError("experiment_id nao encontrado: %s" % experiment_id)

    def get(self, experiment_id: str) -> Optional[dict]:
        for record in _read_all(self.path):
            if record["experiment_id"] == experiment_id:
                return record
        return None

    def search(self, decision_id: Optional[str] = None,
               regime: Optional[str] = None,
               action: Optional[str] = None,
               symbol: Optional[str] = None,
               mode: Optional[str] = None,
               with_outcome: Optional[bool] = None) -> list[dict]:
        """Busca por decisao, regime, acao, simbolo, modo e/ou presenca
        de resultado posterior. Devolve copias na ordem de registo."""
        results = []
        for record in _read_all(self.path):
            if decision_id is not None and \
                    record.get("decision_id") != decision_id:
                continue
            if regime is not None and \
                    record.get("market_conditions", {}).get("regime") != regime:
                continue
            if action is not None and record.get("action") != action:
                continue
            if symbol is not None and record.get("symbol") != symbol:
                continue
            if mode is not None and record.get("mode") != mode:
                continue
            if with_outcome is True and record.get("outcome") is None:
                continue
            if with_outcome is False and record.get("outcome") is not None:
                continue
            results.append(record)
        return results

    def count(self) -> int:
        return len(_read_all(self.path))


def promotion_checklist() -> dict:
    """Checklist dos criterios de promocao (LOSS §7.8): todos
    ``cumprido: False`` por defeito — nenhum criterio e verificado por
    este modulo, e nenhum pode ser marcado automaticamente."""
    return {"criteria": [{ "criterion": c, "cumprido": False,
                           "evidencia": None} for c in PROMOTION_CRITERIA],
            "approved": False}


def request_promotion(experiment_id: str, change: str) -> dict:
    """GUARDA: recusa SEMPRE a promocao automatica.

    Nao existe neste modulo nenhum caminho que promova uma estrategia,
    parametro ou regra ao sistema oficial. A funcao devolve a recusa
    com o motivo e o checklist, e levanta ``PromotionRefused`` para que
    nenhuma chamada automatica possa ignorar a recusa em silencio.
    A promocao real exige validacao independente, revisao humana e
    aprovacao do proprietario, fora deste codigo.
    """
    refusal = {
        "approved": False,
        "experiment_id": experiment_id,
        "change": change,
        "reason": ("Promocao automatica proibida (LOSS §7.8). Nenhuma "
                   "estrategia, parametro ou regra sai do laboratorio "
                   "sem validacao independente, revisao humana e "
                   "aprovacao do proprietario (Isaac Ariel)."),
        "checklist": promotion_checklist(),
        "requested_at": utcnow_iso(),
    }
    err = PromotionRefused(
        "Promocao automatica recusada para %s: %s"
        % (experiment_id, refusal["reason"]))
    err.refusal = refusal  # a recusa viaja com a excecao, para inspecao
    raise err
