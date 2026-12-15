"""Fase 22 — avaliação confirmatória das candidatas congeladas (PRE_REGISTRO.md, Seções 5–7). Determinística, sem IA.

    python avaliacao.py DADOS SAIDA.json [--exploratorio] [--perm 1000] [--boot 5000]

Reaproveita o motor do laboratório (research/fase11): mesma regra SMA, mesma convenção temporal
(posição decidida no fechamento t, mantida no retorno de t+1) e mesmo custo por lado.

Escolhas de implementação, fixadas antes de ver resultados:
- dias faltantes dentro da série de um ativo (≤ 1% pelo filtro do universo) repetem o último fechamento;
- T2: uma chave aleatória por dia do calendário; cada ativo reordena os SEUS retornos elegíveis da janela pela
  ordem dessas chaves. Ativos com a mesma cobertura recebem exatamente a mesma permutação (correlação
  preservada); os 40 dias de aquecimento de cada ativo ficam reais.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path
from statistics import NormalDist

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "fase11"))
from estatistica import holm, indices_estacionarios  # noqa: E402
from estrategias import comprar_manter, sma  # noqa: E402
from motor import CUSTO_OFICIAL, metricas, retornos_liquidos  # noqa: E402

CANDIDATAS = {"sma_12_36": (12, 36), "sma_10_40": (10, 40), "sma_10_30": (10, 30), "sma_8_24": (8, 24)}
CONTROLES = {"sma_50_200": (50, 200), "sma_20_50": (20, 50)}
AQUEC = 40
MIN_ATIVOS = 10
INICIO = (date(2020, 1, 1) - date(1970, 1, 1)).days
DIA_MS = 86_400_000
SEMENTE = 22
N_TENTATIVAS = 500
ALFA = 0.05


def sharpe(g) -> float:
    g = np.asarray(g, float)
    sd = g.std(ddof=1) if len(g) > 1 else 0.0
    return float(g.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0


def sharpe_deflacionado(g, n: int = N_TENTATIVAS) -> float:
    """Bailey e López de Prado (2014), Sharpe por período; variância do estimador pela fórmula de Mertens."""
    g = np.asarray(g, float)
    t, sd = len(g), g.std(ddof=1)
    if sd == 0 or t < 3:
        return 0.0
    sr = g.mean() / sd
    z = (g - g.mean()) / g.std()
    assim, curt = float(np.mean(z ** 3)), float(np.mean(z ** 4))
    v = max((1 - assim * sr + (curt - 1) / 4 * sr ** 2) / (t - 1), 1e-18)
    nd, gama = NormalDist(), 0.5772156649
    sr0 = np.sqrt(v) * ((1 - gama) * nd.inv_cdf(1 - 1 / n) + gama * nd.inv_cdf(1 - 1 / (n * np.e)))
    return float(nd.cdf((sr - sr0) / np.sqrt(v)))


def vizinhos(r: int, l: int) -> list[tuple[int, int]]:
    out = []
    for a in (r - 2, r, r + 2):
        for b in (round(0.8 * l), l, round(1.2 * l)):
            if (a, b) != (r, l) and 1 <= a < b:
                out.append((a, b))
    return out


class Painel:
    """Ativos com fechamentos diários contínuos (dia global = open_time // DIA_MS)."""

    def __init__(self, ativos: dict[str, tuple[int, np.ndarray]], min_ativos: int = MIN_ATIVOS):
        self.ativos = ativos
        fim = max(f + len(c) - 1 for f, c in ativos.values())
        cont = np.zeros(fim + 2, int)
        for f, c in ativos.values():
            k = np.arange(len(c) - 1)
            dias = f + 1 + k
            cont[dias[k >= AQUEC - 1]] += 1
        ok = np.nonzero((cont >= min_ativos) & (np.arange(len(cont)) >= INICIO))[0]
        if not len(ok):
            raise ValueError(f"menos de {min_ativos} ativos elegíveis no período")
        self.d0, self.d1 = int(ok[0]), fim
        self.n = self.d1 - self.d0 + 1

    @classmethod
    def ler(cls, pasta: Path, simbolos=None, min_ativos: int = MIN_ATIVOS) -> "Painel":
        ativos = {}
        for arq in sorted(pasta.glob("*.csv")):
            if simbolos and arq.stem not in simbolos:
                continue
            with arq.open() as fh:
                linhas = [(int(r["open_time"]) // DIA_MS, float(r["close"])) for r in csv.DictReader(fh)]
            f = linhas[0][0]
            c = np.full(linhas[-1][0] - f + 1, np.nan)
            for d, v in linhas:
                c[d - f] = v
            for i in range(1, len(c)):                      # repete o último fechamento nos dias faltantes
                if np.isnan(c[i]):
                    c[i] = c[i - 1]
            ativos[arq.stem] = (f, c)
        return cls(ativos, min_ativos)

    def _mascara(self, f: int, n_g: int):
        k = np.arange(n_g)
        dias = f + 1 + k
        return dias, (k >= AQUEC - 1) & (dias >= self.d0) & (dias <= self.d1)

    def carteira(self, sinal, custo=CUSTO_OFICIAL, atraso=0, precos=None, por_ativo=False):
        soma, cont, ativos = np.zeros(self.n), np.zeros(self.n), {}
        for nome, (f, c) in self.ativos.items():
            c = precos[nome] if precos is not None else c
            pos = sinal(c)
            if atraso:
                pos = np.concatenate([np.zeros(atraso), pos[:-atraso]])
            g = retornos_liquidos(c, pos, custo)
            dias, m = self._mascara(f, len(g))
            soma[dias[m] - self.d0] += g[m]
            cont[dias[m] - self.d0] += 1
            if por_ativo:
                ativos[nome] = g[m]
        assert cont.min() > 0, "dia sem ativo elegível dentro da janela"
        return (soma / cont, ativos) if por_ativo else soma / cont

    def permutado(self, chaves: np.ndarray) -> dict[str, np.ndarray]:
        out = {}
        for nome, (f, c) in self.ativos.items():
            r = c[1:] / c[:-1]
            dias, m = self._mascara(f, len(r))
            idx = np.nonzero(m)[0]
            r = r.copy()
            r[idx] = r[idx][np.argsort(chaves[dias[idx]], kind="stable")]
            out[nome] = c[0] * np.concatenate([[1.0], np.cumprod(r)])
        return out


def avaliar(painel: Painel, n_perm: int = 1000, n_boot: int = 5000, n_tentativas: int = N_TENTATIVAS) -> dict:
    bh, bh_ativos = painel.carteira(comprar_manter, por_ativo=True)
    sh_bh = sharpe(bh)
    mbh = metricas(bh).dict()
    todas = {**CANDIDATAS, **CONTROLES}
    series = {n: painel.carteira(sma(*p), por_ativo=True) for n, p in todas.items()}

    # T1: bootstrap estacionário pareado (mesmos índices para estratégia e comprar-e-manter)
    d_obs = {n: sharpe(series[n][0]) - sh_bh for n in todas}
    excede = {n: 0 for n in todas}
    for i in range(n_boot):
        idx = indices_estacionarios(painel.n, 20.0, np.random.default_rng([SEMENTE, i]))
        sb = sharpe(bh[idx])
        for n in todas:
            if (sharpe(series[n][0][idx]) - sb) - d_obs[n] >= d_obs[n]:
                excede[n] += 1
    p_t1 = {n: (1 + excede[n]) / (n_boot + 1) for n in todas}

    # T2: habilidade de tempo contra a mesma estratégia em caminhos sem estrutura temporal
    sh_obs = {n: sharpe(series[n][0]) for n in todas}
    acima = {n: 0 for n in todas}
    fim = max(f + len(c) for f, c in painel.ativos.values()) + 2
    for i in range(n_perm):
        chaves = np.random.default_rng([SEMENTE, 10_000_000 + i]).random(fim)
        precos = painel.permutado(chaves)
        for n, p in todas.items():
            if sharpe(painel.carteira(sma(*p), precos=precos)) >= sh_obs[n]:
                acima[n] += 1
    p_t2 = {n: (1 + acima[n]) / (n_perm + 1) for n in todas}

    familia = {f"{n}|T1": p_t1[n] for n in CANDIDATAS} | {f"{n}|T2": p_t2[n] for n in CANDIDATAS}
    p_holm = holm(familia)

    out = {"janela": {"inicio": str(date.fromordinal(date(1970, 1, 1).toordinal() + painel.d0)),
                      "fim": str(date.fromordinal(date(1970, 1, 1).toordinal() + painel.d1)),
                      "dias": painel.n, "ativos": len(painel.ativos)},
           "comprar_manter": {**mbh, "sharpe": sh_bh}, "estrategias": {}}
    blocos = np.array_split(np.arange(painel.n), 4)
    for n, p in todas.items():
        g, por_ativo = series[n]
        m = metricas(g).dict()
        dif_caro = sharpe(painel.carteira(sma(*p), custo=2 * CUSTO_OFICIAL)) - sharpe(
            painel.carteira(comprar_manter, custo=2 * CUSTO_OFICIAL))
        dif_atraso = sharpe(painel.carteira(sma(*p), atraso=1)) - sh_bh
        viz = {f"sma_{a}_{b}": sharpe(painel.carteira(sma(a, b))) - sh_bh for a, b in vizinhos(*p)}
        sub = [sharpe(g[b]) - sharpe(bh[b]) for b in blocos]
        amplitude = float(np.mean([sharpe(por_ativo[a]) > sharpe(bh_ativos[a]) for a in por_ativo
                                   if len(por_ativo[a]) > 30]))
        janelas = [float(np.prod(1 + g[k:k + 180]) - np.prod(1 + bh[k:k + 180]))
                   for k in range(0, painel.n - 179, 180)]
        dsr = sharpe_deflacionado(g, n_tentativas)
        vz = np.array(list(viz.values()))
        crit = {
            "A1": n in CANDIDATAS and p_holm[f"{n}|T1"] < ALFA and p_holm[f"{n}|T2"] < ALFA,
            "A2": dif_caro > 0,
            "A3": dif_atraso > 0,
            "A4": bool(np.median(vz) > 0 and np.mean(vz > 0) >= 0.75),
            "A5": sum(s > 0 for s in sub) >= 3,
            "A6": amplitude >= 0.55,
            "A7": m["cagr"] > 0 and m["drawdown_max"] > mbh["drawdown_max"],
            "A8": dsr >= 0.95,
            "A9": float(np.mean(np.array(janelas) > 0)) >= 0.5,
        }
        out["estrategias"][n] = {
            "papel": "candidata" if n in CANDIDATAS else "controle (fora da família)",
            **m, "dif_sharpe_vs_bh": d_obs[n], "p_t1": p_t1[n], "p_t2": p_t2[n],
            "p_holm_t1": p_holm.get(f"{n}|T1"), "p_holm_t2": p_holm.get(f"{n}|T2"),
            "dif_sharpe_custo_dobrado": dif_caro, "dif_sharpe_atraso_1d": dif_atraso,
            "vizinhos": viz, "subperiodos": sub, "amplitude": amplitude,
            "janelas_180d_positivas": float(np.mean(np.array(janelas) > 0)), "n_janelas": len(janelas),
            "sharpe_deflacionado": dsr, "criterios": crit,
            "falhou": [k for k, v in crit.items() if not v],
            "veredito": ("aprovada_para_teste_prospectivo" if n in CANDIDATAS and all(crit.values())
                         else "rejeitada" if n in CANDIDATAS else "controle"),
        }
    aprov = [n for n, e in out["estrategias"].items() if e["veredito"] == "aprovada_para_teste_prospectivo"]
    out["decisao"] = {"aprovadas": aprov, "resultado": "acompanhar no teste prospectivo" if aprov else "WAIT"}
    out["parametros"] = {"n_perm": n_perm, "n_boot": n_boot, "semente": SEMENTE, "n_tentativas": n_tentativas,
                         "custo_lado": CUSTO_OFICIAL, "aquecimento": AQUEC, "bloco_medio": 20}
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    dados, saida = Path(args[0]), Path(args[1])
    n_perm = int(args[args.index("--perm") + 1]) if "--perm" in args else 1000
    n_boot = int(args[args.index("--boot") + 1]) if "--boot" in args else 5000
    simbolos = None
    if "--simbolos" in args:
        simbolos = set(args[args.index("--simbolos") + 1].split(","))
    res = avaliar(Painel.ler(dados, simbolos, 1 if "--exploratorio" in args else MIN_ATIVOS), n_perm, n_boot)
    res["exploratorio"] = "--exploratorio" in args
    saida.write_text(json.dumps(res, indent=1, ensure_ascii=False), "utf-8")
    print(json.dumps(res["decisao"], ensure_ascii=False))
