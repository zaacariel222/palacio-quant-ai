"""24-W: mede NEURAL V1 e V2 nos mesmos casos. Sem rede.

python avaliar_neural.py [--dados ../dados24u] [--processos 4]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.aprimoramento import neural_v2 as V2  # noqa: E402
from palacio.coletivo import cenarios_mercado as M  # noqa: E402
from palacio.quant.neural import logistic_baseline  # noqa: E402

NULAS = ("gaussiano", "caudas_pesadas", "vol_agrupada", "deriva")
PHIS = (0.05, 0.1, 0.2, 0.3)
# nome -> argumentos do V2 (comparação das hipóteses H2 e H3)
VARIANTES = {"v2": {}, "h2_dois": {"janelas": (1, 5)}, "h2_quatro": {"janelas": (1, 2, 5, 20)},
             "h3_sem_trava": {"trava_sobreajuste": False}}
# Blocos de sementes disjuntos, todos de desenvolvimento (< 100000): escolha primeiro, confirmação depois.
# O bloco 50000+ foi visto pela 1ª versão (estatística reprovada); a confirmação atual usa 70000+.
ESCOLHA, FINAL = 0, 70_000


def serie(familia: str, semente: int, n: int = 1000) -> list[float]:
    """n log-retornos (n + 1 fechamentos)."""
    g = np.random.default_rng([semente, sum(map(ord, familia))])
    e = g.standard_normal(n)
    r = 0.02 * e
    if familia == "caudas_pesadas":
        r = 0.02 * g.standard_t(3, n) / math.sqrt(3)
    elif familia == "vol_agrupada":  # GARCH(1,1)
        var = 0.0004
        for i in range(n):
            r[i] = math.sqrt(var) * e[i]
            var = 0.0004 * 0.02 + 0.10 * r[i] ** 2 + 0.88 * var
    elif familia == "deriva":
        r = r + 0.002
    elif familia == "assimetrica":
        r = 0.02 * (g.exponential(1.0, n) - 1)
    elif familia.startswith("ar_"):
        phi = float(familia[3:])
        for i in range(1, n):
            r[i] += phi * r[i - 1]
    return list(100 * np.exp(np.concatenate([[0.0], np.cumsum(r)])))


def um_caso(tarefa: tuple[str, int, tuple[str, ...]]) -> dict:
    familia, semente, versoes = tarefa
    c = serie(familia, semente)
    saida = {}
    for v in versoes:
        inicio = time.perf_counter()
        if v == "v1":
            r = logistic_baseline(c)
            saida[v] = {"vantagem": r["test_accuracy"] > r["majority_baseline_accuracy"], "abster": False, "sobreajuste": False}
        else:
            r = V2.analisar(c, **VARIANTES[v])
            saida[v] = {k: r[k] for k in ("vantagem", "abster", "sobreajuste")}
        saida[v]["s"] = time.perf_counter() - inicio
    return saida


def wilson(k: int, n: int) -> list[float]:
    z, p = 1.96, k / n
    centro, meia = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0.0, (centro - meia) / (1 + z * z / n)), 4), round((centro + meia) / (1 + z * z / n), 4)]


def proporcao(k: int, n: int) -> dict:
    return {"k": k, "n": n, "taxa": round(k / n, 4), "ic95": wilson(k, n)}


def medir(pool, bloco: int, versoes: tuple[str, ...], n_nulas: int, n_phi: int) -> dict:
    saida = {v: {"falsa_vantagem": {}, "deteccao": {}, "abstencao": {}, "sobreajuste": {}} for v in versoes}
    tempos = {v: [] for v in versoes}
    for familia in (*NULAS, *(f"ar_{p}" for p in PHIS)):
        nula = familia in NULAS
        n = n_nulas if nula else n_phi
        casos = pool.map(um_caso, [(familia, bloco + i, versoes) for i in range(n)], chunksize=10)
        for v in versoes:
            tempos[v] += [c[v]["s"] for c in casos]
            chave = "falsa_vantagem" if nula else "deteccao"
            saida[v][chave][familia] = proporcao(sum(c[v]["vantagem"] for c in casos), n)
            saida[v]["abstencao"][familia] = round(sum(c[v]["abster"] for c in casos) / n, 4)
            saida[v]["sobreajuste"][familia] = round(sum(c[v]["sobreajuste"] for c in casos) / n, 4)
    for v in versoes:
        f = saida[v]["falsa_vantagem"].values()
        saida[v]["falsa_vantagem_total"] = proporcao(sum(x["k"] for x in f), sum(x["n"] for x in f))
        saida[v]["ms_por_serie_mediana"] = round(1000 * float(np.median(tempos[v])), 2)
    return saida


def um_tamanho(tarefa: tuple[str, int, int]) -> bool:
    familia, semente, n = tarefa
    return V2.analisar(serie(familia, semente, n))["vantagem"]


def outros_tamanhos(pool, n_series: int = 300) -> dict:
    """Robustez fora do desenho: outros comprimentos e uma nula assimétrica (só V2)."""
    saida = {}
    for n in (200, 400, 1000, 3000):
        familias = ("assimetrica",) if n == 1000 else (*NULAS, "assimetrica", "ar_0.2")
        for familia in familias:
            k = sum(pool.map(um_tamanho, [(familia, FINAL + i, n) for i in range(n_series)], chunksize=10))
            saida[f"{familia}_n{n}"] = proporcao(k, n_series)
    return saida


def curtas() -> dict:
    """Abstenção com menos de 150 fechamentos."""
    k = n = 0
    for familia in (*NULAS, "ar_0.3"):
        for i, tamanho in enumerate((0, 1, 2, 10, 50, 100, 140, 149) * 5):
            k += V2.analisar(serie(familia, FINAL + i, 200)[:tamanho])["abster"]
            n += 1
    return proporcao(k, n)


def reais(pasta: Path) -> dict:
    """Só quantas janelas alegam vantagem: não há gabarito."""
    ativos = {}
    for arquivo in sorted(pasta.glob("*_1d.csv")):
        fechos = [v.close for v in M.ler(arquivo)]  # M.ler recusa o período reservado
        janelas = [fechos[i - 1001:i] for i in range(1001, len(fechos) + 1, 250)]
        ativos[arquivo.stem] = {"janelas": len(janelas),
                                "v1": sum(r["test_accuracy"] > r["majority_baseline_accuracy"] for r in map(logistic_baseline, janelas)),
                                "v2": sum(V2.analisar(j)["vantagem"] for j in janelas)}
    return {"aviso": "janelas de 1001 dias com passo 250, sobrepostas e correlacionadas entre ativos; sem gabarito", "ativos": ativos,
            "total": {k: sum(a[k] for a in ativos.values()) for k in ("janelas", "v1", "v2")}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", default=str(RAIZ.parent / "dados24u"))
    ap.add_argument("--processos", type=int, default=4)
    a = ap.parse_args()
    t = time.perf_counter()
    with Pool(a.processos) as pool:
        escolha = medir(pool, ESCOLHA, tuple(VARIANTES), 500, 500)
        final = medir(pool, FINAL, ("v1", "v2"), 1000, 1000)
        tamanhos = outros_tamanhos(pool)
    f, d = final["v2"]["falsa_vantagem_total"], final["v2"]["deteccao"]["ar_0.2"]
    abst = curtas()
    out = {"aviso": "sintético e exploratório; não mede rentabilidade",
           "sementes": {"escolha": f"{ESCOLHA}+", "final": f"{FINAL}+"}, "retornos_por_serie": 1000,
           "escolha": escolha, "final": final, "outros_tamanhos": tamanhos, "abstencao_amostra_insuficiente": abst,
           "criterios": {
               "falsa_vantagem": f["ic95"][1] <= 0.05 and all(x["taxa"] <= 0.05 for x in final["v2"]["falsa_vantagem"].values()),
               "deteccao_phi_0.2": d["taxa"] >= 0.8,
               "abstencao_insuficiente": abst["taxa"] == 1.0}}
    pasta = Path(a.dados)
    if pasta.is_dir():
        out["dados_reais"] = reais(pasta)
    out["segundos_total"] = round(time.perf_counter() - t, 1)
    (AQUI / "RESULTADO_NEURAL.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False))
