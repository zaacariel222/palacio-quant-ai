"""24-V: diário de cada agente, como VISÃO sobre `memoria.py` (não é um novo armazenamento).

Uma lição é de UM agente, nasce hipótese e só chega às decisões dele depois de validação independente aprovada.
`memoria.py` (congelado) compara datas como texto e grava linha a linha; aqui (24-X) datas são comparadas como instantes e cada
registro é uma transação só.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, timezone

from palacio.coletivo.memoria import Memoria

REINCIDENCIA = 2                                                    # mesma categoria de erro 2 vezes ou mais
_SEMPRE = datetime.max.replace(tzinfo=timezone.utc)


def _instante(texto: str) -> datetime:
    """Sem fuso = UTC. Comparar texto aceitaria evidência futura escrita em outro fuso."""
    t = datetime.fromisoformat(texto)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _quando(texto: str) -> datetime | None:
    """"9999" = sem corte. Data ilegível = None (quem chama decide pelo lado seguro)."""
    if texto == "9999":
        return _SEMPRE
    try:
        return _instante(texto)
    except (TypeError, ValueError):
        return None


def _ate(texto: str, limite: datetime | None) -> bool:
    t = _quando(texto)
    return t is not None and limite is not None and t <= limite


def em_utc(texto: str) -> str:
    """Forma única de gravação: UTC sem sufixo, para a comparação de texto de `memoria.py` ficar correta."""
    return _instante(texto).astimezone(timezone.utc).replace(tzinfo=None).isoformat()


class _SemCommit:
    def __init__(self, db):
        self.db = db

    def execute(self, *a):
        return self.db.execute(*a)

    def commit(self) -> None:
        pass


@contextmanager
def transacao(mem: Memoria):
    """Tudo ou nada, com a escrita travada: falha no meio não deixa metade e dois processos não bifurcam a cadeia de hash."""
    if isinstance(mem.db, _SemCommit):
        yield
        return
    real = mem.db
    real.execute("BEGIN IMMEDIATE")
    mem.db = _SemCommit(real)
    try:
        yield
        real.commit()
    except BaseException:
        real.rollback()
        raise
    finally:
        mem.db = real


def _versoes(mem: Memoria) -> dict:
    out: dict = {}
    for r in mem._linhas("SELECT * FROM conhecimento ORDER BY seq"):
        out.setdefault(r["id"], []).append(r)
    return out


def _erros(mem: Memoria, agora: datetime | None, agente: str | None = None) -> list[dict]:
    return [e for e in mem.erros("9999", agente) if _ate(e["criada_em"], agora)]


def propor_licao(mem: Memoria, agente: str, categoria: str, texto: str, em: str, valido_ate: str, erro: str | None = None) -> str:
    """Só se o agente já errou nessa categoria. Um erro sustenta UMA lição viva, e nunca uma lição datada antes (ou no instante)
    de uma validação já existente: ela herdaria o teste de outro texto (24-W achado G2; 24-X)."""
    agora = em_utc(em)
    dia, fim = agora[:10], date.fromisoformat(valido_ate).isoformat()
    if fim < dia:
        raise ValueError("validade anterior à própria lição")
    with transacao(mem):
        erros = [e for e in _erros(mem, _instante(agora), agente) if e["categoria"] == categoria]
        if not erros:
            raise ValueError(f"{agente} não tem erro registrado em '{categoria}': não há o que aprender")
        if erro is not None and erro not in {e["id"] for e in erros}:
            raise ValueError(f"erro {erro} não é deste agente nesta categoria")
        versoes = _versoes(mem)
        ocupados = {v[0]["erro"] for v in versoes.values() if v[0]["tipo"] == "licao" and all(r["status"] != "invalidado" for r in v)}
        livres = [e["id"] for e in erros if e["id"] not in ocupados
                  and all(_quando(v["criada_em"]) is not None and _quando(v["criada_em"]) < _instante(agora) for v in _validacoes(mem, e["id"]))]
        if erro is None:
            erro = next((i for i in livres if not _aprovadas(mem, i)), livres[0] if livres else None)
        if erro not in livres:
            raise ValueError("não há erro livre para uma lição nova (já tem lição viva ou validação posterior): registre o novo erro")
        base = ident = f"licao-{agente}-{categoria}"
        n = 1
        while ident in versoes:
            n += 1
            ident = f"{base}-{n}"
        mem.publicar(ident, agora, "licao", texto, f"erros do próprio agente ({agente}/{categoria})", dia, fim, erro=erro)
    return ident


def _validacoes(mem: Memoria, erro: str) -> list[dict]:
    return mem._linhas("SELECT * FROM validacoes WHERE erro=? ORDER BY seq", erro)


def _aprovadas(mem: Memoria, erro: str) -> list[str]:
    return [v["criada_em"] for v in _validacoes(mem, erro) if v["veredito"] == "aprovada"]


def _vigente(mem: Memoria, erro: str, agora: datetime) -> dict | None:
    """A ÚLTIMA validação conhecida em `agora` (uma reprovação posterior revoga). Data ilegível bloqueia."""
    todas = _validacoes(mem, erro)
    if any(_quando(v["criada_em"]) is None for v in todas):
        return None
    vistas = [v for v in todas if _ate(v["criada_em"], agora)]
    return max(vistas, key=lambda v: (_quando(v["criada_em"]), v["seq"]), default=None)


def _licoes(mem: Memoria, agente: str, ate: str) -> list[dict]:
    """Versão de cada entrada do agente conhecida em `ate`; invalidação de data ilegível vale sempre."""
    agora = _quando(ate)
    meus = {e["id"] for e in mem.erros("9999", agente)}
    out = []
    for v in _versoes(mem).values():
        vistas = [r for r in v if _ate(r["criada_em"], agora) or (r["status"] == "invalidado" and _quando(r["criada_em"]) is None)]
        if vistas and vistas[-1]["erro"] in meus:
            out.append(vistas[-1])
    return out


def _independente(v: dict, erro: dict) -> bool:
    nome = lambda t: str(t).strip().casefold()                                   # noqa: E731
    return bool(nome(v["revisor"])) and nome(v["revisor"]) not in (nome(erro["autor"]), nome(erro["agente"])) and bool(str(v["evidencia"]).strip())


def licoes_para_decisao(mem: Memoria, agente: str, ate: str) -> list[dict]:
    """O ÚNICO caminho da lição até a decisão: do próprio agente, vigente, e com a última validação aprovada, independente
    e posterior à lição. Memória adulterada não entrega nada (erro explícito)."""
    if not mem.integra():
        raise RuntimeError("memória não está íntegra: nenhuma lição é entregue")
    agora = _quando(ate)
    if agora is None:
        return []
    dia = agora.astimezone(timezone.utc).date()
    erros = {e["id"]: e for e in _erros(mem, agora, agente)}
    versoes = _versoes(mem)
    out, ocupado, livre_desde = [], set(), {}
    for v in versoes.values():                                                   # ordem de publicação
        nasceu, erro = _quando(v[0]["criada_em"]), v[0]["erro"]
        if v[0]["tipo"] != "licao" or erro not in erros or nasceu is None or nasceu > agora:
            continue
        fora = [_quando(r["criada_em"]) or _SEMPRE for r in v                   # data ilegível: invalidada desde sempre
                if r["status"] == "invalidado" and (_quando(r["criada_em"]) is None or _quando(r["criada_em"]) <= agora)]
        if fora:
            livre_desde[erro] = max([*fora, livre_desde.get(erro, nasceu)])
            continue
        if erro in ocupado:                                                      # a segunda lição viva do mesmo erro não herda nada
            continue
        ocupado.add(erro)
        r = [x for x in v if _ate(x["criada_em"], agora)][-1]
        val = _vigente(mem, erro, agora)
        try:
            no_prazo = date.fromisoformat(r["valido_de"]) <= dia <= date.fromisoformat(r["valido_ate"])
        except (TypeError, ValueError):
            continue
        if (r["status"] == "validado" and no_prazo and val and val["veredito"] == "aprovada" and _independente(val, erros[erro])
                and _quando(val["criada_em"]) > max(nasceu, livre_desde.get(erro, nasceu))):
            out.append(r)
    return out


def historico(mem: Memoria, agente: str, ate: str) -> dict:
    agora = _quando(ate)
    erros = _erros(mem, agora, agente)
    cont = Counter(e["categoria"] for e in erros)
    vigentes = [v for e in erros if (v := _vigente(mem, e["id"], agora)) and v["veredito"] == "aprovada"]
    licoes = _licoes(mem, agente, ate)
    return {
        "decisoes": [d for d in mem.experiencias(agente, "9999") if _ate(d["criada_em"], agora)],
        "erros": erros,
        "causas": sorted({e["causa_provavel"] for e in erros}),            # hipótese de causa, não causa demonstrada
        "correcoes_propostas": sorted({e["correcao_proposta"] for e in erros}),
        "reincidentes": {k: n for k, n in sorted(cont.items()) if n >= REINCIDENCIA},
        "licoes": [r for r in licoes if r["status"] != "invalidado"],
        "evidencias_de_melhoria": vigentes,
        "licoes_invalidadas": [r for r in licoes if r["status"] == "invalidado"],
    }
