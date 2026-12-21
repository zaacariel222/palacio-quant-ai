"""Piloto A/E: confirmação EXPERIMENTAL (sem chamada paga) da proteção do teto de US$ 0,50, custo por agente e probabilidade de
a amostra ser concluída. Usa a Guarda REAL do código congelado em livro temporário. Nenhuma API é chamada, nenhum holdout é lido.
Uso: PYTHONPATH=src python research/homologacao/piloto_ae_conclusao.py   (grava docs/homologacao/dados/piloto_ae_conclusao.json)"""
from __future__ import annotations

import csv
import json
import os
import sys
import tempfile
from math import log
from pathlib import Path
from statistics import NormalDist, mean

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import piloto_ae_poder as PP  # noqa: E402

RAIZ = PP.RAIZ
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "piloto_ae_conclusao.json"
N = NormalDist()
PRECO_IN, PRECO_OUT = 0.10, 0.50       # US$/milhão (config/models.yaml, haiku-5-5), conferido em piloto_ae_poder


def teto_com_producao(producao_dia: float, producao_mes: float) -> dict:
    """A Guarda também protege o dia inteiro (US$ 0,50 total) e o mês (US$ 5): quanto o piloto consegue gastar se a produção já gastou X?"""
    X, P = PP._importar_congelado()
    todas = {(a, c) for a in PP.PILOTO for c in set(X.CATEGORIA.values()) | set(X.MT.LICOES)}
    with tempfile.TemporaryDirectory() as d:
        g = P.Guarda(Path(d) / "l.jsonl", producao_dia, producao_mes, teto_avaliacao=PP.TETO_ABSOLUTO_USD, teto_dia_avaliacao=0.25)
        dia_n, feitas, parou = 0, 0, None
        for etapa in ("validacao", "teste"):
            for braco, ag, it in X.plano(PP.PILOTO, etapa, todas):
                s = X.sistema(braco, ag, it.prompt, None if etapa == "validacao" else todas)
                mx = P.estimar_maximo(s, it.prompt)
                while True:
                    dia = f"2027-01-{1 + dia_n:02d}"
                    try:
                        g.reservar(mx, dia)
                        break
                    except P.LimiteExcedido as e:
                        if "diária" in str(e) or "diário" in str(e):
                            dia_n += 1
                            if dia_n < 30:
                                continue
                        parou = str(e).split(":")[0]
                        break
                if parou:
                    break
                g.registrar({"dia": dia, "custo_usd": round(P.custo_usd(int((len(s) + len(it.prompt)) / 3.3), (420 if braco in ("C", "D") else 170)), 8), "status": "ok"})
                feitas += 1
            if parou:
                break
        return {"producao_dia_usd": producao_dia, "producao_mes_usd": producao_mes, "chamadas": feitas, "dias": dia_n + 1,
                "gasto_avaliacao_usd": round(g.gasto(), 4), "parou_por": parou}


def provedor_cobra_acima_do_maximo() -> dict:
    """Ataque: um provedor que cobra MAIS que o máximo reservado em UMA chamada. A Guarda soma o gasto REAL registrado, então o próximo
    reservar já enxerga o excesso: o estouro possível é de, no máximo, a diferença daquela chamada (limite honesto da trava)."""
    X, P = PP._importar_congelado()
    with tempfile.TemporaryDirectory() as d:
        g = P.Guarda(Path(d) / "l.jsonl", 0.0, 0.0, teto_avaliacao=0.50, teto_dia_avaliacao=0.50)
        g.registrar({"dia": "2027-01-01", "custo_usd": 0.49, "status": "ok"})
        g.reservar(0.005, "2027-01-02")                  # cabe (0,49 + 0,005 <= 0,50)
        g.registrar({"dia": "2027-01-02", "custo_usd": 0.05, "status": "ok"})   # o provedor cobrou 10x o reservado
        gasto = g.gasto()
        try:
            g.reservar(0.0001, "2027-01-03")
            depois = "NÃO bloqueou"
        except P.LimiteExcedido:
            depois = "bloqueou a chamada seguinte"
    return {"gasto_final_usd": round(gasto, 4), "excesso_sobre_teto_usd": round(gasto - 0.50, 4), "comportamento": depois}


def distribuicao_saida_empirica(csv_path: str | None) -> dict:
    """Saída (tokens) por chamada reconstruída do livro de IA da produção: (custo - entrada x preco)/preco_saida. Só PULSE e ORACLE têm
    colunas coerentes; CHALLENGER/MAGNUS/STRATEGIST têm outra semântica de coluna (NÃO VERIFICADO)."""
    if not csv_path or not Path(csv_path).exists():
        return {"disponivel": False, "motivo": "livro de IA da produção não informado (PALACIO_AI_CALLS)"}
    por: dict[str, list[float]] = {}
    for r in csv.reader(open(csv_path, encoding="utf-8"), delimiter="|"):
        try:
            tin, custo = float(r[5]), float(r[6])
            if r[2] in ("PULSE", "ORACLE", "SUPERVISOR"):
                por.setdefault(r[2], []).append((custo - tin * PRECO_IN / 1e6) / (PRECO_OUT / 1e6))
        except (ValueError, IndexError):
            continue
    return {"disponivel": True, "aviso": "prompts de produção, NÃO os da bateria do piloto: indicativo, não medida do piloto",
            "agentes": {a: {"n": len(v), "media": round(mean(v), 1), "min": round(min(v)), "max": round(max(v))} for a, v in por.items()}}


def prob_conclusao(k_critico: float, mediana: float, sigma: float) -> float:
    """P(k <= k_critico) com k lognormal (mediana, sigma de log). k = saída média real / saída esperada do protocolo."""
    return N.cdf((log(k_critico) - log(mediana)) / sigma)


def gerar() -> dict:
    tab = PP.tabela_custos()
    crit = PP.multiplicador_ate_teto(tab)
    por_agente = {}
    for a in PP.PILOTO:
        c = PP.custo_cenario(tab, agentes=(a,))
        gs = [PP.simular_guarda(k, agentes=(a,)) for k in (1.0, 2.0, None)]
        por_agente[a] = {"chamadas": c["chamadas"], "pior_caso_usd": c["pior_caso_usd"], "esperado_usd": c["esperado_usd"],
                         "guarda": [{k: v for k, v in g.items() if k in ("k_saida", "gasto_usd", "gasto_dentro_do_teto", "chamadas_feitas", "itens_teste_tocados")} for g in gs]}
    grade = [None, 0.5, 1.0, 1.4, crit, 1.5, 2.0, 3.0, 5.0]
    guarda = []
    for k in grade:
        g = PP.simular_guarda(k)
        guarda.append({k2: v for k2, v in g.items()})
    cenarios = {f"mediana_{m}_sigma_{s}": round(prob_conclusao(crit, m, s), 3) for m in (0.7, 1.0, 1.2, 1.4) for s in (0.2, 0.4)}
    return {"aviso": "Nenhuma chamada paga. Guarda REAL do código congelado; consumo/saída reais do piloto NÃO VERIFICADOS.",
            "k_critico_para_concluir": crit, "teto_usd": PP.TETO_ABSOLUTO_USD,
            "guarda_por_cenario_de_saida": guarda,
            "custo_por_agente": por_agente,
            "producao_ja_consumida": [teto_com_producao(0.0, 0.0), teto_com_producao(0.20, 1.0), teto_com_producao(0.30, 3.0)],
            "provedor_cobra_acima_do_reservado": provedor_cobra_acima_do_maximo(),
            "saida_empirica_producao": distribuicao_saida_empirica(os.environ.get("PALACIO_AI_CALLS")),
            "probabilidade_de_concluir_amostra_completa": {
                "definicao": "P(saída média real / esperada do protocolo <= k_critico), k lognormal assumido (NÃO medido): cenário de planejamento",
                "cenarios": cenarios}}


if __name__ == "__main__":
    r = gerar()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: r[k] for k in ("k_critico_para_concluir", "custo_por_agente", "producao_ja_consumida", "provedor_cobra_acima_do_reservado", "probabilidade_de_concluir_amostra_completa")}, ensure_ascii=False, indent=1, default=str))
