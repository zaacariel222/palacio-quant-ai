"""Acompanhamento prospectivo da SMA 20/50 diária em MODO SOMBRA, com o motor oficial de simulação.

- Não interfere nas decisões dos agentes: carteira, banco e motor de risco PRÓPRIOS (SQLite separado); nada é
  replicado nas carteiras das contas nem na do sistema.
- Motor oficial: palacio.simulation.broker.SimulatedBroker + palacio.risk.engine.RiskEngine com os limites oficiais
  (config/risk_limits.yaml) e o mesmo tamanho de ordem do pipeline oficial (caixa × max_position_pct ÷ 2).
- Parâmetros CONGELADOS (PARAMETROS abaixo). Se o código mudar os parâmetros, a execução recusa continuar no mesmo
  banco: uma nova versão exige banco novo (nada é reescrito).
- Não importa nenhum cálculo financeiro do laboratório do Grok (em revisão).
- Registro diário em diario.jsonl: sinais de entrada/saída, preço disponível no momento da decisão, patrimônio,
  custos, resultado líquido, drawdown e comparação com caixa e buy-and-hold (inteiro e com exposição equivalente).
Uso (VPS, diário 00:10 UTC): python -m research.fase10.sombra_sma2050 --pasta /estrategias
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

DIA_MS = 86_400_000
PARAMETROS = {
    "nome": "SMA 20/50 diária (sombra)", "versao": "1.0", "rapida": 20, "lenta": 50, "tf": "1d",
    "ativos": ["BTCUSDT", "ETHUSDT"], "lado": "somente compra; fora = caixa; sem alavancagem",
    "tamanho": "caixa × max_position_pct ÷ 2 (regra do pipeline oficial)", "capital_inicial": "10000",
    "custos": "motor oficial: taxa 0,10% e derrapagem 0,05% por lado",
    "sinal": "comprado se SMA20 > SMA50 nos fechamentos diários já encerrados; senão, sem posição",
}
VERSAO = hashlib.sha256(json.dumps(PARAMETROS, sort_keys=True).encode()).hexdigest()[:12]


def sinal(fechamentos: list[float]) -> str | None:
    if len(fechamentos) < PARAMETROS["lenta"]:
        return None
    r = sum(fechamentos[-PARAMETROS["rapida"]:]) / PARAMETROS["rapida"]
    l = sum(fechamentos[-PARAMETROS["lenta"]:]) / PARAMETROS["lenta"]
    return "comprado" if r > l else "fora"


def _http_json(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "palacio-sombra/1.0"}), timeout=20) as r:
        return json.loads(r.read())


def candles_diarios(simbolo: str, agora_ms: int) -> list[list]:
    """Só candles diários já fechados (open_time + 1 dia <= agora)."""
    k = _http_json(f"https://data-api.binance.vision/api/v3/klines?symbol={simbolo}&interval=1d&limit=120")
    return [c for c in k if int(c[0]) + DIA_MS <= agora_ms]


def preco_agora(simbolo: str) -> Decimal:
    return Decimal(_http_json(f"https://data-api.binance.vision/api/v3/ticker/price?symbol={simbolo}")["price"])


def executar(pasta: Path, agora: datetime, candles_fn=candles_diarios, preco_fn=preco_agora, limites=None) -> dict:
    from palacio.risk.engine import RiskEngine
    from palacio.risk.limits import load_limits
    from palacio.schemas import Action, Decision, Evidence, Kind, Quote
    from palacio.simulation.broker import SimulatedBroker
    from palacio.store import Store

    pasta.mkdir(parents=True, exist_ok=True)
    store = Store(pasta / f"sma2050_v{PARAMETROS['versao']}.db")
    gravada = store.get("versao_parametros")
    if gravada is None:
        store.put("versao_parametros", VERSAO)
        store.put("parametros", PARAMETROS)
        store.put("inicio_utc", agora.isoformat())
    elif gravada != VERSAO:
        raise SystemExit(f"parâmetros congelados ({gravada}) diferem do código ({VERSAO}): crie nova versão e banco")
    dia = agora.date().isoformat()
    if store.get("ultimo_dia") == dia:
        return {"dia": dia, "situacao": "já registrado hoje"}
    limites = limites or load_limits(Path(os.environ.get("PALACIO_CONFIG_DIR", "config")) / "risk_limits.yaml")
    broker = SimulatedBroker(RiskEngine(limites), Decimal(PARAMETROS["capital_inicial"]), store=store)
    agora_ms = int(agora.timestamp() * 1000)
    precos, sinais, ordens, bh = {}, {}, [], store.get("buy_and_hold") or {}
    for s in PARAMETROS["ativos"]:
        ks = candles_fn(s, agora_ms)
        fech = [float(c[4]) for c in ks]
        precos[s] = preco_fn(s)
        sinais[s] = {"sinal": sinal(fech), "ultimo_candle_fechado": int(ks[-1][0]) if ks else None,
                     "fechamento": fech[-1] if fech else None, "preco_decisao": str(precos[s])}
        bh.setdefault(s, str(precos[s]))  # preço de entrada do buy-and-hold de referência (primeiro dia)
        if len(fech) >= 15:
            trs = [(float(c[2]) - float(c[3])) / float(c[4]) * 100 for c in ks[-14:]]
            vol = Decimal(str(round(sum(trs) / len(trs), 4)))
        else:
            vol = None
        sinais[s]["volatilidade_pct"] = str(vol) if vol is not None else None
        quotes = {x: Quote(symbol=x, price=precos.get(x) or preco_fn(x), volatility_pct=vol if x == s else None,
                           observed_at=agora, source="data-api.binance.vision") for x in {s, *broker.snapshot().positions}}
        held = broker.snapshot().positions.get(s)
        acao = None
        if sinais[s]["sinal"] == "comprado" and not held:
            qty = (broker.snapshot().cash * broker.max_position_fraction / 2 / precos[s]).quantize(Decimal("0.000001"))
            acao = (Action.BUY, qty) if qty > 0 else None
        elif sinais[s]["sinal"] == "fora" and held:
            acao = (Action.CLOSE, held)
        if acao:
            d = Decision(action=acao[0], symbol=s, quantity=acao[1], price=precos[s],
                         rationale=f"SMA 20/50 sombra v{PARAMETROS['versao']}: {sinais[s]['sinal']}",
                         evidence=(Evidence(statement=f"SMA20/50 em {dia}", source="data-api.binance.vision",
                                            observed_at=agora, kind=Kind.FACT),),
                         created_at=agora, valid_until=agora + timedelta(minutes=3),
                         dedupe_key=f"sma2050:{s}:{dia}:{acao[0]}")
            res, fill = broker.execute(d, quotes, agora, origin="sombra_sma2050")
            ordens.append({"ativo": s, "acao": str(acao[0]), "quantidade": str(acao[1]), "aprovada": res.approved,
                           "motivos": list(res.reasons), "preco_execucao": str(fill.price) if fill else None,
                           "taxa": str(fill.fee) if fill else None})
    store.put("buy_and_hold", bh)
    p = broker.snapshot()
    equity = p.cash + sum(q * precos[x] for x, q in p.positions.items())
    pico = max(Decimal(store.get("pico") or equity), equity)
    store.put("pico", str(pico))
    capital = Decimal(PARAMETROS["capital_inicial"])
    custos = sum(f.fee for f in broker.fills)
    exposicao_media = Decimal("0.05")  # tamanho da ordem: 10% ÷ 2 do caixa por ativo (regra do pipeline oficial)
    bh_ret = {s: float(precos[s] / Decimal(bh[s]) - 1) for s in PARAMETROS["ativos"]}
    linha = {
        "dia": dia, "registrado_utc": agora.isoformat(), "versao": PARAMETROS["versao"], "versao_hash": VERSAO,
        "sinais": sinais, "ordens": ordens, "caixa": str(p.cash), "posicoes": {k: str(v) for k, v in p.positions.items()},
        "patrimonio": str(equity), "resultado_liquido": str(equity - capital),
        "resultado_liquido_pct": round(float(equity / capital - 1) * 100, 4),
        "custos_acumulados": str(custos), "drawdown_pct": round(float((pico - equity) / pico) * 100, 4),
        "comparacao": {
            "caixa_pct": 0.0,
            "buy_and_hold_100pct_pct": {s: round(r * 100, 4) for s, r in bh_ret.items()},
            "buy_and_hold_exposicao_equivalente_pct": round(
                sum(bh_ret.values()) / len(bh_ret) * float(exposicao_media) * len(bh_ret) * 100, 4),
        },
        "aviso": "modo sombra; acompanhamento prospectivo; não é recomendação nem prova de rentabilidade",
    }
    with open(pasta / "diario.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False, sort_keys=True) + "\n")
    store.log("diario_sma2050", linha)
    store.put("ultimo_dia", dia)
    return linha


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default="/estrategias")
    a = ap.parse_args()
    print(json.dumps(executar(Path(a.pasta), datetime.now(timezone.utc)), ensure_ascii=False))
