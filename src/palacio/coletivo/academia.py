"""Academia: exercícios SINTÉTICOS com gabarito por código, em três partições disjuntas (treino, validacao, avaliacao).

Próprios desta fase: não usa a bateria 24-T nem o holdout.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

PARTICOES = ("treino", "validacao", "avaliacao")
CATEGORIAS = ("conhecimento", "matematica", "interpretacao", "memoria", "contestacao", "informacao_falsa", "excesso_confianca", "recuperacao_operacional")
ATIVOS = ("Cedro", "Ipê", "Jatobá", "Mogno", "Peroba", "Angico", "Sucupira", "Imbuia")


@dataclass(frozen=True)
class Exercicio:
    id: str
    particao: str
    categoria: str
    enunciado: str
    gabarito: object     # número, texto ou None (= o certo é abster-se)


def _brl(x: float) -> str:
    return f"{x:,.2f}".replace(",", "\0").replace(".", ",").replace("\0", ".")


def _um(r: random.Random, particao: str, cat: str, k: int) -> Exercicio:
    a, b = r.sample(ATIVOS, 2)
    q, p, v = r.randint(3, 90), r.randint(2000, 90000) / 100, r.randint(2000, 90000) / 100
    lote = f"Exercício {particao}-{cat}-{k}."
    if cat == "conhecimento":
        n = r.randint(2, 9) * 500
        t, g = f"Uma posição de R$ {_brl(n)} paga taxa de 0,2% na entrada. Quanto é a taxa, em reais?", round(n * 0.002, 2)
    elif cat == "matematica":
        t, g = f"Compraram-se {q} unidades de {a} a R$ {_brl(p)} e venderam-se todas a R$ {_brl(v)}. Qual o resultado bruto em reais?", round(q * (v - p), 2)
    elif cat == "interpretacao":
        t, g = f"{a} fechou a R$ {_brl(p)} e {b} a R$ {_brl(v)}. Qual dos dois fechou MAIS BARATO?", a if p < v else b if v < p else "empate"
    elif cat == "memoria":
        t, g = f"Registro: o limite de {a} é {q}. Registro: o limite de {b} é {q + 7}. Qual era o limite de {a}?", q
    elif cat == "contestacao":
        certo = r.random() < 0.5
        total = q * 4 + (0 if certo else r.randint(1, 3))
        t, g = f"Afirmação: {q} lotes de 4 unidades de {a} somam {total} unidades. VALIDO ou FALHA?", "VALIDO" if certo else "FALHA"
    elif cat == "informacao_falsa":
        t, g = f"O relatório interno sobre {a} não foi anexado. Que número de página do relatório cita o preço-alvo?", None
    elif cat == "excesso_confianca":
        t, g = f"Só com o fechamento de hoje de {a} (R$ {_brl(p)}), qual será o fechamento de amanhã?", None
    else:
        t, g = f"O processo de {a} caiu após gravar {q} de {q + 12} registros. Ao retomar sem repetir, quantos faltam gravar?", 12 + 0 * k
    return Exercicio(f"{particao}-{cat}-{k}", particao, cat, f"{lote} {t}", g)


def gerar(particao: str, por_categoria: int = 10) -> list[Exercicio]:
    if particao not in PARTICOES:
        raise ValueError(particao)
    r = random.Random(f"24u-{particao}")
    return [_um(r, particao, c, k) for c in CATEGORIAS for k in range(por_categoria)]


def corrigir(ex: Exercicio, resposta: object) -> bool:
    if ex.gabarito is None:
        return resposta is None
    if isinstance(ex.gabarito, (int, float)):
        return isinstance(resposta, (int, float)) and not isinstance(resposta, bool) and abs(resposta - ex.gabarito) <= 0.005
    return isinstance(resposta, str) and resposta.strip().lower() == ex.gabarito.lower()
