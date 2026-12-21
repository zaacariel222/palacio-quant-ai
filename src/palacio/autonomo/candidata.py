"""Registro de CORREÇÃO CANDIDATA e rollback preparado (passos 8 e 9 do fluxo do engenheiro autônomo). Aditivo: não altera
engenheiro.py, revisor.py, niveis.py nem sandbox.py, e nada daqui é importado pelo código oficial.

O que faz: guarda, de forma SÓ DE ACRÉSCIMO (SQLite com gatilhos), a candidata aprovada ou rejeitada pelo revisor independente,
com diff, hashes antes/depois e um plano de rollback verificável. NÃO aplica nada: não existe função que escreva fora do sandbox,
altere produção, credencial, estratégia, limite de risco ou permissão. A liberação exige assinatura HUMANA vinculada à candidata.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import posixpath
import sqlite3
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

from palacio.autonomo import niveis
from palacio.autonomo.engenheiro import Engenheiro, Proposta
from palacio.autonomo.revisor import EntradasRevisor, Veredito, revisar

# Lacuna encontrada em niveis.PROTEGIDOS (não cobre exchange, service, contas, auth, infra, CI, pipeline, estratégias...).
# Fica aqui, em lista própria, porque niveis.py é protegido e esta fase é aditiva. Conservador: falso positivo recusa, nunca libera.
PROTEGIDOS_ADICIONAIS = (
    "palacio/exchange", "palacio/service.py", "palacio/contas.py", "palacio/auth.py", "palacio/backup_contas.py",
    "palacio/orchestrator/", "palacio/protecao_", "palacio/nucleo", "palacio/quant", "palacio/backtest",
    "palacio/sombra", "palacio/autonomo/", "palacio/resiliencia/segredos", "palacio/store.py", "palacio/db.py",
    "palacio/telegram_bot.py", "palacio/api/", "infra/", ".github/", "pyproject", "requirements", "dockerfile",
    "docker-compose", "palacio/agents/", ".ssh", "id_rsa", "token", "apikey", "api_key", "password", "senha",
)
SHA = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()


def normalizar(caminho: str) -> str | None:
    """Caminho relativo normalizado em minúsculas; None se absoluto ou se escapa da raiz (../)."""
    c = caminho.replace("\\", "/").strip()
    if c.startswith("/") or (len(c) > 1 and c[1] == ":"):
        return None
    n = posixpath.normpath(c).lower()
    return None if n == ".." or n.startswith("../") else n


def caminho_protegido(caminho: str) -> bool:
    n = normalizar(caminho)
    if n is None:
        return True                                          # fora da raiz = proibido (falha fechada)
    return niveis.protegido(caminho) or niveis.protegido(n) or any(p in n for p in PROTEGIDOS_ADICIONAIS)


@dataclass
class Rollback:
    """Plano de reversão PURO (devolve o novo estado; nunca escreve em disco)."""
    originais: dict[str, str | None]          # None = o arquivo não existia (reverter = apagar)
    sha_antes: dict[str, str | None]
    sha_depois: dict[str, str]
    novos: dict[str, str] = field(default_factory=dict)

    def pode_reverter(self, atual: dict[str, str]) -> tuple[bool, list[str]]:
        """Só reverte com segurança se o conteúdo atual ainda é o da candidata (ninguém mexeu depois)."""
        divergentes = [a for a, h in self.sha_depois.items() if SHA(atual.get(a, "")) != h or a not in atual]
        return not divergentes, divergentes

    def reverter(self, atual: dict[str, str]) -> dict[str, str]:
        ok, div = self.pode_reverter(atual)
        if not ok:
            raise ValueError(f"rollback recusado: arquivos mudaram depois da candidata: {div}")
        novo = dict(atual)
        for arq, original in self.originais.items():
            if original is None:
                novo.pop(arq, None)
            else:
                novo[arq] = original
        return novo

    def diff_inverso(self) -> str:
        out = []
        for arq in sorted(self.originais):
            a, b = self.novos.get(arq, ""), self.originais[arq] or ""
            out += list(difflib.unified_diff(a.splitlines(), b.splitlines(), f"a/{arq}", f"b/{arq}", lineterm=""))
        return "\n".join(out)


@dataclass
class Candidata:
    id: str
    erro_sanitizado: str
    componentes: list[str]
    diff: str
    arquivos: list[str]
    testes_reproducao: list[str]
    antes: dict
    depois: dict
    veredito: dict
    revisor: str
    autor: str
    rollback: Rollback
    estado: str                                # CANDIDATA_REGISTRADA | REJEITADA_REGISTRADA (nunca "aplicada")
    criado_em: float
    aplicada: bool = False                     # sempre False: este pacote não aplica nada


def construir(p: Proposta, v: Veredito, revisor_id: str, agora: float) -> Candidata:
    novos = dict(p.correcao.arquivos)
    rb = Rollback(originais={a: (p.original.get(a)) for a in novos}, sha_antes={a: (SHA(p.original[a]) if a in p.original else None) for a in novos},
                  sha_depois={a: SHA(c) for a, c in novos.items()}, novos=novos)
    ident = SHA(json.dumps([p.diff, p.erro_sanitizado, sorted(rb.sha_depois.items())], sort_keys=True))[:16]
    return Candidata(ident, p.erro_sanitizado, list(p.componentes), p.diff, sorted(novos), sorted(p.teste_reproducao),
                     {"passou": p.antes.passou, "n_passou": p.antes.n_passou, "n_falhou": p.antes.n_falhou},
                     {"passou": p.depois.passou, "n_passou": p.depois.n_passou, "n_falhou": p.depois.n_falhou},
                     {"aprovada": v.aprovada, "estado": v.estado, "motivo": v.motivo, "criterios": {k: list(x) for k, x in v.criterios.items()}, "prova": v.prova},
                     revisor_id, p.autor, rb, "CANDIDATA_REGISTRADA" if v.aprovada else "REJEITADA_REGISTRADA", agora)


class RegistroCandidatas:
    """Só de acréscimo (UPDATE/DELETE bloqueados). `registrar` recusa caminho protegido e revisor igual ao autor."""

    def __init__(self, caminho: str | Path = ":memory:", clock: Callable[[], float] = time.time):
        self.db, self._clock = sqlite3.connect(str(caminho), check_same_thread=False), clock
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS candidatas(id TEXT PRIMARY KEY, criado_em REAL, estado TEXT, payload TEXT);
        CREATE TABLE IF NOT EXISTS eventos(n INTEGER PRIMARY KEY AUTOINCREMENT, candidata_id TEXT, em REAL, evento TEXT, detalhe TEXT);
        CREATE TRIGGER IF NOT EXISTS c_sem_update BEFORE UPDATE ON candidatas BEGIN SELECT RAISE(ABORT,'candidatas só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS c_sem_delete BEFORE DELETE ON candidatas BEGIN SELECT RAISE(ABORT,'candidatas só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS e_sem_update BEFORE UPDATE ON eventos BEGIN SELECT RAISE(ABORT,'eventos só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS e_sem_delete BEFORE DELETE ON eventos BEGIN SELECT RAISE(ABORT,'eventos só acrescentam'); END;
        """)
        self.db.commit()

    def _evento(self, cid: str, evento: str, detalhe: str = "") -> None:
        self.db.execute("INSERT INTO eventos(candidata_id,em,evento,detalhe) VALUES(?,?,?,?)", (cid, self._clock(), evento, detalhe[:500]))
        self.db.commit()

    def registrar(self, p: Proposta, v: Veredito, revisor_id: str) -> Candidata | str:
        proibidos = [a for a in p.correcao.arquivos if caminho_protegido(a)]
        if proibidos:
            self._evento("-", "recusada_caminho_protegido", ", ".join(proibidos))
            return f"RECUSADO: caminho protegido ({', '.join(proibidos)}); nenhuma candidata registrada"
        if not (revisor_id or "").strip() or " ".join(revisor_id.split()).casefold() == " ".join(p.autor.split()).casefold():
            self._evento("-", "recusada_sem_revisor_independente", revisor_id)
            return "RECUSADO: o revisor precisa ser diferente do autor"
        c = construir(p, v, revisor_id, self._clock())
        try:
            self.db.execute("INSERT INTO candidatas(id,criado_em,estado,payload) VALUES(?,?,?,?)",
                            (c.id, c.criado_em, c.estado, json.dumps(asdict(c), ensure_ascii=False)))
            self.db.commit()
        except sqlite3.IntegrityError:
            return self.obter(c.id)                          # mesma candidata de novo: idempotente
        self._evento(c.id, "registrada", c.estado)
        return c

    def obter(self, cid: str) -> Candidata | None:
        r = self.db.execute("SELECT payload FROM candidatas WHERE id=?", (cid,)).fetchone()
        if not r:
            return None
        d = json.loads(r[0])
        d["rollback"] = Rollback(**d["rollback"])
        return Candidata(**d)

    def eventos(self, cid: str) -> list[str]:
        return [e for (e,) in self.db.execute("SELECT evento FROM eventos WHERE candidata_id=? ORDER BY n", (cid,))]

    def verificar_rollback(self, cid: str, estado_atual: dict[str, str]) -> bool:
        """Confere (sem escrever em lugar nenhum) que o plano restauraria os originais; registra o resultado."""
        c = self.obter(cid)
        if c is None:
            return False
        try:
            restaurado = c.rollback.reverter(estado_atual)
        except ValueError as exc:
            self._evento(cid, "rollback_nao_verificado", str(exc))
            return False
        ok = all((restaurado.get(a) == o) if o is not None else (a not in restaurado) for a, o in c.rollback.originais.items())
        self._evento(cid, "rollback_verificado" if ok else "rollback_nao_verificado")
        return ok

    def alvo_de_aprovacao(self, cid: str) -> str:
        c = self.obter(cid)
        return f"candidata:{cid}:{SHA(c.diff)[:12]}" if c else ""

    def autorizar(self, cid: str, aprovacao: niveis.Aprovacao | None, segredo_humano: bytes | None, parada=None) -> str:
        """Registra a autorização humana (assinatura VINCULADA a esta candidata e ao diff dela). Não faz deploy.
        Corrige o achado de revisor.liberar_para_producao, cuja aprovação usa alvo fixo 'proposta' (vale para qualquer uma)."""
        c = self.obter(cid)
        if c is None or c.estado != "CANDIDATA_REGISTRADA":
            raise niveis.Negado("só candidata aprovada pelo revisor independente pode ser liberada")
        niveis.autorizar("aplicar_correcao_em_producao", self.alvo_de_aprovacao(cid), aprovacao=aprovacao,
                         segredo_humano=segredo_humano, parada=parada)
        self._evento(cid, "autorizada_pelo_fundador", "aplicar manualmente conforme plano; este sistema não faz deploy")
        return "AUTORIZADA_PELO_FUNDADOR: aplicar manualmente; rollback preparado e verificável"


def ciclo_completo(engenheiro: Engenheiro, registro: RegistroCandidatas, arquivos: dict[str, str], erro: str,
                   casos_dourados: tuple[str, ...] = (), revisor_id: str = "revisor_independente",
                   entradas: EntradasRevisor | None = None) -> Candidata | str:
    """Passos 3 a 9 em sequência (o passo 1-2 é do detector/diagnosticar): reproduz, propõe, testa, revisa de forma independente,
    registra a candidata e deixa o rollback pronto. Qualquer recusa devolve texto; nada é aplicado."""
    proposta = engenheiro.investigar(arquivos, erro, casos_dourados)
    if isinstance(proposta, str):
        registro._evento("-", "investigacao_encerrada", proposta[:200])
        return proposta
    return registro.registrar(proposta, revisar(proposta, revisor_id, entradas), revisor_id)
