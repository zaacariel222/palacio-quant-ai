"""Fase 09 — comparação de estratégias em condições equivalentes (EXPLORATÓRIA).

ATENÇÃO À NATUREZA DO RESULTADO
- Período: 2022-01-01 → 2026-12-11 (desenvolvimento). JÁ FOI CONSULTADO nas Fases 06–06.3 (PRE_REGISTRO.md, linha 21).
  Nada aqui é teste inédito; serve para entender prejuízos e escolher o que observar prospectivamente.
- O holdout 2018-07 → 2021-12 já foi usado uma vez (commit 50499eb) e NÃO é reaberto.
- Validação de verdade só com dados posteriores a 11/12/2026 (registro prospectivo na VPS).

Condições iguais para todos: mesmo ativo e período, decisão no fechamento e execução na abertura seguinte,
custos de research/fase06/lab.py (taxa 0,10% + deslizamento/meio spread 0,05% por lado + impacto por liquidez;
cenário elevado: deslizamento 0,15% e impacto 2×), só compra, sem alavancagem.
"Exposição equivalente": comprar e manter com a MESMA exposição média da estratégia (posição constante). Bater o
comprar e manter integral pode ser só efeito de ficar menos exposto; bater a exposição equivalente é o teste relevante.
Uso: python -m research.fase09.comparacao SAIDA.json
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from research.fase06 import lab

INICIO = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
FIM = int(datetime(2026, 12, 11, tzinfo=timezone.utc).timestamp() * 1000)
SEMENTE = 20261214

# (nome legível, grupo, família, tempo gráfico, parâmetro, permanência mínima em candles)
ESTRATEGIAS = [
    ("Tendência 20/50 diária", "tendência diária 20/50", "tendencia", "1d", (20, 50), 0),
    ("Regra oficial do backend (SMA 10/30 em 1 h)", "matemática (regra em produção)", "tendencia", "1h", (10, 30), 0),
    ("Momentum 20 dias", "momentum", "momentum", "1d", 20, 0),
    ("Momentum 60 × 4 h", "momentum", "momentum", "4h", 60, 0),
    ("Reversão à média RSI<30 (1 h)", "reversão à média", "reversao", "1h", 30, 0),
    ("Reversão à média RSI<30 (diário)", "reversão à média", "reversao", "1d", 30, 0),
    ("Regime acima da SMA 200 diária", "baixa frequência", "regime", "1d", 200, 0),
    ("Tendência 50/200 diária", "baixa frequência", "tendencia", "1d", (50, 200), 0),
    ("Tendência 20/50 diária, mínimo 7 dias", "baixa frequência", "tendencia", "1d", (20, 50), 7),
    ("Rompimento 55 dias", "matemática", "rompimento", "1d", 55, 0),
    ("Combinação 2 de 3 (diário)", "matemática", "combinacao", "1d", 2, 0),
    ("Volatilidade baixa (percentil ≤ 50)", "matemática", "volatilidade", "1d", 0.5, 0),
]


def anual(dn: np.ndarray) -> float:
    return float(np.prod(1 + dn) ** (365 / max(1, len(dn))) - 1) if len(dn) else 0.0


def ruina(dn: np.ndarray, rng, n=2000, dias=365, bloco=20, limite=0.5) -> dict:
    """Bootstrap em blocos dos retornos diários líquidos: chance de, em 1 ano, o drawdown passar de 50%."""
    if len(dn) < bloco * 2:
        return {"p_drawdown_50pct_em_1_ano": None}
    cai = 0
    for _ in range(n):
        idx = np.concatenate([np.arange(s, s + bloco) for s in rng.integers(0, len(dn) - bloco, dias // bloco + 1)])[:dias]
        eq = np.cumprod(1 + dn[idx])
        cai += np.max(1 - eq / np.maximum.accumulate(np.r_[1.0, eq])[1:]) >= limite
    return {"p_drawdown_50pct_em_1_ano": cai / n}


def p_vs(dn_a: np.ndarray, dn_b: np.ndarray, rng, n=2000, bloco=20) -> float:
    """P-valor unilateral (bootstrap em blocos) de a média diária de a superar a de b."""
    d = dn_a - dn_b
    if len(d) < bloco * 2 or d.std() == 0:
        return 1.0
    obs, cnt, d0 = d.mean(), 0, d - d.mean()
    for _ in range(n):
        idx = np.concatenate([np.arange(s, s + bloco) for s in rng.integers(0, len(d) - bloco, len(d) // bloco + 1)])[:len(d)]
        cnt += d0[idx].mean() >= obs
    return (cnt + 1) / (n + 1)


def holm(ps: list[float]) -> list[float]:
    ordem = sorted(range(len(ps)), key=lambda i: ps[i])
    out, maior = [0.0] * len(ps), 0.0
    for k, i in enumerate(ordem):
        maior = max(maior, min(1.0, ps[i] * (len(ps) - k)))
        out[i] = maior
    return out


def linha(res, cenario, rng, constante=None) -> tuple[dict, np.ndarray]:
    m = lab.metrics(res, INICIO, FIM)
    _, dn = lab.daily(res.t, res.net, INICIO, FIM)
    a = anual(dn)
    m.update(retorno_anual_pct=a * 100, calmar=(a / (m["drawdown_max_pct"] / 100)) if m["drawdown_max_pct"] > 0 else None,
             cenario_custos=cenario, **ruina(dn, rng))
    return m, dn


def rodar() -> dict:
    rng = np.random.default_rng(SEMENTE)
    saida = {"natureza": "EXPLORATÓRIA: período de desenvolvimento já consultado; não é validação",
             "periodo": "2022-01-01 → 2026-12-11", "semente": SEMENTE, "ativos": {}}
    pvals, chaves = [], []
    for ativo in ("BTCUSDT", "ETHUSDT"):
        h1 = lab.load(ativo)
        barras = {tf: (h1 if tf == "1h" else lab.resample(h1, tf)) for tf in ("1h", "4h", "1d")}
        d = barras["1d"]
        bloco = {"controles": {}, "estrategias": {}}
        for cen in ("normal", "elevado"):
            bh, dn_bh = linha(lab.simulate(d, np.ones(len(d.c)), cen), cen, rng)
            bloco["controles"][f"comprar e manter ({cen})"] = bh
        bloco["controles"]["caixa"] = {"retorno_liquido_pct": 0.0, "drawdown_max_pct": 0.0, "operacoes": 0,
                                       "observacao": "sem risco e sem retorno (rendimento do caixa não modelado)"}
        for nome, grupo, fam, tf, p, minimo in ESTRATEGIAS:
            b = barras[tf]
            alvo = lab.signal(fam, b, p)
            for cen in ("normal", "elevado"):
                res = lab.simulate(b, alvo, cen, min_hold=minimo * (24 // lab.TF_HOURS[tf]) if minimo else 0)
                m, dn = linha(res, cen, rng)
                exp = m["exposicao_pct"] / 100
                eq, dn_eq = linha(lab.simulate(d, np.full(len(d.c), exp), cen), cen, rng)
                n = min(len(dn), len(dn_eq))
                m.update(grupo=grupo, tempo_grafico=tf, parametro=str(p),
                         exposicao_equivalente={"retorno_liquido_pct": eq["retorno_liquido_pct"],
                                                "drawdown_max_pct": eq["drawdown_max_pct"], "sharpe": eq["sharpe"]},
                         vs_exposicao_equivalente_pp=m["retorno_liquido_pct"] - eq["retorno_liquido_pct"],
                         vs_comprar_e_manter_pp=m["retorno_liquido_pct"] - bloco["controles"][f"comprar e manter ({cen})"]["retorno_liquido_pct"])
                if cen == "normal":
                    m["p_vs_exposicao_equivalente"] = p_vs(dn[-n:], dn_eq[-n:], rng)
                    pvals.append(m["p_vs_exposicao_equivalente"]); chaves.append((ativo, nome))
                bloco["estrategias"].setdefault(nome, {})[cen] = m
        bloco["estrategias"]["Matemática com IA"] = {
            "situacao": "não avaliável: não existe histórico de decisões de IA (agentes de IA desconectados) e "
                        "reconstruir respostas de IA para o passado seria inventar dados. O modo sombra começa a gerar "
                        "amostra prospectiva a partir da Fase 09."}
        saida["ativos"][ativo] = bloco
    for (ativo, nome), ph in zip(chaves, holm(pvals)):
        saida["ativos"][ativo]["estrategias"][nome]["normal"]["p_holm"] = ph
    saida["aprovadas_p_holm_menor_0_05"] = sum(p < 0.05 for p in holm(pvals))
    saida["testes"] = len(pvals)
    return saida


if __name__ == "__main__":
    r = rodar()
    Path(sys.argv[1]).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=float), "utf-8")
    for ativo, b in r["ativos"].items():
        print(f"== {ativo}  B&H normal {b['controles']['comprar e manter (normal)']['retorno_liquido_pct']:.1f}% "
              f"DD {b['controles']['comprar e manter (normal)']['drawdown_max_pct']:.1f}%")
        for nome, v in b["estrategias"].items():
            if "normal" not in v:
                continue
            m = v["normal"]
            print(f"  {nome:45s} liq {m['retorno_liquido_pct']:8.1f}%  DD {m['drawdown_max_pct']:5.1f}%  "
                  f"Sharpe {m['sharpe'] or 0:5.2f}  exp {m['exposicao_pct']:5.1f}%  vsEq {m['vs_exposicao_equivalente_pp']:7.1f}pp  "
                  f"p_holm {m['p_holm']:.3f}  ops {m['operacoes']}  elevado {v['elevado']['retorno_liquido_pct']:7.1f}%")
    print("aprovadas:", r["aprovadas_p_holm_menor_0_05"], "de", r["testes"])
