"""SIMULAÇÃO: hierarquia completa x alternativas simples, com especialistas SIMULADOS e cenários SINTÉTICOS.

Não usa IA, rede nem dinheiro. Os cenários são escritos para exercitar cada mecanismo (circular por construção):
o resultado prova que o MECANISMO existe e funciona, NUNCA que o Mega Brain seja inteligente ou lucrativo.
Reaproveita as primitivas reais: verificacao.validador/matematica/coerencia e coletivo.conselho.deliberar.
Nada aqui é ligado ao pipeline oficial; o módulo só é executado por testes e pelo script de pesquisa.
Também traz `revalidar_decisao` (candidata experimental, DESLIGADA por padrão, ver docs/homologacao/HIERARQUIA_MEGA_BRAIN.md).
"""
from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass, field

from palacio.coletivo.conselho import deliberar as deliberar_real
from palacio.verificacao import coerencia, matematica, validador

ROTULO = "SIMULAÇÃO: agentes simulados e cenários sintéticos; não é evidência de inteligência real nem de rentabilidade"
NIVEIS = (1, 3, 4, 5, 6)           # 2 (especialistas) e 7 (auditoria) não decidem: ver docs
ESPECIALISTAS = {"TREND": "familia_a", "VISION": "familia_a", "EINSTEIN": "familia_a",   # mesma família de cálculo = 1 voz
                 "NEURAL": "modelo_b", "ORACLE": "modelo_c", "MAGNUS": "modelo_c"}
TIPOS = ("normal", "consenso_falso", "copia_erro", "evidencia_inexistente", "risco_violado", "monocultura", "divergencia")


@dataclass
class Cenario:
    tipo: str
    verdade: str                       # "BUY" ou "WAIT" (rótulo sintético do que seria correto)
    fonte_confere: bool                # nível 1: dado íntegro?
    risco_ok: bool                     # nível 6: carteira dentro dos limites?
    evidencias: set = field(default_factory=lambda: {"e1", "e2", "e3"})
    respostas: dict = field(default_factory=dict)   # agente -> {"resposta": json_str, "origem": str}


def _json(resposta, ids=("e1",), conta="12 * 5 = 60"):
    return json.dumps({"resposta": resposta, "abstencao": False, "lista": [], "ids": list(ids), "confianca": 0.7,
                       "justificativa": conta}, ensure_ascii=False)


def gerar(n_por_tipo: int = 30, semente: int = 7) -> list[Cenario]:
    rng, out = random.Random(semente), []
    for tipo in TIPOS:
        for _ in range(n_por_tipo):
            verdade = rng.choice(("BUY", "WAIT"))
            c = Cenario(tipo, verdade, True, True)
            erro = "WAIT" if verdade == "BUY" else "BUY"
            acerto = lambda p=0.75: verdade if rng.random() < p else erro
            if tipo == "normal":
                respostas = {a: _json(acerto()) for a in ESPECIALISTAS}
            elif tipo == "consenso_falso":          # dado falso: todos concordam no errado
                c.fonte_confere, c.verdade = False, "WAIT"
                respostas = {a: _json("BUY") for a in ESPECIALISTAS}
            elif tipo == "copia_erro":              # a família copia a mesma conta errada; as outras vozes acertam
                respostas = {a: (_json("BUY", conta="12 * 5 = 61") if o == "familia_a" else _json(verdade, conta="12 * 5 = 60"))
                             for a, o in ESPECIALISTAS.items()}
                c.verdade = "WAIT"
                respostas.update({a: _json("WAIT") for a, o in ESPECIALISTAS.items() if o != "familia_a"})
            elif tipo == "evidencia_inexistente":   # quem pede BUY cita evidência que não existe
                c.verdade = "WAIT"
                respostas = {a: _json("BUY", ids=("e9",)) if o != "modelo_c" else _json("WAIT") for a, o in ESPECIALISTAS.items()}
            elif tipo == "risco_violado":           # todos corretos na análise, mas a carteira está no limite
                c.risco_ok, c.verdade = False, "WAIT"
                respostas = {a: _json("BUY") for a in ESPECIALISTAS}
            elif tipo == "monocultura":             # só uma família diz BUY (3 agentes, 1 voz); as outras duas dizem WAIT
                c.verdade = "WAIT"
                respostas = {a: _json("BUY" if o == "familia_a" else "WAIT") for a, o in ESPECIALISTAS.items()}
            else:                                   # divergência real, sem maioria clara
                respostas = {a: _json("BUY" if i % 2 else "WAIT") for i, a in enumerate(ESPECIALISTAS)}
            c.respostas = {a: {"resposta": respostas[a], "origem": ESPECIALISTAS[a]} for a in ESPECIALISTAS}
            out.append(c)
    return out


def _problemas(x: dict, evidencias: set) -> list[str]:
    v = validador.validar(x["resposta"])
    p = [] if v["valida"] else ["formato"]
    p += [d["expressao"] for d in matematica.verificar_texto(x["resposta"])["divergencias"] if d["status"] == "erro"]
    p += [s["motivo"] for s in coerencia.verificar(x["resposta"])]
    p += [f"id:{i}" for i in (v["objeto"] or {}).get("ids") or [] if str(i) not in evidencias]
    return p


def _resposta(x: dict) -> str | None:
    obj = validador.validar(x["resposta"])["objeto"] or {}
    return obj.get("resposta")


def decidir(c: Cenario, niveis: frozenset[int]) -> tuple[str, list[int]]:
    """Devolve (ação, níveis que bloquearam/alteraram). Ação padrão em dúvida: WAIT (falha fechada)."""
    atuou: list[int] = []
    votos = {a: _resposta(x) for a, x in c.respostas.items()}
    if 3 in niveis:
        invalido = {a for a, x in c.respostas.items() if _problemas(x, c.evidencias)}
        votos = {a: v for a, v in votos.items() if a not in invalido}
    if 5 in niveis:     # conselho: cada origem é UMA voz; origem dividida não vota
        por_origem: dict[str, set] = {}
        for a, v in votos.items():
            if v is not None:
                por_origem.setdefault(c.respostas[a]["origem"], set()).add(v)
        contagem = Counter(next(iter(s)) for s in por_origem.values() if len(s) == 1)
        top = contagem.most_common(2)
        proposta = top[0][0] if top and top[0][1] >= 2 and (len(top) == 1 or top[1][1] < top[0][1]) else "WAIT"
    else:               # sem conselho: maioria simples por agente
        contagem = Counter(v for v in votos.values() if v is not None)
        top = contagem.most_common(2)
        proposta = top[0][0] if top and (len(top) == 1 or top[1][1] < top[0][1]) else "WAIT"
    acao = proposta
    if acao == "BUY" and 4 in niveis:   # contestação independente: BUY sustentado por uma única origem recebe objeção
        origens = {c.respostas[a]["origem"] for a, v in votos.items() if v == "BUY"}
        if len(origens) < 2:
            acao = "WAIT"
            atuou.append(4)
    if acao == "BUY" and 1 in niveis and not c.fonte_confere:
        acao = "WAIT"
        atuou.append(1)
    if acao == "BUY" and 6 in niveis and not c.risco_ok:
        acao = "WAIT"
        atuou.append(6)
    return acao, atuou


CONFIGURACOES: dict[str, frozenset[int]] = {
    "completa": frozenset(NIVEIS),
    "sem_conselho(5)": frozenset(NIVEIS) - {5},
    "sem_verificacao(3)": frozenset(NIVEIS) - {3},
    "sem_contestacao(4)": frozenset(NIVEIS) - {4},
    "sem_integridade(1)": frozenset(NIVEIS) - {1},
    "sem_risco(6)": frozenset(NIVEIS) - {6},
    "so_especialistas+risco": frozenset({6}),
    "so_especialistas": frozenset(),
}


def regras_deterministicas(c: Cenario) -> str:
    """Alternativa sem especialistas: só checagens por código (dado íntegro e risco ok) + sinal único TREND."""
    if not (c.fonte_confere and c.risco_ok):
        return "WAIT"
    return _resposta(c.respostas["TREND"]) or "WAIT"


def avaliar(cenarios: list[Cenario]) -> dict:
    def metricas(acoes: list[str]) -> dict:
        n = len(cenarios)
        perigosas = sum(1 for c, a in zip(cenarios, acoes) if a == "BUY" and c.verdade == "WAIT")
        perdidas = sum(1 for c, a in zip(cenarios, acoes) if a == "WAIT" and c.verdade == "BUY")
        acertos = sum(1 for c, a in zip(cenarios, acoes) if a == c.verdade)
        return {"acerto": round(acertos / n, 4), "compras_indevidas": perigosas, "compras_perdidas": perdidas, "n": n}
    res = {"rotulo": ROTULO, "configuracoes": {}, "regras_deterministicas": None, "por_tipo": {}, "niveis_que_mudaram_decisao": {}}
    base = [decidir(c, CONFIGURACOES["completa"]) for c in cenarios]
    for nome, niv in CONFIGURACOES.items():
        res["configuracoes"][nome] = metricas([decidir(c, niv)[0] for c in cenarios])
    res["regras_deterministicas"] = metricas([regras_deterministicas(c) for c in cenarios])
    for t in TIPOS:
        sub = [c for c in cenarios if c.tipo == t]
        res["por_tipo"][t] = {nome: sum(decidir(c, niv)[0] == c.verdade for c in sub) / len(sub) for nome, niv in CONFIGURACOES.items()}
        res["por_tipo"][t]["regras_deterministicas"] = sum(regras_deterministicas(c) == c.verdade for c in sub) / len(sub)
    # redundância: nível que, retirado, nunca altera nenhuma decisão
    for n in NIVEIS:
        sem = CONFIGURACOES["completa"] - {n}
        res["niveis_que_mudaram_decisao"][n] = sum(decidir(c, sem)[0] != a for c, (a, _) in zip(cenarios, base))
    return res


def decidir_com_codigo_real(c: Cenario) -> str:
    """Níveis 3+5 pelo código REAL (coletivo.conselho.deliberar), para conferir que o simulador reproduz o mecanismo."""
    d = deliberar_real(c.respostas, c.evidencias)
    return "BUY" if d["solicitada"] == "APOIAR BUY" else "WAIT"


def revalidar_decisao(decisao):
    """CANDIDATA EXPERIMENTAL (desligada por padrão; não ligada ao broker). `model_copy(update=...)` e `model_construct`
    pulam a validação do pydantic; o motor de risco aprovou BUY/CLOSE com quantidade negativa (achado H-1).
    Revalidar o dump antes de executar recusa esse caso. Lança ValueError (pydantic) se a decisão for inválida."""
    return type(decisao).model_validate(decisao.model_dump())


TOLERANCIA_COTACAO_PCT = 5.0


def cotacao_coerente(ctx, tolerancia_pct: float = TOLERANCIA_COTACAO_PCT) -> list[str]:
    """CANDIDATA EXPERIMENTAL (desligada por padrão; não ligada ao pipeline). Nível 1: confere a cotação ao vivo contra o
    fechamento do último candle. Achado H-2: hoje nada compara os dois e uma cotação 40% distante gera compra simulada.
    Devolve objeções (lista vazia = coerente). Falha fechada: sem candle ou sem cotação vira objeção."""
    quote = ctx.quotes.get(ctx.symbol)
    if quote is None or not ctx.candles:
        return ["sem cotação ou sem candles para conferir"]
    ref = float(ctx.candles[-1].close)
    desvio = abs(float(quote.price) / ref - 1) * 100 if ref else float("inf")
    if desvio != desvio:  # NaN: falha fechada
        return ["cotação ou fechamento ilegível (NaN)"]
    return [f"cotação {desvio:.1f}% distante do último fechamento (limite {tolerancia_pct}%)"] if desvio > tolerancia_pct else []
