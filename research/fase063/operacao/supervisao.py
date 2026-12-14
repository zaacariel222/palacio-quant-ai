"""Fase 06.3 — peças de operação contínua do trabalhador de pesquisa (somente simulação).

- InstanciaUnica: trava de arquivo do sistema operacional; um segundo processo não processa nada.
- Consumo: conta requisições e bytes por dia UTC; acima do limite o download para (fail closed) e fica registrado.
- registrar_falha / alertar: falhas.jsonl e alertas.jsonl; o alerta só sai da máquina se o proprietário definir
  PALACIO_ALERTA_WEBHOOK (nada é configurado por padrão).
- log rotativo: trabalhador.log com 5 × 5 MB.
- saude(): verificação usada pelo Docker/systemd (código de saída 0 = saudável).
"""
from __future__ import annotations

import json
import logging
import os
import time
import urllib.request
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path


class InstanciaJaAtiva(RuntimeError):
    pass


class InstanciaUnica:
    def __init__(self, pasta: Path):
        self.caminho = Path(pasta) / "trabalhador.lock"
        self._f = None

    def __enter__(self):
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.caminho, "a+")
        try:
            if os.name == "nt":
                import msvcrt
                self._f.seek(0)
                msvcrt.locking(self._f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self._f.close()
            self._f = None
            raise InstanciaJaAtiva(f"outro trabalhador já está ativo ({self.caminho})") from exc
        self._f.seek(0)
        self._f.truncate()
        self._f.write(json.dumps({"pid": os.getpid(), "desde": _agora()}))
        self._f.flush()
        return self

    def __exit__(self, *exc):
        if self._f:
            try:
                if os.name == "nt":
                    import msvcrt
                    self._f.seek(0)
                    msvcrt.locking(self._f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self._f.fileno(), fcntl.LOCK_UN)
            finally:
                self._f.close()
                self._f = None


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class LimiteDeConsumo(RuntimeError):
    pass


class Consumo:
    """Contador diário persistido em consumo.json. Limites por variável de ambiente; padrão conservador."""

    def __init__(self, pasta: Path, max_requisicoes: int | None = None, max_bytes: int | None = None, relogio=time.time):
        self.caminho = Path(pasta) / "consumo.json"
        self.max_req = max_requisicoes or int(os.environ.get("PALACIO_MAX_REQUISICOES_DIA", "2000"))
        self.max_bytes = max_bytes or int(os.environ.get("PALACIO_MAX_BYTES_DIA", str(200 * 1024 * 1024)))
        self._relogio = relogio

    def _dia(self) -> str:
        return datetime.fromtimestamp(self._relogio(), timezone.utc).strftime("%Y-%m-%d")

    def estado(self) -> dict:
        try:
            d = json.loads(self.caminho.read_text("utf-8"))
        except (OSError, ValueError):
            d = {}
        dia = self._dia()
        return d if d.get("dia") == dia else {"dia": dia, "requisicoes": 0, "bytes": 0, "bloqueado": False}

    def _gravar(self, d: dict) -> None:
        tmp = self.caminho.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), "utf-8")
        os.replace(tmp, self.caminho)

    def antes(self) -> None:
        d = self.estado()
        if d["requisicoes"] >= self.max_req or d["bytes"] >= self.max_bytes:
            if not d["bloqueado"]:
                d["bloqueado"] = True
                self._gravar(d)
            raise LimiteDeConsumo(f"limite diário atingido: {d['requisicoes']} requisições, {d['bytes']} bytes")

    def depois(self, n_bytes: int) -> None:
        d = self.estado()
        d["requisicoes"] += 1
        d["bytes"] += n_bytes
        self._gravar(d)

    def baixar(self, url: str, timeout: int = 30) -> bytes:
        self.antes()
        with urllib.request.urlopen(url, timeout=timeout) as r:
            body = r.read()
        self.depois(len(body))
        return body


def _acrescentar(caminho: Path, registro: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def registrar_falha(pasta: Path, etapa: str, erro: str, **extra) -> None:
    _acrescentar(Path(pasta) / "falhas.jsonl", {"em": _agora(), "etapa": etapa, "erro": erro[:500], **extra})


def alertar(pasta: Path, mensagem: str, enviar=None) -> bool:
    """Grava o alerta; envia ao webhook do proprietário só se PALACIO_ALERTA_WEBHOOK existir. Retorna se enviou."""
    _acrescentar(Path(pasta) / "alertas.jsonl", {"em": _agora(), "alerta": mensagem})
    url = os.environ.get("PALACIO_ALERTA_WEBHOOK")
    if not url:
        return False
    try:
        if enviar:
            enviar(url, mensagem)
        else:
            req = urllib.request.Request(url, data=json.dumps({"text": f"Palácio pesquisa: {mensagem}"}).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=10).read()
        return True
    except Exception:  # noqa: BLE001 — falha do alerta não derruba o trabalhador
        return False


def log_rotativo(pasta: Path) -> logging.Logger:
    log = logging.getLogger("palacio.pesquisa")
    if not log.handlers:
        Path(pasta).mkdir(parents=True, exist_ok=True)
        h = RotatingFileHandler(Path(pasta) / "trabalhador.log", maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(h)
        log.setLevel(logging.INFO)
    return log


def saude(pasta: Path, max_idade_s: int = 7200, agora=time.time) -> tuple[bool, dict]:
    pasta = Path(pasta)
    try:
        hb = json.loads((pasta / "heartbeat.json").read_text("utf-8"))
    except (OSError, ValueError):
        return False, {"motivo": "sem batimento"}
    idade = agora() - float(hb.get("ts", 0))
    falhas_24h = 0
    try:
        limite = datetime.fromtimestamp(agora() - 86400, timezone.utc).isoformat(timespec="seconds")
        falhas_24h = sum(1 for l in (pasta / "falhas.jsonl").read_text("utf-8").splitlines() if json.loads(l)["em"] >= limite)
    except (OSError, ValueError):
        pass
    info = {"estado": hb.get("estado"), "idade_s": round(idade), "falhas_24h": falhas_24h,
            "consumo": Consumo(pasta).estado()}
    ok = hb.get("estado") in ("ok", "iniciado") and idade < max_idade_s
    if not ok:
        info["motivo"] = "batimento atrasado ou estado inválido"
    return ok, info
