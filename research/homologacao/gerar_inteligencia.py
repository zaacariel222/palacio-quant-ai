"""Gera docs/homologacao/dados/agentes_avaliacao.json e docs/homologacao/fichas_agentes/*.md a partir da evidência existente.

Sem IA, sem rede. Uso: python research/homologacao/gerar_inteligencia.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.coletivo import avaliacao_agentes as AV  # noqa: E402


def main():
    res = AV.montar_fichas(RAIZ)
    fichas = res["agentes"]
    agg = AV.agregado(fichas)
    saida = {
        "aviso": "Avaliação por eixo com evidência existente (24-T, 24-V, 24-X). Nenhuma nota numérica. Nenhuma chamada paga. Ausência de erro NÃO é prova de excelência.",
        "classes": list(AV.CLASSES),
        "eixos": AV.EIXOS,
        "regra_central": "sem item discriminante que o agente poderia errar, a classificação é 'Não comprovado'; nunca medido é 'NÃO VERIFICADO'",
        "dimensoes_ia_24t": res["disc_dimensoes_ia"],
        "agregado_por_eixo": {e: {c: len(v) for c, v in d.items()} for e, d in agg.items()},
        "agregado_por_eixo_agentes": agg,
        "agentes": fichas,
    }
    destino = RAIZ / "docs/homologacao/dados/agentes_avaliacao.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    pasta = RAIZ / "docs/homologacao/fichas_agentes"
    pasta.mkdir(parents=True, exist_ok=True)
    for cod, f in fichas.items():
        L = [f"# Ficha {f['numero']:02d} — {cod} ({f['tipo']}, {f['departamento']})", "",
             f"**Especialidade:** {f['especialidade']}.  ", f"**Deve dizer que não sabe quando:** {f['deve_dizer_que_nao_sabe_quando']}.  ",
             f"**Medido alguma vez em algum eixo:** {'sim' if f['medido_alguma_vez'] else 'NÃO: nunca medido'}.", "",
             "> Gerado por `research/homologacao/gerar_inteligencia.py`. Sem nota numérica. Ausência de erro não é prova de excelência.", "",
             "| Eixo | Classificação | Evidência e limite |", "|---|---|---|"]
        for e, nome in AV.EIXOS.items():
            r = f["eixos"][e]
            L.append(f"| {nome} | **{r['classificacao']}** | {r['motivo']} |")
        L += ["", "## Melhorias experimentais propostas (NÃO executadas; dependem de autorização do fundador)", ""]
        for i, m in enumerate(f["melhorias_experimentais"], 1):
            L += [f"{i}. **Hipótese:** {m['hipotese']}  ", f"   **Métrica pré-registrada:** {m['metrica']}  ", f"   **Critério de sucesso (fixado antes):** {m['criterio_de_sucesso']}  ",
                  f"   **Itens novos:** {m['itens_novos']}; **chamadas pagas:** {m['chamadas_pagas']}; **custo estimado:** US$ {m['custo_esperado_usd']:.3f} (pior caso US$ {m['custo_pior_caso_usd']:.3f})  "
                  + (f"\n   **Nota:** {m['nota']}" if m["nota"] else "")]
        (pasta / f"{f['numero']:02d}_{cod.lower()}.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(json.dumps(saida["agregado_por_eixo"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
