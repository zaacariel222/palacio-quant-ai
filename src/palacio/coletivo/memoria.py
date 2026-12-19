"""Memória individual e institucional: SQLite só de acréscimo, encadeada por hash, separada da produção.

Regras (todas testadas): nada é atualizado ou apagado; mudança de estado é uma NOVA versão; hipótese não vira conhecimento sozinha
(exige validação por revisor diferente do autor, em casos inéditos, sem regressão); consultas respeitam o instante `ate`; segredos são recusados.
A semelhança é LEXICAL (palavras em comum), não semântica.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from pathlib import Path

CATEGORIAS = ("matematico", "logico", "interpretativo", "operacional", "temporal", "dados_insuficientes", "excesso_confianca",
              "contradicao", "alucinacao", "comunicacao", "falha_ferramenta")
TIPOS = ("erro_recorrente", "experiencia", "incidente", "licao", "experimento", "contradicao", "limitacao")
STATUS = ("hipotese", "validado", "invalidado")
MIN_CASOS_VALIDACAO = 20
_SEGREDO = re.compile(r"sk-[A-Za-z0-9_-]{8,}|\b\d{8,10}:[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|\beyJ[A-Za-z0-9_-]{20,}\.|"
                      r"(?i:\b(?:senha|password|api[_-]?key|secret|token)\s*[=:]\s*\S{6,})|postgres(?:ql)?://[^\s:]+:[^\s@]+@")
_TABELAS = {
    "experiencias": "id TEXT, criada_em TEXT, agente TEXT, versao TEXT, tipo_tarefa TEXT, contexto TEXT, entrada TEXT, resposta TEXT, evidencias TEXT, confianca REAL, resultado TEXT",
    "erros": "id TEXT, criada_em TEXT, experiencia TEXT, categoria TEXT, erro TEXT, causa_provavel TEXT, correcao_proposta TEXT, autor TEXT",
    "validacoes": "erro TEXT, criada_em TEXT, revisor TEXT, casos INTEGER, acertos_antes INTEGER, acertos_depois INTEGER, regressoes INTEGER, veredito TEXT, evidencia TEXT",
    "conhecimento": "id TEXT, versao INTEGER, criada_em TEXT, tipo TEXT, status TEXT, texto TEXT, origem TEXT, erro TEXT, valido_de TEXT, valido_ate TEXT, motivo TEXT",
}


def _palavras(t: str) -> Counter:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return Counter(w for w in re.findall(r"[a-z]{3,}", t) if w not in {"que", "com", "para", "uma", "dos", "das", "por", "qual"})


def semelhanca(a: str, b: str) -> float:
    x, y = _palavras(a), _palavras(b)
    den = math.sqrt(sum(v * v for v in x.values()) * sum(v * v for v in y.values()))
    return sum(v * y[k] for k, v in x.items()) / den if den else 0.0


class Memoria:
    def __init__(self, caminho: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(caminho))
        self.db.row_factory = sqlite3.Row
        for nome, cols in _TABELAS.items():
            self.db.execute(f"CREATE TABLE IF NOT EXISTS {nome}(seq INTEGER PRIMARY KEY AUTOINCREMENT, {cols}, anterior TEXT, hash TEXT)")
            for op in ("UPDATE", "DELETE"):
                self.db.execute(f"CREATE TRIGGER IF NOT EXISTS {nome}_{op.lower()} BEFORE {op} ON {nome} BEGIN SELECT RAISE(ABORT, 'memoria so de acrescimo'); END")
        self.db.commit()

    def _inserir(self, tabela: str, linha: dict) -> None:
        linha = {k: json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, (dict, list, tuple)) else v for k, v in linha.items()}
        corpo = json.dumps(linha, ensure_ascii=False, sort_keys=True)
        if _SEGREDO.search(corpo):
            raise ValueError("conteúdo com aparência de credencial: não armazenado")
        ant = self.db.execute(f"SELECT hash FROM {tabela} ORDER BY seq DESC LIMIT 1").fetchone()
        ant = ant[0] if ant else ""
        cols = [*linha, "anterior", "hash"]
        self.db.execute(f"INSERT INTO {tabela}({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                        [*linha.values(), ant, hashlib.sha256((ant + corpo).encode()).hexdigest()])
        self.db.commit()

    def _linhas(self, sql: str, *args) -> list[dict]:
        return [dict(r) for r in self.db.execute(sql, args)]

    def integra(self) -> bool:
        for tabela in _TABELAS:
            ant = ""
            for r in self._linhas(f"SELECT * FROM {tabela} ORDER BY seq"):
                h = r.pop("hash")
                a = r.pop("anterior")
                r.pop("seq")
                if a != ant or hashlib.sha256((ant + json.dumps(r, ensure_ascii=False, sort_keys=True)).encode()).hexdigest() != h:
                    return False
                ant = h
        return True

    # ---- memória individual ----
    def registrar_experiencia(self, id: str, criada_em: str, agente: str, versao: str, tipo_tarefa: str, contexto: str, entrada: str,
                              resposta: str, evidencias: list, confianca: float | None, resultado: str | None = None) -> None:
        if self._linhas("SELECT 1 FROM experiencias WHERE id=?", id):
            raise ValueError(f"experiência {id} já registrada")
        self._inserir("experiencias", {"id": id, "criada_em": criada_em, "agente": agente, "versao": versao, "tipo_tarefa": tipo_tarefa,
                                       "contexto": contexto, "entrada": entrada, "resposta": resposta, "evidencias": evidencias,
                                       "confianca": confianca, "resultado": resultado})

    def registrar_erro(self, id: str, criada_em: str, experiencia: str, categoria: str, erro: str, causa_provavel: str, correcao_proposta: str, autor: str) -> None:
        if categoria not in CATEGORIAS:
            raise ValueError(f"categoria desconhecida: {categoria}")
        if not self._linhas("SELECT 1 FROM experiencias WHERE id=?", experiencia):
            raise ValueError("erro sem experiência de origem")
        if self._linhas("SELECT 1 FROM erros WHERE id=?", id):
            raise ValueError(f"erro {id} já registrado")
        self._inserir("erros", {"id": id, "criada_em": criada_em, "experiencia": experiencia, "categoria": categoria, "erro": erro,
                                "causa_provavel": causa_provavel, "correcao_proposta": correcao_proposta, "autor": autor})

    def registrar_validacao(self, erro: str, criada_em: str, revisor: str, casos: int, acertos_antes: int, acertos_depois: int, regressoes: int, evidencia: str) -> str:
        e = self._linhas("SELECT e.autor, x.agente FROM erros e JOIN experiencias x ON x.id = e.experiencia WHERE e.id=?", erro)
        if not e:
            raise ValueError("erro desconhecido")
        if revisor in (e[0]["autor"], e[0]["agente"]):
            raise PermissionError("autoaprovação proibida: o revisor precisa ser independente do autor e do agente corrigido")
        if not (0 <= acertos_antes <= casos and 0 <= acertos_depois <= casos):
            raise ValueError("contagens inconsistentes")
        veredito = "aprovada" if casos >= MIN_CASOS_VALIDACAO and acertos_depois > acertos_antes and regressoes == 0 else "rejeitada"
        self._inserir("validacoes", {"erro": erro, "criada_em": criada_em, "revisor": revisor, "casos": casos, "acertos_antes": acertos_antes,
                                     "acertos_depois": acertos_depois, "regressoes": regressoes, "veredito": veredito, "evidencia": evidencia})
        return veredito

    def experiencias(self, agente: str, ate: str) -> list[dict]:
        return self._linhas("SELECT * FROM experiencias WHERE agente=? AND criada_em<=? ORDER BY seq", agente, ate)

    def erros(self, ate: str, agente: str | None = None) -> list[dict]:
        r = self._linhas("SELECT e.*, x.agente, x.tipo_tarefa, x.entrada, x.versao FROM erros e JOIN experiencias x ON x.id=e.experiencia WHERE e.criada_em<=? ORDER BY e.seq", ate)
        return [x for x in r if agente is None or x["agente"] == agente]

    # ---- memória institucional ----
    def publicar(self, id: str, criada_em: str, tipo: str, texto: str, origem: str, valido_de: str, valido_ate: str, erro: str | None = None) -> None:
        """Toda entrada NASCE como hipótese."""
        if tipo not in TIPOS:
            raise ValueError(f"tipo desconhecido: {tipo}")
        if not origem.strip():
            raise ValueError("conhecimento sem origem não é aceito")
        if self._linhas("SELECT 1 FROM conhecimento WHERE id=?", id):
            raise ValueError(f"{id} já existe: use promover/invalidar")
        self._inserir("conhecimento", {"id": id, "versao": 1, "criada_em": criada_em, "tipo": tipo, "status": "hipotese", "texto": texto,
                                       "origem": origem, "erro": erro, "valido_de": valido_de, "valido_ate": valido_ate, "motivo": "publicação"})

    def _nova_versao(self, id: str, em: str, status: str, motivo: str) -> None:
        v = self._linhas("SELECT * FROM conhecimento WHERE id=? ORDER BY versao DESC LIMIT 1", id)
        if not v:
            raise KeyError(id)
        linha = {k: v[0][k] for k in ("id", "tipo", "texto", "origem", "erro", "valido_de", "valido_ate")}
        self._inserir("conhecimento", {**linha, "versao": v[0]["versao"] + 1, "criada_em": em, "status": status, "motivo": motivo})

    def promover(self, id: str, em: str) -> None:
        v = self._linhas("SELECT erro, status FROM conhecimento WHERE id=? ORDER BY versao DESC LIMIT 1", id)
        if not v:
            raise KeyError(id)
        if v[0]["status"] == "invalidado":
            raise PermissionError("conhecimento invalidado não volta: publique uma nova entrada com nova evidência")
        ultima = self._linhas("SELECT veredito FROM validacoes WHERE erro=? ORDER BY seq DESC LIMIT 1", v[0]["erro"])
        if not ultima or ultima[0]["veredito"] != "aprovada":
            raise PermissionError("sem validação independente aprovada: continua hipótese")
        self._nova_versao(id, em, "validado", "validação independente aprovada")

    def invalidar(self, id: str, em: str, motivo: str) -> None:
        self._nova_versao(id, em, "invalidado", motivo)

    def conhecimento(self, ate: str, status: str | None = None) -> list[dict]:
        """Versão vigente em `ate`, dentro da validade temporal."""
        vigente = {r["id"]: r for r in self._linhas("SELECT * FROM conhecimento WHERE criada_em<=? ORDER BY seq", ate)}
        return [r for r in vigente.values() if r["valido_de"] <= ate <= r["valido_ate"] and (status is None or r["status"] == status)]

    def recuperar(self, consulta: str, ate: str, k: int = 3, minimo: float = 0.2, somente_validado: bool = True) -> list[dict]:
        base = self.conhecimento(ate, "validado" if somente_validado else None)
        notas = sorted(((semelhanca(consulta, r["texto"]), r["id"], r) for r in base if r["status"] != "invalidado"), reverse=True)
        return [{**r, "semelhanca": round(s, 3)} for s, _, r in notas[:k] if s >= minimo]
