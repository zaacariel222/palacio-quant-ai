"""Campeonato experimental (EXPLORATÓRIO; ver docs/homologacao/CAMPEONATO.md). Só simulação, sem IA, sem rede, sem dinheiro.
Uso: PALACIO_DADOS_REAIS=<pasta> PYTHONPATH=src python research/homologacao/campeonato/campeonato.py [saida.json]
Cache de sinais (opcional, fora do git): PALACIO_CACHE=<pasta>."""
import itertools
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
sys.path.insert(0, str(AQUI))
from cp_competidores import (SEMENTES_ALEATORIO, VOZES, aleatorio, codigos, com_nao_operar, referencias,  # noqa: E402
                          regra_vetorial, shapley_exato, sinais_originais)
from dados_locais import H, ler, ms  # noqa: E402
from cp_motor import PATRIMONIO, Sinal, simular  # noqa: E402
import cp_sinais as SG  # noqa: E402

SEMENTE_BOOT, B, BLOCO_DIAS = 20261222, 2000, 7
ATIVOS = ("BTCUSDT", "ETHUSDT")
INICIO, SPLIT = ms("2025-03-01T00:00"), ms("2026-01-01T00:00")


def carregar_sinais(velas, i0):
    cache = os.environ.get("PALACIO_CACHE")
    out = {}
    for a in ATIVOS:
        arq = Path(cache) / f"sinais_{a}.npz" if cache else None
        if arq and arq.exists():
            z = np.load(arq)
            out[a] = {k: z[k] for k in SG.CAMPOS}
        else:
            out[a] = SG.calcular(velas[a], a, i0, len(velas[a]) - 1)
            if arq:
                np.savez(arq, **out[a])
    return out


def metricas(res, idx_split):
    eq, ops = res["equity"], res["ops"]
    base = res["i_ini"]
    out = {}
    for nome, (a, b) in {"treino": (0, idx_split - base), "teste": (idx_split - base, len(eq))}.items():
        ant = PATRIMONIO if a == 0 else eq[a - 1]
        seg = np.concatenate([[ant], eq[a:b]])
        pico = np.maximum.accumulate(seg)
        sel = [o for o in ops if a <= o["i_sai"] - base < b]
        out[nome] = {"retorno_pct": round(100 * (seg[-1] / ant - 1), 2), "queda_maxima_pct": round(100 * float((seg / pico - 1).min()), 2),
                     "operacoes": len(sel), "liquido_usd": round(sum(o["liquido"] for o in sel), 2),
                     "taxa_acerto_pct": round(100 * sum(o["liquido"] > 0 for o in sel) / len(sel), 1) if sel else None,
                     "exposicao_media_pct": round(100 * float(res["exposicao"][a:b].mean()), 2)}
    return out


def diarios(res, velas0, idx_split, parte):
    """Retornos diários (fechamento 00:00 UTC) do patrimônio, no trecho 'treino'/'teste'."""
    base, eq = res["i_ini"], res["equity"]
    idx = [i - base for i in range(base, base + len(eq)) if (velas0[i][0] // H) % 24 == 23]
    d = np.array([eq[k] for k in idx])
    r = np.diff(d) / d[:-1]
    tempos = [velas0[base + k][0] for k in idx][1:]
    msk = np.array([(t >= SPLIT) if parte == "teste" else (t < SPLIT) for t in tempos])
    return r[msk]


def bootstrap(dif, rng):
    """IC95% (blocos circulares de 7 dias) da soma das diferenças diárias de retorno, em pontos percentuais."""
    n = len(dif)
    nb = math.ceil(n / BLOCO_DIAS)
    soma = np.empty(B)
    for b in range(B):
        ini = rng.integers(0, n, nb)
        idx = (ini[:, None] + np.arange(BLOCO_DIAS)[None, :]) % n
        soma[b] = dif[idx.ravel()[:n]].sum()
    return [round(100 * float(np.percentile(soma, 2.5)), 2), round(100 * float(np.percentile(soma, 97.5)), 2)]


def main(saida: Path):
    velas = {a: ler(a) for a in ATIVOS}
    assert len(velas["BTCUSDT"]) == len(velas["ETHUSDT"]) and velas["BTCUSDT"][-1][0] < ms("2026-12-16T00:00")
    i0 = next(i for i, v in enumerate(velas["BTCUSDT"]) if v[0] >= INICIO)
    i_split = next(i for i, v in enumerate(velas["BTCUSDT"]) if v[0] >= SPLIT)
    i_fim = len(velas["BTCUSDT"]) - 1
    sg = carregar_sinais(velas, i0)
    cod = {a: codigos(sg[a]) for a in ATIVOS}
    comp: dict = {}        # nome -> (tipo, {ativo: Sinal}, protecao)
    originais = {a: sinais_originais(sg[a], cod[a]) for a in ATIVOS}
    for nome in originais["BTCUSDT"]:
        comp[nome] = ("original" if nome.startswith("orig") else "nucleo" if nome.startswith("nucleo") else "conselho",
                      {a: Sinal(*originais[a][nome]) for a in ATIVOS}, True)
    for base, nome in (("orig_TREND", "ENH_TREND"), ("nucleo_deterministico", "ENH_NUCLEO"), ("conselho_mega_brain", "ENH_CONSELHO")):
        comp[nome] = ("aprimorado_experimental", {a: com_nao_operar(velas[a], *originais[a][base]) for a in ATIVOS}, True)
    refs = {a: referencias(velas[a], i0) for a in ATIVOS}
    for r in ("caixa", "comprar_manter", "sma_20_50", "donchian_20_10"):
        comp[r] = ("referencia", {a: Sinal(*refs[a][r]) for a in ATIVOS}, r not in ("caixa", "comprar_manter"))
    for s in SEMENTES_ALEATORIO:
        comp[f"aleatorio_{s:02d}"] = ("controle_aleatorio", {a: Sinal(*aleatorio(len(velas[a]), i0, s, k)) for k, a in enumerate(ATIVOS)}, True)
    resultados, series = {}, {}
    for nome, (tipo, sn, prot) in comp.items():
        r = simular(velas, sn, i0, i_fim, protecao=prot)
        resultados[nome] = {"tipo": tipo, **metricas(r, i_split)}
        series[nome] = {p: diarios(r, velas["BTCUSDT"], i_split, p) for p in ("treino", "teste")}
        print(nome, resultados[nome]["teste"]["retorno_pct"], resultados[nome]["treino"]["retorno_pct"], flush=True)
    # controle aleatório agregado
    alea = [n for n in comp if n.startswith("aleatorio_")]
    rt = np.array([resultados[n]["teste"]["retorno_pct"] for n in alea])
    ensemble = {p: np.mean([series[n][p] for n in alea], axis=0) for p in ("treino", "teste")}
    series["aleatorio_media"] = ensemble
    resultados["aleatorio_media"] = {"tipo": "controle_aleatorio_agregado", "teste": {"retorno_pct": round(float(rt.mean()), 2), "p5": round(float(np.percentile(rt, 5)), 2), "p95": round(float(np.percentile(rt, 95)), 2)},
                                     "treino": {"retorno_pct": round(float(np.mean([resultados[n]["treino"]["retorno_pct"] for n in alea])), 2)}}
    pos_aleatorio = {n: int((rt < resultados[n]["teste"]["retorno_pct"]).sum()) for n in ("orig_TREND", "nucleo_deterministico", "conselho_mega_brain", "ENH_TREND", "ENH_NUCLEO", "ENH_CONSELHO")}
    ctrl = ("comprar_manter", "sma_20_50", "donchian_20_10", "aleatorio_media")
    melhor = max(ctrl, key=lambda n: resultados[n]["teste"]["retorno_pct"])
    # intervalos e veredito
    rng = np.random.default_rng(SEMENTE_BOOT)
    disputa = [n for n, (t, _, _) in comp.items() if t in ("original", "nucleo", "conselho", "aprimorado_experimental")]
    veredito = {}
    for n in disputa:
        x = series[n]["teste"]
        ic_caixa = bootstrap(x, rng)
        ic_ctrl = bootstrap(x - series[melhor]["teste"], rng)
        venc = ic_caixa[0] > 0 and ic_ctrl[0] > 0
        veredito[n] = {"retorno_teste_pct": resultados[n]["teste"]["retorno_pct"], "ic95_dif_vs_caixa_pp": ic_caixa,
                       f"ic95_dif_vs_{melhor}_pp": ic_ctrl, "atende_criterio_vencedor": bool(venc)}
    vencedores = [n for n, v in veredito.items() if v["atende_criterio_vencedor"]]
    # contribuição individual: Shapley exato (6 vozes) e remoção de um por vez; valor = retorno líquido no teste do conselho com a coalizão
    mats = {a: np.stack([cod[a][v] for v in VOZES]) for a in ATIVOS}
    cache_v = {}

    def v_coalizao(S):
        if S in cache_v:
            return cache_v[S]
        if len(S) < 2:
            cache_v[S] = 0.0
            return 0.0
        sn = {}
        for a in ATIVOS:
            e, s_ = regra_vetorial(mats[a][list(S)])
            sn[a] = Sinal(e, s_)
        r = simular(velas, sn, i0, i_fim, True)
        cache_v[S] = metricas(r, i_split)["teste"]["retorno_pct"]
        return cache_v[S]

    n = len(VOZES)
    shap = {a: round(x, 3) for a, x in zip(VOZES, shapley_exato(n, v_coalizao))}
    pleno = tuple(range(n))
    loo = {a: round(v_coalizao(pleno) - v_coalizao(tuple(x for x in pleno if x != j)), 3) for j, a in enumerate(VOZES)}
    # conferência: conselho real == regra vetorial
    ent_v = {a: regra_vetorial(mats[a])[0] for a in ATIVOS}
    conf = all(bool((ent_v[a] == originais[a]["conselho_mega_brain"][0]).all()) for a in ATIVOS)
    res = {"rotulo": "EXPLORATORIO; janela ja examinada; simulacao; sem IA", "periodo_decisoes": ["2025-03-01", "2026-12-15"], "split_teste_desde": "2026-01-01",
           "patrimonio_inicial_usd": PATRIMONIO, "competidores": resultados, "melhor_controle_no_teste": melhor, "n_controles_aleatorios_superados_no_teste_de_20": pos_aleatorio,
           "veredito": veredito, "vencedores": vencedores,
           "conclusao": "sem vencedor" if not vencedores else f"candidatos (exploratorio, sem correcao para {len(disputa)} testes): {vencedores}",
           "n_competidores_em_disputa": len(disputa),
           "contribuicao_individual_conselho_teste_pp": {"shapley_exato": shap, "remocao_de_um": loo, "valor_conselho_completo_pp": v_coalizao(pleno),
                                                           "soma_shapley": round(sum(shap.values()), 3)},
           "conferencia_conselho_real_igual_regra_vetorial": conf}
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: res[k] for k in ("melhor_controle_no_teste", "veredito", "conclusao", "contribuicao_individual_conselho_teste_pp", "conferencia_conselho_real_igual_regra_vetorial")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parents[2] / "docs/homologacao/dados/campeonato.json")
