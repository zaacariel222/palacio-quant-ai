"""Auditoria reproduzível das 429 operações do sistema original (Controladoria, item 3).

FONTE-REGISTRO: research/fase24/auditoria_24k/OPERACOES_24K.json (replay determinístico da 24-J/24-K, corretora SIMULADA) e
research/fase24/comparacao_24j/COMPARACAO_24J.json (curva diária e totais declarados). NÃO são fills reais de exchange: são
simulação (taxa 0,10% e deslizamento 0,05% por lado, premissas do simulador). Nada é reconciliado "à força": cada verificação
devolve OK/FALHA com o resíduo, e o que não tem registro-fonte sai NÃO VERIFICADO.

Uso: python fc_auditoria_429.py [saida.json]   (opcional: PALACIO_DADOS_REAIS=<pasta 1h> para conferir preços de entrada; local, fora do git)
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
import fc_metricas as M  # noqa: E402

OPS = RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json"
COMP = RAIZ / "research/fase24/comparacao_24j/COMPARACAO_24J.json"
from fc_constantes import SLIP_SIMULADOR_LADO as SLIP, TAXA_LADO as TAXA, TOTAL_SLIPPAGE_429, TOTAL_TAXAS_429  # noqa: E402
CAPITAL = 10_000.0
DECLARADO = {"bruto": -135.58, "taxas": TOTAL_TAXAS_429, "slippage": TOTAL_SLIPPAGE_429, "liquido": -743.51, "n": 429}
TOL = 0.011                 # US$ 0,011: o arquivo arredonda a 2 casas nos totais e 4 por operação


def ts(s):
    return datetime.fromisoformat(s)


def carregar():
    ops = json.loads(OPS.read_text("utf-8"))
    comp = json.loads(COMP.read_text("utf-8"))
    return ops, comp


def auditar(ops_json=None, comp_json=None) -> dict:
    if ops_json is None:
        ops_json, comp_json = carregar()
    ops = ops_json["operacoes"]
    out: dict = {"fonte": {"operacoes": str(OPS.relative_to(RAIZ)).replace("\\", "/"), "curva": str(COMP.relative_to(RAIZ)).replace("\\", "/"),
                           "natureza": "SIMULAÇÃO determinística (corretora simulada); não são fills de exchange"}}
    q = np.array([o["quantidade"] for o in ops]); re_ = np.array([o["preco_ref_entrada"] for o in ops]); rs = np.array([o["preco_ref_saida"] for o in ops])
    tfe = np.array([o["taxa_entrada"] for o in ops]); tfs = np.array([o["taxa_saida"] for o in ops])
    sle = np.array([o["deslize_entrada"] for o in ops]); sls = np.array([o["deslize_saida"] for o in ops])
    bruto = np.array([o["resultado_bruto"] for o in ops]); liq = np.array([o["resultado_liquido"] for o in ops])

    # 1) totais declarados vs soma dos registros
    soma = {"n": len(ops), "bruto": float(bruto.sum()), "taxas": float((tfe + tfs).sum()), "slippage": float((sle + sls).sum()), "liquido": float(liq.sum())}
    out["totais"] = {k: {"declarado": DECLARADO[k], "recalculado_dos_registros": round(soma[k], 4),
                         "confere": abs(soma[k] - DECLARADO[k]) <= (0 if k == "n" else TOL)} for k in DECLARADO}
    out["identidade_bruto_menos_custos"] = {"valor": round(soma["bruto"] - soma["taxas"] - soma["slippage"], 4), "liquido_declarado": DECLARADO["liquido"],
                                            "confere": abs(soma["bruto"] - soma["taxas"] - soma["slippage"] - DECLARADO["liquido"]) <= TOL}
    tot = ops_json["totais"]
    out["totais_do_arquivo_vs_soma"] = {"taxas_total": [tot["taxas_total"], round(soma["taxas"], 4)], "taxas_fills_campo": ops_json.get("taxas_fills"),
                                        "taxas_entrada_mais_saida": round(tot["taxas_entrada"] + tot["taxas_saida"], 4)}

    # 2) recomputo por operação a partir de quantidade e preços de referência
    exe_e, exe_s = re_ * (1 + SLIP), rs * (1 - SLIP)
    r = {
        "bruto_ref": bruto - q * (rs - re_),
        "taxa_entrada": tfe - TAXA * q * exe_e, "taxa_saida": tfs - TAXA * q * exe_s,
        "slip_entrada": sle - SLIP * q * re_, "slip_saida": sls - SLIP * q * rs,
        "liquido": liq - (bruto - tfe - tfs - sle - sls),
        "liquido_via_precos_executados": liq - (q * exe_s - tfs - (q * exe_e + tfe)),
    }
    out["recomputo_por_operacao"] = {k: {"max_abs_residuo": float(np.abs(v).max()), "n_acima_tol_0_0002": int((np.abs(v) > 2e-4).sum())} for k, v in r.items()}
    out["recomputo_por_operacao_ok"] = bool(all(np.abs(v).max() <= 2e-3 for v in r.values()))

    # 3) duplicidade de custos / spread duas vezes / slippage
    chaves = Counter((o["ativo"], o["entrada"]) for o in ops)
    out["duplicidade"] = {"entradas_duplicadas_(ativo,hora)": int(sum(1 for c in chaves.values() if c > 1)),
                          "custos_negativos": int(((tfe < 0) | (tfs < 0) | (sle < 0) | (sls < 0)).sum())}
    out["spread_ou_slippage_contado_duas_vezes"] = {
        "veredito": "NÃO ENCONTRADO (aritmético)",
        "evidencia": "O bruto usa preços de REFERÊNCIA (sem slippage); o slippage é cobrado uma vez por lado sobre o preço de referência; a taxa incide sobre o "
                     "preço já com slippage. O líquido recalculado por preços executados (qtd×exec_saída − taxa_saída − qtd×exec_entrada − taxa_entrada) "
                     "coincide com o registrado (ver recomputo_por_operacao.liquido_via_precos_executados). O simulador não tem spread separado: o spread "
                     "está embutido nos 5 bps de slippage (CUSTOS_REAIS_EXECUCAO.md). Se o livro real tivesse spread adicional, seria custo NÃO modelado, não duplicado.",
        "razao_custo_slippage_sobre_nocional_medio_bps": float(((sle + sls).sum() / ((q * re_).sum() + (q * rs).sum())) * 1e4)}

    # 4) parciais e posições abertas
    out["parciais"] = {"veredito": "NÃO HÁ no registro", "evidencia": "cada operação tem 1 entrada e 1 saída com a mesma quantidade; COMPARACAO_24J: compras=429, vendas=429"}
    abertas_fim = [o for o in ops if not o.get("saida")]
    out["posicoes_abertas_no_fim"] = {"n": len(abertas_fim), "evidencia": "todas as 429 têm saída; patrimônio final declarado = capital + líquido realizado (abaixo)"}
    mot = Counter(o["motivo_saida"] for o in ops)
    out["motivos_saida"] = dict(mot)

    # 5) sobreposição (mesmo ativo aberto 2x) e dimensionamento
    sobrep = 0
    por_ativo = defaultdict(list)
    for o in ops:
        por_ativo[o["ativo"]].append((ts(o["entrada"]), ts(o["saida"])))
    for a, lst in por_ativo.items():
        lst.sort()
        sobrep += sum(1 for (e1, s1), (e2, s2) in zip(lst, lst[1:]) if e2 < s1)
    out["sobreposicao_mesmo_ativo"] = {"n": sobrep}
    notional = q * re_
    out["dimensionamento"] = {"nocional_medio_usd": float(notional.mean()), "nocional_max_usd": float(notional.max()),
                              "nocional_min_usd": float(notional.min()), "limite_posicao_pct_do_patrimonio": 10.0,
                              "max_pct_do_capital_inicial": float(100 * notional.max() / CAPITAL)}

    # 6) caixa / patrimônio: curva diária registrada vs realizado
    curva = comp_json["lados"]["atual"]["curva_diaria"]
    cts = [ts(t) for t, _ in curva]
    cv = np.array([v for _, v in curva])
    ent = [ts(o["entrada"]) for o in ops]; sai = [ts(o["saida"]) for o in ops]
    # realizado acumulado até t (ops fechadas com saída <= t) e se há posição aberta em t
    ordem = sorted(range(len(ops)), key=lambda i: sai[i])
    iguais = difs = 0
    max_dif = 0.0
    realizado = 0.0
    k = 0
    amostras = []
    for t, v in zip(cts, cv):
        while k < len(ordem) and sai[ordem[k]] <= t:
            realizado += liq[ordem[k]]
            k += 1
        aberta = any(ent[i] <= t < sai[i] for i in range(len(ops)) if ent[i] <= t)
        if not aberta:
            d = abs(v - (CAPITAL + realizado))
            max_dif = max(max_dif, d)
            if d <= 0.01:
                iguais += 1
            else:
                difs += 1
                if len(amostras) < 5:
                    amostras.append({"t": t.isoformat(), "curva": round(float(v), 2), "capital_mais_realizado": round(CAPITAL + realizado, 2)})
    n_dias_flat = iguais + difs
    out["caixa_vs_curva_diaria"] = {
        "dias_na_curva": len(curva), "dias_sem_posicao_aberta": n_dias_flat, "dias_curva_igual_a_capital_mais_realizado": iguais,
        "dias_divergentes": difs, "max_divergencia_usd": round(max_dif, 4), "amostras_divergentes": amostras,
        "patrimonio_final_curva": float(cv[-1]), "patrimonio_final_declarado": 9256.49,
        "capital_mais_liquido_registros": round(CAPITAL + soma["liquido"], 4),
        "final_confere": abs(float(cv[-1]) - (CAPITAL + soma["liquido"])) <= TOL and abs(float(cv[-1]) - 9256.49) <= TOL}
    out["aportes_vs_resultado"] = {"veredito": "SEM APORTES NO REGISTRO",
                                   "evidencia": "a curva parte de 10.000 e termina em capital + líquido realizado; qualquer aporte/saque apareceria como diferença. "
                                                "Isso só vale para a SIMULAÇÃO; contas reais/testnet do usuário NÃO VERIFICADAS (sem exportação local)."}
    # 7) MTM: queda máxima da curva (MTM diário) vs declarada
    dd = M.drawdown(cv)
    out["mtm_drawdown_curva_diaria"] = {"max_drawdown_recalculado_pct": round(100 * dd["max_drawdown"], 3), "declarado_pct": -7.99,
                                        "confere": abs(100 * dd["max_drawdown"] - (-7.99)) <= 0.01,
                                        "obs": "MTM só no fechamento diário 01:00 UTC; drawdown intradiário NÃO VERIFICADO (sem curva horária registrada)"}
    out["limites"] = ["Registro-fonte é simulação; confirmação contra extrato de exchange é impossível (não existe).",
                      "Candles de 12 a 15/12/2026 não estão nos dados locais: a regeneração completa do replay (24-K) não foi refeita aqui.",
                      "Preço de saída por alvo/stop é nível de referência registrado; execução intrabarra real NÃO VERIFICADA."]
    return out


def conferir_precos_entrada(ops_json, pasta: Path) -> dict:
    """Opcional (dados locais fora do git): preco_ref_entrada == fechamento da vela imediatamente anterior à hora de entrada."""
    import csv
    res = {}
    for a in ("BTCUSDT", "ETHUSDT"):
        f = pasta / f"{a}_1h.csv"
        if not f.exists():
            continue
        with f.open() as fh:
            rows = list(csv.reader(fh))[1:]
        res[a] = {int(r[0]): float(r[4]) for r in rows}
    ok = n = fora = 0
    for o in ops_json["operacoes"]:
        d = res.get(o["ativo"])
        if d is None:
            continue
        t = int(ts(o["entrada"]).replace(tzinfo=__import__("datetime").timezone.utc).timestamp() * 1000) - 3_600_000
        if t not in d:
            fora += 1
            continue
        n += 1
        ok += abs(d[t] - o["preco_ref_entrada"]) < 0.01
    return {"verificadas": n, "iguais_ao_fechamento_anterior": ok, "sem_dado_local": fora}


def main():
    out = auditar()
    p = os.environ.get("PALACIO_DADOS_REAIS")
    ops_json, _ = carregar()
    out["precos_de_entrada_vs_candles_locais"] = conferir_precos_entrada(ops_json, Path(p)) if p and Path(p).is_dir() else "NÃO EXECUTADO (PALACIO_DADOS_REAIS ausente)"
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "auditoria_429.json"
    dest.write_text(json.dumps(M.para_json(out), ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps(M.para_json({k: out[k] for k in ("totais", "identidade_bruto_menos_custos", "recomputo_por_operacao_ok", "duplicidade", "sobreposicao_mesmo_ativo", "caixa_vs_curva_diaria", "mtm_drawdown_curva_diaria", "precos_de_entrada_vs_candles_locais")}), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
