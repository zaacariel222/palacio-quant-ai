"""AG-A: reexecucao REDUZIDA e deterministica da ablacao 24-X (sem rede, sem IA, sem escrever em research/fase24).

    python ag_ablacao_reduzida.py PASTA_1H SAIDA.json [AGENTE ...]

Reusa `ablacao_agentes.py` (congelado, so importado) no cenario `regras_24j`, periodo curto (2026-10-12 a 2026-12-12,
2.928 ciclos, BTC e ETH). Retira, um a um, so os agentes que a classificacao existente aponta como capazes de mudar
uma decisao ou de proteger, e compara ciclo a ciclo com a base. MULTIVERSE, NEURAL e CHRONOS ficam fora de TODAS as
rodadas (inclusive a base), como no periodo longo da 24-X: custam ~110 ms/ciclo e nao mudaram nenhuma decisao
(RESULTADO_AGENTES.json). Fontes externas (noticias, sentimento, on-chain, macro, livro) sao sinteticas; "0 diferencas"
nao e "inutil". Todo achado e EXPLORATORIO. Usa so velas < 2026-12-16.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "research" / "fase24" / "conclusao_24x"))
import ablacao_agentes as X  # noqa: E402

PADRAO = ("TREND", "VOLUME", "SENTINEL", "CHALLENGER", "MAGNUS", "GUARDIAN", "CAPITAL", "SHIELD", "ATLAS",
          "SUPERVISOR", "STRATEGIST", "EXECUTOR", "AUDITOR")
CAROS = ("MULTIVERSE", "NEURAL", "CHRONOS")


def main(pasta: Path, saida: Path, agentes: tuple[str, ...]):
    X.DADOS.update(X.ler(pasta))
    pares = [(s, t) for s in X.ATIVOS for t in X.horas_de(X.CURTO)]
    # pre-calculo dos analistas que so dependem das velas (iguais em todas as variantes)
    X.SO_MERCADO = tuple(n for n in X.SO_MERCADO if n.upper() not in CAROS)   # nao pre-calcula os 3 caros
    cache = {}
    for i in range(0, len(pares), 400):
        cache.update(X._calcular(pares[i:i + 400]))
    X.CACHE.update(cache)

    def uma(retirado):
        r = X.rodar(("regras", retirado, X.CURTO, CAROS))
        print(retirado, r["retorno_pct"], r["compras"], flush=True)
        return r
    base = uma(None)
    out = {"natureza": "EXPLORATORIO; reexecucao reduzida da ablacao 24-X", "periodo": X.CURTO,
           "fora_de_todas_as_rodadas": CAROS, "base": X.resumo(base, base), "sem": {}}
    for a in agentes:
        out["sem"][a] = X.resumo(uma(a), base)
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), tuple(sys.argv[3:]) or PADRAO)
