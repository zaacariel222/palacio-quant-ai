"""Fase 24 — Central de Rentabilidade: acompanhamento do teste prospectivo de 30 dias.

Regras em docs/fase-24/PRE_REGISTRO.md. Tudo lido do próprio servidor (curva de patrimônio gravada, execuções,
reuniões, candles e contas da Testnet); nada é estimado nem digitado. Antes do dia 30 não há conclusão:
os critérios aparecem "em observação" com o progresso medido.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

INICIO = datetime(2026, 12, 16, tzinfo=timezone.utc)
DIAS = 30
from palacio.custos import CUSTO_LADO  # noqa: E402  (Fase 24-J: taxa 0,10% + derrapagem 0,05%, premissa única)
OPERACOES_MINIMAS = 20
ATIVOS = ("BTCUSDT", "ETHUSDT")


def _preco_no_inicio(db, simbolo: str, inicio: datetime) -> float | None:
    """Abertura do candle de 1 h que começa no início da janela (= fechamento diário anterior)."""
    ms = int(inicio.timestamp() * 1000)
    try:
        r = db.execute("SELECT open FROM candles WHERE symbol=? AND interval='1h' AND open_time=?", (simbolo, ms))
    except Exception:
        return None
    return float(r[0][0]) if r else None


def _drawdown(curva: list[float]) -> float:
    pico, pior = curva[0], 0.0
    for v in curva:
        pico = max(pico, v)
        pior = min(pior, v / pico - 1)
    return pior


def _testnet(svc, inicio: datetime, marcas: dict) -> dict:
    t = getattr(svc, "testnet", None)
    if t is None or not getattr(t, "disponivel", False):
        return {"situacao": "indisponível neste servidor"}
    contas = [c for c in t.todas() if c.conectada and c.automatico]
    patrimonio = capital = 0.0
    ordens = reconciliadas = paradas = 0
    for c in contas:
        p = c.carteira()
        patrimonio += float(p.cash) + sum(float(q) * float(marcas.get(s, 0)) for s, q in p.positions.items())
        capital += float(c.capital())
        ordens += sum(1 for o in c.ordens(500) if str(o.get("criada_em", "")) >= inicio.isoformat())
        reconciliadas += bool((c.store.get("reconciliacao") or {}).get("ok"))
        paradas += bool(c.parada)
    return {"contas_automaticas": len(contas), "patrimonio": round(patrimonio, 4), "capital_alocado": capital,
            "resultado_vs_capital_pct": round((patrimonio / capital - 1) * 100, 4) if capital else None,
            "ordens_na_janela": ordens, "reconciliacao_ok": reconciliadas, "paradas": paradas,
            "dinheiro_real": False, "saque": "bloqueado",
            "evidencia": "contas da Testnet (identificadores não expostos)"}


def prospectivo(svc, now: datetime | None = None, inicio: datetime = INICIO) -> dict:
    now = now or datetime.now(timezone.utc)
    fim = inicio + timedelta(days=DIAS)
    db = svc.store.db
    dias = max(0.0, (min(now, fim) - inicio).total_seconds() / 86400)
    situacao = ("aguardando o início" if now < inicio else
                f"em andamento: dia {int(dias) + 1} de {DIAS} — sem conclusão antes do dia {DIAS}" if now < fim else
                "janela completa — aguardando a avaliação final (Fase 25)")

    w = svc.wallet()
    atual = float(w["equity"])
    pontos = sorted((datetime.fromisoformat(e["at"]), float(e["equity"])) for e in svc.store.events("equity", 20000))
    antes = [v for t, v in pontos if t <= inicio]
    base = antes[-1] if antes else float(w["initial_balance"])
    curva = [base] + [v for t, v in pontos if inicio < t <= now] + ([atual] if now >= inicio else [])
    desde = inicio.isoformat()
    fills = db.execute("SELECT side FROM fills WHERE created_at >= ?", (desde,))
    completas = sum(1 for (lado,) in fills if str(lado).upper() in ("SELL", "CLOSE"))
    reunioes = db.execute("SELECT COUNT(*) FROM audit WHERE event='meeting' AND created_at >= ?", (desde,))[0][0]
    # uma reunião por ativo no início de cada hora, inclusive a hora corrente (a das 00:00 já conta)
    horas = 0 if now < inicio else min(int((now - inicio).total_seconds() // 3600) + 1, DIAS * 24)
    esperadas = horas * len(ATIVOS)

    marcas = {s: float(v) for s, v in (svc.store.get("marks", {}) or {}).items()}
    p0 = {s: _preco_no_inicio(db, s, inicio) for s in ATIVOS}
    if now >= inicio and all(p0.values()) and all(marcas.get(s) for s in ATIVOS):
        bruto = sum(marcas[s] / p0[s] for s in ATIVOS) / len(ATIVOS)
        bh = {"retorno_pct": round((bruto * (1 - CUSTO_LADO) ** 2 - 1) * 100, 4),
              "preco_inicial": p0, "preco_atual": {s: marcas[s] for s in ATIVOS}}
    else:
        bh = {"retorno_pct": None, "motivo": "preço de início ainda não disponível"}

    retorno = round((atual / base - 1) * 100, 4) if now >= inicio and base else None
    return {
        "protocolo": {"inicio": inicio.isoformat(), "avaliacao_final_nao_antes_de": fim.isoformat(),
                      "documento": "docs/fase-24/PRE_REGISTRO.md", "situacao": situacao,
                      "dias_decorridos": round(dias, 2)},
        "oficial": {"patrimonio_inicial": base, "patrimonio": atual, "retorno_pct": retorno,
                    "drawdown_max_pct": round(_drawdown(curva) * 100, 4) if now >= inicio else None,
                    "operacoes_completas": completas, "execucoes": len(fills),
                    "evidencia": "curva de patrimônio gravada e tabela de execuções (simulação)"},
        "referencias": {"caixa_pct": 0.0, "comprar_manter_50_50": bh,
                        "evidencia": "candles de 1 h gravados (início) e últimas cotações; custo 0,15% por lado"},
        "testnet": _testnet(svc, inicio, marcas),
        "tecnico": {"reunioes": reunioes, "reunioes_esperadas": esperadas,
                    "cobertura_pct": round(reunioes / esperadas * 100, 1) if esperadas else None},
        "criterios": [
            {"id": "F1", "texto": f"≥ {DIAS} dias e ≥ {OPERACOES_MINIMAS} operações completas",
             "progresso": f"{dias:.1f}/{DIAS} dias · {completas}/{OPERACOES_MINIMAS} operações"},
            {"id": "F2", "texto": "retorno acima do caixa e do comprar-e-manter 50/50"},
            {"id": "F3", "texto": "excesso significativo (bootstrap, p < 0,05) — só na avaliação final"},
            {"id": "F4", "texto": "drawdown ≤ 10% e menor que o do comprar-e-manter"},
            {"id": "F5", "texto": "Testnet coerente com a simulação"},
            {"id": "F6", "texto": "nenhuma violação de limite de risco"},
        ],
        "veredito": "sem conclusão antes do fim da janela; nada aqui é promessa de rentabilidade",
        "dinheiro_real": False,
    }
