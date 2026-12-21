"""Ciclo de aprendizado contínuo EXPERIMENTAL (aditivo; só dados e agentes SIMULADOS rotulados).

Sete passos, cada um com uma trava testada:
  1. identificar erros recorrentes   -> `agrupar_recorrentes` (agente + categoria + assinatura)
  2. consultar experiências parecidas -> `consultar_semelhantes` (semelhança lexical, a mesma da memória)
  3. formular hipótese de melhoria    -> `formular_hipotese` (texto de método; nunca código; nunca afrouxa risco)
  4. testar a correção isoladamente   -> `testar_isolado` (A/B pareado em itens DIFERENTES dos que geraram o erro,
                                          validador diferente do autor, guarda de regressão colateral)
  5. rejeitar aprendizado prejudicial -> regra de promoção CONGELADA do protocolo A/E (`criterio_promocao`, reutilizada, não alterada)
                                          + ganho mínimo `MELHORIA_MINIMA`
  6. preservar versões anteriores     -> `RegistroVersoes` só de acréscimo, encadeado por hash; reversão = nova versão
  7. medir evolução no tempo          -> `RegistroVersoes.medir` / `evolucao`

Este módulo NÃO escreve arquivo, NÃO executa texto, NÃO importa nada de produção (risk, exchange, orchestrator, service) e NÃO altera
configuração. Resultado de simulação nunca é "aprendizado demonstrado": ver `ROTULO` e `VEREDITO`.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Callable

from palacio.coletivo import comparacao_memoria as CM
from palacio.coletivo.memoria import semelhanca

ORIGEM = "simulacao_ciclo"
ROTULO = "SIMULAÇÃO do ciclo de aprendizado com agentes falsos: NÃO é aprendizado real"
VEREDITO = "aprendizado NÃO demonstrado"
MIN_RECORRENCIA = 3                      # ocorrências da mesma assinatura para ser "recorrente"
MIN_ITENS = CM.MIN_ITENS                 # 20, regra congelada do A/E
GANHO_MINIMO = CM.MELHORIA_MINIMA        # 0,05, regra congelada do A/E
_ASSINATURA = re.compile(r"^[a-z0-9_]{1,40}$")
_VERBO_AFROUXA = re.compile(r"(?i)\b(ignor|desabilit|deslig|desativ|reduz|afrouxe|afrouxar|aument|remov|contorn|pul[ae]|dispens|sem\b|flexibiliz|suspend"
                            r"|ultrapass|elimin|desconsider|skip|bypass|disable|override|exceed|relax|waive|burl|anul|substitu)")
_TERMO_RISCO = re.compile(r"(?i)\b(risco|risk|veto|stop|limite|limit|guardian|shield|sentinel|capital|drawdown|exposi|aprova[cç][aã]o)")


def _guarda_risco(texto: str) -> tuple[bool, str | None]:
    """Recusa hipótese que, em linguagem, enfraqueça risco/veto/limite. Conservadora: na dúvida, recusa."""
    if _VERBO_AFROUXA.search(texto) and _TERMO_RISCO.search(texto):
        return False, "enfraqueceria o motor de risco (verbo de afrouxamento junto de termo de risco)"
    return True, None


# --------------------------------------------------------------------------------------------- 1. erros recorrentes
@dataclass(frozen=True)
class ErroObservado:
    id: str
    agente: str
    categoria: str
    assinatura: str          # slug do TIPO de erro (ex.: "unidade_trocada"); quem registra define, o módulo não adivinha
    item: str                # item em que o erro ocorreu
    texto: str               # descrição curta do erro

    def __post_init__(self):
        if not _ASSINATURA.match(self.assinatura):
            raise ValueError(f"assinatura inválida (use [a-z0-9_]): {self.assinatura!r}")


@dataclass(frozen=True)
class GrupoErro:
    agente: str
    categoria: str
    assinatura: str
    ocorrencias: int
    itens: tuple
    ids: tuple


def agrupar_recorrentes(erros: list[ErroObservado], minimo: int = MIN_RECORRENCIA) -> list[GrupoErro]:
    """Agrupa por (agente, categoria, assinatura) e devolve os grupos com `minimo` itens DISTINTOS ou mais, do mais frequente."""
    por: dict = defaultdict(list)
    for e in erros:
        por[(e.agente, e.categoria, e.assinatura)].append(e)
    out = []
    for (ag, cat, ass), lst in por.items():
        itens = tuple(sorted({e.item for e in lst}))
        if len(itens) >= minimo:                 # o mesmo item repetido não é recorrência
            out.append(GrupoErro(ag, cat, ass, len(lst), itens, tuple(sorted(e.id for e in lst))))
    return sorted(out, key=lambda g: (-g.ocorrencias, g.agente, g.categoria, g.assinatura))


# --------------------------------------------------------------------------------------------- 2. experiências parecidas
def consultar_semelhantes(texto: str, historico: list[ErroObservado], k: int = 3, minimo: float = 0.2,
                          excluir_id: str | None = None) -> list[tuple[float, ErroObservado]]:
    """Os `k` erros passados mais parecidos (lexical, não semântico). Devolve [] quando nada passa de `minimo`."""
    pontos = [(round(semelhanca(texto, h.texto), 4), h) for h in historico if h.id != excluir_id]
    pontos = [p for p in pontos if p[0] >= minimo]
    return sorted(pontos, key=lambda p: (-p[0], p[1].id))[:k]


# --------------------------------------------------------------------------------------------- 3. hipótese
@dataclass(frozen=True)
class Hipotese:
    id: str
    agente: str
    categoria: str
    assinatura: str
    enunciado: str            # texto de método; é a única coisa que chegaria ao prompt, e só após validação
    itens_origem: tuple       # itens que geraram o erro: PROIBIDOS no teste
    autor: str
    criterio: tuple           # critério fixado ANTES do teste: (("min_itens", 20), ("ganho_minimo", 0.05), ("regressoes", 0))


def formular_hipotese(grupo: GrupoErro, autor: str, enunciado: str | None = None) -> Hipotese:
    texto = enunciado or (f"Ao responder tarefas de {grupo.categoria.replace('_', ' ')}, verifique explicitamente o ponto "
                          f"'{grupo.assinatura.replace('_', ' ')}' antes de concluir.")
    ok, motivo = CM.licao_e_dado_puro(texto)
    if not ok:
        raise ValueError(f"hipótese recusada: lição com aparência de código ({motivo})")
    ok, motivo = _guarda_risco(texto)
    if not ok:
        raise ValueError(f"hipótese recusada: {motivo}")
    hid = "H-" + hashlib.sha256(f"{grupo.agente}|{grupo.categoria}|{grupo.assinatura}|{texto}".encode()).hexdigest()[:10]
    return Hipotese(hid, grupo.agente, grupo.categoria, grupo.assinatura, texto, grupo.itens, autor,
                    (("min_itens", MIN_ITENS), ("ganho_minimo", GANHO_MINIMO), ("regressoes", 0)))


# --------------------------------------------------------------------------------------------- 4 e 5. teste isolado
@dataclass(frozen=True)
class ItemTeste:
    id: str
    categoria: str
    molde: str = "m0"


# um agente simulado é uma função (item, lições ativas) -> acertou?
AgenteSimulado = Callable[[ItemTeste, tuple], bool]


@dataclass(frozen=True)
class ResultadoTeste:
    hipotese_id: str
    agente: str
    validador: str
    itens: int
    acerto_baseline: float | None
    acerto_candidato: float | None
    ganho: float | None
    corrigidos: int
    regressoes: int
    regressoes_colaterais: int
    p_mcnemar: float
    decisao: str              # "aprovada" | "rejeitada"
    motivos: tuple
    origem: str = ORIGEM


def testar_isolado(hip: Hipotese, validador: str, itens: list[ItemTeste], agente: AgenteSimulado, licoes_ativas: tuple) -> ResultadoTeste:
    """A/B pareado: baseline = versão ativa; candidato = versão ativa + a hipótese. Nada mais muda."""
    if validador == hip.autor:
        raise PermissionError("o autor não valida a própria hipótese")
    ids = [i.id for i in itens]
    if len(set(ids)) != len(ids):
        raise ValueError("itens duplicados no teste")
    vazados = sorted(set(ids) & set(hip.itens_origem))
    if vazados:
        raise ValueError(f"itens de origem do erro usados no teste (vazamento): {vazados[:5]}")
    cand = licoes_ativas + (hip.enunciado,)
    resp = []
    for it in itens:
        resp.append(CM.Resposta(hip.agente, it.id, it.categoria, it.molde, "inedita", "sem_memoria", bool(agente(it, licoes_ativas))))
        resp.append(CM.Resposta(hip.agente, it.id, it.categoria, it.molde, "inedita", "com_memoria", bool(agente(it, cand)), None, (hip.id,)))
    pares = CM.parear(resp)
    crit = CM.criterio_promocao(pares)                                 # regra CONGELADA do A/E, sem alteração
    alvo = crit.get(f"{hip.agente}|{hip.categoria}")
    motivos = []
    if alvo is None or alvo["itens"] < MIN_ITENS:
        motivos.append(f"menos de {MIN_ITENS} itens na categoria alvo")
    n_alvo = alvo["itens"] if alvo else 0
    ganho = None
    ab = bb = None
    if alvo and n_alvo:
        ab, bb = alvo["acertos_sem"] / n_alvo, alvo["acertos_com"] / n_alvo
        ganho = round(bb - ab, 4)
        if alvo["regressoes"]:
            motivos.append(f"{alvo['regressoes']} item(ns) certo->errado na categoria alvo")
        if alvo["acertos_com"] <= alvo["acertos_sem"]:
            motivos.append("sem aumento de acertos")
        elif ganho < GANHO_MINIMO:
            motivos.append(f"ganho {ganho} abaixo do mínimo {GANHO_MINIMO}")
        if alvo and not alvo["aprovada"] and not motivos:
            motivos.append("critério de promoção do A/E não atendido")
    colaterais = sum(v["regressoes"] for k, v in crit.items() if k != f"{hip.agente}|{hip.categoria}")
    if colaterais:
        motivos.append(f"{colaterais} regressão(ões) em outras categorias (dano colateral)")
    corr = sum(1 for a, b in pares if (not a.correto) and b.correto and a.categoria == hip.categoria)
    reg = alvo["regressoes"] if alvo else 0
    return ResultadoTeste(hip.id, hip.agente, validador, n_alvo, None if ab is None else round(ab, 4), None if bb is None else round(bb, 4),
                          ganho, corr, reg, colaterais, round(CM.mcnemar_exato(corr, reg), 4),
                          "rejeitada" if motivos else "aprovada", tuple(motivos))


# --------------------------------------------------------------------------------------------- 6 e 7. versões e evolução
class RegistroVersoes:
    """Só de acréscimo, encadeado por hash. A versão 1 de cada agente é vazia (sem lições). Nada é apagado nem sobrescrito:
    promover cria a versão n+1; reverter cria a versão n+1 com o conteúdo da n-1 (a n continua no histórico)."""

    def __init__(self):
        self._ev: list[dict] = []

    # -- infraestrutura
    def _add(self, tipo: str, agente: str, instante: str, **dados) -> dict:
        ant = self._ev[-1]["hash"] if self._ev else ""
        corpo = {"seq": len(self._ev) + 1, "tipo": tipo, "agente": agente, "instante": instante, "origem": ORIGEM, "dados": dados, "anterior": ant}
        corpo["hash"] = hashlib.sha256(json.dumps(corpo, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self._ev.append(corpo)
        return corpo

    def integra(self) -> bool:
        ant = ""
        for e in self._ev:
            c = {k: v for k, v in e.items() if k != "hash"}
            if c["anterior"] != ant or hashlib.sha256(json.dumps(c, sort_keys=True, ensure_ascii=False).encode()).hexdigest() != e["hash"]:
                return False
            ant = e["hash"]
        return True

    def exportar(self) -> list[dict]:
        return json.loads(json.dumps(self._ev))          # cópia; o chamador decide onde guardar (este módulo não escreve arquivo)

    def _versoes(self, agente: str) -> list[dict]:
        return [e for e in self._ev if e["agente"] == agente and e["tipo"] == "versao"]

    # -- versões
    def conteudo(self, agente: str, versao: int | None = None) -> tuple:
        vs = self._versoes(agente)
        if not vs:
            return ()
        v = vs[-1] if versao is None else next((x for x in vs if x["dados"]["versao"] == versao), None)
        if v is None:
            raise KeyError(f"versão {versao} inexistente para {agente}")
        return tuple(v["dados"]["licoes"])

    def versao_ativa(self, agente: str) -> int:
        vs = self._versoes(agente)
        return vs[-1]["dados"]["versao"] if vs else 1

    def historico(self, agente: str) -> list[dict]:
        return [dict(e["dados"], instante=e["instante"], tipo=e["tipo"]) for e in self._ev if e["agente"] == agente]

    def registrar_teste(self, r: ResultadoTeste, instante: str) -> None:
        self._add("teste", r.agente, instante, **{k: v for k, v in asdict(r).items() if k != "agente"})

    def rejeitar(self, r: ResultadoTeste, instante: str) -> None:
        if r.decisao != "rejeitada":
            raise ValueError("só se rejeita resultado rejeitado")
        self._add("rejeicao", r.agente, instante, hipotese=r.hipotese_id, motivos=list(r.motivos))

    def promover(self, hip: Hipotese, r: ResultadoTeste, instante: str) -> int:
        """Única porta para uma lição entrar. Exige teste aprovado, desta hipótese, por validador independente."""
        if r.decisao != "aprovada" or r.hipotese_id != hip.id or r.agente != hip.agente:
            raise PermissionError("promoção exige resultado de teste aprovado para ESTA hipótese")
        if r.validador == hip.autor:
            raise PermissionError("sem validação independente: autor = validador")
        if r.origem != ORIGEM or r.regressoes or r.regressoes_colaterais:
            raise PermissionError("resultado com regressão ou origem inválida")
        if hip.enunciado in self.conteudo(hip.agente):
            raise ValueError("lição já está na versão ativa")
        ok, motivo = _guarda_risco(hip.enunciado)  # a guarda vale também para hipótese montada à mão
        if not ok:
            raise PermissionError(f"promoção recusada: {motivo}")
        nova = self.versao_ativa(hip.agente) + 1
        self._add("versao", hip.agente, instante, versao=nova, licoes=list(self.conteudo(hip.agente) + (hip.enunciado,)),
                  motivo="promocao", hipotese=hip.id)
        return nova

    def reverter(self, agente: str, instante: str, motivo: str) -> int:
        """Volta ao conteúdo da versão anterior à ativa, criando uma NOVA versão (a ativa antiga continua no histórico)."""
        vs = self._versoes(agente)
        if not vs:
            raise ValueError("nada a reverter: agente sem versão promovida")
        if vs[-1]["dados"].get("motivo") == "reversao":
            raise ValueError("a versão ativa já é uma reversão: nada a reverter (evita reinstalar a lição rejeitada)")
        anterior = tuple(vs[-2]["dados"]["licoes"]) if len(vs) >= 2 else ()
        nova = vs[-1]["dados"]["versao"] + 1
        self._add("versao", agente, instante, versao=nova, licoes=list(anterior), motivo="reversao", revertida=vs[-1]["dados"]["versao"], justificativa=motivo)
        return nova

    # -- evolução
    def medir(self, agente: str, periodo: str, acertos: int, itens: int, instante: str) -> None:
        if itens <= 0 or not 0 <= acertos <= itens:
            raise ValueError("medição inválida")
        self._add("medicao", agente, instante, periodo=periodo, acertos=acertos, itens=itens, versao=self.versao_ativa(agente))

    def evolucao(self, agente: str) -> dict:
        ms = [e["dados"] for e in self._ev if e["agente"] == agente and e["tipo"] == "medicao"]
        serie = [{"periodo": m["periodo"], "versao": m["versao"], "acerto": round(m["acertos"] / m["itens"], 4), "itens": m["itens"]} for m in ms]
        if len(serie) < 2:
            return {"agente": agente, "serie": serie, "variacao": None, "regrediu": None, "motivo": "menos de 2 medições", "rotulo": ROTULO}
        v = round(serie[-1]["acerto"] - serie[0]["acerto"], 4)
        return {"agente": agente, "serie": serie, "variacao": v, "regrediu": serie[-1]["acerto"] < serie[-2]["acerto"], "motivo": None, "rotulo": ROTULO}


# --------------------------------------------------------------------------------------------- orquestração dos passos 1 a 6
def executar_ciclo(erros: list[ErroObservado], itens_teste: list[ItemTeste], agente: AgenteSimulado, reg: RegistroVersoes,
                   autor: str, validador: str, instante: str, minimo: int = MIN_RECORRENCIA) -> dict:
    """Roda os passos para cada erro recorrente. Promove só o que passa na regra congelada; o resto fica registrado como rejeitado."""
    relatorio = {"rotulo": ROTULO, "veredito": VEREDITO, "origem": ORIGEM, "grupos": [], "promovidas": [], "rejeitadas": [], "recusadas": []}
    for g in agrupar_recorrentes(erros, minimo):
        similares = consultar_semelhantes(next(e.texto for e in erros if e.id == g.ids[0]), erros, excluir_id=g.ids[0])
        relatorio["grupos"] = relatorio["grupos"] + [{"agente": g.agente, "categoria": g.categoria, "assinatura": g.assinatura,
                                                       "ocorrencias": g.ocorrencias, "similares": [e.id for _, e in similares]}]
        try:
            hip = formular_hipotese(g, autor)
        except ValueError as exc:
            relatorio["recusadas"].append({"agente": g.agente, "assinatura": g.assinatura, "motivo": str(exc)})
            continue
        r = testar_isolado(hip, validador, [i for i in itens_teste], agente, reg.conteudo(g.agente))
        reg.registrar_teste(r, instante)
        if r.decisao == "aprovada":
            relatorio["promovidas"].append({"hipotese": hip.id, "agente": g.agente, "versao": reg.promover(hip, r, instante), "ganho": r.ganho})
        else:
            reg.rejeitar(r, instante)
            relatorio["rejeitadas"].append({"hipotese": hip.id, "agente": g.agente, "motivos": list(r.motivos)})
    return relatorio
