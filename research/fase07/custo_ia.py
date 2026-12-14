"""Fase 07 — simulação do custo de IA dos 4 agentes dependentes (SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS).

NADA é chamado: só aritmética com os preços de config/models.yaml e a frequência de eventos medida em candles reais de 1 h.
Cenários:
  A) atual: os 4 agentes em toda reunião (48/dia), contexto bruto até o teto de entrada;
  B) contexto resumido: mesmo número de chamadas, entrada reduzida a um resumo rastreável (ids das evidências);
  C) por evento + resumo: IA só quando há evento relevante (medido); fora disso a decisão é WAIT sem chamada,
     reaproveitando a última análise (cache) — o motor de risco continua decidindo sozinho se algo pode ser executado.
Uso: python research/fase07/custo_ia.py CAMINHO/prospectivo.sqlite
"""
from __future__ import annotations

import json
import sqlite3
import statistics
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CFG = yaml.safe_load((ROOT / "config/models.yaml").read_text("utf-8"))
PRECO = CFG["prices"]
AGENTES = {a: CFG["agents"][a] for a in ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")}
REUNIOES_DIA = 48                  # 24 candles de 1 h × 2 ativos
TOK_POR_CHAR = 0.25                # aproximação conservadora (≈ 4 caracteres por token); medir em ai_calls ao ativar
ENTRADA_BRUTA = int(CFG["limits"]["max_input_chars"] * TOK_POR_CHAR)   # 6000
ENTRADA_RESUMO = 1500              # resumo rastreável: números + ids das evidências, sem texto repetido


def eventos(db: str, simbolo: str = "BTCUSDT") -> dict:
    """Fração de horas com evento relevante: cruzamento SMA 10/30, movimento > 2× a mediana absoluta, ou nova máxima/mínima de 24 h."""
    c = [r[0] for r in sqlite3.connect(f"file:{db}?mode=ro", uri=True).execute(
        "SELECT c FROM candles WHERE simbolo=? ORDER BY t", (simbolo,))]
    ret = [c[i] / c[i - 1] - 1 for i in range(1, len(c))]
    med = statistics.median(abs(x) for x in ret)
    ev = 0
    total = 0
    for i in range(30, len(c)):
        s10, s30 = sum(c[i - 10:i]) / 10, sum(c[i - 30:i]) / 30
        p10, p30 = sum(c[i - 11:i - 1]) / 10, sum(c[i - 31:i - 1]) / 30
        cruzou = (s10 > s30) != (p10 > p30)
        forte = abs(c[i] / c[i - 1] - 1) > 2 * med
        extremo = c[i] >= max(c[i - 24:i]) or c[i] <= min(c[i - 24:i])
        ev += cruzou or forte or extremo
        total += 1
    return {"simbolo": simbolo, "horas": total, "fracao_com_evento": ev / total}


def custo(entrada: int, chamadas_dia: float) -> dict:
    out = {}
    for nome, a in AGENTES.items():
        modelo = a["route"][0].split(":", 1)[1]
        pin, pout = PRECO[modelo]
        saida = a["max_output_tokens"]
        tokens_dia = chamadas_dia * (entrada + saida)
        teto = a["daily_tokens"]
        dia = chamadas_dia * (entrada * pin + saida * pout) / 1e6
        out[nome] = {"modelo": modelo, "chamadas_dia": round(chamadas_dia, 1), "tokens_dia": round(tokens_dia),
                     "cabe_no_teto_diario": tokens_dia <= teto, "teto_diario": teto,
                     "usd_24h": round(dia, 4), "usd_7d": round(7 * dia, 3), "usd_30d": round(30 * dia, 2)}
    out["TOTAL"] = {k: round(sum(v[k] for v in out.values()), 3) for k in ("usd_24h", "usd_7d", "usd_30d")}
    out["TOTAL"]["teto_painel_usd_dia"] = CFG["limits"]["daily_cost_budget_usd"]
    out["TOTAL"]["cabe_no_teto_do_painel"] = out["TOTAL"]["usd_24h"] <= CFG["limits"]["daily_cost_budget_usd"]
    return out


def main(db: str) -> dict:
    ev = [eventos(db, s) for s in ("BTCUSDT", "ETHUSDT")]
    f = max(e["fracao_com_evento"] for e in ev)     # pior caso entre os ativos
    return {
        "aviso": "estimativa sem chamadas reais; tokens por caractere aproximados; medir em ai_calls ao ativar",
        "precos_usd_por_milhao": {m: PRECO[m] for m in {a["route"][0].split(":", 1)[1] for a in AGENTES.values()}},
        "frequencia_de_eventos": ev,
        "A_atual": custo(ENTRADA_BRUTA, REUNIOES_DIA),
        "B_contexto_resumido": custo(ENTRADA_RESUMO, REUNIOES_DIA),
        "C_por_evento_e_resumo": custo(ENTRADA_RESUMO, REUNIOES_DIA * f),
    }


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), ensure_ascii=False, indent=1))
