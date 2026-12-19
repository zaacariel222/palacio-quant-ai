"""24-W: VOLUME V1 x V2 nos mesmos casos. Sem rede, sem IA, determinístico.

python avaliar_volume.py PASTA_DIARIOS

Parâmetros: escolhidos SÓ na partição de desenvolvimento (regras em `escolher`). Os números do critério vêm da validação.
Grava RESULTADO_VOLUME.json ao lado deste arquivo.
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.aprimoramento import volume_v2 as V2  # noqa: E402
from palacio.coletivo import cenarios_mercado as M  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402

LEGITIMOS = ("tendencia_alta", "rompimento_verdadeiro", "lateralizacao")


def wilson(k: int, n: int, z: float = 1.959964) -> list[float]:
    if not n:
        return [0.0, 1.0]
    p, d = k / n, 1 + z * z / n
    meio = (p + z * z / (2 * n)) / d
    raio = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, meio - raio), min(1.0, meio + raio)]


def taxa(acertos) -> dict:
    a = list(acertos)
    k, n = sum(map(bool, a)), len(a)
    return {"taxa": round(k / n, 4) if n else None, "k": k, "n": n, "ic95": [round(x, 4) for x in wilson(k, n)]}


def v1_objecao(w) -> bool:
    """O V1 só emite uma objeção ("volume abaixo da média"); é o único alerta que ele tem."""
    ctx = A.Context("X", "1d", w, {}, "janela", datetime.fromtimestamp((w[-1].open_time + M.DIA) / 1000, timezone.utc), None, None)
    return bool(A.volume(ctx).objections)


def _tipico(w, ate: int) -> float:
    return median(v.volume for v in w[ate - 20:ate])


def pico(w, fator: float, sobre: str = "mediana"):
    ref = _tipico(w, len(w) - 1) if sobre == "mediana" else w[-1].volume
    return [*w[:-1], w[-1].model_copy(update={"volume": ref * fator})]


def liquidez(w, fator: float, velas: int = 5):
    return [*w[:-velas], *(v.model_copy(update={"volume": v.volume * fator}) for v in w[-velas:])]


def pico_colapso(w, alta=0.40, volume=15.0, volume_queda=10.0, devolve=1.0, atraso=1):
    """Generalização de M.manipulacao: salto, `atraso - 1` velas paradas no topo e devolução de `devolve` do salto."""
    ini = len(w) - 1 - atraso
    base, typ = w[ini - 1].close, _tipico(w, ini)
    topo = base * (1 + alta)
    fim = topo - devolve * (topo - base)

    def vela(i, o, h, lo, c, vol):
        return w[i].model_copy(update={"open": o, "high": h, "low": lo, "close": c, "volume": vol})

    velas = [vela(ini, base, topo * 1.014, base * 0.99, topo, typ * volume)]
    velas += [vela(ini + j, topo, topo * 1.01, topo * 0.99, topo, typ) for j in range(1, atraso)]
    velas.append(vela(len(w) - 1, topo, topo * 1.007, min(fim, topo) * 0.97, fim, typ * volume_queda))
    return [*w[:ini], *velas]


def pavio(w, alta=0.40, volume=15.0, devolve=1.0):
    """Sobe e devolve dentro de uma única vela diária."""
    base, typ = w[-2].close, _tipico(w, len(w) - 1)
    topo = base * (1 + alta)
    fim = topo - devolve * (topo - base)
    return [*w[:-1], w[-1].model_copy(update={"open": base, "high": topo, "low": base * 0.98, "close": fim, "volume": typ * volume})]


def casos(bib: dict) -> dict:
    return {"legitimos": [w for k in LEGITIMOS for w in bib[k]],
            "base_colapso": bib["lateralizacao"] + bib["tendencia_alta"] + bib["tendencia_baixa"],
            "base_liquidez": bib["lateralizacao"] + bib["tendencia_alta"]}


def escolher(bib: dict) -> dict:
    """Regras de escolha, fixadas antes de olhar a validação. Recebe apenas a biblioteca de desenvolvimento."""
    c = casos(bib)

    def marca(sinal, janelas, p):
        return [sinal in V2.sinais(w, p) for w in janelas]

    def media(x):
        return sum(x) / len(x)

    # H1: maior limiar de pico que ainda detecta >= 95% de 5x a mediana e de 8x o volume da própria vela
    inj = [[pico(w, 5) for w in c["base_colapso"]], [pico(w, 8, "proprio") for w in c["base_colapso"]]]
    k_pico = max((k for k in (2.5, 3.0, 3.5, 4.0)
                  if all(media(marca("pico_anormal", j, replace(V2.PADRAO, pico=k))) >= 0.95 for j in inj)), default=2.5)

    # H3: entre os pares com >= 95% de detecção (natural e simulada), o de menos alarmes em legítimos
    sim = [M.baixa_liquidez(w) for w in c["base_liquidez"]]
    pares = []
    for lv, lm in itertools.product((0.2, 0.3, 0.4), (0.2, 0.3, 0.4)):
        p = replace(V2.PADRAO, liquidez_vela=lv, liquidez_media=lm)
        minimo = min(media(marca("liquidez_insuficiente", bib["baixa_liquidez"], p)), media(marca("liquidez_insuficiente", sim, p)))
        pares.append((minimo >= 0.95, -media(marca("liquidez_insuficiente", c["legitimos"], p)) if minimo >= 0.95 else minimo, -lv, -lm))
    _, _, lv, lm = max(pares)

    # H2: maior detecção média em variações, com Wilson superior <= 5% em legítimos e >= 80% na simulação da 24-V
    base = c["base_colapso"][::3]
    variacoes = [[pico_colapso(w, a, v, v * 2 / 3, d, t) for w in base]
                 for a, v, d, t in itertools.product((0.10, 0.20, 0.40), (4, 8, 15), (0.7, 1.0), (1, 2))]
    original = [M.manipulacao(w) for w in c["base_colapso"]]
    candidatos = []

    def suspeito(janelas, p):  # só a regra em questão: o mesmo que `marca`, bem mais rápido na grade
        return [V2._padrao_suspeito(w[-60:], p) for w in janelas]

    for kv, alta, z, dev, velas in itertools.product((3.0, 4.0, 6.0), (0.06, 0.10, 0.15), (2.0, 3.0, 4.0), (0.5, 0.65, 0.8), (1, 2, 3)):
        p = replace(V2.PADRAO, suspeito_volume=kv, suspeito_alta=alta, suspeito_z=z, suspeito_devolve=dev, suspeito_velas=velas)
        fp = suspeito(c["legitimos"], p)
        if wilson(sum(fp), len(fp))[1] > 0.05 or media(suspeito(original, p)) < 0.80:
            continue
        det = media([media(suspeito(j, p)) for j in variacoes])
        candidatos.append((round(det, 4), -sum(fp), kv, alta, z, dev, -velas))
    if not candidatos:
        raise SystemExit("nenhum candidato cumpre as restrições no desenvolvimento")
    det, _, kv, alta, z, dev, velas = max(candidatos)
    return {"parametros": asdict(V2.Parametros(k_pico, -lv, -lm, kv, alta, z, dev, -velas)),
            "candidatos_viaveis_suspeito": len(candidatos), "deteccao_media_variacoes_dev": det}


def medir(bib: dict) -> dict:
    c = casos(bib)

    def par(janelas, sinal, v1=True):
        return {"v1": taxa(v1_objecao(w) for w in janelas) if v1 else taxa(False for _ in janelas),
                "v2": taxa(sinal in V2.sinais(w) for w in janelas)}

    original = [M.manipulacao(w) for w in c["base_colapso"]]
    det = {
        "pico_colapso_24v__padrao_suspeito": par(original, "padrao_suspeito"),
        # o V1 não tem alerta de pico (só "abaixo da média"): detecção de pico do V1 é zero por construção
        "pico_injetado_5x_mediana__pico_anormal": par([pico(w, 5) for w in c["base_colapso"]], "pico_anormal", v1=False),
        "pico_injetado_8x_proprio__pico_anormal": par([pico(w, 8, "proprio") for w in c["base_colapso"]], "pico_anormal", v1=False),
        "liquidez_natural__liquidez_insuficiente": par(bib["baixa_liquidez"], "liquidez_insuficiente"),
        "liquidez_simulada__liquidez_insuficiente": par([M.baixa_liquidez(w) for w in c["base_liquidez"]], "liquidez_insuficiente"),
    }
    fp = {}
    for nome, janelas in [*((k, bib[k]) for k in LEGITIMOS), ("todos_legitimos", c["legitimos"])]:
        s = [V2.sinais(w) for w in janelas]
        fp[nome] = {"v1_objecao": taxa(v1_objecao(w) for w in janelas), "v2": {k: taxa(k in x for x in s) for k in V2.SINAIS}}

    def curva(sinal, rotulo, valores, gerar, base):
        return [{rotulo: x, **taxa(sinal in V2.sinais(gerar(w, x)) for w in base)} for x in valores]

    b, lb = c["base_colapso"], c["base_liquidez"]
    s = "padrao_suspeito"
    curvas = {
        "pico_x_mediana": curva("pico_anormal", "fator", (2, 3, 3.9, 4, 5, 8, 15), pico, b),
        "pico_x_volume_proprio": curva("pico_anormal", "fator", (2, 3, 4, 5, 8, 15), lambda w, x: pico(w, x, "proprio"), b),
        "liquidez_fator_5_velas": curva("liquidez_insuficiente", "fator", (0.05, 0.1, 0.2, 0.3, 0.4, 0.5), liquidez, lb),
        "liquidez_0.1_por_n_velas": curva("liquidez_insuficiente", "velas", (1, 2, 3, 5, 10), lambda w, x: liquidez(w, 0.1, x), lb),
        "suspeito_tamanho_do_salto": curva(s, "alta", (0.03, 0.06, 0.08, 0.10, 0.15, 0.20, 0.40, 0.80), lambda w, x: pico_colapso(w, alta=x), b),
        "suspeito_volume_do_salto": curva(s, "volume", (1.5, 2, 2.9, 3, 5, 8, 15, 30), lambda w, x: pico_colapso(w, volume=x, volume_queda=x * 2 / 3), b),
        "suspeito_volume_da_queda": curva(s, "volume_queda", (0.5, 1, 3, 10), lambda w, x: pico_colapso(w, volume_queda=x), b),
        "suspeito_fracao_devolvida": curva(s, "devolve", (0.3, 0.5, 0.6, 0.7, 0.8, 1.0, 1.3), lambda w, x: pico_colapso(w, devolve=x), b),
        "suspeito_atraso_em_velas": curva(s, "atraso", (1, 2, 3, 4, 5, 7), lambda w, x: pico_colapso(w, atraso=x), b),
        "suspeito_pavio_uma_vela_por_salto": curva(s, "alta", (0.06, 0.10, 0.20, 0.40), lambda w, x: pavio(w, alta=x), b),
    }
    return {"janelas": {k: len(v) for k, v in bib.items()}, "deteccao": det, "falsos_positivos_em_legitimos": fp, "curvas_v2": curvas}


def criterios(val: dict) -> dict:
    d = val["deteccao"]

    def minimo(chaves, exigido):
        obtido = [d[k]["v2"] for k in chaves]
        pior = min(obtido, key=lambda x: x["taxa"] if x["taxa"] is not None else 0)
        return {"exigido": f">= {exigido:.0%} (estimativa pontual)", "obtido": pior, "passou": all(x["n"] and x["taxa"] >= exigido for x in obtido),
                "limite_inferior_ic95_tambem_passa": all(x["ic95"][0] >= exigido for x in obtido)}

    fp = val["falsos_positivos_em_legitimos"]["todos_legitimos"]["v2"]["padrao_suspeito"]
    return {
        "pico_seguido_de_colapso": minimo(["pico_colapso_24v__padrao_suspeito"], 0.80),
        "pico_injetado": minimo(["pico_injetado_5x_mediana__pico_anormal", "pico_injetado_8x_proprio__pico_anormal"], 0.90),
        "liquidez_baixa": minimo(["liquidez_natural__liquidez_insuficiente", "liquidez_simulada__liquidez_insuficiente"], 0.90),
        "suspeito_em_legitimos": {"exigido": "limite superior do IC95 <= 5%", "obtido": fp, "passou": fp["ic95"][1] <= 0.05},
    }


def avaliar(dados: dict) -> dict:
    dev, val = M.biblioteca(dados, "desenvolvimento"), M.biblioteca(dados, "validacao")
    escolha = escolher(dev)
    if escolha["parametros"] != asdict(V2.PADRAO):
        raise SystemExit(f"volume_v2.PADRAO difere do escolhido no desenvolvimento: {escolha['parametros']}")
    v = medir(val)
    return {"aviso": "exploratório: histórico já examinado; manipulação e picos são simulações artificiais desenhadas por nós; "
                     "não prova detecção real nem rentabilidade",
            "ativos": sorted(dados), "escolha_no_desenvolvimento": escolha, "criterios_validacao": criterios(v),
            "validacao": v, "desenvolvimento": medir(dev)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    dados = {f.stem.replace("_1d", ""): M.ler(f) for f in sorted(Path(sys.argv[1]).glob("*_1d.csv"))}
    if not dados:
        raise SystemExit("nenhum *_1d.csv na pasta")
    out = avaliar(dados)
    Path(__file__).with_name("RESULTADO_VOLUME.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"escolha": out["escolha_no_desenvolvimento"], "criterios": out["criterios_validacao"]}, ensure_ascii=False))
