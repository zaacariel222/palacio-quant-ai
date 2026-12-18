"""Contêiner descartável para testar correções (Fase 24-P): AVALIAÇÃO DE VIABILIDADE + gerador do comando, NÃO executado aqui.

Na 24-P não foi executado (sem Docker); na 24-R é exercitado de verdade no runner Linux do GitHub Actions (`research/fase24/excelencia_24r/validar_container.py`). O módulo monta o comando
`docker run` com todas as restrições exigidas e o testa como TEXTO (sem Docker). Um dia, com Docker e a imagem já presente, `testes()`
o executa; sem Docker, levanta `ConteinerIndisponivel` e o chamador usa o sandbox de processo com limites (sandbox.py + limites.py).

Restrições do comando: sem rede; sistema de arquivos raiz somente leitura; todas as capacidades removidas; sem novos privilégios;
usuário sem privilégio; CPU, memória e número de processos limitados; só a pasta de trabalho temporária é montada; NENHUMA variável de
ambiente do hospedeiro é repassada; remoção automática ao terminar."""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from palacio.autonomo import niveis

IMAGEM_PADRAO = "palacio-sandbox:24r"   # construída de infra/sandbox/Dockerfile (python:3.12-slim + pytest); só é usada se já existir localmente


class ConteinerIndisponivel(Exception):
    pass


@dataclass(frozen=True)
class PoliticaConteiner:
    imagem: str = IMAGEM_PADRAO
    cpus: float = 0.5
    memoria_mb: int = 256
    processos: int = 64
    tempo_s: int = 120
    tmpfs_mb: int = 64


def disponivel() -> bool:
    return shutil.which("docker") is not None


def argv_restrito(pasta_trabalho: str | Path, pol: PoliticaConteiner = PoliticaConteiner()) -> list[str]:
    """Tudo do `docker run` até a imagem inclusive; o comando a executar é acrescentado depois."""
    pasta = Path(pasta_trabalho).resolve()
    if niveis.protegido(str(pasta)):
        raise niveis.Negado(f"pasta de trabalho protegida: {pasta}")
    return ["docker", "run", "--rm", "--pull", "never", "--network", "none", "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--user", "65534:65534", "--cpus", str(pol.cpus), "--memory", f"{pol.memoria_mb}m",
            "--memory-swap", f"{pol.memoria_mb}m", "--pids-limit", str(pol.processos), "--tmpfs", f"/tmp:rw,size={pol.tmpfs_mb}m",
            "-v", f"{pasta}:/work:rw", "-w", "/work", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONPATH=/work", pol.imagem]


def comando(pasta_trabalho: str | Path, pol: PoliticaConteiner = PoliticaConteiner()) -> list[str]:
    return [*argv_restrito(pasta_trabalho, pol), "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header", "-rf"]


def testes(pasta_trabalho: str | Path, pol: PoliticaConteiner = PoliticaConteiner()):
    if not disponivel():
        raise ConteinerIndisponivel("Docker não encontrado neste ambiente: usar o sandbox de processo com limites")
    import subprocess
    return subprocess.run(comando(pasta_trabalho, pol), capture_output=True, text=True, timeout=pol.tempo_s + 30)
