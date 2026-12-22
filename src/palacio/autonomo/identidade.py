"""Identidade e proveniência verificáveis para autor e revisor (M6, missão 2).

Problema anterior: `revisor_id` e `EntradasRevisor.origem` eram strings livres. O gerador podia chamar-se de outro nome ou declarar
que as entradas vieram do revisor.
Agora: (1) o CARTÓRIO (lado da revisão) emite identificadores estáveis e selados por HMAC com um segredo que o gerador não recebe;
(2) o AMBIENTE DE REVISÃO grava os arquivos do revisor num diretório próprio, disjunto do diretório do autor, e emite comprovantes
selados (id, nome, sha256); (3) na verificação, o conteúdo é relido do disco, o hash recomputado e o selo conferido: o que o
gerador declarar não conta, só o que o cartório selou.
LIMITE HONESTO: é isolamento de objeto, diretório e subprocesso dentro da mesma conta de SO. Um autor que roda código no processo do
revisor ou lê a memória dele poderia obter o segredo; a separação por usuário/contêiner continua pendente (ver conteiner.py).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from palacio.autonomo import niveis

PAPEIS = ("autor", "revisor")


def alfabetos(texto: str) -> set[str]:
    """Alfabetos (LATIN, CYRILLIC, GREEK, ...) das letras do texto, pelo nome Unicode."""
    out = set()
    for c in texto:
        if c.isalpha():
            try:
                out.add(unicodedata.name(c).split()[0])
            except ValueError:
                out.add("DESCONHECIDO")
    return out


def alfabeto_misto(texto: str) -> bool:
    return len(alfabetos(texto)) > 1


@dataclass(frozen=True)
class Identidade:
    id: str                 # estável, emitido pelo cartório: papel:serial:aleatorio
    papel: str
    rotulo: str             # nome legível (informativo; NUNCA usado para decidir independência)
    ambiente: str           # diretório próprio do papel
    emitida_em: float
    selo: str


@dataclass(frozen=True)
class Comprovante:
    revisor_id: str
    nome: str
    sha256: str
    caminho: str
    selo: str


def _sha(b: bytes | str) -> str:
    return hashlib.sha256(b.encode("utf-8") if isinstance(b, str) else b).hexdigest()


def _disjuntos(a: str | Path, b: str | Path) -> bool:
    ra, rb = Path(a).resolve(), Path(b).resolve()
    return ra != rb and ra not in rb.parents and rb not in ra.parents


class Cartorio:
    """Emite e valida identidades. O segredo nunca sai do objeto; quem constrói o cartório é o lado da revisão."""

    def __init__(self, segredo: bytes | None = None, clock=time.time):
        self._segredo = segredo or secrets.token_bytes(32)
        self._clock = clock
        self._emitidas: dict[str, Identidade] = {}
        self._cadeia: list[dict] = []

    # ------------------------------------------------------------ emissão
    def _hmac(self, *partes: str) -> str:
        return hmac.new(self._segredo, "|".join(partes).encode("utf-8"), hashlib.sha256).hexdigest()

    def _registrar(self, evento: dict) -> None:
        prev = self._cadeia[-1]["hash"] if self._cadeia else "0" * 64
        corpo = json.dumps(evento, sort_keys=True, ensure_ascii=False)
        self._cadeia.append({**evento, "prev": prev, "hash": _sha(prev + corpo)})

    def emitir(self, papel: str, rotulo: str, ambiente: str | Path) -> Identidade:
        if papel not in PAPEIS:
            raise ValueError(f"papel desconhecido: {papel}")
        if alfabeto_misto(rotulo):
            raise ValueError(f"rótulo com alfabetos misturados (possível homoglifo): {rotulo!r}")
        amb = str(Path(ambiente).resolve())
        for i in self._emitidas.values():
            if i.papel != papel and not _disjuntos(i.ambiente, amb):
                raise ValueError("o ambiente do autor e o do revisor precisam ser diretórios disjuntos")
        serial = len(self._emitidas) + 1
        ident_id = f"{papel}:{serial:06d}:{secrets.token_hex(4)}"
        em = self._clock()
        ident = Identidade(ident_id, papel, rotulo, amb, em, self._hmac("id", ident_id, papel, amb))
        self._emitidas[ident_id] = ident
        self._registrar({"evento": "emitida", "id": ident_id, "papel": papel, "ambiente": amb, "em": em})
        return ident

    def validar(self, ident: Identidade | None, papel: str | None = None) -> tuple[bool, str]:
        if not isinstance(ident, Identidade):
            return False, "identidade ausente ou não emitida pelo cartório"
        reg = self._emitidas.get(ident.id)
        if reg is None or reg != ident:
            return False, "identidade não consta no registro do cartório (ou foi alterada)"
        if not hmac.compare_digest(ident.selo, self._hmac("id", ident.id, ident.papel, ident.ambiente)):
            return False, "selo da identidade inválido"
        if papel is not None and ident.papel != papel:
            return False, f"identidade é de {ident.papel}, esperado {papel}"
        return True, "ok"

    # ------------------------------------------------------------ comprovantes
    def selar_arquivo(self, ident: Identidade, nome: str, sha: str, caminho: str) -> Comprovante:
        ok, m = self.validar(ident, "revisor")
        if not ok:
            raise PermissionError(m)
        c = Comprovante(ident.id, nome, sha, caminho, self._hmac("arq", ident.id, nome, sha, caminho))
        self._registrar({"evento": "arquivo_selado", "id": ident.id, "nome": nome, "sha256": sha})
        return c

    def comprovante_valido(self, c: Comprovante, ident: Identidade) -> tuple[bool, str]:
        ok, m = self.validar(ident, "revisor")
        if not ok:
            return False, m
        if c.revisor_id != ident.id:
            return False, f"comprovante de outra identidade: {c.nome}"
        if not hmac.compare_digest(c.selo, self._hmac("arq", c.revisor_id, c.nome, c.sha256, c.caminho)):
            return False, f"selo do comprovante inválido: {c.nome}"
        return True, "ok"

    def registro(self) -> list[dict]:
        return [dict(e) for e in self._cadeia]

    def cadeia_integra(self) -> bool:
        prev = "0" * 64
        for e in self._cadeia:
            corpo = json.dumps({k: v for k, v in e.items() if k not in ("prev", "hash")}, sort_keys=True, ensure_ascii=False)
            if e["prev"] != prev or e["hash"] != _sha(prev + corpo):
                return False
            prev = e["hash"]
        return True


NOME_SEGURO = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")


class AmbienteRevisao:
    """Diretório do revisor. Só o ambiente (com o cartório) cria comprovantes; o gerador não tem referência ao cartório."""

    def __init__(self, cartorio: Cartorio, ident: Identidade):
        ok, m = cartorio.validar(ident, "revisor")
        if not ok:
            raise PermissionError(m)
        self._c, self.ident = cartorio, ident
        self.raiz = Path(ident.ambiente)
        self.raiz.mkdir(parents=True, exist_ok=True)

    def _gravar(self, nome: str, conteudo: str) -> Comprovante:
        if not NOME_SEGURO.match(nome) or ".." in nome.split("/") or niveis.protegido(nome):
            raise ValueError(f"nome de arquivo recusado: {nome}")
        p = (self.raiz / nome).resolve()
        if self.raiz.resolve() not in p.parents:
            raise ValueError(f"fora do ambiente de revisão: {nome}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(conteudo.encode("utf-8"))
        return self._c.selar_arquivo(self.ident, nome, _sha(conteudo), str(p))

    def ingerir_teste(self, nome: str, conteudo: str) -> Comprovante:
        return self._gravar(nome, conteudo)

    def ingerir_casos(self, casos: tuple[str, ...]) -> Comprovante:
        return self._gravar("_casos_dourados.json", json.dumps(list(casos), ensure_ascii=False))


@dataclass
class EntradasComprovadas:
    origem: str
    testes: dict[str, str] = field(default_factory=dict)
    casos_dourados: tuple[str, ...] = ()
    problemas: list[str] = field(default_factory=list)
    proveniencia: dict = field(default_factory=dict)


def carregar_comprovadas(cartorio: Cartorio, ident_revisor: Identidade, comprovantes: list[Comprovante],
                         dir_autor: str | Path | None = None) -> EntradasComprovadas:
    """Relê do disco cada arquivo comprovado, recomputa o hash e confere selo, local e isolamento. Qualquer divergência vira problema."""
    r = EntradasComprovadas(origem=ident_revisor.id)
    ok, m = cartorio.validar(ident_revisor, "revisor")
    if not ok:
        r.problemas.append(m)
        return r
    raiz = Path(ident_revisor.ambiente).resolve()
    if dir_autor is not None and not _disjuntos(raiz, dir_autor):
        r.problemas.append("ambiente de revisão não é disjunto do diretório do autor")
    casos: list[str] = []
    for c in comprovantes:
        ok, m = cartorio.comprovante_valido(c, ident_revisor)
        if not ok:
            r.problemas.append(m)
            continue
        p = Path(c.caminho).resolve()
        if raiz not in p.parents:
            r.problemas.append(f"arquivo fora do ambiente de revisão: {c.nome}")
            continue
        if dir_autor is not None and Path(dir_autor).resolve() in p.parents:
            r.problemas.append(f"arquivo dentro do diretório do autor: {c.nome}")
            continue
        try:
            bruto = p.read_bytes()
        except OSError:
            r.problemas.append(f"arquivo comprovado ausente: {c.nome}")
            continue
        if _sha(bruto) != c.sha256:
            r.problemas.append(f"conteúdo alterado depois da comprovação: {c.nome}")
            continue
        txt = bruto.decode("utf-8")
        if c.nome == "_casos_dourados.json":
            casos += json.loads(txt)
        else:
            r.testes[c.nome] = txt
        r.proveniencia[c.nome] = {"sha256": c.sha256, "selo": c.selo[:16]}
    r.casos_dourados = tuple(casos)
    return r
