"""Memória experimental estruturada (Fase 24-M). SQLite próprio, só de acréscimo, separado da produção.

Garantias (todas com teste):
- sem vazamento temporal: toda consulta recebe `ate` e só enxerga registros criados até ali, e resultados só depois
  de conhecidos (`resolvido_em <= ate`);
- sem alteração retrospectiva: previsão registrada não muda; o resultado entra numa tabela à parte, uma única vez;
  gatilhos do banco recusam UPDATE e DELETE; cada linha leva o hash da anterior (cadeia verificável);
- sem informação vencida: evidência tem `valida_ate`; consulta só devolve as válidas no instante pedido;
- contra excesso de confiança: `calibracao()` compara a confiança declarada com o acerto observado;
- contra repetição de erros: `erros_conhecidos()` acha situações (assinaturas) com acerto historicamente baixo;
- contra sobreajuste: hipótese tem critério de aprovação e de reprovação gravados ANTES dos dados (`criada_em`),
  e `avaliar_hipotese` só usa previsões feitas depois disso.
Nada aqui escreve na produção.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

TABELAS = {
    "hipoteses": "id TEXT, fundamentacao TEXT, criada_em TEXT, dados_ate TEXT, criterio_aprovacao TEXT, "
                 "criterio_reprovacao TEXT, versao TEXT, custos TEXT, limitacoes TEXT",
    "previsoes": "id TEXT, criada_em TEXT, agente TEXT, ativo TEXT, assinatura TEXT, direcao INTEGER, "
                 "confianca REAL, horizonte_h REAL, preco REAL, hipotese TEXT, evidencias TEXT, contexto TEXT",
    "resultados": "previsao TEXT, resolvido_em TEXT, retorno_pct REAL, acertou INTEGER",
    "evidencias": "id TEXT, criada_em TEXT, valida_ate TEXT, fonte TEXT, tipo TEXT, conteudo TEXT, confiabilidade REAL",
    "divergencias": "criada_em TEXT, ativo TEXT, agentes TEXT, descricao TEXT",
    "custos": "criada_em TEXT, componente TEXT, tokens INTEGER, usd REAL, detalhe TEXT",
    "licoes": "criada_em TEXT, origem TEXT, texto TEXT, base_em TEXT",
}


def _iso(t) -> str:
    if isinstance(t, (int, float)):
        t = datetime.fromtimestamp(t, timezone.utc)
    return t.astimezone(timezone.utc).isoformat(timespec="seconds") if isinstance(t, datetime) else str(t)


class MemoriaExperimental:
    def __init__(self, caminho: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(caminho))
        for nome, cols in TABELAS.items():
            self.db.execute(f"CREATE TABLE IF NOT EXISTS {nome}(seq INTEGER PRIMARY KEY AUTOINCREMENT, {cols}, "
                            "hash_anterior TEXT, hash TEXT)")
            for op in ("UPDATE", "DELETE"):
                self.db.execute(f"CREATE TRIGGER IF NOT EXISTS {nome}_sem_{op.lower()} BEFORE {op} ON {nome} "
                                f"BEGIN SELECT RAISE(ABORT, 'memória só de acréscimo: {op} proibido'); END")
        self.db.commit()

    # ---- escrita (só acréscimo, encadeada) ----
    def _inserir(self, tabela: str, linha: dict) -> None:
        ant = self.db.execute(f"SELECT hash FROM {tabela} ORDER BY seq DESC LIMIT 1").fetchone()
        ant = ant[0] if ant else ""
        corpo = json.dumps(linha, sort_keys=True, ensure_ascii=False, default=str)
        h = hashlib.sha256((ant + corpo).encode()).hexdigest()
        cols = ", ".join([*linha, "hash_anterior", "hash"])
        self.db.execute(f"INSERT INTO {tabela}({cols}) VALUES ({', '.join('?' * (len(linha) + 2))})",
                        [*(json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                           for v in linha.values()), ant, h])
        self.db.commit()

    def registrar_hipotese(self, id: str, fundamentacao: str, criada_em, dados_ate, aprovacao: str, reprovacao: str,
                           versao: str, custos: str = "", limitacoes: str = "") -> None:
        if self.db.execute("SELECT 1 FROM hipoteses WHERE id=?", (id,)).fetchone():
            raise ValueError(f"hipótese {id} já registrada: critérios não mudam depois de registrados")
        if _iso(dados_ate) > _iso(criada_em):
            raise ValueError("dados_ate posterior à criação: a hipótese não pode usar dados do futuro")
        self._inserir("hipoteses", {"id": id, "fundamentacao": fundamentacao, "criada_em": _iso(criada_em),
                                    "dados_ate": _iso(dados_ate), "criterio_aprovacao": aprovacao,
                                    "criterio_reprovacao": reprovacao, "versao": versao, "custos": custos,
                                    "limitacoes": limitacoes})

    def prever(self, id: str, criada_em, agente: str, ativo: str, assinatura: str, direcao: int, confianca: float,
               horizonte_h: float, preco: float, hipotese: str | None = None, evidencias: list | None = None,
               contexto: dict | None = None) -> None:
        if self.db.execute("SELECT 1 FROM previsoes WHERE id=?", (id,)).fetchone():
            raise ValueError(f"previsão {id} já existe: previsões não são reescritas")
        if not 0 <= confianca <= 1:
            raise ValueError("confiança fora de [0, 1]")
        self._inserir("previsoes", {"id": id, "criada_em": _iso(criada_em), "agente": agente, "ativo": ativo,
                                    "assinatura": assinatura, "direcao": int(direcao), "confianca": float(confianca),
                                    "horizonte_h": float(horizonte_h), "preco": float(preco), "hipotese": hipotese,
                                    "evidencias": evidencias or [], "contexto": contexto or {}})

    def resolver(self, previsao: str, resolvido_em, preco_final: float) -> dict:
        p = self.db.execute("SELECT criada_em, direcao, horizonte_h, preco FROM previsoes WHERE id=?",
                            (previsao,)).fetchone()
        if not p:
            raise KeyError(previsao)
        if self.db.execute("SELECT 1 FROM resultados WHERE previsao=?", (previsao,)).fetchone():
            raise ValueError("resultado já registrado: não se reescreve o passado")
        venc = datetime.fromisoformat(p[0]).timestamp() + p[2] * 3600
        if datetime.fromisoformat(_iso(resolvido_em)).timestamp() < venc:
            raise ValueError("resolução antes do horizonte: seria usar um resultado ainda desconhecido")
        r = (preco_final / p[3] - 1) * 100
        acertou = int((r > 0) == (p[1] > 0)) if p[1] else int(abs(r) < 0.5)
        self._inserir("resultados", {"previsao": previsao, "resolvido_em": _iso(resolvido_em), "retorno_pct": r,
                                     "acertou": acertou})
        return {"retorno_pct": r, "acertou": acertou}

    def evidencia(self, id: str, criada_em, valida_ate, fonte: str, tipo: str, conteudo: str,
                  confiabilidade: float) -> None:
        self._inserir("evidencias", {"id": id, "criada_em": _iso(criada_em), "valida_ate": _iso(valida_ate),
                                     "fonte": fonte, "tipo": tipo, "conteudo": conteudo,
                                     "confiabilidade": float(confiabilidade)})

    def divergencia(self, criada_em, ativo: str, agentes: list[str], descricao: str) -> None:
        self._inserir("divergencias", {"criada_em": _iso(criada_em), "ativo": ativo, "agentes": agentes,
                                       "descricao": descricao})

    def custo(self, criada_em, componente: str, tokens: int, usd: float, detalhe: str = "") -> None:
        self._inserir("custos", {"criada_em": _iso(criada_em), "componente": componente, "tokens": int(tokens),
                                 "usd": float(usd), "detalhe": detalhe})

    def licao(self, criada_em, origem: str, texto: str, base_em: str) -> None:
        self._inserir("licoes", {"criada_em": _iso(criada_em), "origem": origem, "texto": texto, "base_em": base_em})

    # ---- leitura (sempre "como era no instante `ate`") ----
    def resolvidas_ate(self, ate, agente: str | None = None, ativo: str | None = None) -> list[dict]:
        q = ("SELECT p.id, p.agente, p.ativo, p.assinatura, p.direcao, p.confianca, r.retorno_pct, r.acertou "
             "FROM previsoes p JOIN resultados r ON r.previsao = p.id WHERE p.criada_em <= ? AND r.resolvido_em <= ?")
        args: list = [_iso(ate), _iso(ate)]
        if agente:
            q += " AND p.agente = ?"; args.append(agente)
        if ativo:
            q += " AND p.ativo = ?"; args.append(ativo)
        cols = ("id", "agente", "ativo", "assinatura", "direcao", "confianca", "retorno_pct", "acertou")
        return [dict(zip(cols, r)) for r in self.db.execute(q, args)]

    def evidencias_validas(self, ate) -> list[dict]:
        rows = self.db.execute("SELECT id, fonte, tipo, conteudo, confiabilidade, valida_ate FROM evidencias "
                               "WHERE criada_em <= ? AND valida_ate >= ?", (_iso(ate), _iso(ate)))
        return [dict(zip(("id", "fonte", "tipo", "conteudo", "confiabilidade", "valida_ate"), r)) for r in rows]

    def erros_conhecidos(self, ate, assinatura: str, minimo: int = 10, acerto_max: float = 0.4) -> dict | None:
        casos = [r for r in self.resolvidas_ate(ate) if r["assinatura"] == assinatura]
        if len(casos) < minimo:
            return None
        acerto = sum(r["acertou"] for r in casos) / len(casos)
        return {"casos": len(casos), "acerto": round(acerto, 3)} if acerto <= acerto_max else None

    def calibracao(self, ate, agente: str, faixas: int = 5) -> dict:
        """Confiança declarada x acerto observado, por faixa, e erro de Brier. Sem casos: indisponível."""
        casos = self.resolvidas_ate(ate, agente=agente)
        if not casos:
            return {"agente": agente, "casos": 0, "brier": None, "faixas": []}
        brier = sum((r["confianca"] - r["acertou"]) ** 2 for r in casos) / len(casos)
        tabela = []
        for k in range(faixas):
            lo, hi = k / faixas, (k + 1) / faixas
            f = [r for r in casos if lo <= r["confianca"] < hi or (k == faixas - 1 and r["confianca"] == 1)]
            if f:
                tabela.append({"faixa": [lo, hi], "casos": len(f),
                               "confianca_media": round(sum(r["confianca"] for r in f) / len(f), 3),
                               "acerto": round(sum(r["acertou"] for r in f) / len(f), 3)})
        return {"agente": agente, "casos": len(casos), "brier": round(brier, 4), "faixas": tabela}

    def avaliar_hipotese(self, id: str, ate) -> dict:
        h = self.db.execute("SELECT criada_em FROM hipoteses WHERE id=?", (id,)).fetchone()
        if not h:
            raise KeyError(id)
        casos = [r for r in self.resolvidas_ate(ate) if r["id"] in {
            x[0] for x in self.db.execute("SELECT id FROM previsoes WHERE hipotese=? AND criada_em > ?", (id, h[0]))}]
        return {"hipotese": id, "casos_posteriores_ao_registro": len(casos),
                "acerto": round(sum(c["acertou"] for c in casos) / len(casos), 3) if casos else None}

    def cadeia_integra(self) -> bool:
        for tabela in TABELAS:
            ant = ""
            cols = [c[1] for c in self.db.execute(f"PRAGMA table_info({tabela})")][1:-2]
            for row in self.db.execute(f"SELECT {', '.join(cols)}, hash_anterior, hash FROM {tabela} ORDER BY seq"):
                linha = {c: (json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v)
                         for c, v in zip(cols, row[:-2])}
                corpo = json.dumps(linha, sort_keys=True, ensure_ascii=False, default=str)
                if row[-2] != ant or hashlib.sha256((ant + corpo).encode()).hexdigest() != row[-1]:
                    return False
                ant = row[-1]
        return True
