"""Limites de CPU, memória e processos para o sandbox (Fase 24-P). Sem dependências externas.

- Linux/macOS: RLIMIT_AS (memória), RLIMIT_CPU (segundos de CPU), RLIMIT_NPROC e RLIMIT_FSIZE no filho, antes do exec.
- Windows: Job Object (ProcessMemoryLimit, PerProcessUserTimeLimit, ActiveProcessLimit, KILL_ON_JOB_CLOSE), atribuído com o processo
  ainda SUSPENSO e só então liberado, para que nenhum código do filho rode antes do limite existir.
Honestidade: isto limita RECURSOS; não substitui o contêiner (que também isolaria o sistema de arquivos e a rede). Ver conteiner.py."""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class Limites:
    memoria_mb: int = 768
    cpu_s: int = 120
    processos: int = 16
    arquivo_mb: int = 64


def _job_windows(lim: Limites):
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", wintypes.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class IO(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint64) for n in ("a", "b", "c", "d", "e", "f")]

    class Ext(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("Io", IO), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    job = k.CreateJobObjectW(None, None)
    info = Ext()
    # 0x2 tempo de CPU por processo · 0x8 limite de processos ativos · 0x100 memória por processo · 0x2000 matar tudo ao fechar o job
    info.Basic.LimitFlags = 0x2 | 0x8 | 0x100 | 0x2000
    info.Basic.PerProcessUserTimeLimit = int(lim.cpu_s) * 10_000_000          # unidades de 100 ns
    info.Basic.ActiveProcessLimit = int(lim.processos)
    info.ProcessMemoryLimit = int(lim.memoria_mb) * 1024 * 1024
    if not k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        raise OSError("não foi possível aplicar os limites do Job Object")
    return k, job


def executar(cmd: list[str], *, cwd, env: dict, timeout_s: float, lim: Limites = Limites()) -> tuple[int | None, str, str]:
    """Roda `cmd` com limites. Devolve (código de saída, saída combinada, motivo): motivo '' | 'timeout'. Nunca herda segredos: o
    chamador passa o ambiente mínimo."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        k, job = _job_windows(lim)
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace", creationflags=0x4)                 # CREATE_SUSPENDED
        try:
            if not k.AssignProcessToJobObject(job, wintypes.HANDLE(int(proc._handle))):
                proc.kill()
                raise OSError("não foi possível colocar o processo no Job Object")
            ctypes.WinDLL("ntdll").NtResumeProcess(wintypes.HANDLE(int(proc._handle)))
            try:
                saida, _ = proc.communicate(timeout=timeout_s)
                return proc.returncode, saida or "", ""
            except subprocess.TimeoutExpired:
                proc.kill()
                saida, _ = proc.communicate()
                return None, saida or "", "timeout"
        finally:
            k.CloseHandle(job)                                                         # KILL_ON_JOB_CLOSE: nenhum descendente sobra
    import resource

    def limitar():
        resource.setrlimit(resource.RLIMIT_AS, (lim.memoria_mb * 2**20,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (lim.cpu_s,) * 2)
        resource.setrlimit(resource.RLIMIT_FSIZE, (lim.arquivo_mb * 2**20,) * 2)
        resource.setrlimit(resource.RLIMIT_NPROC, (lim.processos,) * 2)
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", preexec_fn=limitar, start_new_session=True)
    try:
        saida, _ = proc.communicate(timeout=timeout_s)
        return proc.returncode, saida or "", ""
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, 9)
        saida, _ = proc.communicate()
        return None, saida or "", "timeout"
