"""24-W: registro de erro dos 24 agentes, sobre a memória só de acréscimo que já existe (não é outro armazenamento).

Nada aqui altera produção: o módulo não escreve configuração nem código, e uma lição só é DEVOLVIDA a quem pergunta depois de
validação independente. Reverter é invalidar (o histórico fica).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from palacio.coletivo import diario
from palacio.coletivo.diario import _instante
from palacio.coletivo.fichas import FICHAS
from palacio.coletivo.memoria import CATEGORIAS, Memoria


@dataclass(frozen=True)
class Erro:
    id: str
    agente: str
    versao: str                       # versão do agente que decidiu
    decidido_em: str                  # ISO; instante da decisão
    contexto: str
    evidencias: tuple                 # ((texto, observado_em), ...) disponíveis NAQUELE momento
    decisao: str
    observado_em: str                 # quando o resultado ficou conhecido
    resultado: str
    categoria: str
    causa_provavel: str
    licao_proposta: str
    teste_de_validacao: str
    risco_de_regressao: str
    reversao: str                     # como voltar atrás


def registrar(mem: Memoria, e: Erro, autor: str, valido_ate: str) -> str:
    """Grava o erro e a lição (como hipótese). Recusa o que usa informação posterior à decisão."""
    if e.agente not in FICHAS:
        raise ValueError(f"agente desconhecido: {e.agente}")
    vazios = [k for k, v in asdict(e).items() if not v]
    if vazios:
        raise ValueError(f"campos obrigatórios vazios: {', '.join(vazios)}")
    if e.categoria not in CATEGORIAS:          # antes de gravar qualquer coisa: o registro não pode ficar pela metade
        raise ValueError(f"categoria desconhecida: {e.categoria}")
    decidido = _instante(e.decidido_em)
    futuras = [t for t, quando in e.evidencias if _instante(quando) > decidido]
    if futuras:
        raise ValueError(f"evidência posterior à decisão (vazamento): {futuras}")
    if _instante(e.observado_em) <= decidido:
        raise ValueError("o resultado precisa ser observado depois da decisão")
    visto = diario.em_utc(e.observado_em)
    with diario.transacao(mem):                # experiência, erro e lição: tudo ou nada
        mem.registrar_experiencia(e.id, visto, e.agente, e.versao, "decisao", e.contexto, f"decidido_em={e.decidido_em}", e.decisao,
                                  [f"{quando}: {t}" for t, quando in e.evidencias], None, e.resultado)
        mem.registrar_erro(f"e-{e.id}", visto, e.id, e.categoria, e.resultado, e.causa_provavel,
                           f"teste: {e.teste_de_validacao} | risco: {e.risco_de_regressao} | reversão: {e.reversao}", autor)
        licao = diario.propor_licao(mem, e.agente, e.categoria, e.licao_proposta, visto, valido_ate, erro=f"e-{e.id}")
    return licao


def coletivo(mem: Memoria, ate: str) -> dict:
    """Categorias em que mais de um agente errou: candidatas a causa comum (hipótese, não lição coletiva automática)."""
    por: dict = {}
    agora = diario._quando(ate)
    for x in (x for x in mem.erros("9999") if diario._ate(x["criada_em"], agora)):
        por.setdefault(x["categoria"], set()).add(x["agente"])
    return {c: sorted(a) for c, a in sorted(por.items()) if len(a) > 1}
