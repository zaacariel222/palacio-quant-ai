"""Trava de escritor único (24-Q): dois processos no mesmo diretório duplicavam reuniões (medido: 4 duplicatas em 6 ciclos).
Usa bloqueio de arquivo do sistema operacional: o próprio SO o libera se o processo morrer (sem trava 'velha' para limpar)."""
from __future__ import annotations

import os
from pathlib import Path


class OutroEscritorAtivo(RuntimeError):
    pass


_DESTE_PROCESSO: dict[str, "TravaEscritor"] = {}      # reinício simulado dentro do mesmo processo (testes) assume a trava da instância anterior


class TravaEscritor:
    def __init__(self, caminho: Path):
        self.caminho, self._fd = Path(caminho), None

    def adquirir(self) -> "TravaEscritor":
        anterior = _DESTE_PROCESSO.pop(str(self.caminho.resolve()), None)
        if anterior is not None:          # a instância anterior é do MESMO processo: considerada encerrada (o que importa é outro processo)
            anterior.liberar()
        fd = os.open(str(self.caminho), os.O_RDWR | os.O_CREAT, 0o600)
        try:
            if os.name == "nt":
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            os.close(fd)
            raise OutroEscritorAtivo(f"outro processo já opera {self.caminho.parent}") from exc
        self._fd = fd
        _DESTE_PROCESSO[str(self.caminho.resolve())] = self
        return self

    def liberar(self) -> None:
        if self._fd is None:
            return
        try:
            if os.name == "nt":
                import msvcrt
                os.lseek(self._fd, 0, os.SEEK_SET)
                msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
        finally:
            os.close(self._fd)
            self._fd = None
