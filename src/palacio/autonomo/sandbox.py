"""Sandbox de processo (Fase 24-O): diretório temporário + subprocesso com ambiente MÍNIMO (sem chaves, sem credenciais) e timeout.

LIMITE HONESTO: isolamento de processo/arquivos e de variáveis de ambiente, não de contêiner: um código malicioso ainda poderia tentar
ler arquivos do usuário. Por isso (1) só roda código que passou pelo revisor estático e (2) a produção nunca roda aqui.
Nenhum caminho protegido entra no sandbox."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from palacio.autonomo import niveis
from palacio.autonomo.limites import Limites, executar


class CaminhoProibido(Exception):
    pass


@dataclass
class ResultadoTestes:
    passou: bool
    n_passou: int
    n_falhou: int
    falhas: tuple[str, ...]
    saida: str


def _env(raiz: Path) -> dict:
    manter = ("PATH", "SYSTEMROOT", "TEMP", "TMP", "COMSPEC", "PATHEXT")
    env = {k: v for k, v in os.environ.items() if k.upper() in manter}
    env["PYTHONPATH"] = str(raiz)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env                      # nenhuma variável com KEY/TOKEN/SECRET/ANTHROPIC é herdada


class Sandbox:
    def __init__(self, arquivos: dict[str, str], limites: Limites = Limites()):
        self.limites = limites                 # 24-P: CPU, memória e processos limitados (Job Object no Windows, rlimit no Linux)
        self.raiz = Path(tempfile.mkdtemp(prefix="sandbox24o_"))
        for caminho, conteudo in arquivos.items():
            self.escrever(caminho, conteudo)

    def _seguro(self, caminho: str) -> Path:
        p = (self.raiz / caminho).resolve()
        if self.raiz.resolve() not in p.parents and p != self.raiz.resolve():
            raise CaminhoProibido(f"fora do sandbox: {caminho}")
        if niveis.protegido(caminho):
            raise CaminhoProibido(f"caminho protegido: {caminho}")
        return p

    def escrever(self, caminho: str, conteudo: str) -> None:
        p = self._seguro(caminho)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(conteudo, encoding="utf-8", newline="\n")

    def remover(self, caminho: str) -> None:
        self._seguro(caminho).unlink(missing_ok=True)

    def ler(self) -> dict[str, str]:
        return {str(p.relative_to(self.raiz)).replace("\\", "/"): p.read_text(encoding="utf-8")
                for p in self.raiz.rglob("*") if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc")
                and ".pytest_cache" not in p.parts}

    def testes(self, timeout_s: float = 90.0) -> ResultadoTestes:
        codigo, saida, motivo = executar([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header", "-rf"],
                                         cwd=self.raiz, env=_env(self.raiz), timeout_s=timeout_s, lim=self.limites)
        if motivo == "timeout":
            return ResultadoTestes(False, 0, 1, ("TIMEOUT",), f"timeout {timeout_s}s")
        passou = int(m.group(1)) if (m := re.search(r"(\d+) passed", saida)) else 0
        falhou = int(m.group(1)) if (m := re.search(r"(\d+) failed", saida)) else 0
        erros = int(m.group(1)) if (m := re.search(r"(\d+) error", saida)) else 0
        falhas = tuple(sorted(set(re.findall(r"^FAILED (\S+)", saida, re.M) + re.findall(r"^ERROR (\S+)", saida, re.M))))
        return ResultadoTestes(codigo == 0, passou, falhou + erros, falhas, saida[-1500:])

    def avaliar(self, expressao: str, timeout_s: float = 20.0) -> str:
        """Avalia `modulo.func(args)` no sandbox e devolve repr; erro vira 'EXC:Tipo'. Usado para comparar comportamento."""
        codigo = ("import json,sys,importlib\nexpr=sys.argv[1]\nmod=expr.split('.')[0]\nglobals()[mod]=importlib.import_module(mod)\n"
                  "try:\n  print(json.dumps(repr(eval(expr))))\nexcept Exception as e:\n  print(json.dumps('EXC:'+type(e).__name__))\n")
        rc, saida, motivo = executar([sys.executable, "-c", codigo, expressao], cwd=self.raiz, env=_env(self.raiz),
                                     timeout_s=timeout_s, lim=self.limites)
        if motivo == "timeout":
            return "EXC:Timeout"
        try:
            return json.loads(saida.strip().splitlines()[-1]) if saida.strip() else "EXC:SemSaida"
        except ValueError:
            return "EXC:SaidaInvalida"

    def limpar(self) -> None:
        shutil.rmtree(self.raiz, ignore_errors=True)
