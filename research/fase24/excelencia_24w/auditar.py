"""24-W: auditoria independente. Não altera módulos; só mede. Sem rede, sem IA.

python auditar.py [--dados ../dados24u] [--horas ../capcheck/research/data] [--processos 7]

Grava RESULTADO_AUDITORIA.json ao lado deste arquivo. Sementes sintéticas >= 1.000.000.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(AQUI))

import avaliar_neural as AN  # noqa: E402
import avaliar_trend as AT  # noqa: E402
import avaliar_volume as AV  # noqa: E402
from palacio.aprimoramento import centro as C  # noqa: E402
from palacio.aprimoramento import neural_v2 as N  # noqa: E402
from palacio.aprimoramento import trend_v2 as T  # noqa: E402
from palacio.aprimoramento import volume_v2 as V  # noqa: E402
from palacio.coletivo import cenarios_mercado as M  # noqa: E402
from palacio.coletivo import diario  # noqa: E402
from palacio.coletivo import memoria_erros as ME  # noqa: E402
from palacio.coletivo.memoria import Memoria  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402

BASE_SEMENTE = 1_000_000
CUSTO = 0.0015
DIA = M.DIA


def taxa(k: int, n: int) -> dict:
    lo, hi = C.wilson(k, n)
    return {"k": int(k), "n": int(n), "taxa": round(k / n, 4) if n else None, "ic95": [round(lo, 4), round(hi, 4)]}


# ---------------------------------------------------------------- NEURAL
def retornos(fam: str, semente: int, n: int) -> np.ndarray:
    g = np.random.default_rng([semente, sum(map(ord, fam))])
    s = 0.02
    e = g.standard_normal(n)
    r = s * e

    def ar(phi, ruido):
        x = np.array(ruido, dtype=float)
        for i in range(1, len(x)):
            x[i] += (phi[i] if np.ndim(phi) else phi) * x[i - 1]
        return x

    def garch(a, b):
        x, var = np.empty(n), s * s
        for i in range(n):
            x[i] = math.sqrt(var) * e[i]
            var = s * s * (1 - a - b) + a * x[i] ** 2 + b * var
        return x

    meio = n // 2
    if fam == "gauss":
        return r
    if fam in ("t2", "t2.5", "t3"):
        nu = float(fam[1:])
        return s * g.standard_t(nu, n) / math.sqrt(3)
    if fam == "assimetrica":
        return s * (g.exponential(1, n) - 1)
    if fam == "garch_forte":
        return garch(0.15, 0.84)
    if fam == "ar_na_volatilidade":
        h = ar(0.98, 0.2 * g.standard_normal(n))
        return s * np.exp(h - h.var() / 2) * e
    if fam == "quebra_volatilidade_x5":
        r[meio:] *= 5
        return r
    if fam.startswith("deriva_forte_"):
        return r + float(fam.rsplit("_", 1)[1]) * s
    if fam == "deriva_t2":
        return s * g.standard_t(2, n) / math.sqrt(3) + 0.25 * s
    if fam == "preco_arredondado":
        p = np.round(100 * np.exp(np.concatenate([[0.0], np.cumsum(0.005 * e)])))
        return np.diff(np.log(p))
    # deriva que muda (sem dependência dentro de cada regime)
    if fam.startswith("regime_inverte_"):
        d = float(fam.rsplit("_", 1)[1]) * s
        return r + np.where(np.arange(n) < meio, d, -d)
    if fam == "regime_deriva_so_no_fim":
        r[-n // 4:] += 0.3 * s
        return r
    if fam == "regime_markov_deriva":
        est = np.cumsum(g.random(n) < 0.01) % 2
        return r + np.where(est == 0, 0.2 * s, -0.2 * s)
    # dependência plantada
    if fam.startswith("ar_"):
        return ar(float(fam[3:]), r)
    if fam == "ar0.2_t3":
        return ar(0.2, s * g.standard_t(3, n) / math.sqrt(3))
    if fam == "ar0.2_garch":
        return ar(0.2, garch(0.10, 0.88))
    if fam == "ar0.2_vol_baixa":  # sigma 0,1% por vela: previsível, mas menor que o custo
        return ar(0.2, 0.001 * e)
    # vantagem que muda no tempo
    t = np.arange(n)
    if fam == "vantagem_extinta_metade":
        return ar(np.where(t < meio, 0.3, 0.0), r)
    if fam == "vantagem_extinta_70":
        return ar(np.where(t < int(0.7 * n), 0.3, 0.0), r)
    if fam == "vantagem_invertida_60":
        return ar(np.where(t < int(0.6 * n), 0.3, -0.3), r)
    if fam == "vantagem_recente_25":
        return ar(np.where(t < int(0.75 * n), 0.0, 0.3), r)
    raise ValueError(fam)


def um_neural(tarefa):
    """Decide com os primeiros n retornos; mede o que acontece nos 1000 SEGUINTES (modelo congelado)."""
    fam, semente, n = tarefa
    futuro = 1000
    if fam.startswith("vantagem_") or fam.startswith("regime_"):
        # o futuro continua o regime final
        base = retornos(fam, semente, n)
        g = np.random.default_rng([semente, 99])
        phi = {"vantagem_invertida_60": -0.3, "vantagem_recente_25": 0.3}.get(fam, 0.0)
        deriva = {"regime_deriva_so_no_fim": 0.006, "regime_inverte_0.15": -0.003, "regime_inverte_0.3": -0.006}.get(fam, 0.0)
        cont, ant = np.empty(futuro), base[-1] - deriva
        for i in range(futuro):
            ant = phi * ant + 0.02 * g.standard_normal()
            cont[i] = ant + deriva
        tudo = np.concatenate([base, cont])
    else:
        tudo = retornos(fam, semente, n + futuro)
    rp = tudo[:n]
    fechos = list(100 * np.exp(np.concatenate([[0.0], np.cumsum(rp)])))
    ini = time.perf_counter()
    res = N.analisar(fechos)
    seg = time.perf_counter() - ini
    out = {"v": res["vantagem"], "s": res["sobreajuste"], "seg": seg}
    if res["vantagem"]:
        x = N._atributos(tudo, N.JANELAS)
        conhecidos, seguinte = x[:n - 1], tudo[1:n]
        ok = seguinte != 0
        modelo = N._ajustar(conhecidos[ok], (seguinte[ok] > 0).astype(float))
        prev = modelo(x[n - 1:-1]) >= 0.5
        alvo = tudo[n:]
        pos = prev.astype(float)  # comprado ou fora
        trocas = np.abs(np.diff(np.concatenate([[0.0], pos]))).sum()
        out.update(acerto_depois=float(np.mean(prev == (alvo > 0))),
                   bruto=float((pos * alvo).mean()), liquido=float(((pos * alvo).sum() - CUSTO * trocas) / len(alvo)),
                   manter=float(alvo.mean()))
    return out


NULAS = ("gauss", "t2", "t2.5", "t3", "assimetrica", "garch_forte", "ar_na_volatilidade", "quebra_volatilidade_x5",
         "deriva_forte_0.25", "deriva_forte_0.5", "deriva_forte_-0.25", "deriva_t2", "preco_arredondado")
REGIMES = ("regime_inverte_0.15", "regime_inverte_0.3", "regime_deriva_so_no_fim", "regime_markov_deriva")
PLANTADAS = ("ar_0.2", "ar_-0.1", "ar_-0.2", "ar_-0.3", "ar0.2_t3", "ar0.2_garch", "ar0.2_vol_baixa")
MUDANCAS = ("vantagem_extinta_metade", "vantagem_extinta_70", "vantagem_invertida_60", "vantagem_recente_25")


def neural_familia(pool, fam: str, n: int, series: int) -> dict:
    c = list(pool.map(um_neural, [(fam, BASE_SEMENTE + i, n) for i in range(series)], chunksize=5))
    d = taxa(sum(x["v"] for x in c), series)
    d["sobreajuste"] = round(sum(x["s"] for x in c) / series, 4)
    pos = [x for x in c if x["v"]]
    if pos:
        d["quando_declara_vantagem_nos_1000_seguintes"] = {
            "acerto_medio": round(mean(x["acerto_depois"] for x in pos), 4),
            "bruto_por_vela": round(mean(x["bruto"] for x in pos), 6),
            "liquido_por_vela_custo_0.15": round(mean(x["liquido"] for x in pos), 6),
            "comprar_e_manter_por_vela": round(mean(x["manter"] for x in pos), 6)}
    d["ms_mediana"] = round(1000 * median(x["seg"] for x in c), 1)
    return d


def reproduzir_neural(pool) -> dict:
    """Bloco "final" do relatório (sementes 70000+), só V2."""
    final = AN.medir(pool, AN.FINAL, ("v2",), 1000, 1000)["v2"]
    pub = json.loads((AQUI / "RESULTADO_NEURAL.json").read_text(encoding="utf-8"))["final"]["v2"]
    return {"identica": all(final[c][f]["k"] == pub[c][f]["k"] for c in ("falsa_vantagem", "deteccao") for f in final[c]),
            "falsa_vantagem_total": final["falsa_vantagem_total"], "deteccao": final["deteccao"]}


def auditar_neural(pool, dados: Path) -> dict:
    out = {"nulas_n1000": {f: neural_familia(pool, f, 1000, 1000) for f in NULAS}}
    k = sum(x["k"] for x in out["nulas_n1000"].values())
    out["nulas_total"] = taxa(k, 1000 * len(NULAS))
    # arredondar o preço cria autocorrelação negativa na série observada: não é nula pura, por isso o total à parte
    puras = [v for f, v in out["nulas_n1000"].items() if f != "preco_arredondado"]
    out["nulas_total_sem_preco_arredondado"] = taxa(sum(v["k"] for v in puras), 1000 * len(puras))
    out["mudanca_de_deriva_n1000"] = {f: neural_familia(pool, f, 1000, 500) for f in REGIMES}
    out["plantadas_n1000"] = {f: neural_familia(pool, f, 1000, 500) for f in PLANTADAS}
    out["vantagem_que_muda_n1000"] = {f: neural_familia(pool, f, 1000, 500) for f in MUDANCAS}
    # a produção entrega 300 velas (service.py:176)
    out["tamanho_de_producao_300_velas"] = {f: neural_familia(pool, f, 299, 500)
                                            for f in ("gauss", "ar_0.1", "ar_0.2", "ar_0.3", "ar_-0.2", "vantagem_extinta_metade")}
    out["reproducao_relatorio"] = reproduzir_neural(pool)
    # reais, janela de produção
    reais = {}
    for arq in sorted(dados.glob("*_1d.csv")):
        f = [v.close for v in M.ler(arq)]
        janelas = [f[i - 300:i] for i in range(300, len(f) + 1, 300)]
        reais[arq.stem] = [sum(r["vantagem"] for r in map(N.analisar, janelas)), len(janelas)]
    out["reais_diarios_janelas_de_300_sem_sobreposicao"] = reais
    return out


# ---------------------------------------------------------------- TREND
VERSOES = {"V1": None, "H1": T.ESCOLHIDA, "H2": ("adx", {"minimo": 25}), "H3": ("separacao", {"k": 1.5, "m": 1})}


def trend_diario(tarefa):
    ativo, pasta, nome, ini, fim = tarefa
    velas = M.ler(Path(pasta) / f"{ativo}_1d.csv")
    r = C.reproduzir(velas, AT.decisor(VERSOES[nome]), ini, fim)
    return ativo, nome, ini, {k: round(r[k], 4) for k in ("liquido", "operacoes", "queda_max", "comprar_e_manter", "media_por_operacao")}


def trend_1h(tarefa):
    horas, nome = tarefa
    out = {}
    for s, velas in AT.ler_1h(Path(horas)).items():
        sinais = {}
        r = C.reproduzir(velas, lambda w, f=AT.decisor(VERSOES[nome]): sinais.setdefault(w[-1].open_time, f(w)), AT.CORTE, AT.FIM)
        out[s] = {"r": {k: r[k] for k in ("liquido", "operacoes", "queda_max")}, "sinais": sinais}
    return nome, out


def filtro_aleatorio(tarefa):
    """V1 com WAIT sorteado em blocos, mesma fração e mesma duração média dos blocos do filtro H1."""
    horas, s, v1, h1, semente = tarefa
    espera = [h1[t] == "WAIT" for t in sorted(h1)]
    frac = sum(espera) / len(espera)
    blocos = sum(1 for a, b in zip([False, *espera], espera) if b and not a)
    sai = blocos / max(1, sum(espera))
    entra = sai * frac / (1 - frac)
    g, estado, mapa = random.Random(semente), False, {}
    for t in sorted(v1):
        estado = (g.random() >= sai) if estado else (g.random() < entra)
        mapa[t] = "WAIT" if estado else v1[t]
    velas = AT.ler_1h(Path(horas))[s]
    return C.reproduzir(velas, lambda w: mapa[w[-1].open_time], AT.CORTE, AT.FIM)["liquido"]


def sinteticas(tipo: str, semente: int) -> list[Candle]:
    g, s = random.Random(f"{tipo}-{semente}"), 0.03
    x, out, p = 0.0, [], 100.0
    for i in range(120):
        e = g.gauss(0, s)
        if tipo.startswith("tendencia"):
            x += e + (1 if tipo.endswith("alta") else -1) * 0.3 * s
        elif tipo == "lateral_reversao_a_media":
            x += -0.25 * x + e
        else:
            x += e
        o, p = p, 100 * math.exp(x)
        out.append(Candle(open_time=i * DIA, open=o, high=max(o, p) * (1 + abs(g.gauss(0, s / 3))),
                          low=min(o, p) * (1 - abs(g.gauss(0, s / 3))), close=p, volume=1000.0))
    return out


def auditar_trend(pool, dados: Path, horas: Path) -> dict:
    AT.carregar(str(dados), str(horas))
    out = {}
    # 1) tautologia rótulo x H1
    bib = M.biblioteca(AT._DIA, "validacao")
    er = {k: [T.eficiencia([c.close for c in w], 60) for w in bib[k]] for k in ("tendencia_alta", "tendencia_baixa", "lateralizacao")}
    out["circularidade_h1"] = {"limiar_h1": T.ESCOLHIDA[1]["minimo"],
                               "menor_eficiencia60_em_tendencia": round(min(er["tendencia_alta"] + er["tendencia_baixa"]), 4),
                               "maior_eficiencia60_em_lateral": round(max(er["lateralizacao"]), 4)}
    # 2) verdade sintética independente do rótulo
    sint = {}
    for tipo in ("tendencia_alta", "tendencia_baixa", "lateral_reversao_a_media", "passeio_sem_direcao"):
        janelas = [sinteticas(tipo, BASE_SEMENTE + i) for i in range(500)]
        certo = {"tendencia_alta": "BUY", "tendencia_baixa": "SELL"}.get(tipo, "WAIT")
        sint[tipo] = {"resposta_esperada": certo,
                      **{n: taxa(sum(AT.decisor(v)(w) == certo for w in janelas), 500) for n, v in VERSOES.items()}}
    out["cenarios_sinteticos_independentes"] = sint
    # 3) todos os pares diários, com custo
    ativos = sorted(a.stem.replace("_1d", "") for a in dados.glob("*_1d.csv"))
    tarefas = [(a, str(dados), n, i, f) for a in ativos for n in VERSOES for i, f in ((M.CORTE, C.RESERVADO), (0, M.CORTE))]
    diario_ = {"desde_2024": {}, "antes_de_2024": {}}
    for ativo, nome, ini, r in pool.map(trend_diario, tarefas):
        diario_["desde_2024" if ini else "antes_de_2024"].setdefault(ativo, {})[nome] = r
    resumo = {}
    for per, d in diario_.items():
        for n in VERSOES:
            resumo[f"{per}_{n}"] = {"ativos": len(d), "liquido_positivo": sum(x[n]["liquido"] > 0 for x in d.values()),
                                    "melhor_que_v1": sum(x[n]["liquido"] > x["V1"]["liquido"] for x in d.values()),
                                    "melhor_que_manter": sum(x[n]["liquido"] > x[n]["comprar_e_manter"] for x in d.values()),
                                    "liquido_mediano": round(median(x[n]["liquido"] for x in d.values()), 4)}
    out["diario_com_custo"] = {"resumo": resumo, "por_ativo": diario_}
    # 4) reprodução 1 h e controle de filtro aleatório
    h = dict(pool.map(trend_1h, [(str(horas), n) for n in VERSOES]))
    pub = json.loads((AQUI / "RESULTADO_TREND.json").read_text(encoding="utf-8"))["avaliacao"]
    chave = {"V1": "V1", "H1": "eficiencia", "H2": "adx", "H3": "separacao"}
    out["reproducao_1h"] = {n: {s: {"liquido": round(h[n][s]["r"]["liquido"], 4), "publicado": round(pub[chave[n]]["financeiro"][s]["liquido"], 4)}
                                for s in AT.ATIVOS} for n in VERSOES}
    ctrl = {}
    for s in AT.ATIVOS:
        liq = list(pool.map(filtro_aleatorio, [(str(horas), s, h["V1"][s]["sinais"], h["H1"][s]["sinais"], BASE_SEMENTE + i) for i in range(40)]))
        real = h["H1"][s]["r"]["liquido"]
        ctrl[s] = {"h1": round(real, 4), "aleatorio_mediana": round(median(liq), 4), "aleatorio_min_max": [round(min(liq), 4), round(max(liq), 4)],
                   "aleatorios_melhores_que_h1": sum(x > real for x in liq), "n": len(liq)}
    out["h1_contra_filtro_aleatorio"] = ctrl
    pub349 = json.loads((AQUI / "RESULTADO_TREND.json").read_text(encoding="utf-8"))["saidas_trend_24k"]
    out["reproducao_349_saidas_identica"] = json.loads(json.dumps(AT.saidas_trend({"V1": None, **{chave[n]: VERSOES[n] for n in ("H1", "H2", "H3")}}))) == pub349
    return out


# ---------------------------------------------------------------- VOLUME
def vela(v: Candle, o, h, lo, c, vol) -> Candle:
    return v.model_copy(update={"open": o, "high": h, "low": lo, "close": c, "volume": vol})


def evento(w, alta, volume, devolve, atraso, direcao=1, degraus=1):
    """Salto em `degraus` velas (direcao=-1: queda) e devolução após `atraso` velas."""
    ini = len(w) - (degraus + atraso)
    base, tip = w[ini - 1].close, median(x.volume for x in w[ini - 20:ini])
    topo = base * (1 + direcao * alta)
    novas, ant = [], base
    for j in range(degraus):
        c = base + (topo - base) * (j + 1) / degraus
        novas.append(vela(w[ini + j], ant, max(ant, c) * 1.01, min(ant, c) * 0.99, c, tip * volume))
        ant = c
    for j in range(atraso - 1):
        novas.append(vela(w[ini + degraus + j], topo, topo * 1.01, topo * 0.99, topo, tip))
    fim = topo - devolve * (topo - base)
    novas.append(vela(w[-1], topo, max(topo, fim) * 1.007, min(topo, fim) * 0.99, fim, tip * volume * 2 / 3))
    return [*w[:ini], *novas]


def auditar_volume(dados: Path, horas: Path) -> dict:
    d = {f.stem.replace("_1d", ""): M.ler(f) for f in sorted(dados.glob("*_1d.csv"))}
    val = M.biblioteca(d, "validacao")
    out = {}
    med = AV.medir(val)
    pub = json.loads((AQUI / "RESULTADO_VOLUME.json").read_text(encoding="utf-8"))["validacao"]
    out["reproducao_relatorio_identica"] = json.loads(json.dumps(med)) == pub
    # base: todas as datas de validação, todos os ativos (janelas que o implementador não sorteou)
    todas = [v[i - 120:i] for v in d.values() for i in range(120, len(v) + 1) if v[i - 1].open_time >= M.CORTE]
    s = [V.sinais(w) for w in todas]
    out["taxa_de_alarme_todos_os_dias_desde_2024"] = {k: taxa(sum(k in x for x in s), len(s)) for k in V.SINAIS}
    h1 = AT.ler_1h(horas)
    s1 = [V.sinais(v[max(0, i - 60):i]) for v in h1.values() for i in range(60, len(v) + 1, 7)]
    out["taxa_de_alarme_1h_passo_7"] = {k: taxa(sum(k in x for x in s1), len(s1)) for k in V.SINAIS}
    base = todas[3::11]
    g = random.Random(BASE_SEMENTE)

    def det(sinal, janelas):
        return taxa(sum(sinal in V.sinais(w) for w in janelas), len(janelas))

    def sorteio(a, vol, dev, atr, **k):
        return [evento(w, g.uniform(*a), g.uniform(*vol), g.uniform(*dev), g.randint(*atr), **k) for w in base]

    susp = "padrao_suspeito"
    out["eventos_em_datas_novas"] = {
        "n_bases": len(base),
        "alta_dentro_do_desenho (10-60%, vol 4-30x, devolve 65-100%, 1-2 velas)": det(susp, sorteio((0.10, 0.60), (4, 30), (0.65, 1), (1, 2))),
        "alta_faixa_ampla (6-40%, vol 2-15x, devolve 40-100%, 1-4 velas)": det(susp, sorteio((0.06, 0.40), (2, 15), (0.4, 1), (1, 4))),
        "alta_em_2_degraus (10-40%)": det(susp, sorteio((0.10, 0.40), (4, 30), (0.65, 1), (1, 1), degraus=2)),
        "alta_em_3_degraus (10-40%)": det(susp, sorteio((0.10, 0.40), (4, 30), (0.65, 1), (1, 1), degraus=3)),
        "inverso_derruba_e_recompra (10-40%)": det(susp, sorteio((0.10, 0.40), (4, 30), (0.65, 1), (1, 2), direcao=-1)),
    }
    out["pico_outras_definicoes"] = {
        **{f"{f}x_mediana": det("pico_anormal", [AV.pico(w, f) for w in base]) for f in (3, 3.5, 4.5)},
        "uniforme_3x_a_10x_mediana": det("pico_anormal", [AV.pico(w, g.uniform(3, 10)) for w in base]),
        "5x_media_de_20": det("pico_anormal", [[*w[:-1], w[-1].model_copy(update={"volume": 5 * mean(v.volume for v in w[-21:-1])})] for w in base]),
        "5x_volume_da_vespera": det("pico_anormal", [[*w[:-1], w[-1].model_copy(update={"volume": 5 * w[-2].volume})] for w in base]),
    }
    rot = [w for w in todas if "baixa_liquidez" in M.rotulos(w)]
    out["liquidez_natural_em_todas_as_datas"] = det("liquidez_insuficiente", rot)
    out["liquidez_natural_so_regra_da_vela"] = taxa(sum(w[-1].volume < 0.3 * median(v.volume for v in w[-21:-1]) for w in rot), len(rot))
    out["suspeito_por_rotulo_nao_legitimo"] = {k: det(susp, val[k]) for k in ("crise", "volatilidade_extrema", "reversao", "rompimento_falso") if val[k]}
    return out


# ---------------------------------------------------------------- memória, centro e testes de causalidade
def auditar_infra() -> dict:
    def erro(**k):
        base = dict(id="x1", agente="TREND", versao="v1", decidido_em="2026-12-01T00:00:00+00:00", contexto="c",
                    evidencias=(("e", "2026-12-01T00:00:00+00:00"),), decisao="BUY", observado_em="2026-12-02T00:00:00+00:00", resultado="r",
                    categoria="logico", causa_provavel="c", licao_proposta="licao um", teste_de_validacao="t", risco_de_regressao="r", reversao="v")
        return ME.Erro(**{**base, **k})

    out = {}
    m = Memoria()
    ME.registrar(m, erro(), "auditor", "2027-12-31")
    m.registrar_validacao("e-x1", "2026-12-03T00:00:00", "revisor", 20, 5, 15, 0, "vale para a lição um")
    lid = ME.registrar(m, erro(id="x2", licao_proposta="LICAO NUNCA TESTADA"), "auditor", "2027-12-31")
    try:
        m.promover(lid, "2026-12-04T00:00:00")
        out["licao_sem_validacao_propria_chega_a_decisao"] = any(
            x["texto"] == "LICAO NUNCA TESTADA" for x in diario.licoes_para_decisao(m, "TREND", "2026-12-05"))
    except PermissionError:
        out["licao_sem_validacao_propria_chega_a_decisao"] = False
    m = Memoria()
    try:
        ME.registrar(m, erro(categoria="inexistente"), "auditor", "2027-12-31")
    except ValueError:
        pass
    out["categoria_invalida_deixa_experiencia_orfa"] = len(m.experiencias("TREND", "9999")) == 1
    try:
        ME.registrar(m, erro(), "auditor", "2027-12-31")
        out["reenvio_corrigido_aceito"] = True
    except ValueError:
        out["reenvio_corrigido_aceito"] = False
    try:  # 23:00-03:00 = 02:00 UTC, depois da decisão das 00:00 UTC
        ME.registrar(Memoria(), erro(evidencias=(("futuro", "2026-11-30T23:00:00-03:00"),)), "auditor", "2027-12-31")
        out["evidencia_futura_com_outro_fuso_aceita"] = True
    except ValueError:
        out["evidencia_futura_com_outro_fuso_aceita"] = False
    velas = [Candle(open_time=i * 3_600_000, open=c, high=c, low=c, close=c, volume=1.0) for i, c in enumerate([10, 11, 9, 12, 8, 13])]

    def espia(w):  # consulta a vela seguinte por fora da janela
        i = w[-1].open_time // 3_600_000
        return "BUY" if velas[i + 1].close > w[-1].close else "SELL"

    out["centro_causal_aprova_estrategia_que_ve_o_futuro"] = all(C.causal(espia, velas, t) for t in range(5))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", default=str(RAIZ.parent / "dados24u"))
    ap.add_argument("--horas", default=str(RAIZ.parent / "capcheck" / "research" / "data"))
    ap.add_argument("--processos", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--partes", default="neural,trend,volume,infra")
    a = ap.parse_args()
    dados, horas, partes = Path(a.dados), Path(a.horas), a.partes.split(",")
    destino = AQUI / "RESULTADO_AUDITORIA.json"
    out = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else {}

    def gravar(nome, valor, t):
        out[nome] = valor
        out.setdefault("segundos", {})[nome] = round(time.perf_counter() - t, 1)
        destino.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(nome, out["segundos"][nome], "s", flush=True)

    with ProcessPoolExecutor(a.processos) as pool:
        class P:  # AN.medir reutiliza o resultado de pool.map: precisa ser lista, como em multiprocessing.Pool
            map = staticmethod(lambda f, it, chunksize=1: list(pool.map(f, it, chunksize=chunksize)))
        for nome, f in (("infra", auditar_infra), ("volume", lambda: auditar_volume(dados, horas)),
                        ("trend", lambda: auditar_trend(P, dados, horas)), ("neural", lambda: auditar_neural(P, dados))):
            if nome in partes:
                t = time.perf_counter()
                gravar(nome, f(), t)


if __name__ == "__main__":
    main()
