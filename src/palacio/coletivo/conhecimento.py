"""Memória institucional: conhecimento com estado, origem, evidência, limites, validade e histórico — só de acréscimo e encadeado.

Estados: observacao → hipotese → evidencia_parcial → validado; de qualquer um se vai a rejeitado ou desatualizado.
Nada sobe sozinho: cada passo exige evidência registrada por alguém que não é o autor. Só conhecimento `validado`, vigente,
chega a um agente, e só aos agentes para os quais há evidência (validar para um NÃO vale para os outros).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from palacio.coletivo.diario import _ate, _quando
from palacio.coletivo.memoria import _SEGREDO

ESTADOS = ("observacao", "hipotese", "evidencia_parcial", "validado", "rejeitado", "desatualizado")
PASSOS = {"observacao": ("hipotese",), "hipotese": ("evidencia_parcial",), "evidencia_parcial": ("validado",), "validado": (), "rejeitado": (), "desatualizado": ()}
CAMPOS = ("texto", "origem", "evidencia", "limitacoes", "contexto", "valido_de", "valido_ate")
MIN_CASOS = 20


class Recusado(ValueError):
    pass


class Conhecimento:
    def __init__(self, caminho: str | Path | None = None):
        self.caminho = Path(caminho) if caminho else None
        self.linhas: list[dict] = []
        if self.caminho and self.caminho.exists():
            self.linhas = [json.loads(x) for x in self.caminho.read_text(encoding="utf-8").splitlines() if x.strip()]
            if not self.integra():
                raise Recusado("histórico adulterado")

    @staticmethod
    def _hash(anterior: str, corpo: dict) -> str:
        return hashlib.sha256((anterior + json.dumps(corpo, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()

    def integra(self) -> bool:
        ant = ""
        for x in self.linhas:
            corpo = {k: v for k, v in x.items() if k not in ("anterior", "hash")}
            if x.get("anterior") != ant or x.get("hash") != self._hash(ant, corpo):
                return False
            ant = x["hash"]
        return True

    def _gravar(self, reg: dict) -> dict:
        if _SEGREDO.search(json.dumps(reg, ensure_ascii=False)):
            raise Recusado("conteúdo com aparência de credencial")
        ant = self.linhas[-1]["hash"] if self.linhas else ""
        reg = json.loads(json.dumps(reg, ensure_ascii=False))
        reg.update(anterior=ant, hash=self._hash(ant, reg))
        self.linhas.append(reg)
        if self.caminho:
            with self.caminho.open("a", encoding="utf-8") as f:
                f.write(json.dumps(reg, ensure_ascii=False) + "\n")
        return reg

    def historico(self, cid: str) -> list[dict]:
        return [dict(x) for x in self.linhas if x["id"] == cid]

    def atual(self, cid: str, agora: str) -> dict | None:
        h = self.historico(cid)
        if not h:
            return None
        x = h[-1]
        if x["estado"] not in ("rejeitado", "desatualizado") and x["valido_ate"] < agora[:10]:
            x["estado"] = "desatualizado"
        return x

    def observar(self, cid: str, quando: str, autor: str, **campos) -> dict:
        faltam = [c for c in CAMPOS if not campos.get(c)]
        if faltam:
            raise Recusado(f"campos obrigatórios ausentes: {faltam}")
        if self.historico(cid):
            raise Recusado("id já existe: use revisar")
        return self._gravar({"id": cid, "quando": quando, "autor": autor, "estado": "observacao", "agentes": [], **{c: campos[c] for c in CAMPOS}, "prova": None})

    def revisar(self, cid: str, quando: str, revisor: str, novo: str, *, evidencia: str, prova: dict | None = None) -> dict:
        x = self.atual(cid, quando)
        if x is None:
            raise Recusado("conhecimento inexistente")
        if novo not in ESTADOS or not evidencia:
            raise Recusado("estado desconhecido ou revisão sem evidência")
        autor = self.historico(cid)[0]["autor"]
        if novo not in ("rejeitado", "desatualizado"):
            if novo not in PASSOS[x["estado"]]:
                raise Recusado(f"não se passa de {x['estado']} para {novo}")
            if revisor == autor:
                raise Recusado("o autor não aprova o próprio conhecimento")
        agentes = list(x["agentes"])
        if novo == "validado":
            p = prova or {}
            if (p.get("casos_ineditos", 0) < MIN_CASOS or p.get("acertos_depois", 0) <= p.get("acertos_antes", 0)
                    or p.get("regressoes", 1) != 0 or not p.get("agentes")):
                raise Recusado(f"validação exige {MIN_CASOS} casos inéditos, ganho, zero regressão e os agentes testados")
            agentes = sorted(p["agentes"])
        return self._gravar({**{k: v for k, v in x.items() if k not in ("anterior", "hash")}, "quando": quando, "autor": revisor, "estado": novo,
                             "evidencia": evidencia, "prova": prova, "agentes": agentes})

    def para_agente(self, agente: str, agora: str) -> list[dict]:
        """No formato de memoria_controlada.filtrar. Só validado, vigente e com prova para ESTE agente."""
        out = []
        limite = _quando(agora)
        vistas = {x["id"]: x for x in self.linhas if _ate(x["quando"], limite)}      # revisão futura não conta (24-X)
        for cid, x in vistas.items():
            if x["estado"] == "validado" and x["valido_ate"] >= agora[:10] and agente in x["agentes"] and x["valido_de"] <= agora[:10]:
                out.append({"id": cid, "texto": x["texto"], "status": "validado", "valido_de": x["valido_de"], "valido_ate": x["valido_ate"], "chave": x["contexto"], "orientacao": cid})
        return out
