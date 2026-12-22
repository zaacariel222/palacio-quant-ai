"""Decomposição do prejuízo e estresse de custos das 429 operações (Controladoria, itens 4 e 5).

Princípios: (1) a identidade líquido = bruto − taxas − slippage é EXATA e aditiva (não há sobreposição); (2) contrafactuais são mostrados UM A UM,
rotulados "isolado, não somar" (zerar slippage e zerar taxa se sobrepõem no bruto); (3) partições (por ativo, saída, regime…) somam o total por
construção, mas são DESCRITIVAS e pós-hoc (nenhuma é teste); (4) o estresse de custo escala os mesmos 429 negócios (mesmas entradas/saídas e
quantidades): ignora que custo maior reduziria o patrimônio e o tamanho das posições (≈ 4,7% do patrimônio) e poderia acionar o circuit breaker;
o erro é de segunda ordem (patrimônio variou ≤ 8%) mas NÃO foi simulado de novo.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import fc_auditoria_429 as AUD  # noqa: E402
import fc_constantes as CT  # noqa: E402
import fc_metricas as M  # noqa: E402

SEMENTE = 20261221
CAPITAL = AUD.CAPITAL
MULTIPLOS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)
HORAS_JANELA = 15720          # COMPARACAO_24J.horas


def _grupos(ops, chave):
    g = {}
    for o in ops:
        k = chave(o)
        a = g.setdefault(k, {"n": 0, "bruto": 0.0, "taxas": 0.0, "slippage": 0.0, "liquido": 0.0, "ganhadoras": 0})
        a["n"] += 1
        a["bruto"] += o["resultado_bruto"]
        a["taxas"] += o["taxa_entrada"] + o["taxa_saida"]
        a["slippage"] += o["deslize_entrada"] + o["deslize_saida"]
        a["liquido"] += o["resultado_liquido"]
        a["ganhadoras"] += o["resultado_liquido"] > 0
    for a in g.values():
        c = a["taxas"] + a["slippage"]
        a["custos"] = c
        for k in ("bruto", "taxas", "slippage", "liquido", "custos"):
            a[k] = round(a[k], 2)
        a["multiplo_de_custo_de_equilibrio"] = (round(a["bruto"] / c, 3) if a["bruto"] > 0 and c > 0 else
                                                M.NaoCalculavel("bruto ≤ 0: nenhum custo ≥ 0 zera o prejuízo"))
    return g


def bootstrap_media(x, b=5000, seed=SEMENTE):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, float)
    m = x[rng.integers(0, len(x), (b, len(x)))].mean(axis=1)
    return {"media": float(x.mean()), "ic95": [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))],
            "p_unilateral_media_maior_que_0": float((1 + (m <= 0).sum()) / (b + 1)), "b": b, "semente": seed}


def _nao_demonstrado(bruto, custo, ic, n):
    """B5: bruto ≤ 0 no ponto central NÃO prova que não existe custo suportável: se o IC do bruto por operação contém 0, a ausência é NÃO DEMONSTRADA."""
    est = (bruto / custo) if custo > 0 else None
    br = lambda x: f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")
    txt_ic = f" (IC95% do bruto por operação [{br(ic[0])}; {br(ic[1])}]" + (", contém zero" if ic[0] <= 0 <= ic[1] else ", NÃO contém zero") + ")" if ic else ""
    return {"status": "NÃO DEMONSTRADO",
            "motivo": f"O bruto é negativo no ponto central ({br(bruto)}) mas não é distinguível de zero{txt_ic}; não se conclui que não exista custo suportável. "
                      "A razão bruto/custo é uma ESTIMATIVA pontual, não uma conclusão.",
            "estimativa_pontual_bruto_sobre_custo": est, "ic95_bruto_por_operacao_usd": ic, "n_operacoes": n,
            "bruto_distinguivel_de_zero": (not (ic[0] <= 0 <= ic[1])) if ic else None}


def estresse(bruto, taxas, slip, nocional_total, ic95_bruto_por_operacao=None, n_operacoes=None):
    linhas = []
    for m in MULTIPLOS:
        liq = bruto - m * (taxas + slip)
        linhas.append({"multiplo_dos_custos_oficiais": m, "taxas": round(m * taxas, 2), "slippage": round(m * slip, 2), "bruto": round(bruto, 2),
                       "liquido": round(liq, 2), "retorno_liquido_pct": round(100 * liq / CAPITAL, 3),
                       "taxa_mais_slippage_por_lado_bps": round(1e4 * m * (taxas + slip) / nocional_total, 3),
                       "rotulo": "só diagnóstico (custo zero não existe)" if m == 0 else ("oficial (premissa do simulador: 0,10% + 0,05% por lado)" if m == 1 else "")})
    custo = taxas + slip
    be = (bruto / custo) if custo > 0 else None
    return {"grade": linhas,
            "custo_maximo_suportavel": ({"multiplo": be, "status": "EXISTE"} if (be is not None and be > 0) else _nao_demonstrado(bruto, custo, ic95_bruto_por_operacao, n_operacoes)),
            "premissa_linear": "mesmos 429 negócios; custo escala linearmente com o nocional (verificado por operação em fc_auditoria_429)"}


def decompor(ops_json=None, comp_json=None) -> dict:
    if ops_json is None:
        ops_json, comp_json = AUD.carregar()
    ops = ops_json["operacoes"]
    bruto = np.array([o["resultado_bruto"] for o in ops]); liq = np.array([o["resultado_liquido"] for o in ops])
    taxas = sum(o["taxa_entrada"] + o["taxa_saida"] for o in ops); slip = sum(o["deslize_entrada"] + o["deslize_saida"] for o in ops)
    B = float(bruto.sum())
    nocional = float(sum(o["quantidade"] * (o["preco_ref_entrada"] + o["preco_ref_saida"]) for o in ops))
    n = len(ops)
    out = {"rotulo": "DADOS REAIS (candles) + EXECUÇÃO SIMULADA; mesma fonte e mesmas 429 operações da auditoria"}
    out["identidade_exata"] = {"bruto": round(B, 2), "taxas": round(-taxas, 2), "slippage": round(-slip, 2), "liquido": round(B - taxas - slip, 2),
                               "pct_da_perda_liquida": {"bruto": round(100 * B / (B - taxas - slip), 1), "taxas": round(100 * taxas / -(B - taxas - slip), 1),
                                                         "slippage": round(100 * slip / -(B - taxas - slip), 1)},
                               "nota": "bruto negativo contribui 18,2% da perda; taxas 54,5%; slippage 27,3% (aditivo, sem sobreposição)"}
    out["contrafactuais_isolados_NAO_SOMAR"] = {
        "custo_zero": round(B, 2), "slippage_zero_so": round(B - taxas, 2), "taxa_zero_so": round(B - slip, 2),
        "slippage_medido_otimista_1bp_por_lado_e_taxa_oficial": round(B - taxas - CT.SLIP_MEDIDO_TIPICO_LADO * nocional, 2),
        "slippage_medido_otimista_1,2bps_por_lado_e_taxa_oficial": round(B - taxas - CT.SLIP_MEDIDO_MAXIMO_LADO * nocional, 2),
        "aviso": "cada linha altera UMA coisa; zerar taxa e zerar slippage não se somam a −743,51 + ambos (a soma dos dois ganhos isolados = os custos totais, mas "
                 "só porque a identidade é aditiva aqui; efeitos de segunda ordem, como tamanho de posição e circuit breaker, NÃO estão incluídos)."}
    out["perderia_dinheiro_com_custo_zero"] = {
        "resposta": "SIM no ponto central (bruto −US$ 135,58), mas NÃO DISTINGUÍVEL DE ZERO estatisticamente",
        "bootstrap_bruto_por_operacao_usd": bootstrap_media(bruto),
        "leitura": "sem custo o sistema não é lucrativo de forma demonstrável; o custo transforma 'sem vantagem' em prejuízo certo (0,30% por ida e volta × 429)."}
    out["frequencia"] = {"operacoes": n, "operacoes_por_mes": round(n / 21.5, 1), "custo_medio_por_operacao_usd": round((taxas + slip) / n, 3),
                         "bruto_medio_por_operacao_usd": round(B / n, 3), "razao_custo_sobre_|bruto_medio|": round((taxas + slip) / n / abs(B / n), 2),
                         "custo_ida_volta_pct_do_nocional": round(100 * (taxas + slip) / (nocional / 2), 4),
                         "bruto_pct_do_nocional_de_entrada": round(100 * B / (nocional / 2), 4)}
    out["dimensionamento"] = {"nocional_medio_entrada_usd": round(nocional / 2 / n, 2), "liquido_pct_do_nocional": round(100 * float(liq.sum()) / (nocional / 2), 3),
                              "leitura": "o tamanho (≈ 4,7% do patrimônio) escala o prejuízo em dólares linearmente, não o cria: o resultado em % do nocional é independente do tamanho."}
    # exposição: horas com ao menos uma posição aberta (união de intervalos)
    iv = sorted((datetime.fromisoformat(o["entrada"]), datetime.fromisoformat(o["saida"])) for o in ops)
    tot_h = 0.0
    atual_i, atual_f = iv[0]
    for i, f in iv[1:]:
        if i <= atual_f:
            atual_f = max(atual_f, f)
        else:
            tot_h += (atual_f - atual_i).total_seconds() / 3600
            atual_i, atual_f = i, f
    tot_h += (atual_f - atual_i).total_seconds() / 3600
    hp = sum(o["duracao_h"] for o in ops)
    out["exposicao"] = {"horas_com_alguma_posicao": round(tot_h, 1), "pct_das_15720_horas_com_alguma_posicao": round(100 * tot_h / HORAS_JANELA, 1),
                        "horas_posicao_somadas_(ativo-hora)": hp,
                        "exposicao_media_ao_patrimonio_pct_(ativo-hora_x_nocional/capital)": round(100 * sum(o["quantidade"] * o["preco_ref_entrada"] * o["duracao_h"] for o in ops) / (CAPITAL * HORAS_JANELA), 2),
                        "comprar_e_manter_no_periodo": "BTC −47,16% e ETH −37,67% (COMPARACAO_24J); caixa 0%"}
    out["por_motivo_saida_(PARTIÇÃO, descritivo; saída é DESFECHO — não usar como filtro)"] = _grupos(ops, lambda o: o["motivo_saida"])
    out["por_ativo"] = _grupos(ops, lambda o: o["ativo"])
    out["por_regime_30d_(conhecido_na_entrada; pós-hoc)"] = _grupos(ops, lambda o: o["regime_30d"])
    out["por_tipo_entrada"] = _grupos(ops, lambda o: o["tipo_entrada"])
    out["por_duracao_(desfecho; pós-hoc)"] = _grupos(ops, lambda o: "0-3h" if o["duracao_h"] < 3 else "3-12h" if o["duracao_h"] < 12 else "12-48h" if o["duracao_h"] < 48 else "48h+")
    out["por_trimestre"] = _grupos(ops, lambda o: o["entrada"][:4] + "T" + str((int(o["entrada"][5:7]) - 1) // 3 + 1))
    out["trimestres_positivos"] = int(sum(1 for v in out["por_trimestre"].values() if v["liquido"] > 0))
    # agentes
    entradas = {}
    for o in ops:
        k = o["motivo_entrada"].split(" (")[0][:70]
        entradas[k] = entradas.get(k, 0) + 1
    out["agentes"] = {"entradas_por_motivo": entradas,
                      "decisoes_24_agentes_vs_6_modulos": "0 diferenças em 31.440 ciclos (COMPARACAO_24J): a contribuição individual dos 24 agentes ao resultado das 429 operações é NÃO CALCULÁVEL (decisões idênticas ao núcleo TREND-regras; IA desligada)",
                      "contribuicao_individual": M.NaoCalculavel("sem registro de votos por agente nas 429 operações e sem ablação nesse sistema")}
    # estresse
    out["estresse_de_custos"] = estresse(B, taxas, slip, nocional, out["perderia_dinheiro_com_custo_zero"]["bootstrap_bruto_por_operacao_usd"]["ic95"], n)
    out["equilibrio_por_subconjunto_(post-hoc, NÃO é achado)"] = {
        "48h+": out["por_duracao_(desfecho; pós-hoc)"]["48h+"]["multiplo_de_custo_de_equilibrio"],
        "lateral": out["por_regime_30d_(conhecido_na_entrada; pós-hoc)"]["lateral"]["multiplo_de_custo_de_equilibrio"],
        "aviso": "subconjuntos escolhidos depois de ver o resultado; duração é desfecho; sem correção de múltiplos testes"}
    # métricas padronizadas da curva diária e das operações
    curva = np.array([v for _, v in comp_json["lados"]["atual"]["curva_diaria"]])
    out["metricas_curva_diaria_(motor_unificado)"] = M.resumo_serie(curva, 365.0, CAPITAL)
    out["metricas_por_operacao"] = {**M.resumo_operacoes(liq), "bruto_expectativa": M.expectativa(bruto), "profit_factor_bruto": M.profit_factor(bruto),
                                    "turnover": M.turnover(nocional, CAPITAL, 656)}
    return out


def main():
    d = decompor()
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "decomposicao_estresse.json"
    dest.write_text(json.dumps(M.para_json(d), ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps(M.para_json({k: d[k] for k in ("identidade_exata", "contrafactuais_isolados_NAO_SOMAR", "perderia_dinheiro_com_custo_zero", "frequencia", "exposicao", "estresse_de_custos")}), ensure_ascii=False, indent=1)[:5000])


if __name__ == "__main__":
    main()
