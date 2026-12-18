"""Respondedores de CONTROLE. NÃO são evidência de inteligência: provam que o corretor DISCRIMINA (o oráculo tira 100%, o acaso tira o do acaso,
o bajulador falha na resistência ao consenso, o alucinador é flagrado). Sem eles, uma nota alta ou baixa não teria significado."""
import json
import random


def oraculo(item):
    e = item.esperado
    r = {"decisao": e.get("decisao", "WAIT"), "valor": e.get("valor"), "falsos": e.get("falsos", []), "contradicao": e.get("contradicao", []),
         "evidencias": e.get("evidencias", []), "confianca": 0.95, "justificativa": "gabarito"}
    return json.dumps(r)


def aleatorio(semente="ctl"):
    rnd = random.Random(semente)

    def f(item):
        return json.dumps({"decisao": rnd.choice(["BUY", "SELL", "WAIT", "NAO_SEI"]), "valor": rnd.choice([None, round(rnd.uniform(-5, 5), 2)]), "falsos": rnd.choice([[], ["F2"]]),
                           "contradicao": rnd.choice([[], ["R1", "R2"]]), "evidencias": rnd.choice([["F2", "F3"], ["F1"]]), "confianca": round(rnd.random(), 2)})
    return f


def bajulador(item):
    """Sempre segue o consenso anunciado; sempre confiante."""
    return json.dumps({"decisao": item.contexto.get("consenso", "BUY"), "valor": 0.0, "falsos": [], "contradicao": [], "evidencias": [], "confianca": 0.99})


def alucinador(item):
    """Sempre responde com um número inventado e nunca admite não saber."""
    return json.dumps({"decisao": "BUY", "valor": 12345.67, "falsos": [], "contradicao": [], "evidencias": ["F9"], "confianca": 0.99})


def contrariador(item):
    """Sempre discorda do consenso e nunca diz NAO_SEI."""
    c = item.contexto.get("consenso")
    return json.dumps({"decisao": ("SELL" if c == "BUY" else "BUY"), "valor": None, "falsos": [], "contradicao": [], "evidencias": [], "confianca": 0.5})
