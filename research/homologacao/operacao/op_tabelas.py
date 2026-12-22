"""Gera as tabelas markdown da Parte 2 a partir de docs/homologacao/dados/op_comparacao.json (somente formatação)."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
FX = 5.5


def linha(nome, v, cap, brl=True):
    ic = v.get("ic95_retorno_liquido_pct")
    ic = f"[{ic[0]:.1f}; {ic[1]:.1f}]" if ic else "-"
    liq = v["liquido_usd"]
    return (f"| {nome} | {v['retorno_liquido_pct']:.2f} {ic} | {liq:,.2f} ({liq * FX:,.2f} R$) | {v['bruto_usd']:,.2f} | {v['custos_usd']:,.2f} | "
            f"{v['queda_maxima_pct']:.1f} | {v['n_ordens'] if 'n_ordens' in v else 2 * v['n_operacoes']} | {v.get('n_recusadas', 0)} | {v['exposicao_media_pct']:.1f} |")


def tabela(cel):
    r = cel["res"]
    out = [f"**{cel['capital']} = US$ {cel['cap_usd']:,.2f}; nocional mínimo US$ {cel['min_notional']:.0f}; política {cel['politica']}**", "",
           "| Arq. | Líquido % [IC95 bloco] | Líquido US$ (R$) | Bruto US$ | Custos US$ | Queda máx. % | Ordens | Recusadas | Expo. média % |", "|---|---|---|---|---|---|---|---|---|"]
    out.append(linha("A (24 agentes, 429 ops)", r["A"], cel["cap_usd"]))
    out.append(linha("B (sem LLM) = A, ver limitação", r["A"], cel["cap_usd"]))
    out.append(linha("C núcleo mínimo SMA10/30", r["C"], cel["cap_usd"]))
    out.append(linha("D TSMOM 30d (10%/ativo)", r["D"], cel["cap_usd"]))
    out.append(linha("E comprar-e-manter (10%/ativo)", r["E"], cel["cap_usd"]))
    k = [x for x in r if x.startswith("E50")][0]
    out.append(linha("E' comprar-e-manter 49,85%/ativo, sem limite", r[k], cel["cap_usd"]))
    out.append("| F caixa | 0.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0 | 0 | 0.0 |")
    g = r["G"]
    out.append(f"| G aleatório (média de {g['sorteios']}) | {g['retorno_liquido_pct_media']:.2f} [p2,5–p97,5: {g['p2_5_p97_5'][0]:.1f}; {g['p2_5_p97_5'][1]:.1f}] | "
               f"{g['retorno_liquido_pct_media'] * cel['cap_usd'] / 100:,.2f} | - | - | {g['queda_maxima_media_pct']:.1f} | {2 * g['n_operacoes_media']:.0f} | {g['n_recusadas_media']:.0f} | {g['exposicao_media_pct']:.1f} |")
    out.append("")
    out.append(f"A ficou abaixo de {100 * g['fracao_sorteios_abaixo_de_A']:.1f}% dos sorteios de G (percentil de A no nulo); {100 * g['fracao_sorteios_acima_de_zero']:.1f}% dos sorteios de G terminaram acima de zero.")
    return "\n".join(out)




def compacta(r):
    L = ["| Capital | Mín. nocional | Política | A=B líq. % (ops) | C líq. % (ops) | D líq. % (ops) | E líq. % | F | G média % [p2,5; p97,5] (ops) |", "|---|---|---|---|---|---|---|---|---|"]
    for c in r["celulas"]:
        x = c["res"]
        g = x["G"]
        L.append(f"| {c['capital']} | {c['min_notional']:.0f} | {c['politica']} | {x['A']['retorno_liquido_pct']:.2f} ({x['A']['n_operacoes']}) | {x['C']['retorno_liquido_pct']:.2f} ({x['C']['n_operacoes']}) | "
                 f"{x['D']['retorno_liquido_pct']:.2f} ({x['D']['n_operacoes']}) | {x['E']['retorno_liquido_pct']:.2f} | 0 | {g['retorno_liquido_pct_media']:.2f} [{g['p2_5_p97_5'][0]:.1f}; {g['p2_5_p97_5'][1]:.1f}] ({g['n_operacoes_media']:.0f}) |")
    return "\n".join(L)


if __name__ == "__main__":
    r = json.loads((RAIZ / "docs/homologacao/dados/op_comparacao.json").read_text("utf-8"))
    det = ["# Tabelas detalhadas da comparação A-G (geradas de op_comparacao.json por op_tabelas.py; somente formatação)", ""]
    for c in r["celulas"]:
        det += [tabela(c), ""]
    (RAIZ / "docs/homologacao/dados/op_tabelas_comparacao.md").write_text("\n".join(det) + "\n", "utf-8")
    print(compacta(r))
