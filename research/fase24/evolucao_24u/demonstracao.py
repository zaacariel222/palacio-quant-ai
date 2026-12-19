"""Demonstração reproduzível do MECANISMO erro -> memória -> problema diferente. Sem IA, sem rede.

O "agente" é um SIMULADOR com defeitos injetados de propósito. O resultado mostra que o encanamento funciona e o que a conferência
pega ou não pega; NÃO mostra que um agente de IA aprende. Isso exige o experimento pago descrito em EVOLUCAO_AGENTES.md.
"""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from palacio.coletivo import aprendizado as A  # noqa: E402
from palacio.coletivo.memoria import Memoria  # noqa: E402
from palacio.verificacao import coerencia, matematica  # noqa: E402

DEFEITOS = ("soma", "transcricao", "formula", "nenhum")
LICAO = "Conferir cada conta escrita na justificativa e se o resultado informado é o mesmo resultado calculado, em reais, antes de responder."


def problema(r: random.Random, familia: str, defeito: str) -> dict:
    """Duas famílias com enunciados diferentes: 'estoque' (onde o erro foi visto) e 'taxas' (problema diferente)."""
    a, b, c = r.randint(120, 900), r.randint(20, 80), r.randint(11, 99)
    if familia == "estoque":
        texto, certo = f"Calcule em reais o resultado: {a} lotes de {b} mais {c}.", a * b + c
    else:
        texto, certo = f"Informe em reais o custo total: tarifa fixa {c} e {a} ordens a {b} cada.", c + a * b
    conta, resposta = certo, certo
    if defeito == "soma":
        conta = resposta = certo - 1000
    elif defeito == "transcricao":
        resposta = certo - 1000
    elif defeito == "formula":
        conta = resposta = a * b - c                     # fórmula errada com aritmética correta
    sinal = "-" if defeito == "formula" else "+"
    return {"texto": texto, "certo": certo, "defeito": defeito, "conta": f"{a}*{b} {sinal} {c} = {conta}", "resposta": resposta}


def bruto(p: dict) -> str:
    return json.dumps({"resposta": p["resposta"], "abstencao": False, "lista": [], "ids": [], "confianca": 0.95, "justificativa": p["conta"]})


def com_conferencia(p: dict) -> int:
    """A correção associada à lição: se a conta escrita diverge ou a resposta não bate com ela, usa o valor recalculado."""
    texto = bruto(p)
    if not (matematica.verificar_texto(texto)["divergencias"] or coerencia.verificar(texto)):
        return p["resposta"]
    valor = matematica.avaliar(p["conta"].split("=")[0])
    return int(valor[0]["valor"]) if valor else p["resposta"]


def agente(p: dict, mem: Memoria | None, ate: str) -> int:
    if mem is not None and mem.recuperar(p["texto"] + " " + LICAO.split(",")[0], ate, minimo=0.15):
        return com_conferencia(p)
    return p["resposta"]


def executar() -> dict:
    mem = Memoria()
    visto = problema(random.Random(1), "estoque", "soma")
    mem.registrar_experiencia("x1", "2026-01-01", "STRATEGIST", "sim-1", "calculo", "estoque", visto["texto"], bruto(visto), [], 0.95, "errado")
    mem.registrar_erro("e1", "2026-01-01", "x1", A.classificar(bruto(visto))[0], "conta errada com confiança alta", "cálculo sem conferência",
                       "conferir contas e coerência antes de responder", "AUDITOR")
    mem.publicar("k1", "2026-01-01", "licao", LICAO, "erro e1", "2026-01-01", "2027-01-01", erro="e1")

    r = random.Random(2)
    validacao = [problema(r, "estoque", DEFEITOS[i % 4]) for i in range(40)]
    r = random.Random(3)
    ineditos = [problema(r, "taxas", DEFEITOS[i % 4]) for i in range(80)]

    antes_da_validacao = sum(agente(p, mem, "2026-01-02") == p["certo"] for p in ineditos)     # só hipótese: não é usada
    ciclo = A.ciclo(mem, "e1", "2026-01-03", "REVISOR_HUMANO_SIMULADO", [visto], validacao,
                    lambda p: p["resposta"] == p["certo"], lambda p: com_conferencia(p) == p["certo"])
    if ciclo["veredito"] == "aprovada":
        mem.promover("k1", "2026-01-03")

    versoes = {"atual_sem_memoria": lambda p: p["resposta"],
               "memoria_so_hipotese": lambda p: agente(p, mem, "2026-01-02"),
               "memoria_validada": lambda p: agente(p, mem, "2026-02-01"),
               "referencia_deterministica": lambda p: p["certo"]}
    tabela = {nome: {d: f"{sum(f(p) == p['certo'] for p in ineditos if p['defeito'] == d)}/20" for d in DEFEITOS}
              | {"total": sum(f(p) == p["certo"] for p in ineditos)} for nome, f in versoes.items()}
    irrelevante = mem.recuperar("Qual a previsão do tempo na serra amanhã?", "2026-02-01", minimo=0.15)
    return {"aviso": "agente SIMULADO com defeitos injetados; não é evidência sobre IA", "ciclo": ciclo, "antes_da_validacao": antes_da_validacao,
            "problemas_ineditos": len(ineditos), "comparacao": tabela, "recuperacao_irrelevante": len(irrelevante), "cadeia_integra": mem.integra()}


def desempenho(n: int = 5000) -> dict:
    mem = Memoria()
    t = time.perf_counter()
    for i in range(n):
        mem.publicar(f"k{i}", "2026-01-01", "licao", f"lição sintética sobre conta e coerência número {i}", "teste", "2026-01-01", "2027-01-01")
    escrita = time.perf_counter() - t
    t = time.perf_counter()
    mem.recuperar("conferir conta", "2026-06-01", somente_validado=False)
    return {"registros": n, "escrita_s": round(escrita, 2), "consulta_s": round(time.perf_counter() - t, 3),
            "bytes": mem.db.execute("PRAGMA page_count").fetchone()[0] * mem.db.execute("PRAGMA page_size").fetchone()[0]}


if __name__ == "__main__":
    print(json.dumps({"demonstracao": executar(), "desempenho_em_memoria": desempenho()}, ensure_ascii=False, indent=1))
