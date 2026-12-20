"""Memória de incidentes (código oficial, usado pelo vigia do trabalhador; nasceu na Fase 24-O): SQLite SÓ DE ACRÉSCIMO (UPDATE/DELETE bloqueados por gatilho) — incidentes malsucedidos ficam preservados.

Um incidente nasce uma vez; cada tentativa de recuperação é uma linha nova. 'Resolvido' é derivado (existe tentativa 'ok' validada).
`falhou_antes` impede repetir um procedimento que já falhou nas mesmas condições (assinatura = agente + causa) na mesma versão do código."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Callable


class MemoriaIncidentes:
    def __init__(self, caminho: str | Path = ":memory:", clock: Callable[[], float] = time.time):
        self.db, self._clock = sqlite3.connect(str(caminho), check_same_thread=False), clock
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS incidentes(id INTEGER PRIMARY KEY AUTOINCREMENT, aberto_em REAL, agente TEXT, sintomas TEXT,
            causa TEXT, severidade TEXT, assinatura TEXT, versao_codigo TEXT, teste_regressao TEXT);
        CREATE TABLE IF NOT EXISTS tentativas(id INTEGER PRIMARY KEY AUTOINCREMENT, incidente_id INTEGER, em REAL, procedimento TEXT,
            resultado TEXT, duracao_s REAL, detalhe TEXT, assinatura TEXT, versao_codigo TEXT);
        CREATE TRIGGER IF NOT EXISTS inc_sem_update BEFORE UPDATE ON incidentes BEGIN SELECT RAISE(ABORT,'incidentes só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS inc_sem_delete BEFORE DELETE ON incidentes BEGIN SELECT RAISE(ABORT,'incidentes só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS tent_sem_update BEFORE UPDATE ON tentativas BEGIN SELECT RAISE(ABORT,'tentativas só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS tent_sem_delete BEFORE DELETE ON tentativas BEGIN SELECT RAISE(ABORT,'tentativas só acrescentam'); END;
        """)
        self.db.commit()

    @staticmethod
    def assinatura(agente: str, causa: str) -> str:
        return f"{agente}|{causa}"

    def abrir(self, agente: str, sintomas: str, causa: str, severidade: str, versao_codigo: str, teste_regressao: str = "") -> int:
        cur = self.db.execute("INSERT INTO incidentes(aberto_em,agente,sintomas,causa,severidade,assinatura,versao_codigo,teste_regressao)"
                              " VALUES(?,?,?,?,?,?,?,?)", (self._clock(), agente, sintomas[:300], causa, severidade,
                                                            self.assinatura(agente, causa), versao_codigo, teste_regressao))
        self.db.commit()
        return cur.lastrowid

    def tentativa(self, incidente_id: int, procedimento: str, resultado: str, duracao_s: float, detalhe: str = "") -> None:
        """resultado: ok | falhou | revertido | recusado"""
        row = self.db.execute("SELECT assinatura, versao_codigo FROM incidentes WHERE id=?", (incidente_id,)).fetchone()
        self.db.execute("INSERT INTO tentativas(incidente_id,em,procedimento,resultado,duracao_s,detalhe,assinatura,versao_codigo)"
                        " VALUES(?,?,?,?,?,?,?,?)", (incidente_id, self._clock(), procedimento, resultado, duracao_s, detalhe[:300], *row))
        self.db.commit()

    def falhou_antes(self, assinatura: str, procedimento: str, versao_codigo: str, limite: int = 2) -> bool:
        n = self.db.execute("SELECT COUNT(*) FROM tentativas WHERE assinatura=? AND procedimento=? AND versao_codigo=? "
                            "AND resultado IN ('falhou','revertido')", (assinatura, procedimento, versao_codigo)).fetchone()[0]
        return n >= limite

    def recorrencia(self, assinatura: str) -> int:
        return self.db.execute("SELECT COUNT(*) FROM incidentes WHERE assinatura=?", (assinatura,)).fetchone()[0]

    def resolvido(self, incidente_id: int) -> bool:
        return self.db.execute("SELECT COUNT(*) FROM tentativas WHERE incidente_id=? AND resultado='ok'", (incidente_id,)).fetchone()[0] > 0

    def resumo(self) -> dict:
        ids = [r[0] for r in self.db.execute("SELECT id FROM incidentes")]
        res = sum(self.resolvido(i) for i in ids)
        rec = self.db.execute("SELECT COUNT(*) FROM (SELECT assinatura FROM incidentes GROUP BY assinatura HAVING COUNT(*)>1)").fetchone()[0]
        tempos = [r[0] for r in self.db.execute("SELECT SUM(duracao_s) FROM tentativas GROUP BY incidente_id")]
        return {"incidentes": len(ids), "resolvidos": res, "nao_resolvidos": len(ids) - res, "assinaturas_recorrentes": rec,
                "tempo_total_medio_s": (sum(tempos) / len(tempos)) if tempos else None}


def resumo_incidentes(caminho: Path, limite: int = 20) -> dict | None:
    """Leitura para o painel. None = nenhum registro neste servidor (não quer dizer que não houve falha)."""
    import sqlite3
    if not Path(caminho).is_file():
        return None
    db = sqlite3.connect(f"file:{Path(caminho).as_posix()}?mode=ro", uri=True)
    try:
        linhas = db.execute(
            "SELECT i.aberto_em, i.agente, i.causa, i.severidade, "
            "(SELECT COUNT(*) FROM tentativas t WHERE t.incidente_id=i.id AND t.procedimento NOT IN ('-','detectar','escalar','observar') AND t.resultado<>'recusado'), "
            "(SELECT COUNT(*) FROM tentativas t WHERE t.incidente_id=i.id AND t.resultado='ok' AND t.procedimento<>'reiniciar_processo'), "
            "(SELECT COUNT(*) FROM tentativas t WHERE t.incidente_id=i.id AND t.resultado='ok' AND t.procedimento='reiniciar_processo') "
            "FROM incidentes i ORDER BY i.id DESC LIMIT ?", (limite,)).fetchall()
    finally:
        db.close()
    itens = [{"em": em, "componente": ag, "causa": causa, "gravidade": grav, "tentativas": n,
              # reiniciar não prova que voltou: só a validação posterior conta como resolvido
              "situacao": "resolvido" if ok else "reiniciado, sem confirmação" if re else "pendente"}
             for em, ag, causa, grav, n, ok, re in linhas]
    return {"itens": itens, "pendentes": sum(i["situacao"] == "pendente" for i in itens)}
