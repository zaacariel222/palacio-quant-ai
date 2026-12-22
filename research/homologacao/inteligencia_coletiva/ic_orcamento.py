"""M10 / Missão 4: orçamento do menor experimento pago cientificamente útil e comparação US$ 0 / 5 / 20 por mês. NENHUMA chamada é feita: aritmética sobre
preços do repositório (config/models.yaml), tokens medidos no livro 24-T (agregados em m10_custos_chamada.json) e o tamanho de amostra da calculadora M10.
Uso: python ic_orcamento.py [--livro <livro_pago_t.jsonl>]  (com --livro regrava os agregados de tokens)."""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ic_amostra as A  # noqa: E402

RAIZ = Path(__file__).resolve().parents[3]
CUSTOS = RAIZ / "docs/homologacao/dados/m10_custos_chamada.json"
SAIDA = RAIZ / "docs/homologacao/dados/m10_orcamento.json"
PRECO = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}            # US$ por milhão de tokens (config/models.yaml)
TETO_DIA, TETO_MES, MARGEM_DIA = 0.50, 5.00, 0.10                                         # tetos duros e margem do executor 24-T
PROD_DIA = {"regime_16_17_dez": 0.07, "media_4_dias_inclui_15_dez": 0.15, "pico_15_dez": 0.454}   # consumo medido da produção (CUSTO_REAL.md), US$/dia
MEMORIA_TOKENS_ENTRADA = 180                                                              # PREMISSA: 3 lições de ~60 tokens (config/models.yaml: memory_entries 3)
FATOR_SAIDA_CALCULAR_ANTES = 2.0                                                          # PREMISSA: justificativa/cálculo antes da resposta dobra a saída (não medido)
DEFF = 1 + (3 - 1) * 0.40                                                                  # efeito de agrupamento: 3 agentes no mesmo item, correlação ~0,40 (M10: 0,33 a 0,47)


def agregar(livro: Path) -> dict:
    L = [json.loads(x) for x in Path(livro).read_text(encoding="utf-8").splitlines() if x.strip()]
    seen = {}
    for r in L:
        if r["status"] in ("ok", "max_tokens") and not (r["status"] == "max_tokens" and r.get("teto", 400) < 700):
            seen[(r["agente"], r["chamada"])] = r
    por = {}
    for (_, c), r in seen.items():
        por.setdefault(c.split("-")[0], []).append(r)
    dims = {d: {"chamadas": len(v), "entrada_media": round(statistics.mean(x["entrada"] for x in v), 1), "saida_media": round(statistics.mean(x["saida"] for x in v), 1),
                "custo_medio_usd": round(sum(x["custo_usd"] for x in v) / len(v), 7)} for d, v in por.items()}
    return {"fonte": "livro 24-T (fora do repositório), chamadas concluídas por uso devolvido pela API", "chamadas_concluidas": len(seen),
            "custo_total_concluidas_usd": round(sum(r["custo_usd"] for r in seen.values()), 6), "custo_total_do_livro_com_reservas_usd": round(sum(r["custo_usd"] for r in L), 6),
            "linhas_do_livro": len(L), "entrada_media": round(statistics.mean(r["entrada"] for r in seen.values()), 1), "saida_media": round(statistics.mean(r["saida"] for r in seen.values()), 1),
            "custo_medio_por_chamada_usd": round(sum(r["custo_usd"] for r in seen.values()) / len(seen), 7), "por_dimensao": dims}


def custo_chamada(ent, sai, modelo="haiku"):
    pi, po = PRECO[modelo]
    return (ent * pi + sai * po) / 1e6


def experimento_minimo(c) -> dict:
    """E1: formato 'calcular antes de responder' (justificativa antes da resposta, resultado da calculadora devolvido ao agente) contra o formato atual, nas dimensões
    aritméticas (matemática + calibração), Haiku, itens INÉDITOS (semente nova), 3 agentes de menor acerto aritmético (MAGNUS, CHALLENGER, SUPERVISOR), pareado por item e agente."""
    acc0, delta = 0.60, 0.20            # acerto aritmético combinado dos 3 agentes na 24-T (55/90 = 0,61); melhoria-alvo de +20 pp
    d = c["por_dimensao"]; ent = (d["matematica"]["entrada_media"] + d["calibracao"]["entrada_media"]) / 2; sai = (d["matematica"]["saida_media"] + d["calibracao"]["saida_media"]) / 2
    lim = A.limites(acc0, delta)
    saida = {"hipotese": "calcular antes de responder (+ calculadora devolvida) eleva o acerto aritmético em >= 20 pp sobre o formato atual", "acc0": acc0, "delta": delta, "limites_D": lim,
             "tokens_base": {"entrada": ent, "saida": sai}, "deff_agrupamento": DEFF, "cenarios": []}
    for D in (0.30, 0.40, 0.60):
        if not (lim["D_min"] - 1e-9 <= D <= lim["D_max"] + 1e-9):
            continue
        for alvo in (0.8, 0.9):
            r = A.n_minimo(acc0, delta, D, alvo, "exato")
            pares = r["n_robusto"]; itens = math.ceil(pares * DEFF / 3)
            pares_eq = itens * 3
            for rep in (1, 3):
                cA = custo_chamada(ent + MEMORIA_TOKENS_ENTRADA * 0, sai); cB = custo_chamada(ent + MEMORIA_TOKENS_ENTRADA, sai * FATOR_SAIDA_CALCULAR_ANTES)
                esperado = pares_eq * rep * (cA + cB)
                pior = pares_eq * rep * (custo_chamada(ent * 1.3, 700) * 2)          # reserva de pior caso: entrada +30% e saída no teto 700 nos dois braços
                saida["cenarios"].append({"D": D, "poder": alvo, "pares_item_agente_teste_exato": pares, "itens_ineditos_necessarios": itens, "chamadas": 2 * pares_eq * rep, "repeticoes": rep,
                                          "custo_esperado_usd": round(esperado, 4), "custo_pior_caso_usd": round(pior, 4)})
    return saida


def dias_meses(custo, prod_dia):
    folga_dia = round(TETO_DIA - prod_dia - MARGEM_DIA, 9)
    prod_mes = prod_dia * 30
    return {"folga_diaria_usd": round(folga_dia, 3), "dias_minimos": math.ceil(round(custo / folga_dia, 9)) if folga_dia > 0 else None,
            "cabe_no_mes_corrente": bool(custo <= TETO_MES - prod_mes), "folga_mensal_usd": round(TETO_MES - prod_mes, 2)}


def comparar_orcamentos(c) -> dict:
    ent, sai = c["entrada_media"], c["saida_media"]
    base = custo_chamada(ent, sai); com_mem = custo_chamada(ent + MEMORIA_TOKENS_ENTRADA, sai)
    out = {"custo_por_chamada_haiku_usd": {"medio_24t": c["custo_medio_por_chamada_usd"], "calculado_pelo_preco": round(base, 7), "com_memoria_(+180 tokens, premissa)": round(com_mem, 7),
                                           "sonnet_mesmo_tamanho": round(custo_chamada(ent, sai, "sonnet"), 6)}, "orcamentos": []}
    for orc in (0.0, 5.0, 20.0):
        for nome, prod in (("produção em regime (US$ 0,07/dia)", 0.07), ("produção média 4 dias (US$ 0,15/dia)", 0.15)):
            livre = max(0.0, orc - prod * 30)
            # com teto duro de US$ 5/mês e US$ 0,50/dia a parcela só existe se orc <= 5; para orc = 20 é só comparação
            teto_efetivo = min(livre, TETO_MES - prod * 30) if orc <= TETO_MES else livre
            lin = {"orcamento_mes": orc, "producao": nome, "livre_para_pesquisa_usd": round(teto_efetivo, 2), "respeita_tetos_duros": orc <= TETO_MES}
            for rot, cc, mult in (("avaliações Haiku simples (1 chamada)", base, 1), ("com memória (+180 tokens de entrada)", com_mem, 1),
                                  ("com memória, braço calcular-antes (saída ×2)", custo_chamada(ent + MEMORIA_TOKENS_ENTRADA, sai * FATOR_SAIDA_CALCULAR_ANTES), 1),
                                  ("avaliação pareada A/B, 3 repetições, com memória (6 chamadas)", base * 3 + custo_chamada(ent + MEMORIA_TOKENS_ENTRADA, sai * FATOR_SAIDA_CALCULAR_ANTES) * 3, 1),
                                  ("avaliações Sonnet simples", custo_chamada(ent, sai, "sonnet"), 1)):
                lin[rot] = int(teto_efetivo / (cc * mult)) if teto_efetivo > 0 else 0
            lin["baterias_completas_24T_(1.170 chamadas, US$ 0,175)"] = round(teto_efetivo / c["custo_total_concluidas_usd"], 1)
            out["orcamentos"].append(lin)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--livro"); a = ap.parse_args(argv)
    if a.livro:
        CUSTOS.write_text(json.dumps(agregar(Path(a.livro)), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    c = json.loads(CUSTOS.read_text(encoding="utf-8"))
    e = experimento_minimo(c)
    for s in e["cenarios"]:
        s.update(dias_meses(s["custo_pior_caso_usd"], PROD_DIA["media_4_dias_inclui_15_dez"]) | {"dias_com_producao_em_regime": dias_meses(s["custo_pior_caso_usd"], PROD_DIA["regime_16_17_dez"])["dias_minimos"]})
    out = {"premissas": {"precos_usd_por_milhao": PRECO, "tetos": {"dia": TETO_DIA, "mes": TETO_MES, "margem_dia": MARGEM_DIA}, "producao_usd_dia": PROD_DIA, "memoria_tokens_entrada": MEMORIA_TOKENS_ENTRADA,
                          "fator_saida_calcular_antes": FATOR_SAIDA_CALCULAR_ANTES, "deff": DEFF}, "custos_medidos": c, "experimento_minimo": e, "comparacao_orcamentos": comparar_orcamentos(c)}
    SAIDA.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(e["cenarios"], ensure_ascii=False)[:1800])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
