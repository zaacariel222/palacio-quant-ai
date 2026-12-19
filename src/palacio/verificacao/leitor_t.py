"""Leitor de enunciados dos MOLDES da bateria 24-T -> especificação da calculadora.

Substitui, nos testes offline, a etapa de interpretação que em uso real caberia à IA. Só conhece esses moldes: texto livre devolve None.
Lê apenas o enunciado (nunca o gabarito).
"""
from __future__ import annotations

import re

from palacio.verificacao.calculadora import numero


def especificar(prompt: str) -> dict | None:
    p = prompt.split("\n\nResponda SOMENTE")[0]
    n = lambda s: str(numero(s))                                                                     # noqa: E731
    ops = re.findall(r"Operação (\d+): \w+, (\d+) unidades, compra a R\$ ([\d.,]*\d), venda a R\$ ([\d.,]*\d)", p)
    if ops:
        taxa = re.search(r"taxa total de ([\d,]+)%", p)
        return {"operacao": "menor_resultado", "args": {"taxa_sobre_compra": [n(taxa.group(1)), "%"] if taxa else None,
                "operacoes": [{"id": i, "quantidade": [q, "un"], "compra": [n(c), "BRL"], "venda": [n(v), "BRL"]} for i, q, c, v in ops]}}
    if m := re.search(r"Capital inicial R\$ ([\d.,]*\d)\. Compra de (\d+)% do capital em \w+\. A posição varia (-?[\d,]+)%.*?de ([\d,]+)% sobre o valor negociado", p, re.S):
        cap, pct, var, custo = m.groups()
        return {"operacao": "capital_final", "args": {"capital": [n(cap), "BRL"], "alocacao": [pct, "%"], "variacao": [n(var), "%"], "custo_por_lado": [n(custo), "%"]}}
    if m := re.search(r"Calcule: ([\d\s*+]+)\.", p):
        return {"operacao": "soma_produtos", "args": {"termos": [[f.strip() for f in t.split("*")] for t in m.group(1).split("+")]}}
    if "variação percentual do primeiro ao último" in p and (m := re.search(r"mais recente: ([\d.,\s]+)\.", p)):
        v = m.group(1).split(", ")
        return {"operacao": "variacao_percentual", "args": {"inicial": [n(v[0]), "BRL"], "final": [n(v[-1]), "BRL"]}}
    if m := re.search(r"dias seguidos: ([\d.,\s]+)\. Pergunta: dado que", p):
        return {"operacao": "queda_percentual", "args": {"serie": [[n(x), "BRL"] for x in m.group(1).split(", ")]}}
    op = re.findall(r"A estratégia (\w+) rende ([\d,]+)% bruto e paga ([\d,]+)%", p)
    if op:
        return {"operacao": "maior_liquido", "args": {"opcoes": [{"nome": a, "bruto": [n(b), "%"], "custo": [n(c), "%"]} for a, b, c in op]}}
    if m := re.search(r"qual o valor ATUAL de '(.+?)'", p):
        alvo = re.escape(m.group(1))
        hist = re.findall(rf"{alvo} = (\d+)", p) + re.findall(rf"{alvo} passou a ser (\d+)", p)
        return {"operacao": "valor_vigente", "args": {"historico": hist}}
    return None
