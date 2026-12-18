"""Monitoramento de recursos e critérios de parada automática. Limites duros (CPU/memória/processos/rede) são do contêiner (--cpus, --memory,
--pids-limit, --network none; provados no Linux em 24-R); aqui ficam os limites MOLES que desligam o modo sombra antes que o duro seja tocado."""
import os
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LimitesSombra:
    memoria_mb: float = 512.0               # teto absoluto; linha de base MEDIDA do processo no laboratório ≈ 255 MB (Python + dependências)
    crescimento_mb: float = 64.0            # vazamento: aumento sobre a 1ª amostra do processo
    armazenamento_mb: float = 500.0
    disco_livre_min_mb: float = 2048.0
    carga_max: float = 1.9                  # carga média de 1 min do hospedeiro (não se aplica onde não existe: Windows)
    ciclo_lento_s: float = 5.0
    ciclos_lentos_seguidos: int = 3
    erros_seguidos: int = 3
    dados_atrasados_h: float = 3.0


def rss_mb() -> float:
    if sys.platform.startswith("linux"):
        for linha in Path("/proc/self/status").read_text().splitlines():
            if linha.startswith("VmRSS:"):
                return int(linha.split()[1]) / 1024
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        if ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
            return c.WorkingSetSize / 1048576
    return float("nan")


def pasta_mb(pasta: Path) -> float:
    return sum(f.stat().st_size for f in Path(pasta).rglob("*") if f.is_file()) / 1048576


class Monitor:
    def __init__(self, pasta: Path, lim: LimitesSombra = LimitesSombra(), relogio=time.monotonic):
        self.pasta, self.lim, self.relogio = Path(pasta), lim, relogio
        self.lentos = self.erros = 0
        self.rss0 = None
        self.t0, self.cpu0 = relogio(), time.process_time()

    def amostrar(self) -> dict:
        carga = os.getloadavg()[0] if hasattr(os, "getloadavg") else None
        return {"rss_mb": round(rss_mb(), 1), "pasta_mb": round(pasta_mb(self.pasta), 2), "disco_livre_mb": round(shutil.disk_usage(self.pasta).free / 1048576),
                "carga_1m": carga, "cpu_s_processo": round(time.process_time() - self.cpu0, 2)}

    def avaliar(self, amostra: dict, duracao_s: float, erro: bool, atraso_dados_h: float = 0.0) -> str | None:
        """Devolve o motivo da parada, ou None. Cada critério é pré-registrado em LimitesSombra."""
        lim = self.lim
        self.lentos = self.lentos + 1 if duracao_s > lim.ciclo_lento_s else 0
        self.erros = self.erros + 1 if erro else 0
        if self.rss0 is None and amostra["rss_mb"] == amostra["rss_mb"]:
            self.rss0 = amostra["rss_mb"]
        if self.rss0 is not None and amostra["rss_mb"] - self.rss0 > lim.crescimento_mb:
            return f"crescimento de memória {amostra['rss_mb'] - self.rss0:.1f} MB > {lim.crescimento_mb} (possível vazamento)"
        if amostra["rss_mb"] == amostra["rss_mb"] and amostra["rss_mb"] > lim.memoria_mb:      # NaN (plataforma sem medição) não dispara, mas fica registrado
            return f"memória {amostra['rss_mb']} MB > {lim.memoria_mb}"
        if amostra["pasta_mb"] > lim.armazenamento_mb:
            return f"armazenamento da sombra {amostra['pasta_mb']} MB > {lim.armazenamento_mb}"
        if amostra["disco_livre_mb"] < lim.disco_livre_min_mb:
            return f"disco livre {amostra['disco_livre_mb']} MB < {lim.disco_livre_min_mb}"
        if amostra["carga_1m"] is not None and amostra["carga_1m"] > lim.carga_max:
            return f"carga do hospedeiro {amostra['carga_1m']} > {lim.carga_max}"
        if self.lentos >= lim.ciclos_lentos_seguidos:
            return f"{self.lentos} ciclos seguidos acima de {lim.ciclo_lento_s} s"
        if self.erros >= lim.erros_seguidos:
            return f"{self.erros} ciclos seguidos com erro"
        if atraso_dados_h > lim.dados_atrasados_h:
            return f"dados de mercado atrasados {atraso_dados_h:.1f} h > {lim.dados_atrasados_h}"
        return None
