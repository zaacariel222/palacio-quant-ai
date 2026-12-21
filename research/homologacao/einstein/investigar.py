"""Investigação do EINSTEIN (EXPLORATÓRIA; ver docs/homologacao/INVESTIGACAO_EINSTEIN.md; critérios pré-declarados no commit anterior).
Uso: PALACIO_DADOS_REAIS=<pasta> PYTHONPATH=src python research/homologacao/einstein/investigar.py [saida.json]
Só agregados e IDs anonimizados saem; nenhuma vela é gravada."""
import json
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import nucleo as N  # noqa: E402
from dados_locais import H, ler, ms  # noqa: E402

from palacio.custos import CUSTO_LADO  # noqa: E402
from palacio.homologacao import nao_operar as NO  # noqa: E402

ATIVOS = ("BTCUSDT", "ETHUSDT")
INICIO, SPLIT = ms("2025-03-01T00:00"), ms("2026-01-01T00:00")
SEMENTE, SORTEIOS = 20261222, 20_000
CUSTO_IDA_VOLTA_PCT = 100 * 2 * CUSTO_LADO


def resumo_periodo(ops, i_split_por_ativo, velas):
    out = {}
    for nome in ("treino", "teste"):
        sel = [o for o in ops if (o["i_sai"] >= i_split_por_ativo[o["ativo"]]) == (nome == "teste")]
        out[nome] = {"operacoes": len(sel), "retorno_pct": round(N.retorno_pct(sel), 3), "liquido_usd": round(sum(o["liquido"] for o in sel), 2)}
    return out


def por_operacao(ops, velas, t_ser):
    tabela = []
    for k, o in enumerate(sorted(ops, key=lambda x: (x["i_ent"], x["ativo"])), 1):
        v, a = velas[o["ativo"]], o["ativo"]
        ie, isai = o["i_ent"], o["i_sai"]
        c = np.array([x[4] for x in v[max(0, ie - N.JANELA): ie]])                    # só fechamentos conhecidos na decisão
        r = c[1:] / c[:-1] - 1
        f = NO.features_pit(v, ate=ie)
        o_ent, o_sai = v[ie][1], v[isai][1]
        hi = max(x[2] for x in v[ie:isai]) / o_ent - 1
        lo = min(x[3] for x in v[ie:isai]) / o_ent - 1
        pos24 = (v[isai + 24][1] / o_sai - 1) if isai + 24 < len(v) else None
        pos72 = (v[isai + 72][1] / o_sai - 1) if isai + 72 < len(v) else None
        bruto_pct = 100 * (o_sai / o_ent - 1)
        tabela.append({
            "id": f"ein_{k}", "ativo": a, "mes_entrada": __import__("datetime").datetime.fromtimestamp(v[ie][0] / 1000, __import__("datetime").timezone.utc).strftime("%Y-%m"),
            "t_na_decisao": round(float(t_ser[a][ie - 1]), 2), "retorno_medio_horario_pct": round(100 * float(r.mean()), 4), "desvio_horario_pct": round(100 * float(r.std(ddof=1)), 3),
            "alta_acumulada_300h_pct": round(100 * (c[-1] / c[0] - 1), 1),
            "ret_24h_pct": None if f.get("ret_24h_pct") is None else round(f["ret_24h_pct"], 2), "ret_7d_pct": round(100 * (c[-1] / c[-169] - 1), 2) if len(c) >= 169 else None,
            "acima_sma50": bool(f["close"] > f["sma50"]), "dist_sma50_pct": round(100 * (f["close"] / f["sma50"] - 1), 2), "adx14": None if f.get("adx14") is None else round(f["adx14"], 1),
            "atr_pct": round(f["atr_pct"], 3), "rank_vol": None if f.get("rank_vol") is None else round(f["rank_vol"], 2),
            "movimento_bruto_pct": round(bruto_pct, 2), "custo_ida_volta_pct": CUSTO_IDA_VOLTA_PCT, "movimento_em_multiplos_do_custo": round(bruto_pct / CUSTO_IDA_VOLTA_PCT, 1),
            "motivo_saida": o["motivo"], "duracao_h": isai - ie, "liquido_usd": round(o["liquido"], 2),
            "mfe_pct": round(100 * hi, 2), "mae_pct": round(100 * lo, 2),
            "pos_saida_24h_pct": None if pos24 is None else round(100 * pos24, 2), "pos_saida_72h_pct": None if pos72 is None else round(100 * pos72, 2)})
    return tabela


def nulo(velas, ops, i_ini, i_fim, rng, restringir_alta=False):
    """Soma do líquido de len(ops) operações aleatórias: mesmo ativo, duração e nocional de cada operação real, entradas uniformes em [i_ini, i_fim-d]."""
    soma = np.zeros(SORTEIOS)
    for o in ops:
        v = velas[o["ativo"]]
        d = o["i_sai"] - o["i_ent"]
        ab = np.array([x[1] for x in v])
        cand = np.arange(i_ini, i_fim - d + 1)
        if restringir_alta:
            c = np.array([x[4] for x in v])
            cs = np.concatenate([[0.0], np.cumsum(c)])
            sma = np.where(np.arange(len(c)) >= 49, (cs[np.arange(len(c)) + 1] - cs[np.maximum(np.arange(len(c)) - 49, 0)]) / 50, np.nan)
            cand = cand[c[cand - 1] > sma[cand - 1]]                            # decisão no fechamento anterior à entrada
        s = rng.choice(cand, SORTEIOS)
        soma += o["nocional"] * (ab[s + d] / ab[s] * (1 - CUSTO_LADO) - (1 + CUSTO_LADO))
    return soma / N.PATRIMONIO * 100


def nulo_bloco(velas, ops, i_ini, i_fim, rng):
    """Controle C: as operações mantêm os deslocamentos relativos entre si (um único episódio); sorteia-se só um deslocamento comum."""
    ent0 = min(o["i_ent"] for o in ops)
    fim_max = max(o["i_sai"] for o in ops)
    span = fim_max - ent0
    novos = rng.integers(i_ini, i_fim - span + 1, SORTEIOS)
    soma = np.zeros(SORTEIOS)
    for o in ops:
        ab = np.array([x[1] for x in velas[o["ativo"]]])
        d = o["i_sai"] - o["i_ent"]
        s = novos + (o["i_ent"] - ent0)
        soma += o["nocional"] * (ab[s + d] / ab[s] * (1 - CUSTO_LADO) - (1 + CUSTO_LADO))
    return soma / N.PATRIMONIO * 100


def poder(nul, obs_notional_total):
    q95, q20, sd = float(np.percentile(nul, 95)), float(np.percentile(nul, 20)), float(nul.std())
    mde_pp_total = q95 - float(np.percentile(nul, 20))                              # deslocamento que dá poder 80% (alfa 5% unilateral)
    pp_por_op = lambda shift_total_pct: shift_total_pct / (obs_notional_total / N.PATRIMONIO * 100) * 100
    efeitos = {}
    for e in (0.5, 1.0, 2.0, 3.0):
        shift = e / 100 * obs_notional_total / N.PATRIMONIO * 100
        efeitos[f"{e:g}pp_bruto_medio_por_op"] = round(float((nul + shift >= q95).mean()), 3)
    return {"desvio_da_soma_pct": round(sd, 3), "limiar_5pct_unilateral_pct": round(q95, 3), "efeito_minimo_detectavel_poder80_bruto_medio_por_op_pp": round(pp_por_op(mde_pp_total), 2), "poder_por_efeito_verdadeiro": efeitos}


def main(saida: Path):
    velas = {a: ler(a) for a in ATIVOS}
    i0 = next(i for i, v in enumerate(velas["BTCUSDT"]) if v[0] >= INICIO)
    isp = next(i for i, v in enumerate(velas["BTCUSDT"]) if v[0] >= SPLIT)
    i_fim = len(velas["BTCUSDT"]) - 1
    split = {a: isp for a in ATIVOS}
    t = {a: N.t_serie(velas[a], i0, i_fim, a) for a in ATIVOS}
    res = {"rotulo": "EXPLORATORIO; janela ja examinada; simulacao; nao declara vantagem"}
    # 1) reprodução
    r = N.rodar(velas, t, i0, i_fim)
    ops = r["ops"]
    res["reproducao"] = {**resumo_periodo(ops, split, velas), "retorno_teste_campeonato_pct": 0.47, "operacoes_teste_campeonato": 5, "queda_maxima_ver_campeonato": True}
    teste = [o for o in ops if o["i_sai"] >= isp]
    treino = [o for o in ops if o["i_sai"] < isp]
    # 2) raridade
    rar = {}
    for a in ATIVOS:
        for nome, (lo, hi) in {"treino": (i0, isp), "teste": (isp, i_fim + 1)}.items():
            x = t[a][lo:hi]
            rar[f"{a}_{nome}"] = {"horas": int(len(x)), "horas_t_acima_1_96": int((x > N.LIMIAR).sum()), "pct_horas": round(100 * float((x > N.LIMIAR).mean()), 2),
                                  "t_max": round(float(x.max()), 2), "t_mediana": round(float(np.median(x)), 2)}
    pos_ret = {}
    for a in ATIVOS:
        c = np.array([x[4] for x in velas[a]])
        r1 = c[1:] / c[:-1] - 1
        sd = float(r1[i0:isp].std(ddof=1))
        pos_ret[a] = {"desvio_horario_pct_treino": round(100 * sd, 3), "deriva_horaria_minima_para_t_1_96_pct": round(100 * 1.96 * sd / math.sqrt(N.JANELA - 1), 4),
                      "alta_acumulada_minima_em_300h_pct": round(100 * ((1 + 1.96 * sd / math.sqrt(N.JANELA - 1)) ** (N.JANELA - 1) - 1), 1)}
    res["raridade"] = {"por_ativo_periodo": rar, "exigencia_para_entrar": pos_ret,
                       "entradas_totais": len(ops), "motivos_saida": {m: sum(o["motivo"] == m for o in ops) for m in sorted({o["motivo"] for o in ops})}}
    # 3) por operação (as do teste, as 5 em foco; e as do treino para contexto agregado)
    res["operacoes_teste"] = por_operacao(teste, velas, t)
    res["operacoes_treino_resumo"] = {"n": len(treino), "liquido_usd": round(sum(o["liquido"] for o in treino), 2),
                                      "n_ganhadoras": sum(o["liquido"] > 0 for o in treino)}
    res["operacoes_treino"] = por_operacao(treino, velas, t)
    # 4) nulos
    rng = np.random.default_rng(SEMENTE)
    obs = N.retorno_pct(teste)
    obs_liq = sum(o["liquido"] for o in teste) / N.PATRIMONIO * 100
    notional_tot = sum(o["nocional"] for o in teste)
    res["controles"] = {"observado_soma_liquido_pct": round(obs_liq, 3), "n_operacoes": len(teste), "sorteios": SORTEIOS, "semente": SEMENTE}
    for nome, restr in (("A_aleatorio_mesma_duracao", False), ("B_aleatorio_em_regime_de_alta", True)):
        nul = nulo(velas, teste, isp, i_fim, rng, restr)
        p = float((np.sum(nul >= obs_liq) + 1) / (SORTEIOS + 1))
        res["controles"][nome] = {"media_nulo_pct": round(float(nul.mean()), 3), "p5": round(float(np.percentile(nul, 5)), 3), "p95": round(float(np.percentile(nul, 95)), 3),
                                  "p_valor_unilateral": round(p, 4), "p_ajustado_sidak_10_competidores": round(1 - (1 - p) ** 10, 4)}
        if nome.startswith("A"):
            res["poder_5_operacoes"] = poder(nul, notional_tot)
    nul_c = nulo_bloco(velas, teste, isp, i_fim, rng)
    pc = float((np.sum(nul_c >= obs_liq) + 1) / (SORTEIOS + 1))
    res["controles"]["C_um_unico_episodio_mesmos_deslocamentos"] = {"media_nulo_pct": round(float(nul_c.mean()), 3), "p5": round(float(np.percentile(nul_c, 5)), 3), "p95": round(float(np.percentile(nul_c, 95)), 3),
                                                                     "p_valor_unilateral": round(pc, 4), "p_ajustado_sidak_10_competidores": round(1 - (1 - pc) ** 10, 4)}
    pnl = sorted(o["liquido"] for o in teste)
    meses = sorted({__import__("datetime").datetime.fromtimestamp(velas[o["ativo"]][o["i_ent"]][0] / 1000, __import__("datetime").timezone.utc).strftime("%Y-%m") for o in teste})
    ra = np.array([x[4] for x in velas["BTCUSDT"]]); re_ = np.array([x[4] for x in velas["ETHUSDT"]])
    res["concentracao"] = {"meses_distintos_de_entrada": meses, "retorno_sem_a_melhor_operacao_pct": round(100 * sum(pnl[:-1]) / N.PATRIMONIO, 3),
                           "retorno_sem_as_duas_melhores_pct": round(100 * sum(pnl[:-2]) / N.PATRIMONIO, 3),
                           "correlacao_retornos_horarios_BTC_ETH_teste": round(float(np.corrcoef(ra[isp + 1:] / ra[isp:-1] - 1, re_[isp + 1:] / re_[isp:-1] - 1)[0, 1]), 3),
                           "operacoes_com_saida_no_alvo": sum(o["motivo"] == "alvo" for o in teste)}
    liq = np.array([o["liquido"] / o["nocional"] * 100 for o in teste])
    res["teste_t_nas_5_operacoes"] = {"media_pct_por_op": round(float(liq.mean()), 3), "desvio_pct": round(float(liq.std(ddof=1)), 3),
                                       "t": round(float(liq.mean() / (liq.std(ddof=1) / math.sqrt(len(liq)))), 2), "graus_liberdade": len(liq) - 1,
                                       "n_ganhadoras": int((liq > 0).sum()), "nota": "t com 4 graus de liberdade; t_crit (5% unilateral) = 2,13"}
    # nulo no treino (mesma regra no período anterior)
    obs_tr = sum(o["liquido"] for o in treino) / N.PATRIMONIO * 100
    nul_tr = nulo(velas, treino, i0, isp - 1, rng, False)
    res["controles"]["treino_regra_original"] = {"observado_pct": round(obs_tr, 3), "n_operacoes": len(treino), "media_nulo_pct": round(float(nul_tr.mean()), 3),
                                                  "p_valor_unilateral": round(float((np.sum(nul_tr >= obs_tr) + 1) / (SORTEIOS + 1)), 4)}
    # 5) sensibilidade pré-declarada (5 variações) + divisões
    sens = {"original": {**resumo_periodo(ops, split, velas), "n_total": len(ops)}}
    for nome, lim in (("V1_limiar_1_64", 1.64), ("V2_limiar_2_33", 2.33)):
        rr = N.rodar(velas, t, i0, i_fim, limiar=lim)
        sens[nome] = {**resumo_periodo(rr["ops"], split, velas), "n_total": len(rr["ops"])}
    for nome, w in (("V3_janela_150", 150), ("V4_janela_600", 600)):
        tw = {a: N.t_serie(velas[a], i0, i_fim, a, janela=w) for a in ATIVOS}
        rr = N.rodar(velas, tw, i0, i_fim)
        sens[nome] = {**resumo_periodo(rr["ops"], split, velas), "n_total": len(rr["ops"])}
    # V5: mesmas entradas da regra original, saída por tempo fixo de 72 h (por operação; aproximação sem carteira)
    v5 = {"treino": [], "teste": []}
    for o in ops:
        v = velas[o["ativo"]]
        j = min(o["i_ent"] + 72, len(v) - 1)
        v5["teste" if o["i_sai"] >= isp else "treino"].append(N.liquido(o["nocional"], v[o["i_ent"]][1], v[j][1]))
    sens["V5_saida_72h_mesmas_entradas_aproximacao"] = {k: {"operacoes": len(x), "retorno_pct": round(100 * sum(x) / N.PATRIMONIO, 3)} for k, x in v5.items()}
    por_ativo = {}
    for a in ATIVOS:
        sel = [o for o in ops if o["ativo"] == a]
        por_ativo[a] = resumo_periodo(sel, split, velas)
    res["sensibilidade_pre_declarada"] = sens
    res["divisao_por_ativo_regra_original"] = por_ativo
    variacoes = [k for k in sens if k != "original"]
    pos_teste = 0
    for k in variacoes:
        x = sens[k]["teste"]["retorno_pct"]
        pos_teste += x > 0
    c = res["controles"]
    criterios = {"treino_positivo": sens["original"]["treino"]["retorno_pct"] > 0, "teste_positivo": sens["original"]["teste"]["retorno_pct"] > 0,
                 "variacoes_positivas_no_teste": f"{pos_teste}/5", "variacoes_ok": pos_teste >= 4,
                 "p_controle_A_ajustado_menor_0_05": c["A_aleatorio_mesma_duracao"]["p_ajustado_sidak_10_competidores"] < 0.05,
                 "p_controle_C_informativo": c["C_um_unico_episodio_mesmos_deslocamentos"]["p_valor_unilateral"]}
    criterios["reprodutivel"] = bool(criterios["treino_positivo"] and criterios["teste_positivo"] and criterios["variacoes_ok"] and criterios["p_controle_A_ajustado_menor_0_05"])
    res["criterios_preDeclarados"] = criterios
    res["conclusao"] = ("amostra insuficiente (5 operações; mínimo pré-declarado de 30)"
                        + ("; compatível com acaso" if c["A_aleatorio_mesma_duracao"]["p_ajustado_sidak_10_competidores"] >= 0.05 else "; p ajustado < 0,05, ainda assim sem poder para confirmar")
                        + ("" if criterios["reprodutivel"] else "; NÃO reprodutível pelos critérios pré-declarados"))
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: res[k] for k in ("reproducao", "raridade", "controles", "poder_5_operacoes", "concentracao", "teste_t_nas_5_operacoes", "sensibilidade_pre_declarada", "divisao_por_ativo_regra_original", "criterios_preDeclarados", "conclusao")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parents[2] / "docs/homologacao/dados/investigacao_einstein.json")
