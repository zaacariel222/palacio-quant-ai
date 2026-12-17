"""Fase 24-M: campeonato de arquiteturas com o laboratório CORRIGIDO (palacio.mega_brain.laboratorio).

    python analisar_campeonato.py CAMPEONATO_DADOS.json PASTA_DADOS_1H SAIDA.json

Arquiteturas (nomenclatura do Grok):
  A  TREND + VOLUME + SENTINEL   -> a implementação do núcleo usa exatamente esses três agentes: mesma execução que B
  B  núcleo de seis módulos      -> execução real da corretora simulada, curva diária e operações datadas
  C  24 agentes originais        -> NÃO reexecutada aqui (≈ 2 h de CPU); evidência registrada na 24-J:
                                    0 decisões diferentes do núcleo em 15.720 horas × 2 ativos (modo regras, sem IA)
  D  Mega Brain experimental     -> execução real, mesmas condições
  E  referência determinística   -> comprado quando fechamento > SMA100 (1 h), por ativo, custo 0,15 % por lado,
                                    avaliado pelo laboratório a partir de sinais; versão com o MESMO tamanho de posição
                                    do núcleo (4,72 % do patrimônio por ativo) e versão com 50 % por ativo
Mais: caixa e comprar-e-manter 50/50.
Período 01/03/2025–15/12/2026 (exploratório: já examinado em fases anteriores). Nada de fora da amostra: holdout
a partir de 16/12/2026 permanece intocado.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_abcd import ATIVOS, H, ler  # noqa: E402

from palacio.mega_brain import laboratorio as L  # noqa: E402

H5S = 5000
PESO_NUCLEO = 0.0472   # posição mediana do núcleo (24-L): 4,72 % do patrimônio


def ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso).timestamp() * 1000)


def posicoes_de_ops(ops: list[dict], horas: list[int]) -> dict:
    """Posição decidida no fechamento de cada hora t: 1 se há operação aberta DEPOIS da decisão de t."""
    pos = {(t, a): 0.0 for t in horas for a in ATIVOS}
    for o in ops:
        e, s = ms(o["entrada"]), ms(o["saida"])
        for t in horas:
            fecha = t + H + H5S
            if e <= fecha < s and (t, o["ativo"]) in pos:
                pos[(t, o["ativo"])] = 1.0
    return pos


def main(dados_p: Path, pasta: Path, saida: Path):
    d = json.loads(dados_p.read_text(encoding="utf-8"))
    candles = ler(pasta)
    horas = sorted({ms(h) for h in d["horas"]})
    fech = {s: {c.open_time: c.close for c in v} for s, v in candles.items()}
    ret = {}
    for s in ATIVOS:
        for a, b in zip(horas, horas[1:]):
            ret[(b, s)] = fech[s][b] / fech[s][a] - 1          # retorno do período que termina em b
    ret = L.validar([(t, s, v) for (t, s), v in ret.items()], "retornos")
    datas_curva = [ms(x) for x in d["datas_curva"]]
    res, notas = {}, {}
    for nome, chave in (("B_nucleo (=A)", "A"), ("D_mega_brain", "C")):
        curva = [10000.0] + d[chave]["curva_diaria"]
        t0 = [horas[0]] + datas_curva
        res[nome] = L.avaliar_curva(nome, t0[:len(curva)], curva)
    pos_a = posicoes_de_ops(d["A"]["ops"], horas)
    pos_d = posicoes_de_ops(d["C"]["ops"], horas)
    # E: SMA100 por ativo; sinal em t usa só preços até t (verificação de causalidade abaixo)
    gerador = L.sma_posicao(100)
    sinais = {}
    causal = {}
    for s in ATIVOS:
        precos = [fech[s][t] for t in horas]
        g = gerador(precos)
        for t, v in zip(horas, g):
            sinais[(t, s)] = v
        causal[s] = L.verificar_causalidade(gerador, precos[:3000], range(150, 3000, 97))
    for nome, escala in (("E_SMA100_mesmo_tamanho_do_nucleo", PESO_NUCLEO * 2), ("E_SMA100_50pct_por_ativo", 1.0)):
        pos = {k: v * escala for k, v in sinais.items()}
        res[nome] = L.avaliar_sinais(nome, pos, ret, custo_lado=0.0015)
    res["REF_comprar_e_manter_50_50"] = L.avaliar_sinais(
        "REF_comprar_e_manter_50_50", {(t, s): 1.0 for t in horas for s in ATIVOS}, ret, custo_lado=0.0015)
    res["REF_caixa"] = L.avaliar_sinais("REF_caixa", {(t, s): 0.0 for t in horas for s in ATIVOS}, ret)
    dec = {"B_vs_D": L.comparar_decisoes(pos_a, pos_d)}
    pos_e = {k: v for k, v in sinais.items()}
    dec["B_vs_E_SMA100"] = L.comparar_decisoes(pos_a, pos_e)
    cur = {"B_vs_D": L.comparar_curvas(res["B_nucleo (=A)"], res["D_mega_brain"])}
    comp = L.competicao(list(res.values()), fora_da_amostra=False)

    def linha(r: L.Resultado) -> dict:
        return {"status": r.status, "periodos": r.observacoes, "retorno_composto_pct": None if r.retorno_total is None else round(r.retorno_total * 100, 2),
                "queda_max_pct": None if r.queda_maxima is None else round(r.queda_maxima * 100, 2),
                "sharpe_anualizado_pela_frequencia": None if r.sharpe is None else round(r.sharpe, 2),
                "periodos_por_ano": None if r.periodos_ano is None else round(r.periodos_ano, 1),
                "custos_pct_do_patrimonio": None if r.custos_fracao is None else round(r.custos_fracao * 100, 2),
                "mudancas_de_posicao": r.operacoes, "ic95_media_por_periodo_pct": None if r.ic_media_periodo is None else [round(x * 100, 5) for x in r.ic_media_periodo],
                "ic_inclui_zero": r.ic_inclui_zero, "notas": r.notas}
    out = {"periodo": ["2025-03-01", "2026-12-15T23:00Z"], "classificacao": "EXPLORATÓRIO (dados já examinados); sem fora da amostra",
           "resultados": {k: linha(v) for k, v in res.items()},
           "decisoes": {k: {x: y for x, y in v.items() if x != "primeiras_divergencias"} for k, v in dec.items()},
           "curvas": cur, "equivalencia_B_D": L.equivalencia(dec["B_vs_D"], cur["B_vs_D"]),
           "causalidade_E": causal,
           "arquitetura_C_24_agentes": {"status": "NÃO REEXECUTADA nesta fase",
                                         "motivo": "o pipeline completo leva ≈ 228 ms/ciclo × 31.440 ciclos ≈ 2 h de CPU local; a 24-J já o executou em modo regras",
                                         "evidencia_registrada": "COMPARACAO_24J.json: decisoes_diferentes = 0 em 15.720 horas × 2 ativos",
                                         "classificacao_do_dado": "RECONSTRUÍDO (replay histórico em modo regras), não decisão real de produção; versão com IA (B do ChatGPT) NÃO REPRODUZÍVEL sem chamadas pagas"},
           "competicao": comp}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for k, v in out["resultados"].items():
        print(f"{k:36s} ret {v['retorno_composto_pct']}%  dd {v['queda_max_pct']}%  sharpe {v['sharpe_anualizado_pela_frequencia']}  custos {v['custos_pct_do_patrimonio']}%  IC0 {v['ic_inclui_zero']}")
    print(out["decisoes"], out["curvas"], out["equivalencia_B_D"], comp["status"], causal)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
