"""Recuperação automática CONTROLADA (Fase 24-N). Stdlib; relógio, espera e sorteio injetáveis (testes determinísticos)."""
from __future__ import annotations

import json
import os
import random
import time
import hashlib
import tempfile
from concurrent.futures import ThreadPoolExecutor, TimeoutError as _Timeout
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


class ErroTransitorio(Exception):
    """Falha que pode passar sozinha (rede, timeout, 5xx). Só ela é repetida."""


class ErroPermanente(Exception):
    """Falha que repetir não resolve (dado inválido, 4xx, contrato violado)."""


class OperacaoNaoIdempotente(Exception):
    """Tentativa de repetir efeito externo sem chave de idempotência."""


class Esgotado(Exception):
    def __init__(self, tentativas: int, ultimo: BaseException):
        super().__init__(f"esgotadas {tentativas} tentativas: {type(ultimo).__name__}")
        self.tentativas, self.ultimo = tentativas, ultimo


def espera(tentativa: int, base_s: float, teto_s: float, jitter: float, rng: random.Random) -> float:
    """Espera exponencial com jitter 'equal' (metade fixa + metade aleatória): sempre limitada por teto_s."""
    bruta = min(teto_s, base_s * 2 ** tentativa)
    return bruta * (1 - jitter) + bruta * jitter * rng.random()


def com_timeout(fn: Callable, timeout_s: float):
    """Limita a espera pelo resultado. A função NÃO é morta (Python não mata threads): o chamador segue em frente
    e a thread termina sozinha; por isso só se usa com funções sem efeito externo irreversível."""
    ex = ThreadPoolExecutor(max_workers=1)
    fut = ex.submit(fn)
    try:
        return fut.result(timeout=timeout_s)
    except _Timeout as exc:
        raise ErroTransitorio(f"timeout após {timeout_s}s") from exc
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


def com_retentativas(fn: Callable, *, tentativas: int = 3, base_s: float = 1.0, teto_s: float = 30.0, jitter: float = 0.5,
                     timeout_s: float | None = None, dormir: Callable[[float], None] = time.sleep,
                     rng: random.Random | None = None, log: list | None = None):
    """No máximo `tentativas` execuções; só repete ErroTransitorio; ErroPermanente e demais exceções sobem na hora."""
    rng = rng or random.Random()
    ultimo: BaseException | None = None
    for n in range(max(1, tentativas)):
        try:
            return com_timeout(fn, timeout_s) if timeout_s else fn()
        except ErroTransitorio as exc:
            ultimo = exc
            pausa = espera(n, base_s, teto_s, jitter, rng) if n < tentativas - 1 else 0.0
            if log is not None:
                log.append({"tentativa": n + 1, "erro": type(exc).__name__, "espera_s": round(pausa, 3)})
            if n < tentativas - 1:
                dormir(pausa)
    raise Esgotado(max(1, tentativas), ultimo)  # type: ignore[arg-type]


@dataclass
class Disjuntor:
    """Circuit breaker: FECHADO -> ABERTO após `limite` falhas seguidas; MEIO_ABERTO após a espera, deixa passar UMA prova."""
    limite: int = 3
    base_s: float = 60.0
    teto_s: float = 3600.0
    clock: Callable[[], float] = time.time
    falhas: int = 0
    abertura: int = 0
    aberto_ate: float = 0.0
    prova_em_curso: bool = False

    @property
    def estado(self) -> str:
        if self.falhas < self.limite:
            return "FECHADO"
        return "ABERTO" if self.clock() < self.aberto_ate else "MEIO_ABERTO"

    def permite(self) -> bool:
        e = self.estado
        if e == "FECHADO":
            return True
        if e == "MEIO_ABERTO" and not self.prova_em_curso:
            self.prova_em_curso = True
            return True
        return False

    def sucesso(self) -> None:
        self.falhas, self.abertura, self.prova_em_curso = 0, 0, False

    def falha(self) -> None:
        self.prova_em_curso = False
        self.falhas += 1
        if self.falhas >= self.limite:
            self.aberto_ate = self.clock() + min(self.teto_s, self.base_s * 2 ** self.abertura)
            self.abertura += 1


class Checkpoint:
    """Estado em disco, atômico (arquivo temporário + os.replace) e verificável (SHA-256). Leitura corrompida = None, nunca exceção."""

    def __init__(self, caminho: str | Path, fsync: bool = True):
        self.caminho, self._fsync = Path(caminho), fsync      # fsync=False só em simulações aceleradas

    @staticmethod
    def _sha(corpo: str) -> str:
        return hashlib.sha256(corpo.encode("utf-8")).hexdigest()

    def salvar(self, estado: dict) -> None:
        corpo = json.dumps(estado, sort_keys=True, ensure_ascii=False, default=str)
        envelope = json.dumps({"sha256": self._sha(corpo), "estado": corpo})
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.caminho.parent, prefix=self.caminho.name, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(envelope)
                f.flush()
                if self._fsync:
                    os.fsync(f.fileno())
            if self.caminho.exists():
                os.replace(self.caminho, self.caminho.with_suffix(self.caminho.suffix + ".bak"))
            os.replace(tmp, self.caminho)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def carregar(self) -> dict | None:
        for p in (self.caminho, self.caminho.with_suffix(self.caminho.suffix + ".bak")):
            try:
                env = json.loads(p.read_text(encoding="utf-8"))
                if self._sha(env["estado"]) == env["sha256"]:
                    return json.loads(env["estado"])
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return None


@dataclass
class Idempotencia:
    """Impede processamento duplicado: cada chave (ex.: id do ciclo + agente) produz efeito no máximo uma vez, mesmo após reinício."""
    checkpoint: Checkpoint | None = None
    vistas: dict = field(default_factory=dict)
    max_chaves: int = 500            # janela: o estado em disco NÃO cresce para sempre (chaves antigas saem; só o ciclo em curso precisa ser lembrado)

    def __post_init__(self):
        if self.checkpoint:
            self.vistas = (self.checkpoint.carregar() or {}).get("vistas", {})

    def uma_vez(self, chave: str, fn: Callable):
        if chave in self.vistas:
            return self.vistas[chave]
        resultado = fn()
        self.vistas[chave] = resultado if isinstance(resultado, (str, int, float, bool, type(None))) else "feito"
        while len(self.vistas) > self.max_chaves:
            self.vistas.pop(next(iter(self.vistas)))
        if self.checkpoint:
            self.checkpoint.salvar({"vistas": self.vistas})
        return resultado


def efeito_externo(fn: Callable, *, chave: str | None, idem: Idempotencia):
    """Efeito externo (enviar, ordenar, gravar fora): exige chave de idempotência; sem ela, recusa."""
    if not chave:
        raise OperacaoNaoIdempotente("efeito externo sem chave de idempotência não é executado nem repetido")
    return idem.uma_vez(chave, fn)


def isolar(tarefas: dict[str, Callable], on_erro: Callable[[str, BaseException], None] | None = None) -> dict[str, tuple[bool, object]]:
    """Executa cada agente separadamente: a falha de um nunca derruba os outros."""
    out: dict[str, tuple[bool, object]] = {}
    for nome, fn in tarefas.items():
        try:
            out[nome] = (True, fn())
        except Exception as exc:  # noqa: BLE001
            out[nome] = (False, exc)
            if on_erro:
                on_erro(nome, exc)
    return out
