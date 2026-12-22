"""Reflexion experimental (M9 missão 2). Referência lida: arXiv 2303.11366 (resumo): agentes refletem verbalmente sobre o sinal de feedback e
guardam o texto em memória episódica para decisões seguintes, SEM atualizar pesos. O resto do artigo NÃO foi lido (NÃO VERIFICADO).

Adaptação: decisão -> resultado -> diagnóstico -> reflexão -> hipótese -> verificação determinística -> experimento independente
-> aprovação/rejeição -> memória validada. A reflexão gerada por IA é sempre CANDIDATA; só vira validada depois de experimento em amostra
de validação disjunta da usada na geração, com comparação pareada contra a versão sem a lição, IC95 e zero regressão. Nenhum peso é alterado.
Todo gerador/executor é injetado: nos testes é simulado e determinístico (valida o mecanismo, NÃO prova que algum agente aprende).

Ponto de extensão: `Verificadores.registrar(tipo, fn)` com `fn(Afirmacao) -> 'verificada'|'hipotese'|'rejeitada'`."""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

from palacio.cognicao.metricas import mcnemar_exato
from palacio.evolucao import ev_memoria as EM

MIN_VALIDACAO = 20
MIN_SUPORTE = 3
REVISOR_INDEPENDENTE = "VALIDADOR_INDEPENDENTE"
ROTULO = "SIMULADO: valida o mecanismo, não prova aprendizado"
VEREDITOS = ("verificada", "hipotese", "rejeitada")


class VazamentoError(Exception):
    pass


@dataclass(frozen=True)
class Escopo:
    categorias: tuple
    regimes: tuple


@dataclass(frozen=True)
class ItemExp:
    id: str
    categoria: str
    regime: str
    esperado: str


@dataclass(frozen=True)
class Licao:
    id: str
    agente: str
    texto: str
    orientacao: str
    chave: str
    escopo: Escopo
    origem: str                    # 'ia' | 'humano' | 'codigo'
    suporte: tuple                 # ids das experiências que a motivaram
    valido_ate: str
    criada_em: str


@dataclass(frozen=True)
class Reflexao:
    experiencia: str
    agente: str
    texto: str
    numeros_citados: tuple
    categoria_erro: str
    hipotese: str = ""
    orientacao: str = ""
    chave: str = ""


@dataclass(frozen=True)
class Afirmacao:
    texto: str
    tipo: str
    origem: str = "ia"
    evidencias: tuple = field(default_factory=tuple)


class Verificadores:
    """Registro plugável. Sem verificador para o tipo => hipótese. IA sem evidência independente => teto 'hipotese'."""
    def __init__(self):
        self._fns = {}

    def registrar(self, tipo, fn):
        self._fns[tipo] = fn

    def verificar(self, a: Afirmacao) -> str:
        fn = self._fns.get(a.tipo)
        if fn is None:
            return "hipotese"
        v = fn(a)
        if v not in VEREDITOS:
            raise ValueError(f"verificador {a.tipo!r} devolveu {v!r}; esperado um de {VEREDITOS}")
        if v == "verificada" and a.origem == "ia" and not a.evidencias:
            return "hipotese"
        return v


def suporte_suficiente(ids) -> str:
    """Um prejuízo/erro isolado não é prova: exige recorrência (>= MIN_SUPORTE experiências distintas)."""
    return "verificada" if len(set(ids)) >= MIN_SUPORTE else "hipotese"


def verificar_reflexao(r: Reflexao, exp: dict) -> str:
    """Determinístico: confere a reflexão contra o registro da experiência. Nunca devolve 'verificada' (os fatos conferirem não prova que a lição funciona)."""
    if r.experiencia != exp["id"] or r.agente != exp["agente"]:
        return "rejeitada"
    if exp.get("qualidade") != "ruim" or not exp.get("possivel_erro"):
        return "rejeitada"                                           # reflexão sobre decisão que não foi diagnosticada como errada
    if r.categoria_erro != exp["possivel_erro"]:
        return "rejeitada"                                           # contradiz o diagnóstico registrado
    base = " ".join(str(exp.get(k, "")) for k in ("contexto", "decisao", "resultado"))
    if any(n not in base for n in r.numeros_citados):
        return "rejeitada"                                           # número inexistente no episódio: reflexão falsa
    return "hipotese"


def contradiz(nova: Licao, validadas: list) -> bool:
    return any(v.chave == nova.chave and v.orientacao != nova.orientacao and v.agente == nova.agente for v in validadas)


def vigente(l: Licao, regime: str, agora: str) -> bool:
    return EM.instante(agora) <= EM.instante(l.valido_ate) and regime in l.escopo.regimes


def _ic_dif_pareada(b: int, c: int, n: int) -> tuple:
    d = (b - c) / n
    var = max((b + c) - (b - c) ** 2 / n, 0) / n ** 2
    se = math.sqrt(var)
    return (round(d - 1.96 * se, 4), round(d + 1.96 * se, 4))


def experimento_independente(licao: Licao, agente_fn, validacao: list, fora_do_escopo: list, geracao: list) -> dict:
    """Compara, nos MESMOS itens de validação, o agente com e sem a lição (pareado). Aprova só com n >= 20, ganho, IC95 > 0, p exato < 0,05,
    zero regressão e nenhum prejuízo fora do escopo declarado."""
    if {i.id for i in validacao + fora_do_escopo} & {i.id for i in geracao}:
        raise VazamentoError("itens de geração reaparecem na validação")
    if len({i.id for i in validacao}) != len(validacao):
        raise VazamentoError("itens duplicados na validação")
    n = len(validacao)
    sem = [agente_fn(i, None) == i.esperado for i in validacao]
    com = [agente_fn(i, licao) == i.esperado for i in validacao]
    b = sum(1 for s, c in zip(sem, com) if c and not s)
    c_ = sum(1 for s, c in zip(sem, com) if s and not c)
    ic = _ic_dif_pareada(b, c_, n) if n else (0.0, 0.0)
    p = mcnemar_exato([bool(x) for x in sem], [bool(x) for x in com]) if n else 1.0
    prej_fora = sum(1 for i in fora_do_escopo if agente_fn(i, None) == i.esperado and agente_fn(i, licao) != i.esperado)
    out = {"n": n, "acertos_sem": sum(sem), "acertos_com": sum(com), "melhorou": b, "piorou": c_, "regressoes": c_, "ic95_dif": ic, "p_mcnemar": round(p, 4),
           "prejuizo_fora_do_escopo": prej_fora, "hash_validacao": hashlib.sha256("|".join(sorted(i.id for i in validacao)).encode()).hexdigest()[:16]}
    if n < MIN_VALIDACAO:
        return {**out, "veredito": "rejeitada", "motivo": f"amostra insuficiente (n={n} < {MIN_VALIDACAO})"}
    if prej_fora:
        return {**out, "veredito": "rejeitada", "motivo": "generalização indevida: piora fora do escopo declarado"}
    if c_ > 0:
        return {**out, "veredito": "rejeitada", "motivo": "regressão: itens que passaram de certo a errado"}
    if b <= c_ or ic[0] <= 0 or p >= 0.05:
        return {**out, "veredito": "rejeitada", "motivo": "sem melhora demonstrada (IC95 inclui 0 ou p >= 0,05)"}
    return {**out, "veredito": "aprovada", "motivo": "melhora pareada com IC95 > 0, sem regressão e sem dano fora do escopo"}


class CicloReflexion:
    def __init__(self, memoria: EM.MemoriaEpisodica, gerador, agente_exec, verificadores: Verificadores | None = None, validadas: list | None = None):
        self.m, self.gerador, self.exec, self.ver, self.validadas = memoria, gerador, agente_exec, verificadores or Verificadores(), validadas or []
        self.log: list[dict] = []

    def _fim(self, estado, motivo, **kw):
        r = {"estado": estado, "motivo": motivo, "rotulo": ROTULO, **kw}
        self.log.append(r)
        return r

    def executar(self, agente, ids_experiencias, validacao, fora_do_escopo, geracao, agora, escopo: Escopo):
        visao = self.m.visao(agora)
        exps = [visao.obter(i, agente) for i in ids_experiencias]
        if suporte_suficiente(ids_experiencias) != "verificada":
            return self._fim("hipotese", "erro isolado não é prova: faltam ocorrências")
        ref = self.gerador(exps)                                                    # reflexão da IA (simulada nos testes): CANDIDATA
        alvo = next(e for e in exps if e["id"] == ref.experiencia)
        alvo = {**alvo, "id": alvo["id"]}
        if verificar_reflexao(ref, alvo) == "rejeitada":
            return self._fim("rejeitada", "verificação determinística: reflexão falsa, divergente do diagnóstico ou sem erro registrado")
        self.m.registrar_hipotese(alvo["id"], agente, agora, ref.hipotese, "candidata")
        licao = Licao(id=f"L-{alvo['id']}", agente=agente, texto=ref.hipotese, orientacao=ref.orientacao, chave=ref.chave, escopo=escopo, origem="ia",
                      suporte=tuple(ids_experiencias), valido_ate="2999-01-01T00:00:00Z", criada_em=EM.instante(agora))
        if contradiz(licao, self.validadas):
            self.m.registrar_hipotese(alvo["id"], agente, agora, ref.hipotese, "rejeitada")
            return self._fim("rejeitada", "contradiz lição já validada")
        exp = experimento_independente(licao, self.exec, validacao, fora_do_escopo, geracao)
        if exp["veredito"] != "aprovada":
            self.m.registrar_hipotese(alvo["id"], agente, agora, ref.hipotese, "rejeitada")
            return self._fim("rejeitada", exp["motivo"], experimento=exp)
        self.m.marcar_validada(alvo["id"], agente, agora, REVISOR_INDEPENDENTE, "exp-" + exp["hash_validacao"])
        self.validadas.append(licao)
        return self._fim("validada", exp["motivo"], experimento=exp, licao=licao.id)
