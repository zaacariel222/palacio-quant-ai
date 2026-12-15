"""Fase 11 — carteiras virtuais comparativas, prospectivas, em MODO SOMBRA (nunca decidem nada oficial).

Mesmo capital inicial (10 000), mesmo motor de simulação e de risco OFICIAIS (SimulatedBroker + RiskEngine com
config/risk_limits.yaml), mesmo tamanho de ordem do pipeline (caixa × max_position_pct ÷ 2), mesmos custos.
Cada carteira tem banco próprio; nada é replicado nas carteiras das contas nem na do sistema.

  1. sistema_atual      — carteira oficial do sistema (lida do banco, somente leitura).
  2. sistema_com_ia     — não simulada: só existe quando a IA paga for autorizada (aí a oficial passa a ser ela).
  3. sma_20_50          — research/fase10/sombra_sma2050 (diária, já em andamento; lida do diário dela).
  4. adaptativa_grok    — seletor adaptativo do Grok com parâmetros congelados (diária, aqui).
  5. comprar_e_manter   — referência: preço de entrada no 1º dia, com exposição total e equivalente (5%/ativo).
  6. caixa              — referência: 0%.
  + regras_sem_ia       — o MESMO conselho oficial decidindo pelas regras determinísticas do pipeline
                          (TREND + objeções de todos os agentes + SENTINEL), aplicado às reuniões já gravadas,
                          sem IA generativa. É o "sistema sem IA" que de fato opera; o oficial hoje só faz WAIT.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from estrategias import adaptativa  # noqa: E402

H_MS, DIA_MS = 3_600_000, 86_400_000
ATIVOS = ("BTCUSDT", "ETHUSDT")
CAPITAL = Decimal("10000")
ADAPTATIVA = {"nome": "adaptativa_grok", "versao": "1.0", "janela": 20, "vol_max": 0.02, "tendencia_min": 0.001,
              "tf": "1d", "ativos": list(ATIVOS), "origem": "research/grok/phase09/adaptive.py (4dbd855)"}
REGRAS = {"nome": "regras_sem_ia", "versao": "1.0", "regra": "pipeline.decide com rules_fallback (TREND; objeções de "
          "todos os relatórios; SENTINEL); travas oficiais", "ativos": list(ATIVOS)}


def _hash(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:12]


def _http_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "palacio-pesquisa/1.0"}), timeout=20) as r:
        return json.loads(r.read())


def klines(simbolo, intervalo, fim_ms, limite=1000):
    return _http_json(f"https://data-api.binance.vision/api/v3/klines?symbol={simbolo}&interval={intervalo}"
                      f"&limit={limite}&endTime={fim_ms - 1}")


class Carteira:
    """Carteira sombra com o motor oficial. Parâmetros congelados: hash diferente recusa o mesmo banco."""

    def __init__(self, pasta: Path, params: dict, limites=None):
        from palacio.risk.engine import RiskEngine
        from palacio.risk.limits import load_limits
        from palacio.simulation.broker import SimulatedBroker
        from palacio.store import Store
        pasta.mkdir(parents=True, exist_ok=True)
        self.params, self.versao = params, _hash(params)
        self.store = Store(pasta / f"{params['nome']}_v{params['versao']}.db")
        gravada = self.store.get("versao_parametros")
        if gravada is None:
            self.store.put("versao_parametros", self.versao)
            self.store.put("parametros", params)
        elif gravada != self.versao:
            raise SystemExit(f"{params['nome']}: parâmetros congelados ({gravada}) diferem do código ({self.versao})")
        limites = limites or load_limits(Path(os.environ.get("PALACIO_CONFIG_DIR", "config")) / "risk_limits.yaml")
        self.broker = SimulatedBroker(RiskEngine(limites), CAPITAL, store=self.store)

    def operar(self, acao: str, simbolo: str, preco: Decimal, vol: Decimal | None, agora: datetime, chave: str, motivo: str):
        from palacio.schemas import Action, Decision, Evidence, Kind, Quote
        p = self.broker.snapshot()
        held = p.positions.get(simbolo)
        if acao == "BUY" and not held:
            qty = (p.cash * self.broker.max_position_fraction / 2 / preco).quantize(Decimal("0.000001"), ROUND_DOWN)
            if qty <= 0:
                return None
            a = (Action.BUY, qty)
        elif acao == "CLOSE" and held:
            a = (Action.CLOSE, held)
        else:
            return None
        quotes = {x: Quote(symbol=x, price=preco if x == simbolo else Decimal(self.store.get("marks", {}).get(x, str(preco))),
                           volatility_pct=vol if x == simbolo else None, observed_at=agora,
                           source="data-api.binance.vision") for x in {simbolo, *p.positions}}
        d = Decision(action=a[0], symbol=simbolo, quantity=a[1], price=preco, rationale=motivo[:480],
                     evidence=(Evidence(statement=motivo[:200], source="data-api.binance.vision", observed_at=agora,
                                        kind=Kind.FACT),),
                     created_at=agora, valid_until=agora + timedelta(minutes=3), dedupe_key=chave)
        res, fill = self.broker.execute(d, quotes, agora, origin=self.params["nome"])
        return {"ativo": simbolo, "acao": str(a[0]), "quantidade": str(a[1]), "aprovada": res.approved,
                "motivos": list(res.reasons), "preco": str(fill.price) if fill else None, "taxa": str(fill.fee) if fill else None}

    def marcar(self, precos: dict, quando: str) -> dict:
        marks = {**self.store.get("marks", {}), **{k: str(v) for k, v in precos.items()}}
        self.store.put("marks", marks)
        p = self.broker.snapshot()
        equity = p.cash + sum(q * Decimal(marks[x]) for x, q in p.positions.items())
        pico = max(Decimal(self.store.get("pico") or equity), equity)
        self.store.put("pico", str(pico))
        custos = sum((f.fee + f.slippage for f in self.broker.fills), Decimal(0))
        linha = {"quando": quando, "patrimonio": str(equity), "caixa": str(p.cash),
                 "posicoes": {k: str(v) for k, v in p.positions.items()},
                 "resultado_liquido_pct": round(float(equity / CAPITAL - 1) * 100, 4),
                 "drawdown_pct": round(float((pico - equity) / pico) * 100, 4) if pico else 0.0,
                 "exposicao_pct": round(float((equity - p.cash) / equity) * 100, 4) if equity else 0.0,
                 "custos": str(custos), "operacoes": len(self.broker.fills), "versao": self.versao}
        self.store.log("diario", linha)
        return linha


def _vol(ks) -> Decimal | None:
    if len(ks) < 14:
        return None
    trs = [(float(c[2]) - float(c[3])) / float(c[4]) * 100 for c in ks[-14:]]
    return Decimal(str(round(sum(trs) / len(trs), 4)))


def decisao_por_regras(relatorios: dict, held: bool) -> tuple[str, str]:
    """Cópia fiel do caminho rules_fallback de Pipeline.decide + travas oficiais (BUY com posição → HOLD,
    SELL sem posição → WAIT, BUY exige SENTINEL sem objeções)."""
    trend = relatorios.get("TREND") or {}
    if trend.get("status") != "ok":
        return "WAIT", "TREND indisponível"
    sinal = trend.get("signal")
    objecoes = [o for r in relatorios.values() for o in (r.get("objections") or [])]
    if held and sinal == "SELL":
        return "CLOSE", f"TREND SELL com posição ({trend.get('summary')})"
    if not held and sinal == "BUY" and not objecoes:
        if (relatorios.get("SENTINEL") or {}).get("objections"):
            return "WAIT", "SENTINEL bloqueou"
        return "BUY", f"TREND BUY sem objeções ({trend.get('summary')})"
    if not held and sinal == "BUY":
        return "WAIT", f"TREND BUY com {len(objecoes)} objeção(ões): " + "; ".join(objecoes)[:300]
    return ("HOLD" if held else "WAIT"), f"TREND {sinal}"


def rodar_regras(pasta: Path, reunioes: list[tuple[int, dict]], klines_fn=klines) -> dict:
    """Aplica a regra a cada reunião gravada ainda não processada, na ordem. Preço = fechamento do candle de 1 h
    que motivou a reunião (o mesmo disponível ao conselho); volatilidade = média de 14 amplitudes até ele."""
    c = Carteira(pasta, REGRAS)
    ultimo = int(c.store.get("ultima_reuniao") or 0)
    novas = [(i, m) for i, m in reunioes if i > ultimo and m.get("symbol") in ATIVOS and m.get("interval") == "1h"]
    cache, ops = {}, []
    for i, m in novas:
        hora = datetime.fromisoformat(m["at"])
        s, hora_ms = m["symbol"], int(hora.timestamp() * 1000)
        if (s, hora_ms // DIA_MS) not in cache:
            cache[(s, hora_ms // DIA_MS)] = klines_fn(s, "1h", hora_ms + DIA_MS)
        ks = [k for k in cache[(s, hora_ms // DIA_MS)] if int(k[0]) + H_MS <= hora_ms]
        if not ks:
            continue
        rel = {r["agent"]: r for r in m.get("reports", [])}
        held = bool(c.broker.snapshot().positions.get(s))
        acao, motivo = decisao_por_regras(rel, held)
        preco = Decimal(str(ks[-1][4]))
        if acao in ("BUY", "CLOSE"):
            op = c.operar(acao, s, preco, _vol(ks), hora, f"regras:{i}:{acao}", f"regras sem IA: {motivo}")
            if op:
                ops.append({**op, "reuniao": i, "hora": m["at"]})
        c.marcar({s: preco}, m["at"])
        c.store.put("ultima_reuniao", i)
    return {"processadas": len(novas), "operacoes": ops, "ultima_reuniao": int(c.store.get("ultima_reuniao") or 0)}


def rodar_adaptativa(pasta: Path, agora: datetime, klines_fn=klines) -> dict:
    import numpy as np
    c = Carteira(pasta, ADAPTATIVA)
    dia = agora.date().isoformat()
    if c.store.get("ultimo_dia") == dia:
        return {"dia": dia, "situacao": "já registrado hoje"}
    agora_ms = int(agora.timestamp() * 1000)
    f = adaptativa(ADAPTATIVA["janela"], ADAPTATIVA["vol_max"], ADAPTATIVA["tendencia_min"])
    precos, sinais, ops = {}, {}, []
    for s in ATIVOS:
        ks = [k for k in klines_fn(s, "1d", agora_ms, 120) if int(k[0]) + DIA_MS <= agora_ms]
        fech = np.array([float(k[4]) for k in ks])
        pos = f(fech)[-1] if len(fech) > ADAPTATIVA["janela"] else 0.0
        precos[s] = Decimal(str(ks[-1][4]))
        sinais[s] = {"sinal": "comprado" if pos else "fora", "ultimo_candle": int(ks[-1][0]), "preco": str(precos[s])}
        acao = "BUY" if pos else "CLOSE"
        op = c.operar(acao, s, precos[s], _vol(ks), agora, f"adaptativa:{s}:{dia}:{acao}", f"adaptativa {sinais[s]['sinal']}")
        if op:
            ops.append(op)
    linha = {**c.marcar(precos, agora.isoformat()), "dia": dia, "sinais": sinais, "ordens": ops}
    c.store.put("ultimo_dia", dia)
    return linha


def ler_reunioes(desde_id: int = 0) -> list[tuple[int, dict]]:
    import psycopg
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.read_only = True
        return [(i, p if isinstance(p, dict) else json.loads(p)) for i, p in conn.execute(
            "SELECT id, payload FROM audit WHERE event='meeting' AND id > %s ORDER BY id", (desde_id,)).fetchall()]


def ler_sistema() -> list[dict]:
    import psycopg
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.read_only = True
        return [p if isinstance(p, dict) else json.loads(p) for (p,) in conn.execute(
            "SELECT payload FROM audit WHERE event='equity' ORDER BY id").fetchall()]


def ultimo_fechamento(velas, agora_ms):
    """Usa somente o último dia UTC completo. Recusa série atrasada."""
    esperado = agora_ms // 86_400_000 * 86_400_000 - 1
    for vela in reversed(velas):
        if int(vela[6]) == esperado:
            preco = Decimal(str(vela[4]))
            if preco.is_finite() and preco > 0:
                return preco
    raise ValueError("Sem fechamento diário válido para a referência")


def referencia_compra(entrada, atuais, fracao):
    """Compra no início, em partes iguais, e marca a mercado sem venda fictícia."""
    capital = Decimal("10000")
    verba = capital * Decimal(str(fracao))
    por_ativo = verba / len(ATIVOS)
    valor = capital - verba
    custos = Decimal(0)
    for ativo in ATIVOS:
        inicial = Decimal(str(entrada[ativo]))
        atual = Decimal(str(atuais[ativo]))
        if not all(p.is_finite() and p > 0 for p in (inicial, atual)):
            raise ValueError("Preço inválido na referência")
        execucao = inicial * Decimal("1.0005")
        quantidade = por_ativo / (execucao * Decimal("1.001"))
        custos += por_ativo - quantidade * inicial
        valor += quantidade * atual
    return valor, (valor / capital - 1) * 100, custos


def comparacao(pasta: Path, agora: datetime, sistema: list[dict], precos_hoje: dict) -> Path:
    """Relatório diário: referências com entrada persistida e marcação a mercado."""
    from palacio.store import Store
    linhas = {}
    for nome, arq in (("regras_sem_ia", f"regras_sem_ia_v{REGRAS['versao']}.db"),
                      ("adaptativa_grok", f"adaptativa_grok_v{ADAPTATIVA['versao']}.db"),
                      ("sma_20_50", "sma2050_v1.0.db")):
        if (pasta / arq).exists():
            st = Store(pasta / arq)
            ev = st.events("diario", 1) or st.events("diario_sma2050", 1)
            if ev:
                linhas[nome] = ev[0]
    ref = Store(pasta / "referencias.db")
    entrada = ref.get("entrada") or {s: str(precos_hoje[s]) for s in ATIVOS}
    ref.put("entrada", entrada)
    ref.put("inicio", ref.get("inicio") or agora.isoformat())
    referencias = [referencia_compra(entrada, precos_hoje, f) for f in (1, 0.1)]
    sis = sistema[-1] if sistema else None
    out = [f"# Carteiras comparativas — {agora.date().isoformat()}", "",
           f"Referências desde {ref.get('inicio')[:10]}; capital 10 000 cada; motor oficial; modo sombra.", "",
           "| Carteira | Patrimônio | Resultado líquido | Drawdown | Exposição | Custos | Operações |", "|---|---|---|---|---|---|---|"]
    if sis and sis.get("equity") is not None:
        eq = float(sis["equity"])
        out.append(f"| 1. Sistema atual (oficial) | {eq:,.2f} | {(eq / 10000 - 1) * 100:+.4f}% | — | — | — | — |")
    else:
        out.append("| 1. Sistema atual (oficial) | indisponível | — | — | — | — | — |")
    out.append("| 2. Sistema com IA | não simulada | aguardando autorização da IA paga | | | | |")
    for nome, rot in (("sma_20_50", "3. SMA 20/50"), ("adaptativa_grok", "4. Adaptativa (Grok)"), ("regras_sem_ia", "+ Regras sem IA")):
        l = linhas.get(nome)
        if not l:
            out.append(f"| {rot} | sem registro ainda | | | | | |")
            continue
        out.append(f"| {rot} | {float(l['patrimonio']):,.2f} | {l['resultado_liquido_pct']:+.4f}% | {l['drawdown_pct']:.4f}% | "
                   f"{l.get('exposicao_pct', '—')} | {l.get('custos_acumulados', l.get('custos'))} | {l.get('operacoes', len(l.get('ordens', [])))} |")
    for nome, (valor, resultado, custos) in zip(("5. Comprar e manter (100% inicial)",
                                                   "5b. Comprar e manter (5% inicial por ativo)"), referencias):
        out.append(f"| {nome} | {valor:,.2f} | {resultado:+.4f}% | — | — | {custos:.4f} | {len(ATIVOS)} compras |")
    out += ["| 6. Caixa | 10,000.00 | +0.0000% | 0% | 0% | 0 | 0 |", "",
            "Referências marcadas a mercado com taxa de 0,10% e derrapagem de 0,05% na compra. "
            "Sem venda ou custo de saída. As carteiras podem ter datas de início diferentes.", "",
            "Período ainda curto: nenhuma diferença aqui é estatisticamente significativa. Nenhuma estratégia é promovida."]
    destino = pasta / "comparacao"
    destino.mkdir(exist_ok=True)
    arq = destino / f"{agora.date().isoformat()}.md"
    arq.write_text("\n".join(out) + "\n", encoding="utf-8")
    return arq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", type=Path, default=Path("/estrategias"))
    a = ap.parse_args()
    agora = datetime.now(timezone.utc)
    print(json.dumps({"regras": rodar_regras(a.pasta, ler_reunioes()), "adaptativa": rodar_adaptativa(a.pasta, agora)},
                     ensure_ascii=False, default=str))
    precos = {s: ultimo_fechamento(klines(s, "1d", int(agora.timestamp() * 1000), 2), int(agora.timestamp() * 1000)) for s in ATIVOS}
    print(comparacao(a.pasta, agora, ler_sistema(), precos))


if __name__ == "__main__":
    main()
