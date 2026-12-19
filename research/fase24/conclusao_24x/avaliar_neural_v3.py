"""24-X: decomposição da queda da V2 e avaliação da NEURAL V3. Só dados sintéticos, sem rede.

python avaliar_neural_v3.py desenvolvimento   # decomposição e escolha (sementes 0+)
python avaliar_neural_v3.py confirmacao       # uma vez (sementes 2000000+)
"""
from __future__ import annotations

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
sys.path.insert(0, str(AQUI.parents[2] / "src"))

from palacio.aprimoramento import neural_v2 as V2  # noqa: E402
from palacio.aprimoramento import neural_v3 as V3  # noqa: E402

SAIDA = AQUI / "RESULTADO_NEURAL_V3.json"
TAMANHOS = (300, 600, 1000, 2000, 5000)
NULAS = ("gaussiano", "caudas_pesadas", "vol_agrupada", "deriva")
PHIS = (0.05, 0.1, 0.2, 0.3)
ESTRESSE = ("extinta_70", "extinta_50", "inversao_0.3", "inversao_0.15", "deriva_no_fim", "sigma_0.1pct",
            "preco_arredondado")
N = 1000
DEV, CONF = 0, 2_000_000
CANDIDATOS = ("c1", "c2", "c3")


def retornos(familia: str, semente: int, n: int) -> np.ndarray:
    g = np.random.default_rng([semente, *familia.encode()])
    e = g.standard_normal(n)
    r = 0.02 * e
    if familia == "caudas_pesadas":
        r = 0.02 * g.standard_t(3, n) / math.sqrt(3)
    elif familia == "vol_agrupada":
        var = 0.0004
        for i in range(n):
            r[i] = math.sqrt(var) * e[i]
            var = 0.0004 * 0.02 + 0.10 * r[i] ** 2 + 0.88 * var
    elif familia == "deriva":
        r = r + 0.002
    elif familia.startswith("ar_") or familia in ("extinta_70", "extinta_50", "sigma_0.1pct"):
        if familia == "sigma_0.1pct":
            r, phi, ate = 0.001 * e, 0.2, n
        elif familia.startswith("ar_"):
            phi, ate = float(familia[3:]), n
        else:
            phi, ate = 0.3, int(n * int(familia[-2:]) / 100)
        for i in range(1, ate):
            r[i] += phi * r[i - 1]
    elif familia.startswith("inversao_"):
        d = 0.02 * float(familia.split("_")[1])
        r[:n // 2] += d
        r[n // 2:] -= d
    elif familia == "deriva_no_fim":
        r[2 * n // 3:] += 0.3 * 0.02
    return r


def fechamentos(familia: str, semente: int, n: int) -> list[float]:
    c = 100 * np.exp(np.concatenate([[0.0], np.cumsum(retornos(familia, semente, n - 1))]))
    if familia == "preco_arredondado":  # passo de 2 sigma
        c = np.maximum(np.round(c / 4), 1) * 4
    return list(c)


def um(tarefa) -> dict:
    versao, familia, semente, n = tarefa
    c = fechamentos(familia, semente, n)
    ini = time.perf_counter()
    if versao == "v2":
        v = dep = V2.analisar(c)["vantagem"]
    elif versao == "c3":
        v = dep = V3.candidato_c3(c)
    else:
        r = V3.analisar(c, t_recente={"c1": 0.5, "c2": 1.0, "v3": V3.T_RECENTE}[versao])
        v, dep = r["vantagem"], r["dependencia"]
    return {"v": v, "dep": dep, "s": time.perf_counter() - ini}


def taxa(k: int, n: int) -> dict:
    z, p = 1.96, k / n
    centro, meia = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return {"k": int(k), "n": n, "taxa": round(p, 4),
            "ic95": [round(max(0.0, (centro - meia) / (1 + z * z / n)), 4), round((centro + meia) / (1 + z * z / n), 4)]}


def celula(pool, versao, familia, bloco, n, series=N) -> dict:
    casos = pool.map(um, [(versao, familia, bloco + i, n) for i in range(series)], chunksize=25)
    saida = taxa(sum(c["v"] for c in casos), series)
    saida["dependencia"] = round(sum(c["dep"] for c in casos) / series, 4)
    saida["ms"] = round(1000 * float(np.median([c["s"] for c in casos])), 3)
    return saida


# ---------- decomposição da V2 ----------

def phi_n(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2))


def teorico(phi: float, n: int) -> dict:
    """Aproximações assintóticas, gaussiano, n retornos."""
    ganho = math.asin(phi) / math.pi          # acerto de sinal acima de 50%
    fora = n - (100 if n - 1 < 400 else min(200, (n - 1) // 4))
    return {"oraculo_magnitude_unilateral_2.5%": round(phi_n(phi * math.sqrt(n / (1 - phi * phi)) - 1.96), 4),
            "teste_bilateral_2.5%_sem_conhecer_sinal": round(phi_n(phi * math.sqrt(n / (1 - phi * phi)) - 2.241), 4),
            "oraculo_direcao_amostra_toda": round(phi_n(ganho * math.sqrt(n) / 0.5 - 1.96), 4),
            "oraculo_direcao_so_fora_da_amostra_v2": round(phi_n(ganho * math.sqrt(fora) / 0.5 - 1.96), 4)}


def wf_v2(r: np.ndarray, inicio: int):
    """Walk-forward da V2 com treino inicial variável."""
    x, y = r[:-1, None], (r[1:] > 0).astype(float)
    prob = np.empty(len(y) - inicio)
    for a in range(inicio, len(y), V2.PASSO):
        b = min(a + V2.PASSO, len(y))
        prob[a - inicio:b - inicio] = V2._ajustar(x[:a], y[:a])(x[a:b])
    return (prob >= 0.5).astype(float), y[inicio:]


def z_direcao(previsao, alvo) -> float:
    d = V2._acima_do_acaso(previsao, alvo)
    ep = V2._erro_padrao(d)
    return float(d.mean()) / ep if ep else 0.0


def um_decomposicao(tarefa) -> dict:
    semente, n, phi = tarefa
    c = fechamentos(f"ar_{phi}", semente, n)
    r = np.diff(np.log(c))
    comp = V2.analisar(c)
    sem = V2.analisar(c, trava_sobreajuste=False)
    z100 = z_direcao(*wf_v2(r, 100 if len(r) < 400 else min(200, len(r) // 4)))
    sinal = (r > 0).astype(float)
    x, y = r[:-1], r[1:]
    return {"1_v2_completa": comp["vantagem"],
            "2_sem_trava_sobreajuste": sem["vantagem"],
            "3_sem_nenhuma_trava_p2.5%": z100 > 1.96,
            "4_sem_trava_nivel_5%": z100 > 1.645,
            "5_sem_trava_nivel_10%": z100 > 1.282,
            "6_treino_inicial_60": z_direcao(*wf_v2(r, 60)) > 1.96,
            "7_treino_inicial_30": z_direcao(*wf_v2(r, 30)) > 1.96,
            "8_oraculo_phi_direcao_fora_v2": z_direcao(sinal[-len(wf_v2(r, 100)[1]) - 1:-1],
                                                       sinal[-len(wf_v2(r, 100)[1]):]) > 1.96,
            "9_oraculo_phi_direcao_toda": z_direcao(sinal[:-1], sinal[1:]) > 1.96,
            # Neyman-Pearson com phi e sigma conhecidos: soma(x*y) padronizada pelo valor sob H0
            "10_oraculo_phi_magnitude": float(x @ y) / (0.0004 * math.sqrt(len(y))) > 1.96}


def decompor(pool) -> dict:
    saida = {}
    for n, series in ((300, 1000), (1000, 500)):
        casos = pool.map(um_decomposicao, [(DEV + i, n, 0.2) for i in range(series)], chunksize=10)
        saida[f"n{n}"] = {k: taxa(sum(c[k] for c in casos), series) for k in casos[0]}
    saida["v2_por_tamanho_phi_0.2"] = {str(n): celula(pool, "v2", "ar_0.2", DEV, n, 300) for n in TAMANHOS}
    return saida


# ---------- fases ----------

def desenvolvimento(pool) -> dict:
    saida = {"decomposicao_v2": decompor(pool), "candidatos": {}}
    for v in CANDIDATOS:
        nulas = {f"{f}_n{n}": celula(pool, v, f, DEV, n) for n in TAMANHOS for f in NULAS}
        saida["candidatos"][v] = {
            "falsa_vantagem": nulas,
            "maior_limite_superior_nulas": max(x["ic95"][1] for x in nulas.values()),
            "deteccao_phi_0.2": {str(n): celula(pool, v, "ar_0.2", DEV, n) for n in TAMANHOS},
            "extinta_70_n300": celula(pool, v, "extinta_70", DEV, 300)}
    c = saida["candidatos"]
    eleg = [v for v in CANDIDATOS if c[v]["maior_limite_superior_nulas"] <= 0.05]
    meta = [v for v in eleg if c[v]["deteccao_phi_0.2"]["300"]["taxa"] >= 0.8]
    saida["elegiveis"] = eleg
    saida["escolhido"] = (min(meta, key=lambda v: c[v]["extinta_70_n300"]["taxa"]) if meta else
                          max(eleg, key=lambda v: c[v]["deteccao_phi_0.2"]["300"]["taxa"]) if eleg else None)
    return saida


def liquido_futuro(pool, familia: str, series: int = 200) -> dict:
    """Quando alega vantagem, líquido médio por período (long/short, 0,15% por lado) nos 1000 retornos seguintes."""
    liquidos = []
    for i in range(series):
        if familia.startswith("extinta"):  # extinção DENTRO da janela de 300; o futuro é só ruído
            base = retornos(familia, CONF + i, 299)
            ruido = retornos("gaussiano", CONF + i, 1000)
            c = 100 * np.exp(np.concatenate([[0.0], np.cumsum(np.concatenate([base, ruido]))]))
        else:
            c = np.asarray(fechamentos(familia, CONF + i, 1300))
        if V3.analisar(list(c[:300]))["vantagem"]:
            r = np.diff(np.log(c))
            z, _ = V3._limpar(r[:299])
            b = V3._coeficiente(z[:-1], z[1:])[0]
            lado = np.sign(b * r[298:-1])
            liquidos.append(float(np.mean(lado * r[299:]) - V3.CUSTO * np.mean(np.abs(np.diff(lado)))))
    return {"alegacoes": len(liquidos), "series": series,
            "liquido_medio_por_periodo": round(float(np.mean(liquidos)), 6) if liquidos else None,
            "fracao_positiva": round(float(np.mean(np.array(liquidos) > 0)), 4) if liquidos else None}


def confirmacao(pool) -> dict:
    nulas = {f"{f}_n{n}": celula(pool, "v3", f, CONF, n) for n in TAMANHOS for f in NULAS}
    det = {f"phi_{p}": {str(n): celula(pool, "v3", f"ar_{p}", CONF, n) for n in TAMANHOS} for p in PHIS}
    estresse = {f: {v: {str(n): celula(pool, v, f, CONF, n, N if v == "v3" else 500)
                        for n in (300, 1000)} for v in ("v3", "v2")} for f in ESTRESSE}
    curtas = [V3.analisar(fechamentos(f, CONF + i, 300)[:t])["abster"]
              for f in (*NULAS, "ar_0.3") for i, t in enumerate((0, 1, 2, 10, 50, 100, 140, 149) * 5)]
    liquido = {f: liquido_futuro(pool, f) for f in ("ar_0.2", "extinta_70", "sigma_0.1pct", "preco_arredondado")}
    return {"candidato": "c1", "t_recente": V3.T_RECENTE, "falsa_vantagem": nulas, "deteccao": det,
            "maior_limite_superior_nulas": max(x["ic95"][1] for x in nulas.values()),
            "teorico": {f"phi_{p}": {str(n): teorico(p, n) for n in TAMANHOS} for p in PHIS},
            "estresse": estresse, "abstencao_curtas": taxa(sum(curtas), len(curtas)),
            "liquido_apos_custo_1000_seguintes_n300": liquido}


if __name__ == "__main__":
    fase = sys.argv[1]
    out = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {
        "aviso": "sintético; não mede rentabilidade", "sementes": {"desenvolvimento": "0+", "confirmacao": "2000000+"}}
    if fase == "confirmacao" and "confirmacao" in out:
        sys.exit("a confirmação roda uma única vez")
    t = time.perf_counter()
    with Pool(2) as pool:
        out[fase] = {"desenvolvimento": desenvolvimento, "confirmacao": confirmacao}[fase](pool)
    out[fase]["segundos"] = round(time.perf_counter() - t, 1)
    SAIDA.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(out[fase]["segundos"])
