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
import statistics
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from estrategias import adaptativa, sma  # noqa: E402

H_MS, DIA_MS = 3_600_000, 86_400_000
ATIVOS = ("BTCUSDT", "ETHUSDT")
CAPITAL = Decimal("10000")
ADAPTATIVA = {"nome": "adaptativa_grok", "versao": "1.0", "janela": 20, "vol_max": 0.02, "tendencia_min": 0.001,
              "tf": "1d", "ativos": list(ATIVOS), "origem": "research/grok/phase09/adaptive.py (4dbd855)"}
# Fase 12: SMA 10/30 diária em sombra. Candidata histórica em ETH e SOL (laboratório, Holm); NUNCA promovida.
SMA1030 = {"nome": "sma_10_30", "versao": "1.0", "rapida": 10, "lenta": 30, "tf": "1d", "ativos": list(ATIVOS),
           "origem": "laboratório Fase 11: candidata em ETH e SOL; aqui nos mesmos ativos do campeonato"}
SMA1030_ES = {"nome": "sma_10_30_eth_sol", "versao": "1.0", "rapida": 10, "lenta": 30, "tf": "1d",
              "ativos": ["ETHUSDT", "SOLUSDT"], "origem": "laboratório Fase 11: p_holm 0,0315 (ETH) e 0,0392 (SOL)"}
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


def _rodar_diaria(pasta: Path, agora: datetime, params: dict, f, minimo: int, klines_fn=klines) -> dict:
    """Uma decisão por dia, no último candle diário FECHADO; posição 1 = comprar (se fora), 0 = zerar."""
    import numpy as np
    c = Carteira(pasta, params)
    dia = agora.date().isoformat()
    if c.store.get("ultimo_dia") == dia:
        return {"dia": dia, "situacao": "já registrado hoje"}
    agora_ms = int(agora.timestamp() * 1000)
    precos, sinais, ops = {}, {}, []
    for s in params["ativos"]:
        ks = [k for k in klines_fn(s, "1d", agora_ms, 120) if int(k[0]) + DIA_MS <= agora_ms]
        fech = np.array([float(k[4]) for k in ks])
        pos = f(fech)[-1] if len(fech) > minimo else 0.0
        precos[s] = Decimal(str(ks[-1][4]))
        sinais[s] = {"sinal": "comprado" if pos else "fora", "ultimo_candle": int(ks[-1][0]), "preco": str(precos[s])}
        acao = "BUY" if pos else "CLOSE"
        prefixo = "adaptativa" if params is ADAPTATIVA else params["nome"]   # chave antiga preservada
        op = c.operar(acao, s, precos[s], _vol(ks), agora, f"{prefixo}:{s}:{dia}:{acao}",
                      f"{'adaptativa' if params is ADAPTATIVA else params['nome']} {sinais[s]['sinal']}")
        if op:
            ops.append(op)
    linha = {**c.marcar(precos, agora.isoformat()), "dia": dia, "sinais": sinais, "ordens": ops}
    c.store.put("ultimo_dia", dia)
    return linha


def rodar_adaptativa(pasta: Path, agora: datetime, klines_fn=klines) -> dict:
    f = adaptativa(ADAPTATIVA["janela"], ADAPTATIVA["vol_max"], ADAPTATIVA["tendencia_min"])
    return _rodar_diaria(pasta, agora, ADAPTATIVA, f, ADAPTATIVA["janela"], klines_fn)


def rodar_sma1030(pasta: Path, agora: datetime, klines_fn=klines) -> dict:
    return {p["nome"]: _rodar_diaria(pasta, agora, p, sma(p["rapida"], p["lenta"]), p["lenta"], klines_fn)
            for p in (SMA1030, SMA1030_ES)}


def metricas(store) -> dict:
    """Fase 12: métricas do campeonato a partir do diário e das ordens da própria carteira."""
    import math
    diario = list(reversed(store.events("diario", None)))
    por_dia: dict[str, float] = {}
    for d in diario:
        por_dia[d["quando"][:10]] = float(d["patrimonio"])
    serie = [float(CAPITAL)] + list(por_dia.values())
    r = [b / a - 1 for a, b in zip(serie, serie[1:]) if a]
    fechadas = [float(x[0]) for x in store.db.execute("SELECT realized_pnl FROM fills WHERE realized_pnl IS NOT NULL")]
    ganhos, perdas = [x for x in fechadas if x > 0], [-x for x in fechadas if x < 0]
    dp = statistics.pstdev(r) if len(r) > 1 else 0.0
    neg = [x for x in r if x < 0]
    dd_neg = math.sqrt(sum(x * x for x in neg) / len(r)) if r and neg else 0.0
    media = sum(r) / len(r) if r else 0.0
    # Tempo de recuperação: maior número de dias abaixo do pico anterior.
    pico, abaixo, pior = serie[0], 0, 0
    for v in serie:
        if v >= pico:
            pico, abaixo = v, 0
        else:
            abaixo += 1
            pior = max(pior, abaixo)
    hoje = r[-1] * 100 if r else 0.0
    return {"dias": len(r), "resultado_dia_pct": round(hoje, 4),
            "resultado_acumulado_pct": round((serie[-1] / serie[0] - 1) * 100, 4),
            "operacoes_fechadas": len(fechadas),
            "taxa_de_acerto": round(len(ganhos) / len(fechadas), 4) if fechadas else None,
            "profit_factor": round(sum(ganhos) / sum(perdas), 4) if perdas else (None if not ganhos else "∞"),
            "expectativa_por_operacao": round(sum(fechadas) / len(fechadas), 4) if fechadas else None,
            "sharpe_anual": round(media / dp * math.sqrt(365), 3) if dp else None,
            "sortino_anual": round(media / dd_neg * math.sqrt(365), 3) if dd_neg else None,
            "dias_maximos_abaixo_do_pico": pior}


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


def ler_custo_ia() -> dict:
    """Custo REAL das chamadas de IA do sistema (tabela ai_calls), somente leitura."""
    import psycopg
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.read_only = True
        n, custo, primeira = conn.execute("SELECT COUNT(*), COALESCE(SUM(cost_usd),0), MIN(at) FROM ai_calls").fetchone()
    return {"chamadas": int(n), "custo_usd": float(custo), "desde": primeira}


def comparacao(pasta: Path, agora: datetime, sistema: list[dict], precos_hoje: dict, custo_ia: dict | None = None) -> Path:
    """Relatório diário: referências com entrada persistida e marcação a mercado."""
    from palacio.store import Store
    linhas = {}
    mets = {}
    for nome, arq in (("regras_sem_ia", f"regras_sem_ia_v{REGRAS['versao']}.db"),
                      ("adaptativa_grok", f"adaptativa_grok_v{ADAPTATIVA['versao']}.db"),
                      ("sma_20_50", "sma2050_v1.0.db"),
                      ("sma_10_30", f"sma_10_30_v{SMA1030['versao']}.db"),
                      ("sma_10_30_eth_sol", f"sma_10_30_eth_sol_v{SMA1030_ES['versao']}.db")):
        if (pasta / arq).exists():
            st = Store(pasta / arq)
            ev = st.events("diario", 1) or st.events("diario_sma2050", 1)
            if ev:
                linhas[nome] = ev[0]
                if st.events("diario", 1):
                    mets[nome] = metricas(st)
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
    if custo_ia and custo_ia.get("chamadas") and sis and sis.get("equity") is not None:
        liq = float(sis["equity"]) - custo_ia["custo_usd"]          # US$ ≈ USDT: custo da IA sai do resultado
        out.append(f"| 2. Sistema com IA, líquido do custo de IA | {liq:,.2f} | {(liq / 10000 - 1) * 100:+.4f}% | — | — | "
                   f"IA US$ {custo_ia['custo_usd']:.4f} ({custo_ia['chamadas']} chamadas desde {str(custo_ia['desde'])[:16]}) | — |")
    else:
        out.append("| 2. Sistema com IA | sem chamadas de IA ainda | — | | | | |")
    for nome, rot in (("regras_sem_ia", "2b. Sistema sem IA generativa (regras)"), ("sma_20_50", "3. SMA 20/50"),
                      ("sma_10_30", "3b. SMA 10/30 (BTC/ETH)"), ("sma_10_30_eth_sol", "3c. SMA 10/30 (ETH/SOL, candidata)"),
                      ("adaptativa_grok", "4. Adaptativa (Grok)")):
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
            "Período ainda curto: nenhuma diferença aqui é estatisticamente significativa. Nenhuma estratégia é promovida.", "",
            "## Métricas por carteira (prospectivo, em sombra)", "",
            "| Carteira | Dias | Dia | Acumulado | Acerto | Profit Factor | Expectativa/op | Sharpe | Sortino | Dias abaixo do pico |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for nome, m in mets.items():
        fmt = lambda v: "—" if v is None else v
        out.append(f"| {nome} | {m['dias']} | {m['resultado_dia_pct']:+.4f}% | {m['resultado_acumulado_pct']:+.4f}% | "
                   f"{fmt(m['taxa_de_acerto'])} | {fmt(m['profit_factor'])} | {fmt(m['expectativa_por_operacao'])} | "
                   f"{fmt(m['sharpe_anual'])} | {fmt(m['sortino_anual'])} | {m['dias_maximos_abaixo_do_pico']} |")
    out += ["", "Sharpe e Sortino com menos de 30 dias não têm valor estatístico; aparecem só para acompanhamento.",
            "Custo de API: 0 (IA paga não autorizada). Resultados separados: **histórico** = laboratório "
            "(/var/lib/palacio-laboratorio/dados/relatorios); **prospectivo** = esta tabela; **Testnet** = ainda sem "
            "chave conectada, nenhuma ordem."]
    destino = pasta / "comparacao"
    destino.mkdir(exist_ok=True)
    # Fase 12: ranking legível pela Central (ordenado pelo resultado líquido; caixa e referências incluídas).
    ranking = [{"carteira": n, "patrimonio": float(l["patrimonio"]), "resultado_liquido_pct": l["resultado_liquido_pct"],
                "drawdown_pct": l.get("drawdown_pct"), "operacoes": l.get("operacoes", len(l.get("ordens", []))),
                "metricas": mets.get(n)} for n, l in linhas.items()]
    if custo_ia and custo_ia.get("chamadas") and sis and sis.get("equity") is not None:
        liq = float(sis["equity"]) - custo_ia["custo_usd"]
        ranking.append({"carteira": "sistema_com_ia_liquido", "patrimonio": liq,
                        "resultado_liquido_pct": round((liq / 10000 - 1) * 100, 4), "custo_ia_usd": custo_ia["custo_usd"],
                        "chamadas_ia": custo_ia["chamadas"]})
    if sis and sis.get("equity") is not None:
        ranking.append({"carteira": "sistema_oficial", "patrimonio": float(sis["equity"]),
                        "resultado_liquido_pct": round((float(sis["equity"]) / 10000 - 1) * 100, 4)})
    for n, (valor, resultado, _) in zip(("comprar_e_manter_100", "comprar_e_manter_5_por_ativo"), referencias):
        ranking.append({"carteira": n, "patrimonio": float(valor), "resultado_liquido_pct": round(float(resultado), 4)})
    ranking.append({"carteira": "caixa", "patrimonio": 10000.0, "resultado_liquido_pct": 0.0})
    ranking.sort(key=lambda r: r["resultado_liquido_pct"], reverse=True)
    (destino / f"{agora.date().isoformat()}.json").write_text(json.dumps(
        {"dia": agora.date().isoformat(), "tipo": "prospectivo (sombra)", "ranking": ranking,
         "aviso": "período curto: sem significância estatística; nenhuma estratégia é promovida"},
        ensure_ascii=False, indent=1), encoding="utf-8")
    arq = destino / f"{agora.date().isoformat()}.md"
    arq.write_text("\n".join(out) + "\n", encoding="utf-8")
    return arq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", type=Path, default=Path("/estrategias"))
    a = ap.parse_args()
    agora = datetime.now(timezone.utc)
    print(json.dumps({"regras": rodar_regras(a.pasta, ler_reunioes()), "adaptativa": rodar_adaptativa(a.pasta, agora),
                      "sma_10_30": rodar_sma1030(a.pasta, agora)},
                     ensure_ascii=False, default=str))
    precos = {s: ultimo_fechamento(klines(s, "1d", int(agora.timestamp() * 1000), 2), int(agora.timestamp() * 1000)) for s in ATIVOS}
    sistema = ler_sistema()
    try:
        custo_ia = ler_custo_ia()
    except Exception as e:  # noqa: BLE001 — sem custo lido, a linha "com IA" não aparece (nunca é estimada)
        print(json.dumps({"custo_ia": {"erro": f"{type(e).__name__}: {e}"}}, ensure_ascii=False))
        custo_ia = None
    print(comparacao(a.pasta, agora, sistema, precos, custo_ia))
    # Fase 12.2: campeonato prospectivo das 9 candidatas, isolado (falha aqui não afeta as carteiras acima).
    try:
        import campeonato
        r = campeonato.rodar(a.pasta / "campeonato", agora, sistema=sistema[-1] if sistema else None)
        print(json.dumps({"campeonato": {k: v for k, v in r.items() if k != "linhas"}}, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001 — registrado e visível no log; nada é inventado
        print(json.dumps({"campeonato": {"erro": f"{type(e).__name__}: {e}"}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
