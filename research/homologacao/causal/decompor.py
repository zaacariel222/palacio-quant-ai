"""Decomposição causal do resultado (EXPLORATÓRIA; ver docs/homologacao/DECOMPOSICAO_CAUSAL.md, critérios pré-declarados no commit anterior).
Uso: PALACIO_DADOS_REAIS=<pasta> PALACIO_CACHE=<cache de sinais do campeonato> PYTHONPATH=src python research/homologacao/causal/decompor.py [saida.json]
Só agregados; nenhuma vela é gravada."""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
for p in (AQUI, AQUI.parent, AQUI.parent / "campeonato"):
    sys.path.insert(0, str(p))
import cp_competidores as C  # noqa: E402
import exits as X  # noqa: E402
import campeonato as CP  # noqa: E402
import estat as E  # noqa: E402
from dados_locais import OPERACOES, ler, ms  # noqa: E402
from cp_motor import Sinal, simular  # noqa: E402

ATIVOS = ("BTCUSDT", "ETHUSDT")
HORIZONTES = (1, 4, 12, 24, 72)
ALFA_HORIZ = 0.05 / len(HORIZONTES)
SEMENTE = 20261222
CUSTO_IV_PCT = 100 * 2 * X.CUSTO_LADO


def mc_soma_bruta(ab, ops, lo, hi, rng, B=3000):
    """Permutação das datas de entrada: mesmo ativo e duração; soma do retorno bruto (em % do nocional)."""
    sim = np.zeros(B)
    for o in ops:
        a = ab[o["ativo"]]
        d = o["i_sai"] - o["i_ent"]
        cand = np.arange(lo, hi - d)
        s = rng.choice(cand, B)
        sim += a[s + d] / a[s] - 1
    return sim


def analisar(ops, velas, ab, periodos, rng, rotulo):
    """ops: dicts com ativo, i_ent, i_sai. periodos: {nome: (lo, hi)} em índices de entrada."""
    out = {"n_operacoes": len(ops)}
    for nome, (lo, hi) in periodos.items():
        sel = [o for o in ops if lo <= o["i_ent"] < hi]
        r = {"n": len(sel)}
        if len(sel) < 5:
            r["nota"] = "amostra insuficiente (< 5 operações)"
            out[nome] = r
            continue
        t = [velas[o["ativo"]][o["i_ent"]][0] for o in sel]
        entradas = [(o["ativo"], o["i_ent"], tt) for o, tt in zip(sel, t)]
        # (i) entradas
        ent = {}
        for h in HORIZONTES:
            e = E.entrada_vs_nulo(ab, entradas, h, lo, hi, rng)
            if e:
                e["significativo_melhor"] = bool(e["ic95_dif_pp"][0] > 0 and e["p_melhor_que_acaso"] < ALFA_HORIZ)
                e["significativo_pior"] = bool(e["ic95_dif_pp"][1] < 0 and e["p_pior_que_acaso"] < ALFA_HORIZ)
            ent[f"{h}h"] = e
        ok = [x for x in ent.values() if x]
        r["entradas"] = ent
        r["veredito_entradas"] = ("melhores que o acaso" if ok and all(x["significativo_melhor"] for x in ok) else "piores que o acaso" if ok and all(x["significativo_pior"] for x in ok)
                                  else "sem qualidade de selecao demonstravel (indistinguivel do acaso)" if not any(x["significativo_melhor"] or x["significativo_pior"] for x in ok)
                                  else "misto: " + ", ".join(f"{k}:{'melhor' if v['significativo_melhor'] else 'pior' if v['significativo_pior'] else 'neutro'}" for k, v in ent.items() if v))
        # (ii) saídas
        liq, idxs = {}, {}
        for nome_r, f in X.REGRAS.items():
            idx = [f(velas[o["ativo"]], o["i_ent"], o["i_sai"]) for o in sel]
            idxs[nome_r] = idx
            liq[nome_r] = np.array([X.liquido(X.NOCIONAL, velas[o["ativo"]][o["i_ent"]][1], velas[o["ativo"]][j][1]) for o, j in zip(sel, idx)])
        base = liq["S0_real"]
        sai = {}
        for k, x in liq.items():
            ic = E.ic_media(x, t, rng)
            d = {"media_usd_por_op": round(float(x.mean()), 3), "soma_usd": round(float(x.sum()), 2), "ic95_media": [round(ic[0], 3), round(ic[1], 3)],
                 "duracao_media_h": round(float(np.mean([j - o["i_ent"] for o, j in zip(sel, idxs[k])])), 1)}
            if k != "S0_real":
                icd = E.ic_dif_pareada(x, base, t, rng)
                d["dif_vs_S0_usd_por_op"] = round(float((x - base).mean()), 3)
                d["ic95_dif_vs_S0"] = [round(icd[0], 3), round(icd[1], 3)]
                d["melhora_demonstravel" if not k.startswith("ORACULO") else "teto_teorico_rotulo"] = bool(icd[0] > 0) if not k.startswith("ORACULO") else True
            sai[k] = d
        r["saidas"] = sai
        r["veredito_saidas"] = ("nenhuma saida alternativa realizavel melhora de forma demonstravel; so o oraculo (inalcancavel) melhora"
                                if not any(v.get("melhora_demonstravel") for v in sai.values()) else
                                "melhora demonstravel (exploratorio, sem correcao de multiplicidade): " + ", ".join(k for k, v in sai.items() if v.get("melhora_demonstravel")))
        # (iii) custos (saída real, nocional fixo)
        bruto = np.array([velas[o["ativo"]][j][1] / velas[o["ativo"]][o["i_ent"]][1] - 1 for o, j in zip(sel, idxs["S0_real"])])
        custo_usd = X.NOCIONAL * (X.CUSTO_LADO * 2 + 0)            # aproximação por operação (US$ 500 x 0,30%)
        r["custos"] = {"ponto_de_equilibrio_pct": CUSTO_IV_PCT, "frac_ops_movimento_bruto_acima_do_custo": round(float((100 * bruto > CUSTO_IV_PCT).mean()), 3),
                       "frac_ops_ganho_bruto_positivo": round(float((bruto > 0).mean()), 3), "frac_ops_dentro_da_banda_de_custo": round(float((np.abs(100 * bruto) < CUSTO_IV_PCT).mean()), 3),
                       "bruto_soma_usd": round(float(X.NOCIONAL * bruto.sum()), 2), "custo_soma_usd": round(float(custo_usd * len(sel)), 2),
                       "liquido_soma_usd": round(float(base.sum()), 2), "liquido_se_custo_zero_usd": round(float(X.NOCIONAL * bruto.sum()), 2),
                       "liquido_se_custo_dobrado_usd": round(float(X.NOCIONAL * bruto.sum() - 2 * custo_usd * len(sel)), 2),
                       "movimento_absoluto_mediano_pct": round(float(np.median(np.abs(100 * bruto))), 3)}
        # (iv) vantagem estatística
        icb, icl = E.ic_media(bruto * 100, t, rng), E.ic_media(base / X.NOCIONAL * 100, t, rng)
        sim = mc_soma_bruta(ab, sel, lo, hi, rng)
        ob = float(bruto.sum())
        r["vantagem_estatistica"] = {"bruto_medio_pct_por_op": round(100 * float(bruto.mean()), 4), "ic95_bruto_medio_pct": [round(icb[0], 4), round(icb[1], 4)],
                                     "liquido_medio_pct_por_op": round(float((base / X.NOCIONAL * 100).mean()), 4), "ic95_liquido_medio_pct": [round(icl[0], 4), round(icl[1], 4)],
                                     "p_sinal_permutacao_bruto_bilateral": round(E.p_sinal_permutacao(bruto, t, rng), 4),
                                     "p_permutacao_datas_bruto_unilateral": round(float((np.sum(sim >= ob) + 1) / (len(sim) + 1)), 4),
                                     "nulo_bruto_medio_pct_por_op": round(100 * float(sim.mean()) / len(sel), 4),
                                     "veredito": "liquido significativamente NEGATIVO" if icl[1] < 0 else "liquido positivo demonstravel" if icl[0] > 0 else "liquido indistinguivel de zero (sem vantagem demonstrada)"}
        if len(sel) < 30 or len(set(np.asarray(t) // E.BLOCO_MS)) < E.MIN_BLOCOS:
            r["amostra_insuficiente"] = True
            for k in ("veredito_entradas", "veredito_saidas"):
                r[k] = "amostra insuficiente (menos de 30 operacoes ou de 8 blocos de 7 dias): sem conclusao"
            r["vantagem_estatistica"]["veredito"] = "amostra insuficiente: sem conclusao"
            for v in r["saidas"].values():
                v.pop("melhora_demonstravel", None)
        out[nome] = r
    return out


def limpar(x):
    if isinstance(x, float) and x != x:
        return None
    if isinstance(x, dict):
        return {k: limpar(v) for k, v in x.items()}
    if isinstance(x, list):
        return [limpar(v) for v in x]
    return x


def carregar_u1(velas):
    d = json.loads(OPERACOES.read_text("utf-8"))
    idx = {a: {v[0]: i for i, v in enumerate(velas[a])} for a in velas}
    ops = []
    for o in sorted(d["operacoes"], key=lambda o: (o["entrada"], o["ativo"])):
        ops.append({"ativo": o["ativo"], "i_ent": idx[o["ativo"]][ms(o["entrada"])], "i_sai": idx[o["ativo"]][ms(o["saida"])], "liquido": o["resultado_liquido"],
                    "bruto": o["resultado_bruto"], "motivo": o["motivo_saida"]})
    return ops, d["totais"]


def competidores(velas, i0, isp, i_fim):
    sg = CP.carregar_sinais(velas, i0)
    cod = {a: C.codigos(sg[a]) for a in ATIVOS}
    orig = {a: C.sinais_originais(sg[a], cod[a]) for a in ATIVOS}
    comp = {}
    for nome in orig["BTCUSDT"]:
        comp[nome] = ({a: Sinal(*orig[a][nome]) for a in ATIVOS}, True)
    for base, nome in (("orig_TREND", "ENH_TREND"), ("nucleo_deterministico", "ENH_NUCLEO"), ("conselho_mega_brain", "ENH_CONSELHO")):
        comp[nome] = ({a: C.com_nao_operar(velas[a], *orig[a][base]) for a in ATIVOS}, True)
    refs = {a: C.referencias(velas[a], i0) for a in ATIVOS}
    for r in ("sma_20_50", "donchian_20_10"):
        comp[r] = ({a: Sinal(*refs[a][r]) for a in ATIVOS}, True)
    for s in C.SEMENTES_ALEATORIO:
        comp[f"aleatorio_{s:02d}"] = ({a: Sinal(*C.aleatorio(len(velas[a]), i0, s, k)) for k, a in enumerate(ATIVOS)}, True)
    res = {}
    for nome, (sn, prot) in comp.items():
        r = simular(velas, sn, i0, i_fim, protecao=prot)
        res[nome] = r["ops"]
    return res


def main(saida: Path):
    velas = {a: ler(a) for a in ATIVOS}
    ab = {a: np.array([x[1] for x in velas[a]]) for a in ATIVOS}
    i0 = next(i for i, v in enumerate(velas["BTCUSDT"]) if v[0] >= CP.INICIO)
    isp = next(i for i, v in enumerate(velas["BTCUSDT"]) if v[0] >= CP.SPLIT)
    n = len(velas["BTCUSDT"])
    per = {"treino": (i0, isp), "teste": (isp, n)}
    rng = np.random.default_rng(SEMENTE)
    res = {"rotulo": "EXPLORATORIO; janela ja examinada; simulacao; nao declara vantagem", "premissa_custo_ida_e_volta_pct": CUSTO_IV_PCT, "nocional_usd": X.NOCIONAL}
    ops1, tot = carregar_u1(velas)
    res["U1_429_operacoes"] = {"totais_registrados": {k: tot[k] for k in ("operacoes", "resultado_bruto_antes_custos", "taxas_total", "deslizamento_total", "resultado_liquido")},
                               **analisar(ops1, velas, ab, per, rng, "U1")}
    camp = json.loads((AQUI.parents[2] / "docs/homologacao/dados/campeonato.json").read_text("utf-8"))
    ops2 = competidores(velas, i0, isp, n - 1)
    conf = {}
    for nome, ops in ops2.items():
        if nome in camp["competidores"]:
            tst = [o for o in ops if o["i_sai"] >= isp]
            conf[nome] = {"ops_teste": len(tst), "ops_teste_campeonato": camp["competidores"][nome]["teste"]["operacoes"], "ok": len(tst) == camp["competidores"][nome]["teste"]["operacoes"]}
    res["conferencia_reproducao_do_campeonato"] = {"todas_ok": all(v["ok"] for v in conf.values()), "detalhe": conf}
    u2 = {}
    for nome, ops in ops2.items():
        if nome.startswith("aleatorio_"):
            continue
        u2[nome] = analisar(ops, velas, ab, per, rng, nome)
    pool = [o for k, ops in ops2.items() if k.startswith("aleatorio_") for o in ops]
    u2["aleatorio_agregado_20_sementes_CALIBRACAO"] = analisar(pool, velas, ab, per, rng, "alea")
    res["U2_competidores"] = u2
    # famílias refutadas (critério pré-declarado)
    fam = {}
    for nome, v in camp["veredito"].items():
        tr = camp["competidores"][nome]["treino"]["retorno_pct"]
        fam[nome] = {"teste_pct": camp["competidores"][nome]["teste"]["retorno_pct"], "treino_pct": tr, "ic95_dif_vs_caixa_pp": v["ic95_dif_vs_caixa_pp"],
                     "status": "REFUTADA" if v["ic95_dif_vs_caixa_pp"][1] < 0 and tr < 0 else "nao confirmada (sem evidencia a favor; nao e vencedora)"}
    res["familias"] = fam
    saida.write_text(json.dumps(limpar(res), ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({"conf": res["conferencia_reproducao_do_campeonato"]["todas_ok"]}))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parents[2] / "docs/homologacao/dados/decomposicao_causal.json")
