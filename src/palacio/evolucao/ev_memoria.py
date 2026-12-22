"""Memória episódica individual dos 24 agentes (M9 missão 1). SQLite só de acréscimo, hash encadeado por agente, gravação atômica.

Garantia temporal ESTRUTURAL: não existe nenhum método de leitura sem instante. Toda leitura passa por `VisaoTemporal` (imutável, criada com
um instante) e o SQL sempre filtra `em < instante`. Cada fato (decisão, resultado, avaliação, hipótese, validação) é um evento com o
instante em que passou a ser CONHECIDO; num replay, o resultado de uma decisão passada só aparece depois do instante em que foi observado.
Limite honesto: o conteúdo livre de `contexto` é responsabilidade de quem registra (aqui só se exige `dados_ate` <= `decidido_em`).
A semelhança é lexical (reuso de coletivo.memoria.semelhanca), não semântica.

Pontos de extensão (não implementados aqui): novos tipos de evento entram em `_dobrar`; novos níveis de memória (operacional, semântica,
segurança) devem ser outras classes que reutilizam `instante`/`VisaoTemporal`; quarentena = novo tipo de evento que `_dobrar` trata.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from palacio.coletivo.fichas import FICHAS
from palacio.coletivo.memoria import _SEGREDO, semelhanca

AGENTES = tuple(sorted(FICHAS))
ESTADOS_HIPOTESE = ("candidata", "rejeitada", "expirada")          # "validada" só por marcar_validada (revisor independente)
QUALIDADES = ("boa", "regular", "ruim", "indeterminada")
CABECALHO = "Episódios anteriores relevantes (são experiência passada, não dado atual; o enunciado prevalece):\n"
_TABELA = ("CREATE TABLE IF NOT EXISTS eventos(seq INTEGER PRIMARY KEY AUTOINCREMENT, agente TEXT NOT NULL, id_exp TEXT NOT NULL, tipo TEXT NOT NULL, "
           "em TEXT NOT NULL, regime TEXT, tipo_tarefa TEXT, payload TEXT NOT NULL, anterior TEXT NOT NULL, hash TEXT NOT NULL)")


def instante(s) -> str:
    """Normaliza para UTC com microssegundos; recusa texto inválido e instante sem fuso (ambíguo)."""
    if isinstance(s, datetime):
        d = s
    else:
        if not isinstance(s, str):
            raise TypeError("instante deve ser texto ISO-8601 com fuso")
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError as e:
            raise ValueError(f"instante inválido: {s!r}") from e
    if d.tzinfo is None:
        raise ValueError("instante sem fuso horário é recusado")
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def tokens(txt: str) -> int:
    return max(1, -(-len(txt) // 4))


def _hash(anterior: str, corpo: dict) -> str:
    return hashlib.sha256((anterior + json.dumps(corpo, ensure_ascii=False, sort_keys=True)).encode()).hexdigest()


class MemoriaEpisodica:
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(self.caminho), timeout=30, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute(_TABELA)
        self._db.execute("CREATE INDEX IF NOT EXISTS ix_ag_em ON eventos(agente, em)")
        self._db.execute("CREATE INDEX IF NOT EXISTS ix_ag_reg ON eventos(agente, tipo, regime, tipo_tarefa, em)")
        for op in ("UPDATE", "DELETE"):
            self._db.execute(f"CREATE TRIGGER IF NOT EXISTS eventos_{op.lower()} BEFORE {op} ON eventos BEGIN SELECT RAISE(ABORT, 'memoria so de acrescimo'); END")

    # ---------------- escrita ----------------
    def _anexar(self, agente, id_exp, tipo, em, payload, regime=None, tipo_tarefa=None):
        if agente not in AGENTES:
            raise ValueError(f"agente desconhecido: {agente}")
        texto = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        if _SEGREDO.search(texto):
            raise ValueError("conteúdo com aparência de credencial: não armazenado")
        corpo = {"agente": agente, "id_exp": id_exp, "tipo": tipo, "em": em, "payload": payload}
        self._db.execute("BEGIN IMMEDIATE")                                  # leitura da cadeia + escrita na mesma transação (atômica)
        try:
            ant = self._db.execute("SELECT hash FROM eventos WHERE agente=? ORDER BY seq DESC LIMIT 1", (agente,)).fetchone()
            ant = ant[0] if ant else ""
            self._db.execute("INSERT INTO eventos(agente,id_exp,tipo,em,regime,tipo_tarefa,payload,anterior,hash) VALUES(?,?,?,?,?,?,?,?,?)",
                             (agente, id_exp, tipo, em, regime, tipo_tarefa, texto, ant, _hash(ant, corpo)))
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            raise

    def _decisao(self, id_exp, agente) -> dict:
        r = self._db.execute("SELECT em, payload FROM eventos WHERE agente=? AND id_exp=? AND tipo='decisao'", (agente, id_exp)).fetchone()
        if r is None:
            raise KeyError(f"decisão {id_exp} do agente {agente} não existe")
        return {"em": r["em"], **json.loads(r["payload"])}

    def registrar_decisao(self, *, id, agente, versao_agente, decidido_em, dados_ate, regime, tipo_tarefa, contexto, decisao, confianca, evidencias):
        em, ate = instante(decidido_em), instante(dados_ate)
        if ate > em:
            raise ValueError("dados_ate no futuro em relação à decisão: informação futura não pode compor o contexto")
        if confianca is not None and not 0 <= confianca <= 1:
            raise ValueError("confiança fora de [0,1]")
        if agente in AGENTES and self._db.execute("SELECT 1 FROM eventos WHERE agente=? AND id_exp=? AND tipo='decisao'", (agente, id)).fetchone():
            raise ValueError(f"experiência {id} já registrada")
        self._anexar(agente, id, "decisao", em, {"versao_agente": versao_agente, "dados_ate": ate, "regime": regime, "tipo_tarefa": tipo_tarefa, "contexto": contexto,
                                                 "decisao": decisao, "confianca": confianca, "evidencias": list(evidencias)}, regime, tipo_tarefa)

    def _posterior(self, id, agente, em, tipo, payload):
        d = self._decisao(id, agente)
        em = instante(em)
        if em < d["em"]:
            raise ValueError("evento anterior à decisão que descreve")
        self._anexar(agente, id, tipo, em, payload)

    def registrar_resultado(self, id, agente, observado_em, resultado):
        self._posterior(id, agente, observado_em, "resultado", {"resultado": resultado})

    def registrar_avaliacao(self, id, agente, avaliado_em, qualidade, possivel_erro):
        if qualidade not in QUALIDADES:
            raise ValueError(f"qualidade deve ser uma de {QUALIDADES}")
        self._posterior(id, agente, avaliado_em, "avaliacao", {"qualidade": qualidade, "possivel_erro": possivel_erro})

    def registrar_hipotese(self, id, agente, em, hipotese, estado="candidata"):
        if estado not in ESTADOS_HIPOTESE:
            raise ValueError(f"estado {estado!r} não permitido aqui; válidos: {ESTADOS_HIPOTESE} (validada só via marcar_validada)")
        self._posterior(id, agente, em, "hipotese", {"hipotese_melhoria": hipotese, "estado_validacao": estado})

    def marcar_validada(self, id, agente, em, revisor, evidencia_id):
        if not revisor or revisor == agente:
            raise PermissionError("a validação exige revisor diferente do agente")
        if not evidencia_id:
            raise ValueError("validação sem evidência")
        ult = self._db.execute("SELECT payload FROM eventos WHERE agente=? AND id_exp=? AND tipo='hipotese' ORDER BY seq DESC LIMIT 1", (agente, id)).fetchone()
        if ult is None or json.loads(ult["payload"])["estado_validacao"] != "candidata":
            raise PermissionError("só uma hipótese candidata pode ser validada")
        self._posterior(id, agente, em, "validacao", {"estado_validacao": "validada", "revisor": revisor, "evidencia_id": evidencia_id})

    # ---------------- integridade ----------------
    def integra(self) -> bool:
        for (ag,) in self._db.execute("SELECT DISTINCT agente FROM eventos").fetchall():
            ant = ""
            for r in self._db.execute("SELECT * FROM eventos WHERE agente=? ORDER BY seq", (ag,)).fetchall():
                corpo = {"agente": r["agente"], "id_exp": r["id_exp"], "tipo": r["tipo"], "em": r["em"], "payload": json.loads(r["payload"])}
                if r["anterior"] != ant or _hash(ant, corpo) != r["hash"]:
                    return False
                ant = r["hash"]
        return True

    def contagem(self) -> int:
        return self._db.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]

    def fechar(self):
        self._db.close()

    # ---------------- leitura: SÓ por visão temporal ----------------
    def visao(self, em) -> "VisaoTemporal":
        return VisaoTemporal(self, instante(em))


def _dobrar(eventos: list[dict]) -> dict:
    e = {"resultado": None, "qualidade": None, "possivel_erro": None, "hipotese_melhoria": None, "estado_validacao": None, "revisor": None}
    for ev in eventos:
        p = ev["payload"]
        if ev["tipo"] == "decisao":
            e.update({"id": ev["id_exp"], "agente": ev["agente"], "decidido_em": ev["em"], "versao_agente": p["versao_agente"], "contexto": p["contexto"], "regime": p["regime"],
                      "tipo_tarefa": p["tipo_tarefa"], "decisao": p["decisao"], "confianca": p["confianca"], "evidencias": p["evidencias"]})
        elif ev["tipo"] == "resultado":
            e["resultado"] = p["resultado"]
        elif ev["tipo"] == "avaliacao":
            e["qualidade"], e["possivel_erro"] = p["qualidade"], p["possivel_erro"]
        elif ev["tipo"] == "hipotese":
            e["hipotese_melhoria"], e["estado_validacao"] = p["hipotese_melhoria"], p["estado_validacao"]
        elif ev["tipo"] == "validacao":
            e["estado_validacao"], e["revisor"] = "validada", p["revisor"]
    return e


@dataclass(frozen=True)
class VisaoTemporal:
    """Tudo o que um agente pode ler da memória num replay: somente eventos estritamente anteriores a `instante`."""
    memoria: MemoriaEpisodica = field(repr=False)
    instante: str
    ultima_consulta: dict = field(default_factory=dict, compare=False)

    def _eventos(self, agente, ids):
        out = {i: [] for i in ids}
        for i in range(0, len(ids), 200):
            lote = ids[i:i + 200]
            q = f"SELECT * FROM eventos WHERE agente=? AND em<? AND id_exp IN ({','.join('?' * len(lote))}) ORDER BY seq"
            for r in self.memoria._db.execute(q, (agente, self.instante, *lote)).fetchall():
                out[r["id_exp"]].append({**dict(r), "payload": json.loads(r["payload"])})
                self.ultima_consulta["linhas_lidas"] = self.ultima_consulta.get("linhas_lidas", 0) + 1
        return out

    def obter(self, id, agente) -> dict:
        self.ultima_consulta.clear()
        ev = self._eventos(agente, [id])[id]
        if not any(x["tipo"] == "decisao" for x in ev):
            raise KeyError(id)
        return _dobrar(ev)

    def recuperar(self, agente, consulta: dict, k=3, orcamento_tokens=400, max_candidatos=200) -> list[dict]:
        """Top-k por regime (0,4) + tipo de tarefa (0,3) + semelhança lexical do texto (0,3), dentro do orçamento de tokens."""
        self.ultima_consulta.clear()
        reg, tipo, texto = consulta.get("regime"), consulta.get("tipo_tarefa"), consulta.get("texto", "")
        db = self.memoria._db
        cand = [r["id_exp"] for r in db.execute("SELECT id_exp FROM eventos WHERE agente=? AND tipo='decisao' AND em<? AND (regime=? OR tipo_tarefa=?) ORDER BY em DESC LIMIT ?",
                                                (agente, self.instante, reg, tipo, max_candidatos)).fetchall()]
        self.ultima_consulta["linhas_lidas"] = len(cand)
        if len(cand) < k:                                                       # poucos casos do mesmo contexto: completa com os mais recentes
            extra = [r["id_exp"] for r in db.execute("SELECT id_exp FROM eventos WHERE agente=? AND tipo='decisao' AND em<? ORDER BY em DESC LIMIT ?", (agente, self.instante, 50)).fetchall()]
            cand += [i for i in extra if i not in cand]
        eps = [_dobrar(ev) for ev in self._eventos(agente, cand).values() if ev]
        pont = []
        for e in eps:
            if "id" not in e:
                continue
            s = 0.4 * (e["regime"] == reg) + 0.3 * (e["tipo_tarefa"] == tipo) + 0.3 * semelhanca(texto, e["contexto"])
            pont.append((s, e["decidido_em"], e))
        pont.sort(key=lambda x: (x[0], x[1]), reverse=True)
        saida, gasto = [], 0
        for s, _, e in pont:
            if len(saida) >= k:
                break
            linha = self._linha(e)
            t = tokens(linha)
            if gasto + t > orcamento_tokens:
                continue
            gasto += t
            saida.append({**e, "pontuacao": round(s, 3), "tokens": t, "linha": linha})
        return saida

    @staticmethod
    def _linha(e: dict) -> str:
        p = [f"{e['decidido_em'][:10]}", f"regime={e['regime']}", f"tarefa={e['tipo_tarefa']}", f"decisão={e['decisao']}", f"confiança={e['confianca']}"]
        if e["resultado"] is not None:
            p.append(f"resultado={e['resultado']}")
        if e["qualidade"] is not None:
            p.append(f"qualidade={e['qualidade']}")
        if e["possivel_erro"]:
            p.append(f"erro={e['possivel_erro']}")
        if e["estado_validacao"] == "validada":                                  # hipótese só vai ao prompt depois de validada por revisor independente
            p.append(f"lição validada={e['hipotese_melhoria']}")
        return "- " + "; ".join(p)

    def prompt_lembretes(self, agente, consulta, k=3, orcamento_tokens=400) -> str:
        r = self.recuperar(agente, consulta, k=k, orcamento_tokens=orcamento_tokens)
        return CABECALHO + "\n".join(x["linha"] for x in r) if r else ""
