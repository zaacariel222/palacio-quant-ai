"""Orçamento de uma avaliação REAL com modelos externos. Tudo é ESTIMADO (tokens ≈ caracteres/4; saída média assumida e teto de 700 tokens). Nada é gasto aqui."""
import yaml

from palacio.cognicao.condicoes import PAPEIS_CONSELHO, RAIZ, prompt_do_papel

MODELOS = {"claude-haiku-5-5": None, "claude-sonnet-5-5": None, "claude-opus-5-5": None}


def precos():
    return yaml.safe_load((RAIZ / "config/models.yaml").read_text(encoding="utf-8"))["prices"]


def tok(txt: str) -> int:
    return max(1, round(len(txt) / 4))


def estimar(itens, saida_media=250, teto=700, repeticoes=1) -> dict:
    sistemas = {p: tok(prompt_do_papel(p)) for p in PAPEIS_CONSELHO}
    entrada_item = sum(tok(i.prompt) for i in itens) / len(itens)
    condicoes = {"baseline_sem_ia": [], "individual_" + "SUPERVISOR": ["SUPERVISOR"], "individual_CHALLENGER": ["CHALLENGER"], "individual_STRATEGIST": ["STRATEGIST"], "individual_MAGNUS": ["MAGNUS"],
                 "conselho_reduzido": ["SUPERVISOR", "MAGNUS"], "conselho_completo": list(PAPEIS_CONSELHO)}
    for p in PAPEIS_CONSELHO:
        condicoes[f"ablacao_sem_{p}"] = [q for q in PAPEIS_CONSELHO if q != p]
    tabela = {}
    for nome, papeis in condicoes.items():
        ent = sai = 0
        for pos, p in enumerate(papeis):                         # cada papel vê o item + as saídas anteriores
            ent += (sistemas[p] + entrada_item + pos * saida_media) * len(itens) * repeticoes
            sai += saida_media * len(itens) * repeticoes
        tabela[nome] = {"chamadas": len(papeis) * len(itens) * repeticoes, "tokens_entrada": round(ent), "tokens_saida_media": round(sai), "tokens_saida_no_teto": round(len(papeis) * teto * len(itens) * repeticoes)}
    pr = precos()
    custo = {}
    for m in MODELOS:
        pin, pout = pr[m]
        tot_in = sum(t["tokens_entrada"] for t in tabela.values())
        tot_out = sum(t["tokens_saida_media"] for t in tabela.values())
        tot_teto = sum(t["tokens_saida_no_teto"] for t in tabela.values())
        custo[m] = {"usd_saida_media": round((tot_in * pin + tot_out * pout) / 1e6, 2), "usd_saida_no_teto": round((tot_in * pin + tot_teto * pout) / 1e6, 2),
                    "por_condicao_usd": {n: round((t["tokens_entrada"] * pin + t["tokens_saida_media"] * pout) / 1e6, 3) for n, t in tabela.items()}}
    return {"itens": len(itens), "repeticoes": repeticoes, "saida_media_assumida": saida_media, "tabela": tabela, "custo_por_modelo_usd": custo,
            "nota": "ESTIMADO (caracteres/4). Preços de config/models.yaml. Não inclui reexecuções por JSON inválido (+5–15% típico, NÃO medido)."}
