"""Inteligência coletiva — scorecard experimental. Quant Research Lab,
Fase 05.2 (P07).

Mede o coletivo (não o agente isolado): precisão por regime,
inconsistência (divergência entre agentes), correlação entre agentes,
custos por agente e evidências independentes.

GUARDA — AGENTES NÃO PODEM ALTERAR PERMISSÕES/LIMITES:
este módulo é SOMENTE leitura e cálculo. Não existe aqui nenhuma
função que escreva, altere ou proponha alteração de limites de risco,
permissões, configurações ou do sistema oficial. O scorecard produz
recomendações; qualquer mudança exige revisão humana e aprovação do
proprietário (LOSS_INVESTIGATION.md §7.8). O teste
``test_sem_funcao_de_escrita_de_limites`` verifica esta guarda por
inspeção do código-fonte deste módulo.

CONTROLE DE AMOSTRA E INCERTEZA:
- 30 observações NÃO são automaticamente suficientes. O tamanho
  necessário é CALCULADO (``required_sample_size``) para o efeito que
  se quer detectar, e cada métrica reporta ``sufficient`` (n >=
  necessário) e o seu IC 95% por bootstrap (seed fixa, determinístico).
- Quando n é insuficiente, a conclusão é "inconclusivo por falta de
  amostra", nunca "sem edge" nem "com edge".
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field

# z para alfa=0.05 bilateral (1.96) e poder 0.80 (z_beta=0.84).
Z_ALPHA = 1.96
Z_BETA = 0.84

# Nenhuma função neste módulo escreve limites. (Guarda documentada;
# verificada por teste de inspeção do código-fonte.)


@dataclass
class AgentRecord:
    """Um sinal julgado de um agente (ou um agregado por regime).

    ``correct``: 1 se o sinal estava certo a 24 candles, 0 se errado.
    ``return_pct``: retorno líquido do sinal (após custos), em fração.
    ``regime``: regime da janela (REGIME 29).
    ``cost_usd``: custo associado ao sinal (IA + execução rateada).
    ``sources``: fontes de evidência distintas do sinal
    (ex.: ["binance_candles", "rss"]).
    """
    agent: str
    regime: str
    correct: int
    return_pct: float = 0.0
    cost_usd: float = 0.0
    sources: list[str] = field(default_factory=list)


def required_sample_size(p: float = 0.5, delta: float = 0.05,
                         z_alpha: float = Z_ALPHA,
                         z_beta: float = Z_BETA) -> int:
    """N necessário para detectar uma acurácia ``p`` vs. 0.5 com margem
    ``delta`` (teste de proporção, poder 80% por omissão).

    Ex.: p=0.5, delta=0.05 -> 784. Ou seja, 30 observações estão longe
    de bastar para afirmar vantagem de 5 pontos percentuais.
    """
    if not 0 < p < 1:
        raise ValueError("p deve estar entre 0 e 1")
    if not 0 < delta < 1:
        raise ValueError("delta deve estar entre 0 e 1")
    if z_alpha <= 0 or z_beta <= 0:
        raise ValueError("z_alpha e z_beta devem ser > 0")
    n = ((z_alpha + z_beta) ** 2 * p * (1 - p)) / (delta ** 2)
    # Tolerância contra ruído de ponto flutuante (ex.: 784.0000000001).
    return math.ceil(n - 1e-9)


def required_sample_size_mean(sigma: float, delta: float,
                              z_alpha: float = Z_ALPHA,
                              z_beta: float = Z_BETA) -> int:
    """N necessário para detectar um retorno médio ``delta`` com
    desvio-padrão ``sigma`` (teste-t aproximado, poder 80%)."""
    if sigma <= 0 or delta <= 0:
        raise ValueError("sigma e delta devem ser > 0")
    return math.ceil(((z_alpha + z_beta) ** 2 * sigma ** 2) / (delta ** 2) - 1e-9)


def bootstrap_ci(values: list[float], confidence: float = 0.95,
                 n_boot: int = 1000, seed: int = 42) -> tuple[float, float]:
    """IC da média por bootstrap (percentil), determinístico."""
    if not values:
        return (0.0, 0.0)
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence deve estar entre 0 e 1")
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n
                   for _ in range(n_boot))
    alpha = (1 - confidence) / 2
    return (means[int(alpha * n_boot)],
            means[min(n_boot - 1, int((1 - alpha) * n_boot))])


def accuracy_by_regime(records: list[AgentRecord],
                       delta: float = 0.05) -> dict:
    """Precisão por regime, com IC 95% e suficiência de amostra.

    ``delta``: margem mínima que se quer detectar (5 p.p. por omissão).
    """
    if not isinstance(records, list) or not records:
        raise ValueError("records deve ser uma lista não vazia")
    by_regime: dict[str, list[AgentRecord]] = {}
    for r in records:
        if r.correct not in (0, 1):
            raise ValueError("correct deve ser 0 ou 1")
        by_regime.setdefault(r.regime, []).append(r)
    needed = required_sample_size(delta=delta)
    out: dict[str, dict] = {}
    for reg, rs in sorted(by_regime.items()):
        n = len(rs)
        acc = sum(r.correct for r in rs) / n
        lo, hi = bootstrap_ci([float(r.correct) for r in rs])
        out[reg] = {
            "n": n,
            "accuracy": round(acc, 4),
            "ci_95": (round(lo, 4), round(hi, 4)),
            "required_n": needed,
            "sufficient": n >= needed,
            "conclusion": ("inconclusivo por falta de amostra"
                           if n < needed else
                           ("acima do acaso (IC exclui 0.5)"
                            if lo > 0.5 else
                            "não distingue do acaso (IC inclui 0.5)")),
        }
    return out


def inconsistency(signals: dict[str, list[int]]) -> dict:
    """Divergência entre agentes.

    ``signals``: {agente: [sinal por decisão]}, sinais em -1 (SELL),
    0 (WAIT/abstenção) ou 1 (BUY). Devolve a taxa média de desacordo
    entre pares de agentes por decisão e a taxa de decisões sem
    consenso (nem todos os agentes com o mesmo sinal).
    """
    if not isinstance(signals, dict) or len(signals) < 2:
        raise ValueError("signals precisa de ao menos 2 agentes")
    lengths = {len(v) for v in signals.values()}
    if len(lengths) != 1:
        raise ValueError("todos os agentes precisam do mesmo nº de sinais")
    for agent, series in signals.items():
        if any(s not in (-1, 0, 1) for s in series):
            raise ValueError(f"sinais de {agent} devem ser -1, 0 ou 1")
    agents = sorted(signals)
    n_dec = len(signals[agents[0]])
    if n_dec == 0:
        raise ValueError("séries de sinais vazias")
    pair_disagree = 0
    pair_total = 0
    no_consensus = 0
    for i in range(n_dec):
        vals = [signals[a][i] for a in agents]
        if len(set(vals)) > 1:
            no_consensus += 1
        for x in range(len(vals)):
            for y in range(x + 1, len(vals)):
                pair_total += 1
                if vals[x] != vals[y]:
                    pair_disagree += 1
    return {
        "n_decisions": n_dec,
        "n_agents": len(agents),
        "pairwise_disagreement_rate": round(pair_disagree / pair_total, 4),
        "no_consensus_rate": round(no_consensus / n_dec, 4),
    }


def _pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs)
                    * sum((y - my) ** 2 for y in ys))
    if den == 0:
        return 0.0
    return num / den


def correlation_between_agents(signals: dict[str, list[int]]) -> dict:
    """Correlação de Pearson entre os sinais de cada par de agentes.

    Correlação |r| > 0.9 sinaliza redundância (H4/H20): os agentes
    dizem o mesmo com nomes diferentes.
    """
    if not isinstance(signals, dict) or len(signals) < 2:
        raise ValueError("signals precisa de ao menos 2 agentes")
    agents = sorted(signals)
    pairs: dict[str, float] = {}
    for i, a in enumerate(agents):
        for b in agents[i + 1:]:
            xs = [float(v) for v in signals[a]]
            ys = [float(v) for v in signals[b]]
            if len(xs) != len(ys) or not xs:
                raise ValueError("séries com comprimentos diferentes ou vazias")
            pairs[f"{a} x {b}"] = round(_pearson(xs, ys), 4)
    max_pair = max(pairs, key=lambda k: abs(pairs[k])) if pairs else None
    return {
        "pairs": pairs,
        "max_abs_correlation": abs(pairs[max_pair]) if max_pair else 0.0,
        "max_pair": max_pair,
        "redundant_pairs": [k for k, v in pairs.items() if abs(v) > 0.9],
    }


def cost_per_agent(records: list[AgentRecord]) -> dict:
    """Custo total e por sinal, por agente."""
    if not isinstance(records, list) or not records:
        raise ValueError("records deve ser uma lista não vazia")
    out: dict[str, dict] = {}
    for r in records:
        if r.cost_usd < 0:
            raise ValueError("cost_usd deve ser >= 0")
        slot = out.setdefault(r.agent, {"n": 0, "total_usd": 0.0})
        slot["n"] += 1
        slot["total_usd"] += r.cost_usd
    for slot in out.values():
        slot["total_usd"] = round(slot["total_usd"], 6)
        slot["cost_per_signal"] = round(slot["total_usd"] / slot["n"], 6)
    return out


def independent_evidence(records: list[AgentRecord]) -> dict:
    """Quantas fontes INDEPENDENTES sustentam cada sinal.

    Agentes que leem os mesmos candles não são evidências
    independentes (H20/§6.3): conta-se o nº de fontes distintas por
    sinal e a fração de sinais sustentados por uma única fonte.
    """
    if not isinstance(records, list) or not records:
        raise ValueError("records deve ser uma lista não vazia")
    counts = [len(set(r.sources)) for r in records]
    single = sum(1 for c in counts if c <= 1)
    return {
        "n_signals": len(records),
        "mean_distinct_sources": round(statistics.fmean(counts), 2),
        "single_source_rate": round(single / len(records), 4),
        "max_distinct_sources": max(counts),
        "warning": ("maioria dos sinais com <= 1 fonte distinta: "
                    "diversidade aparente, não independência real (H20)."
                    if single / len(records) > 0.5 else ""),
    }


def build_scorecard(records: list[AgentRecord],
                    signals: dict[str, list[int]] | None = None,
                    delta: float = 0.05) -> dict:
    """Scorecard experimental completo do coletivo."""
    if not isinstance(records, list) or not records:
        raise ValueError("records deve ser uma lista não vazia")
    card = {
        "accuracy_by_regime": accuracy_by_regime(records, delta=delta),
        "cost_per_agent": cost_per_agent(records),
        "independent_evidence": independent_evidence(records),
        "n_records": len(records),
        "required_n_for_delta": required_sample_size(delta=delta),
        "note": "Experimental. Nenhuma métrica aqui altera permissões "
                "ou limites; vereditos são recomendações.",
    }
    if signals is not None:
        card["inconsistency"] = inconsistency(signals)
        card["correlation"] = correlation_between_agents(signals)
    # Retorno médio líquido por agente, com IC e suficiência.
    all_rets = [r.return_pct for r in records]
    sigma = statistics.pstdev(all_rets) if len(all_rets) >= 2 else 0.0
    needed_mean = (required_sample_size_mean(sigma=sigma, delta=0.01)
                   if sigma > 0 else None)
    by_agent: dict[str, list[float]] = {}
    for r in records:
        by_agent.setdefault(r.agent, []).append(r.return_pct)
    per_agent = {}
    for agent, rets in sorted(by_agent.items()):
        lo, hi = bootstrap_ci(rets)
        per_agent[agent] = {
            "n": len(rets),
            "mean_return_pct": round(statistics.fmean(rets), 6),
            "ci_95": (round(lo, 6), round(hi, 6)),
            "required_n_mean": needed_mean,
            "sufficient_for_mean": (len(rets) >= needed_mean
                                    if needed_mean else False),
        }
    card["return_by_agent"] = per_agent
    return card
