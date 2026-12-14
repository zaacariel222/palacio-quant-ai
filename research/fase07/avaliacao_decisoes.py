"""Fase 07 — memória de aprendizado: avalia cada decisão do conselho contra o preço SEGUINTE (somente leitura).

Para cada reunião (ativo, candle analisado, ação), mede o retorno do próximo candle de 1 h e de 4 h e classifica:
  BUY:  correta se o retorno líquido (após 0,15% por lado) > 0; senão incorreta (motivo do prejuízo registrado).
  SELL/CLOSE: correta se o retorno seguinte < 0 (evitou queda); senão incorreta.
  WAIT: "oportunidade_perdida" se o retorno seguinte > custo de ida e volta (0,30%); "protecao" se < -0,30%; senão "neutra".
Regime do mercado no momento da decisão: retorno das 24 h anteriores (alta > +2%, baixa < -2%, senão lateral).
Nada aqui altera o motor oficial, os limites ou as estratégias. Decisões cujo horizonte ainda não terminou ficam "pendente".
Uso: python research/fase07/avaliacao_decisoes.py reunioes.jsonl prospectivo.sqlite
"""
from __future__ import annotations

import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime

H = 3_600_000
CUSTO_IDA_VOLTA = 0.003


def _ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def avaliar(reunioes: list[dict], fechamentos: dict[str, dict[int, float]]) -> dict:
    linhas = []
    for m in reunioes:
        sym, acao = m["symbol"], str(m["decision"].get("action", "WAIT")).upper()
        t = _ms(m["at"]) // H * H                      # hora da reunião; o candle analisado fechou nesta hora
        c = fechamentos.get(sym, {})
        base = c.get(t - H)                            # fechamento do candle analisado (abre em t-1h)
        l = {"cycle_id": m["cycle_id"], "ativo": sym, "hora_decisao_ms": t, "acao": acao}
        ant = c.get(t - 25 * H)
        l["regime"] = ("desconhecido" if base is None or ant is None else
                       "alta" if base / ant - 1 > 0.02 else "baixa" if base / ant - 1 < -0.02 else "lateral")
        for nome, k in (("1h", 1), ("4h", 4)):
            fut = c.get(t - H + k * H)
            if base is None or fut is None:
                l[nome] = {"estado": "pendente"}
                continue
            r = fut / base - 1
            if acao == "BUY":
                liq = r - CUSTO_IDA_VOLTA
                cls = "correta" if liq > 0 else "incorreta"
                motivo = None if liq > 0 else ("custos maiores que o movimento" if r > 0 else "preço caiu após a compra")
            elif acao in ("SELL", "CLOSE"):
                cls, motivo = ("correta", None) if r < 0 else ("incorreta", "preço subiu após a venda")
            else:
                cls = ("oportunidade_perdida" if r > CUSTO_IDA_VOLTA else "protecao" if r < -CUSTO_IDA_VOLTA else "neutra")
                motivo = (m.get("motivo_wait") or "")[:160] if cls == "oportunidade_perdida" else None
            l[nome] = {"estado": "avaliada", "retorno_pct": round(r * 100, 4), "classe": cls, "motivo": motivo}
        linhas.append(l)
    resumo = {}
    for nome in ("1h", "4h"):
        por_regime = defaultdict(Counter)
        for l in linhas:
            por_regime[l["regime"]][l[nome].get("classe", "pendente")] += 1
        resumo[nome] = {r: dict(v) for r, v in por_regime.items()}
    return {"aviso": "amostra pequena não permite conclusão; WAIT por falta de IA não é decisão de mercado",
            "decisoes": len(linhas), "resumo_por_regime": resumo, "linhas": linhas}


def main(arq_reunioes: str, db: str) -> dict:
    reunioes = [json.loads(x) for x in open(arq_reunioes, encoding="utf-8") if x.strip().startswith("{")]
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fech = defaultdict(dict)
    for s, t, c in con.execute("SELECT simbolo, t, c FROM candles"):
        fech[s][t] = c
    return avaliar(reunioes, fech)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
