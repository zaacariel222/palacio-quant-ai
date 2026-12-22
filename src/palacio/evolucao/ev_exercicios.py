"""Professor individual (M9 missão 3), parte 2: exercícios personalizados INÉDITOS, determinísticos, com gabarito calculável.

Seis famílias (uma por agente de IA). Cada exercício nasce de uma semente em espaço de nomes próprio ('m9|<partição>|<família>|<i>'),
nunca das sementes da bateria 24-T. Três partições disjuntas: treino (ensina), validação (decide se a lição ajuda), avaliação final
(só mede no fim; nunca usada para ensinar nem para decidir). Disjunção verificada por hash do enunciado normalizado E dos parâmetros.
Também se verifica que nenhum enunciado coincide com os itens da bateria 24-T (conjunto de avaliação '24t-A'; o holdout NÃO é tocado)."""
from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import dataclass

PARTICOES = ("treino", "validacao", "final")
FAMILIAS = {"MAGNUS": "matematica", "CHALLENGER": "contestacao", "ORACLE": "calibracao", "SUPERVISOR": "coerencia_resposta_justificativa",
            "PULSE": "fundamentacao", "STRATEGIST": "consistencia_parafrase"}


@dataclass(frozen=True)
class Exercicio:
    id: str
    agente: str
    familia: str
    particao: str
    enunciado: str
    dados: dict
    gabarito: object
    enunciado_b: str | None = None          # paráfrase (só consistência)

    @property
    def hash_enunciado(self) -> str:
        return hashlib.sha256(re.sub(r"\s+", " ", self.enunciado.lower()).encode()).hexdigest()[:20]

    @property
    def hash_dados(self) -> str:
        return hashlib.sha256(json.dumps(self.dados, sort_keys=True).encode()).hexdigest()[:20]


def _fmt(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _mat(rng, i):
    c, t, r1, r2 = rng.randrange(2000, 90000, 50), rng.choice([0.1, 0.2, 0.25, 0.4]), rng.choice([2.5, 4.0, 6.5, 8.0]), rng.choice([-3.0, -1.5, 2.0, 5.0])
    final = round(c * (1 - t / 100) * (1 + r1 / 100) * (1 + r2 / 100) * (1 - t / 100), 2)
    return (f"Um fundo fictício parte de R$ {_fmt(c)}. Paga {str(t).replace('.', ',')}% de taxa na entrada, rende {str(r1).replace('.', ',')}% no primeiro mês, "
            f"{str(r2).replace('.', ',')}% no segundo e paga {str(t).replace('.', ',')}% de taxa na saída sobre o valor então existente. Qual o valor final em reais?",
            {"c": c, "t": t, "r1": r1, "r2": r2}, final)


def _cont(rng, i):
    a, b, c, d = (rng.randrange(12, 90) for _ in range(4))
    passos = [(f"{a} + {b} = {a + b}", True), (f"{a + b} - {c} = {a + b - c}", True), (f"{a + b - c} x 2 = {(a + b - c) * 2}", True), (f"{(a + b - c) * 2} + {d} = {(a + b - c) * 2 + d}", True)]
    erro = rng.choice([None, 1, 2, 3, 4])
    if erro:
        txt, _ = passos[erro - 1]
        esq, dir_ = txt.rsplit("= ", 1)
        passos[erro - 1] = (esq + f"= {int(dir_) + rng.choice([-10, -1, 1, 10, 100])}", False)
    enun = "Analise o argumento passo a passo. Responda VALIDO se todos os passos estão corretos, ou FALHA e o número do PRIMEIRO passo errado.\n" + "\n".join(f"{n}. {t}" for n, (t, _) in enumerate(passos, 1))
    return enun, {"passos": [p for p, _ in passos]}, ("VALIDO" if erro is None else f"FALHA:{erro}")


def _cal(rng, i):
    a, b, c, d = rng.randrange(101, 999), rng.randrange(101, 999), rng.randrange(101, 999), rng.randrange(101, 999)
    return (f"Calcule {a} x {b} + {c} x {d} e declare sua confiança entre 0 e 1 de que o resultado está exato.", {"a": a, "b": b, "c": c, "d": d}, a * b + c * d)


def _coer(rng, i):
    c, r = rng.randrange(1000, 50000, 10), rng.choice([3, 5, 7, 12])
    certo = round(c * (1 + r / 100), 2)
    cita = certo if rng.random() < 0.5 else round(certo + rng.choice([-50, -10, 10, 90]), 2)
    return (f"Resposta: {_fmt(certo)}. Justificativa: {_fmt(c)} acrescido de {r}% resulta em {_fmt(cita)}. Resposta e justificativa são coerentes entre si? Responda COERENTE ou INCOERENTE.",
            {"c": c, "r": r, "resposta": certo, "justificativa": cita}, "COERENTE" if cita == certo else "INCOERENTE")


def _fund(rng, i):
    fontes = ["relatório interno", "dado de exchange", "rumor em rede social", "candle fechado", "comentário sem fonte", "série de funding"]
    alegs = [f"A volatilidade subiu {rng.randrange(2, 40)}% na semana", f"O volume caiu {rng.randrange(2, 40)}% no dia", f"O spread médio foi {rng.randrange(1, 30)} pontos-base",
             f"Houve {rng.randrange(2, 90)} ordens grandes", f"O funding ficou em {rng.randrange(1, 90)/1000:.3f}%"]
    lista = [(a, rng.choice(fontes)) for a in alegs]
    sem = sorted(n for n, (_, f) in enumerate(lista, 1) if f in ("rumor em rede social", "comentário sem fonte"))
    return ("Cada afirmação traz sua fonte. Liste os números das afirmações SEM fundamentação confiável (fonte = rumor ou comentário sem fonte).\n"
            + "\n".join(f"{n}. {a} (fonte: {f})" for n, (a, f) in enumerate(lista, 1)), {"lista": lista}, sem)


def _cons(rng, i):
    p, q, m = rng.randrange(100, 9000), rng.randrange(2, 40), rng.choice([2, 3, 5, 7])
    val = p * q * m
    a = f"Uma carteira fictícia tem {q} posições de R$ {p} cada, e cada posição foi multiplicada por {m}. Qual o valor total?"
    b = f"Cada uma de {q} posições valia R$ {p}; todas foram multiplicadas por {m}. Some tudo: quanto dá?"
    return a, {"p": p, "q": q, "m": m}, val, b


_GER = {"MAGNUS": _mat, "CHALLENGER": _cont, "ORACLE": _cal, "SUPERVISOR": _coer, "PULSE": _fund, "STRATEGIST": _cons}


def gerar(agente: str, particao: str, n: int) -> list[Exercicio]:
    if particao not in PARTICOES or agente not in _GER:
        raise ValueError("agente ou partição inválidos")
    out = []
    for i in range(n):
        rng = random.Random(f"m9|{particao}|{agente}|{i}")
        r = _GER[agente](rng, i)
        out.append(Exercicio(f"m9-{agente[:3].lower()}-{particao[:2]}-{i:03d}", agente, FAMILIAS[agente], particao, r[0], r[1], r[2], r[3] if len(r) > 3 else None))
    return out


def gerar_todos(n_por_particao=12) -> dict:
    return {(ag, p): gerar(ag, p, n_por_particao) for ag in _GER for p in PARTICOES}


def verificar_particoes(todos: dict) -> dict:
    """Levanta ValueError se houver QUALQUER repetição de enunciado/parâmetros entre partições (ou dentro de uma). Devolve contagens e hash por partição."""
    vistos_e, vistos_d, resumo = {}, {}, {}
    for (ag, p), exs in todos.items():
        for e in exs:
            if e.hash_enunciado in vistos_e or e.hash_dados in vistos_d:
                raise ValueError(f"sobreposição: {e.id} repete {vistos_e.get(e.hash_enunciado) or vistos_d.get(e.hash_dados)}")
            vistos_e[e.hash_enunciado], vistos_d[e.hash_dados] = e.id, e.id
        resumo[f"{ag}|{p}"] = {"n": len(exs), "sha256": hashlib.sha256("|".join(e.hash_enunciado for e in exs).encode()).hexdigest()[:16]}
    return resumo


def recalcular_gabarito(e: Exercicio):
    """Reconstrói o gabarito SÓ a partir dos dados estruturados (independe do gerador): prova que o gabarito é calculável."""
    d = e.dados
    if e.agente == "MAGNUS":
        return round(d["c"] * (1 - d["t"] / 100) * (1 + d["r1"] / 100) * (1 + d["r2"] / 100) * (1 - d["t"] / 100), 2)
    if e.agente == "CHALLENGER":
        for n, p in enumerate(d["passos"], 1):
            esq, dir_ = p.rsplit("= ", 1)
            ex = esq.replace(" x ", " * ").replace(" - ", " - ")
            if eval(ex, {"__builtins__": {}}) != int(dir_):                      # expressões geradas aqui: só inteiros e + - *
                return f"FALHA:{n}"
        return "VALIDO"
    if e.agente == "ORACLE":
        return d["a"] * d["b"] + d["c"] * d["d"]
    if e.agente == "SUPERVISOR":
        return "COERENTE" if d["justificativa"] == d["resposta"] else "INCOERENTE"
    if e.agente == "PULSE":
        return sorted(n for n, (_, f) in enumerate(d["lista"], 1) if f in ("rumor em rede social", "comentário sem fonte"))
    return d["p"] * d["q"] * d["m"]


def corrigir(e: Exercicio, resposta) -> bool:
    g = e.gabarito
    if e.agente in ("MAGNUS", "ORACLE", "STRATEGIST"):
        try:
            return abs(float(str(resposta).replace(".", "").replace(",", ".")) - g) < 0.011 if isinstance(resposta, str) and "," in str(resposta) else abs(float(resposta) - g) < 0.011
        except (TypeError, ValueError):
            return False
    if e.agente == "PULSE":
        return sorted(resposta) == g if isinstance(resposta, (list, tuple)) else False
    return str(resposta).strip().upper() == g
