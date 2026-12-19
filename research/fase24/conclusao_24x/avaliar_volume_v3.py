"""24-X: VOLUME V3 x V2 em BTC/ETH 1 h. Sem rede, sem IA, determinístico (2 processos).

python avaliar_volume_v3.py dev PASTA_1H         # escolhe o candidato só com dados anteriores a 2025-03-01
python avaliar_volume_v3.py confirmar PASTA_1H   # roda UMA vez; recusa se já houver confirmação gravada

Definições, fixadas antes da primeira execução:
* Partições pelo tempo da vela avaliada. Desenvolvimento: antes de 2025-03-01. Confirmação: de 2025-03-01 em diante.
  Nada a partir de 2026-12-16. Só entram velas com 721 anteriores. A janela do detector pode olhar antes da fronteira (passado).
* Injeção: vela s sorteada (semente fixa, 600 por ativo). sigma = desvio dos retornos das 720 velas anteriores; volume de s =
  m x mediana da mesma hora nos 30 dias anteriores; fechamento = base x (1 +/- k sigma). Devolve fração f ~ U[0,8; 1,0] em linha
  reta em d ~ {1,2,3} velas, que mantêm o volume original. Pavios relativos originais preservados. Detectado = `padrao_suspeito`
  em alguma vela de s até s+d. Mesmos s, f, d para todas as células, candidatos e V2.
* Falsos positivos naturais: fração de TODAS as velas da partição, sem injeção, com `padrao_suspeito` (estimativa pontual <= 0,5%).
* Rompimento legítimo (critério): retorno da vela s >= 4 sigma(720) e fechamento de s+24 >= fechamento de s. O caminho entre as
  duas não é filtrado, para o rótulo não repetir a regra do detector. Alerta = `padrao_suspeito` em alguma vela de s a s+3.
  Critério: limite superior de Wilson 95% <= 5%. Secundário (só relatado): além disso, todos os fechamentos até s+24 acima do meio
  do salto. Movimentos sobrepostos não são removidos.
* Escolha (desenvolvimento): entre os candidatos que cumprem os três critérios (k=6, m=6 de alta >= 80%; naturais <= 0,5%;
  legítimos IC superior <= 5%), a maior detecção média na grade 3x3 de alta e queda; empate: menos alertas naturais. Se nenhum
  cumprir: o de maior detecção principal entre os que cumprem os dois critérios de alarme; se nenhum, o de menos alarmes naturais.
"""
from __future__ import annotations

import csv
import json
import math
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from statistics import median, pstdev

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.aprimoramento import volume_v2 as V2  # noqa: E402
from palacio.aprimoramento import volume_v3 as V3  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402

SAIDA = Path(__file__).with_name("RESULTADO_VOLUME_V3.json")
HORA = 3_600_000
ms = lambda a, m, d: int(datetime(a, m, d, tzinfo=timezone.utc).timestamp() * 1000)  # noqa: E731
CORTE, LIMITE = ms(2025, 3, 1), ms(2026, 12, 16)
AQUECE, SITIOS, SEMENTE = 721, 600, 24_240
GRADE = [(k, m) for k in (4, 6, 10) for m in (3, 6, 12)]


def ler(caminho: Path) -> list[Candle]:
    with open(caminho, newline="") as f:
        velas = [Candle(open_time=int(r["t"]), open=r["o"], high=r["h"], low=r["l"], close=r["c"], volume=r["v"])
                 for r in csv.DictReader(f)]
    return [v for v in velas if v.open_time < LIMITE]


def iso(t: int) -> str:
    return datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def wilson(k: int, n: int, z: float = 1.959964) -> list[float]:
    if not n:
        return [0.0, 1.0]
    p, d = k / n, 1 + z * z / n
    meio = (p + z * z / (2 * n)) / d
    raio = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, meio - raio), min(1.0, meio + raio)]


def taxa(par) -> dict:
    k, n = par
    return {"taxa": round(k / n, 5) if n else None, "k": k, "n": n, "ic95": [round(x, 5) for x in wilson(k, n)]}


def sigma720(velas, s) -> float:
    f = [v.close for v in velas[s - 721:s]]
    return pstdev([b / a - 1 for a, b in zip(f, f[1:])])


def mediana_hora(velas, s) -> float:
    """Mediana do volume na mesma hora do dia nos 30 dias anteriores a s."""
    t = velas[s].open_time
    return median(v.volume for v in velas[max(0, s - 24 * 31):s]
                  if (t - v.open_time) % V3.DIA == 0 and t - v.open_time <= 30 * V3.DIA)


def injetar(velas, s, k, m, sentido, f, d) -> list[Candle]:
    """Cópia de velas[:s+d+1] com o salto em s e a devolução em s+1..s+d."""
    base = velas[s - 1].close
    topo = base * (1 + sentido * k * sigma720(velas, s))
    precos = [base, topo, *(topo - (topo - base) * f * j / d for j in range(1, d + 1))]
    novas = []
    for j in range(d + 1):
        v, o, c = velas[s + j], precos[j], precos[j + 1]
        dados = {"open": o, "close": c, "high": max(o, c) * v.high / max(v.open, v.close),
                 "low": min(o, c) * v.low / min(v.open, v.close)}
        if j == 0:
            dados["volume"] = m * mediana_hora(velas, s)
        novas.append(v.model_copy(update=dados))
    return [*velas[:s], *novas]


def indices(velas, particao: str) -> list[int]:
    return [i for i in range(AQUECE, len(velas)) if (velas[i].open_time < CORTE) == (particao == "dev")]


def sitios(velas, particao: str, ativo: str) -> list[tuple[int, float, int]]:
    idx = indices(velas, particao)
    validos = idx[:-4]
    r = random.Random(f"{SEMENTE}-{particao}-{ativo}")
    return [(s, r.uniform(0.8, 1.0), r.choice((1, 2, 3))) for s in sorted(r.sample(validos, SITIOS))]


def rompimentos(velas, particao: str) -> dict:
    idx = set(indices(velas, particao))
    criterio, estrito = [], []
    for s in sorted(idx):
        if s + 24 not in idx:
            continue
        base, c = velas[s - 1].close, velas[s].close
        if c <= base or c / base - 1 < 4 * sigma720(velas, s) or velas[s + 24].close < c:
            continue
        criterio.append(s)
        if all(velas[j].close >= (base + c) / 2 for j in range(s + 1, s + 25)):
            estrito.append(s)
    return {"criterio": criterio, "secundario": estrito}


def detectores(nomes):
    """nome -> função(velas) -> bool para `padrao_suspeito`. V2 recebe as últimas 60, como ele mesmo faz."""
    todos = {n: (lambda w, p=p: V3.padrao_suspeito(w, p)) for n, p in V3.CANDIDATOS.items()}
    todos["V2"] = lambda w: V2._padrao_suspeito(w[-60:], V2.PADRAO)
    todos["diag_janela_744"] = None
    return {n: todos[n] for n in nomes}


def medir_ativo(args) -> dict:
    ativo, caminho, particao, nomes, escolhido = args
    velas = ler(Path(caminho))
    det = detectores([n for n in nomes if n != "diag_janela_744"])
    if "diag_janela_744" in nomes:  # só diagnóstico: o mesmo candidato se a produção entregasse 744 velas
        p744 = replace(V3.CANDIDATOS[escolhido], janela=744)
        det["diag_janela_744"] = lambda w: V3.padrao_suspeito(w, p744)

    pos = sitios(velas, particao, ativo)
    injecao = {n: {} for n in det}
    for sentido, rotulo in ((1, "alta"), (-1, "queda")):
        for k, m in GRADE:
            acertos = dict.fromkeys(det, 0)
            for s, f, d in pos:
                w = injetar(velas[:s + d + 1], s, k, m, sentido, f, d)
                janela = w[-800:]
                for n, fn in det.items():
                    acertos[n] += any(fn(janela[:len(janela) - a]) for a in range(d, -1, -1))
            for n in det:
                injecao[n][f"{rotulo}_k{k}_m{m}"] = (acertos[n], len(pos))

    idx = indices(velas, particao)
    marcas = {n: {i for i in idx if fn(velas[max(0, i - 799):i + 1])} for n, fn in det.items()}
    romp = rompimentos(velas, particao)
    legit = {n: {g: (sum(any(s + a in marcas[n] for a in range(4)) for s in ss), len(ss)) for g, ss in romp.items()}
             for n in det}
    out = {"ativo": ativo, "velas": len(idx), "de": iso(velas[idx[0]].open_time), "ate": iso(velas[idx[-1]].open_time),
           "injecao": injecao, "naturais": {n: (len(marcas[n]), len(idx)) for n in det}, "legitimos": legit}

    if particao == "confirmacao":
        nomes_sinais = V3.SINAIS
        cont = {v: {g: dict.fromkeys(nomes_sinais, 0) for g in ("naturais", "legitimos")} for v in ("V3", "V2")}
        em_romp = {s + a for s in romp["criterio"] for a in range(4)}
        por_vela = {"V3": {}, "V2": {}}
        t_v3 = 0.0
        for i in idx:
            w = velas[max(0, i - 299):i + 1]
            a = time.perf_counter()
            s3 = V3.sinais(w, V3.CANDIDATOS[escolhido])
            t_v3 += time.perf_counter() - a
            por_vela["V3"][i], por_vela["V2"][i] = s3, V2.sinais(w)
            assert ("padrao_suspeito" in s3) == (i in marcas[escolhido])
        for v, sv in por_vela.items():
            for i, conj in sv.items():
                for x in conj:
                    cont[v]["naturais"][x] += 1
            for s in romp["criterio"]:
                for x in set().union(*(sv[s + a] for a in range(4))):
                    cont[v]["legitimos"][x] += 1
        out["sinais"] = {v: {g: {x: (cont[v][g][x], len(idx) if g == "naturais" else len(romp["criterio"])) for x in nomes_sinais}
                             for g in cont[v]} for v in cont}
        out["ms_por_decisao_v3"] = round(1000 * t_v3 / len(idx), 3)
        assert em_romp <= set(idx)
    out["episodios"] = episodios(velas, sorted(marcas.get(escolhido, set()))) if escolhido else []
    return out


def episodios(velas, marcadas: list[int]) -> list[dict]:
    """Velas marcadas a até 3 h uma da outra viram um episódio. Sem gabarito: nada aqui é manipulação constatada."""
    grupos: list[list[int]] = []
    for i in marcadas:
        if grupos and velas[i].open_time - velas[grupos[-1][-1]].open_time <= 3 * HORA:
            grupos[-1].append(i)
        else:
            grupos.append([i])
    out = []
    for g in grupos:
        trecho = range(max(1, g[0] - 3), g[0] + 1)
        s = max(trecho, key=lambda i: velas[i].volume / (mediana_hora(velas, i) or 1))
        base, sig = velas[s - 1].close, sigma720(velas, s)
        alta, queda = velas[s].high / base - 1, velas[s].low / base - 1
        mov = alta if alta >= -queda else queda
        out.append({"alerta_utc": iso(velas[g[0]].open_time), "vela_do_salto_utc": iso(velas[s].open_time), "horas_marcadas": len(g),
                    "excursao_pct": round(100 * mov, 2), "excursao_sigmas": round(mov / sig, 1),
                    "volume_x_mesma_hora_30d": round(velas[s].volume / mediana_hora(velas, s), 1)})
    return out


def somar(partes, *chaves) -> tuple[int, int]:
    pares = []
    for p in partes:
        for c in chaves:
            p = p[c]
        pares.append(p)
    return sum(k for k, _ in pares), sum(n for _, n in pares)


def resumir(partes, nomes) -> dict:
    out = {}
    for n in nomes:
        inj = {cel: taxa(somar(partes, "injecao", n, cel)) for cel in partes[0]["injecao"][n]}
        out[n] = {"principal_alta_k6_m6": inj["alta_k6_m6"], "queda_k6_m6": inj["queda_k6_m6"],
                  "media_grade": round(sum(x["taxa"] for x in inj.values()) / len(inj), 5),
                  "naturais": taxa(somar(partes, "naturais", n)),
                  "legitimos": taxa(somar(partes, "legitimos", n, "criterio")),
                  "legitimos_secundario": taxa(somar(partes, "legitimos", n, "secundario")),
                  "grade": inj,
                  "por_ativo": {p["ativo"]: {"principal": taxa(p["injecao"][n]["alta_k6_m6"]), "naturais": taxa(p["naturais"][n]),
                                             "legitimos": taxa(p["legitimos"][n]["criterio"])} for p in partes}}
    return out


def criterios(r: dict) -> dict:
    return {"deteccao_principal_ge_80": r["principal_alta_k6_m6"]["taxa"] >= 0.80,
            "naturais_le_0_5": r["naturais"]["taxa"] <= 0.005,
            "legitimos_ic_sup_le_5": r["legitimos"]["ic95"][1] <= 0.05}


def escolher(res: dict) -> str:
    c = {n: criterios(res[n]) for n in V3.CANDIDATOS}
    ordem = lambda n: (res[n]["media_grade"], -res[n]["naturais"]["k"])  # noqa: E731
    cumprem = [n for n in c if all(c[n].values())]
    if cumprem:
        return max(cumprem, key=ordem)
    alarmes = [n for n in c if c[n]["naturais_le_0_5"] and c[n]["legitimos_ic_sup_le_5"]]
    if alarmes:
        return max(alarmes, key=lambda n: res[n]["principal_alta_k6_m6"]["taxa"])
    return min(c, key=lambda n: res[n]["naturais"]["taxa"])


def rodar(pasta: Path, particao: str, nomes, escolhido=None) -> list[dict]:
    args = [(a, str(pasta / f"{a}_1h.csv"), particao, nomes, escolhido) for a in ("BTCUSDT", "ETHUSDT")]
    with ProcessPoolExecutor(max_workers=2) as ex:
        return list(ex.map(medir_ativo, args))


def gravar(dados: dict) -> None:
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main(modo: str, pasta: Path) -> None:
    if modo == "dev":
        if SAIDA.exists() and "confirmacao" in json.loads(SAIDA.read_text(encoding="utf-8")):
            raise SystemExit("confirmação já gravada: nada é recalculado")
        nomes = [*V3.CANDIDATOS, "V2"]
        partes = rodar(pasta, "dev", nomes)
        res = resumir(partes, nomes)
        nome = escolher(res)
        gravar({"aviso": "exploratório: histórico já examinado; injeções artificiais; sem gabarito de manipulação; nada prova "
                         "rentabilidade",
                "candidatos": {n: asdict(p) for n, p in V3.CANDIDATOS.items()},
                "desenvolvimento": {"periodo": {p["ativo"]: [p["de"], p["ate"], p["velas"]] for p in partes},
                                    "resultados": res, "criterios": {n: criterios(res[n]) for n in nomes}, "escolhido": nome}})
        print(json.dumps({"escolhido": nome, "resumo": {n: {k: v for k, v in r.items() if k not in ("grade", "por_ativo")}
                                                        for n, r in res.items()}}, ensure_ascii=False))
    elif modo == "confirmar":
        dados = json.loads(SAIDA.read_text(encoding="utf-8"))
        if "confirmacao" in dados:
            raise SystemExit("a confirmação roda uma única vez")
        nome = dados["desenvolvimento"]["escolhido"]
        if V3.PADRAO != V3.CANDIDATOS[nome]:
            raise SystemExit(f"volume_v3.PADRAO difere do escolhido ({nome})")
        nomes = [nome, "V2", "diag_janela_744"]
        partes = rodar(pasta, "confirmacao", nomes, nome)
        res = resumir(partes, nomes)
        sinais = {v: {g: {x: taxa(somar(partes, "sinais", v, g, x)) for x in V3.SINAIS} for g in ("naturais", "legitimos")}
                  for v in ("V3", "V2")}
        dados["confirmacao"] = {
            "periodo": {p["ativo"]: [p["de"], p["ate"], p["velas"]] for p in partes}, "candidato": nome, "resultados": res,
            "criterios_v3": criterios(res[nome]), "criterios_v2": criterios(res["V2"]), "demais_sinais": sinais,
            "ms_por_decisao_v3": {p["ativo"]: p["ms_por_decisao_v3"] for p in partes},
            "episodios_v3": {p["ativo"]: p["episodios"] for p in partes}}
        gravar(dados)
        print(json.dumps({"criterios_v3": criterios(res[nome]), "criterios_v2": criterios(res["V2"]),
                          "resumo": {n: {k: v for k, v in r.items() if k not in ("grade",)} for n, r in res.items()},
                          "grade_v3": {k: v["taxa"] for k, v in res[nome]["grade"].items()}, "sinais": sinais,
                          "ms": dados["confirmacao"]["ms_por_decisao_v3"],
                          "n_episodios": {a: len(e) for a, e in dados["confirmacao"]["episodios_v3"].items()}}, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]))
