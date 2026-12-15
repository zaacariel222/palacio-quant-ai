"""Fase 12.2 — campeonato PROSPECTIVO das 9 candidatas (sombra; nunca decide nada oficial, nunca promove).

Pré-registro (gravado em campeonato/registro.json na 1ª execução; se o código mudar as regras, a execução PARA em
vez de reescrever o registro — um campeonato novo exige pasta nova):
  carteiras  para cada candidata (ativo, regra): "original" (sinal 0/1) e "protegida" (protecao.posicoes,
             mecanismo "conjunto"); por ativo: comprar e manter; uma carteira caixa; o sistema oficial dos agentes
             (lido do banco, somente leitura) entra no estado para comparação.
  capital    10 000 por carteira; mesmo dia de início para todas; mesmo preço.
  execução   uma vez por dia, depois das 00:00 UTC: sinal calculado com os fechamentos diários até o último
             candle FECHADO (série desde 2024-06-01, fixa); executa nesse fechamento com custo oficial por lado
             (taxa 0,10% + derrapagem 0,05%); rebalanceia só quando a exposição desejada difere da atual em mais de
             5 p.p. ou quando o alvo é zero. Sem alavancagem, sem venda a descoberto.
  histórico  tabela só de inserção (dia, carteira) única: um dia gravado nunca é reescrito.
  critérios  avaliação só depois de ≥ 90 dias. "Protegida" é APROVADA para proposta ao proprietário (nunca promoção
             automática) se: drawdown máximo ≤ 60% do drawdown da original, retorno líquido > caixa e Sharpe ≥ 0,8 ×
             o da original. Uma candidata é REJEITADA se, após 180 dias, a original perder para caixa e para o
             comprar e manter do ativo, ou se a protegida tiver drawdown > 40%. Fora disso: inconclusiva.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import protecao  # noqa: E402
from motor import CUSTO_OFICIAL  # noqa: E402

DIA_MS = 86_400_000
INICIO_SERIE_MS = int(datetime(2024, 6, 1, tzinfo=timezone.utc).timestamp() * 1000)
CAPITAL = 10_000.0
TOLERANCIA = 0.05
REGISTRO = {"versao": "1.0", "candidatas": protecao.CANDIDATAS, "protecao_versao": protecao.VERSAO,
            "protecao_parametros": protecao.PARAMETROS, "mecanismo_protegida": "conjunto", "capital": CAPITAL,
            "custo_lado": CUSTO_OFICIAL, "tolerancia_rebalanceamento": TOLERANCIA, "inicio_serie": "2024-06-01",
            "criterios": {"dias_minimos": 90, "aprovacao": {"dd_relativo_max": 0.6, "retorno_maior_que_caixa": True,
                                                            "sharpe_relativo_min": 0.8},
                          "rejeicao": {"dias": 180, "original_perde_para_caixa_e_comprar_manter": True,
                                       "dd_protegida_max": 0.40}},
            "promocao_automatica": False}


def _hash(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:16]


def klines_desde(simbolo: str, inicio_ms: int, fim_ms: int) -> list:
    out, cursor = [], inicio_ms
    while cursor < fim_ms:
        url = (f"https://data-api.binance.vision/api/v3/klines?symbol={simbolo}&interval=1d&startTime={cursor}"
               f"&endTime={fim_ms - 1}&limit=1000")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "palacio-pesquisa/1.0"}), timeout=20) as r:
            lote = json.loads(r.read())
        if not lote:
            break
        out += lote
        cursor = int(lote[-1][0]) + DIA_MS
    return out


def _db(pasta: Path) -> sqlite3.Connection:
    pasta.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(pasta / "campeonato.db")
    db.execute("CREATE TABLE IF NOT EXISTS diario(dia TEXT, carteira TEXT, ativo TEXT, alvo REAL, preco REAL, "
               "quantidade REAL, caixa REAL, patrimonio REAL, custo_dia REAL, ordem TEXT, PRIMARY KEY(dia, carteira))")
    return db


def _registrar(pasta: Path) -> dict:
    arq = pasta / "registro.json"
    atual = {**REGISTRO, "hash": _hash(REGISTRO)}
    if arq.exists():
        antigo = json.loads(arq.read_text("utf-8"))
        if antigo["hash"] != atual["hash"]:
            raise RuntimeError("regras do campeonato mudaram depois do pré-registro: use outra pasta; nada foi gravado")
        return antigo
    pasta.mkdir(parents=True, exist_ok=True)
    atual["registrado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    arq.write_text(json.dumps(atual, indent=1, ensure_ascii=False), encoding="utf-8")
    return atual


def alvos(fech: np.ndarray, regra: str) -> dict:
    base = protecao.REGRAS[regra](fech)
    return {"original": float(base[-1]), "protegida": float(protecao.posicoes(fech, base, "conjunto")[-1])}


def _ultimo(db, carteira):
    r = db.execute("SELECT quantidade, caixa FROM diario WHERE carteira=? ORDER BY dia DESC LIMIT 1", (carteira,)).fetchone()
    return (0.0, CAPITAL) if r is None else (float(r[0]), float(r[1]))


def _executar(db, dia, carteira, ativo, alvo, preco) -> dict:
    qtd, caixa = _ultimo(db, carteira)
    pat = caixa + qtd * preco
    atual = qtd * preco / pat if pat > 0 else 0.0
    ordem, custo = None, 0.0
    if (alvo == 0 and qtd > 0) or abs(alvo - atual) > TOLERANCIA:
        valor = alvo * pat - qtd * preco                     # + compra, − venda
        custo = abs(valor) * CUSTO_OFICIAL
        qtd += valor / preco
        caixa -= valor + custo
        if alvo == 0:
            qtd = 0.0
        ordem = {"lado": "compra" if valor > 0 else "venda", "valor": round(abs(valor), 2), "preco": preco,
                 "custo": round(custo, 4)}
    pat = caixa + qtd * preco
    db.execute("INSERT INTO diario VALUES (?,?,?,?,?,?,?,?,?,?)",
               (dia, carteira, ativo, alvo, preco, qtd, caixa, pat, custo, json.dumps(ordem) if ordem else None))
    return {"carteira": carteira, "alvo": alvo, "patrimonio": round(pat, 2), "ordem": ordem}


def rodar(pasta: Path, agora: datetime, klines_fn=klines_desde, sistema: dict | None = None) -> dict:
    reg = _registrar(pasta)
    db = _db(pasta)
    dia = agora.date().isoformat()
    if db.execute("SELECT 1 FROM diario WHERE dia=? LIMIT 1", (dia,)).fetchone():
        return {"dia": dia, "situacao": "já registrado hoje (histórico não é reescrito)"}
    agora_ms = int(agora.timestamp() * 1000)
    series = {}
    for ativo in sorted({a for a, _ in protecao.CANDIDATAS}):
        ks = [k for k in klines_fn(ativo, INICIO_SERIE_MS, agora_ms) if int(k[0]) + DIA_MS <= agora_ms]
        series[ativo] = np.array([float(k[4]) for k in ks])
    linhas = []
    with db:
        for ativo, regra in protecao.CANDIDATAS:
            f = series[ativo]
            a = alvos(f, regra) if len(f) > protecao.PARAMETROS["regime_media"] else {"original": 0.0, "protegida": 0.0}
            for tipo in ("original", "protegida"):
                linhas.append(_executar(db, dia, f"{ativo}:{regra}:{tipo}", ativo, a[tipo], float(f[-1])))
        for ativo, f in series.items():
            linhas.append(_executar(db, dia, f"{ativo}:comprar_manter", ativo, 1.0, float(f[-1])))
        linhas.append(_executar(db, dia, "caixa", "-", 0.0, 1.0))
    estado = avaliar(db, reg, sistema)
    (pasta / "estado.json").write_text(json.dumps({**estado, "dia": dia}, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"dia": dia, "carteiras": len(linhas), "linhas": linhas}


def _metricas(pats: list[float]) -> dict:
    serie = [CAPITAL] + pats
    r = [b / a - 1 for a, b in zip(serie, serie[1:])]
    pico, dd = serie[0], 0.0
    for v in serie:
        pico = max(pico, v)
        dd = min(dd, v / pico - 1)
    sd = float(np.std(r, ddof=1)) if len(r) > 1 else 0.0
    return {"dias": len(pats), "patrimonio": round(serie[-1], 2), "retorno_pct": round((serie[-1] / CAPITAL - 1) * 100, 4),
            "drawdown_max_pct": round(dd * 100, 4),
            "sharpe": round(float(np.mean(r)) / sd * math.sqrt(365), 3) if sd > 0 else None}


def avaliar(db, reg: dict, sistema: dict | None = None) -> dict:
    por: dict[str, list] = {}
    custos: dict[str, float] = {}
    for c, p, k in db.execute("SELECT carteira, patrimonio, custo_dia FROM diario ORDER BY dia"):
        por.setdefault(c, []).append(float(p))
        custos[c] = custos.get(c, 0.0) + float(k)
    m = {c: {**_metricas(v), "custos": round(custos[c], 4)} for c, v in por.items()}
    cr = reg["criterios"]
    vereditos = {}
    for ativo, regra in protecao.CANDIDATAS:
        o, p = m.get(f"{ativo}:{regra}:original"), m.get(f"{ativo}:{regra}:protegida")
        bh, cx = m.get(f"{ativo}:comprar_manter"), m.get("caixa")
        if not (o and p) or o["dias"] < cr["dias_minimos"]:
            vereditos[f"{ativo}:{regra}"] = f"em andamento ({o['dias'] if o else 0} de {cr['dias_minimos']} dias)"
            continue
        if o["dias"] >= cr["rejeicao"]["dias"] and (
                (o["retorno_pct"] < cx["retorno_pct"] and o["retorno_pct"] < bh["retorno_pct"])
                or -p["drawdown_max_pct"] > cr["rejeicao"]["dd_protegida_max"] * 100):
            vereditos[f"{ativo}:{regra}"] = "rejeitada"
        elif (o["drawdown_max_pct"] < 0 and p["drawdown_max_pct"] >= cr["aprovacao"]["dd_relativo_max"] * o["drawdown_max_pct"]
              and p["retorno_pct"] > cx["retorno_pct"] and (p["sharpe"] or 0) >= cr["aprovacao"]["sharpe_relativo_min"] * (o["sharpe"] or 0)):
            vereditos[f"{ativo}:{regra}"] = "protegida aprovada para proposta ao proprietário (não promovida)"
        else:
            vereditos[f"{ativo}:{regra}"] = "inconclusiva"
    if sistema and sistema.get("equity") is not None:
        m["sistema_oficial"] = {"patrimonio": float(sistema["equity"]),
                                "retorno_pct": round((float(sistema["equity"]) / CAPITAL - 1) * 100, 4),
                                "nota": "carteira oficial (reuniões dos agentes), lida somente leitura"}
    return {"tipo": "prospectivo (sombra)", "registro": reg["hash"], "carteiras": m, "vereditos": vereditos,
            "aviso": "nenhuma estratégia é promovida automaticamente; histórico só de inserção"}
