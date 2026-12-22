"""M6: travas do coletor prospectivo. (1) exclusão entre execuções simultâneas (trava do SO + arquivo de dono), (2) bloqueio técnico na VPS/produção,
(3) bloqueio de execução agendada/não interativa. Falha FECHADA: sem prova de que é uma máquina de desenvolvimento autorizada, recusa.
Nada aqui imprime IP ou nome de máquina, e nada apaga dado."""
import json
import os
import secrets
import socket
import sys
import time
from contextlib import contextmanager
from pathlib import Path

AMBIENTES_PROIBIDOS = ("vps", "producao", "produção", "production", "prod")
# variáveis que só existem no serviço de produção (ver docker-compose/infra)
VARS_PRODUCAO = ("PALACIO_API_TOKEN", "PALACIO_WORKER", "PALACIO_RELEASE", "PALACIO_CREDENCIAIS_CHAVE", "PALACIO_TELEGRAM_TOKEN", "PALACIO_DOMAIN", "PALACIO_PRODUCAO", "PALACIO_VPS")
# lançadores agendados / não interativos conhecidos (systemd, CI, contêineres orquestrados, agendadores)
VARS_AGENDADO = ("INVOCATION_ID", "JOURNAL_STREAM", "CRON", "CRON_TZ", "CI", "GITHUB_ACTIONS", "KUBERNETES_SERVICE_HOST", "SUPERVISOR_ENABLED",
                 "SCHEDULED_TASK", "PALACIO_AGENDADO", "TASK_SCHEDULER")
MARCADORES_FS = ("/opt/palacio-quant-ai", "/.dockerenv")
PADROES_HOST = ("vps", "srv", "hstgr", "hostinger", "prod")


class ErroTrava(Exception):
    pass


class ErroAmbiente(Exception):
    pass


@contextmanager
def trava_exclusiva(pasta):
    """Não bloqueante. A trava é do SO (liberada automaticamente se o dono morrer, sem arquivo órfão que trave para sempre) e um arquivo `coletor.dono`
    registra quem a detém. Arquivo de dono sobrando com a trava livre => o dono anterior morreu sem limpar: `info["dono_morto"]` e a execução segue (o arquivo de dono é substituído; dado nenhum é tocado).
    Dono vivo => ErroTrava."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    f = (pasta / "coletor.lock").open("a+b")
    dono = pasta / "coletor.dono"
    try:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            try:
                d = json.loads(dono.read_text(encoding="utf-8"))
                quem = f" (pid {int(d['pid'])}, há {int(time.time() - float(d['inicio']))}s)"
            except (OSError, ValueError, KeyError, TypeError):
                quem = ""
            raise ErroTrava(f"outra execução do coletor está em andamento{quem}") from None
        info = {"dono_morto": None}
        if dono.exists():
            try:
                d = json.loads(dono.read_text(encoding="utf-8"))
                info["dono_morto"] = {"pid": int(d["pid"]), "token": d.get("token")}
            except (OSError, ValueError, KeyError, TypeError):
                info["dono_morto"] = {"pid": None, "token": None, "ilegivel": True}
        tmp = dono.with_suffix(".dono.tmp")
        tmp.write_text(json.dumps({"pid": os.getpid(), "inicio": time.time(), "token": secrets.token_hex(8)}), encoding="utf-8")
        tmp.replace(dono)
        try:
            yield info
        finally:
            try:
                dono.unlink()
            except OSError:
                pass
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    finally:
        f.close()


def verificar_ambiente(env=None, hostname=None, existe=os.path.exists) -> None:
    """Recusa (ErroAmbiente) salvo prova de máquina de desenvolvimento autorizada. As mensagens nunca contêm IP ou nome da máquina."""
    env = os.environ if env is None else env
    if env.get("PALACIO_COLETOR_AUTORIZADO") != "1":
        raise ErroAmbiente("recusado: defina PALACIO_COLETOR_AUTORIZADO=1 no ambiente do operador (máquina de desenvolvimento autorizada)")
    if str(env.get("PALACIO_AMBIENTE", "")).lower() in AMBIENTES_PROIBIDOS:
        raise ErroAmbiente("recusado: o coletor prospectivo não roda na VPS/produção (PALACIO_AMBIENTE)")
    achou = [v for v in VARS_PRODUCAO if env.get(v)]
    if achou:
        raise ErroAmbiente(f"recusado: variáveis do serviço de produção presentes ({len(achou)}); não é máquina de desenvolvimento")
    for m in MARCADORES_FS:
        try:
            if existe(m):
                raise ErroAmbiente("recusado: marcador do serviço de produção presente neste sistema de arquivos")
        except OSError:
            raise ErroAmbiente("recusado: não foi possível determinar o ambiente (falha fechada)") from None
    try:
        nome = (socket.gethostname() if hostname is None else hostname).lower()
    except OSError:
        raise ErroAmbiente("recusado: não foi possível determinar a máquina (falha fechada)") from None
    if not nome or any(p in nome for p in PADROES_HOST):
        raise ErroAmbiente("recusado: o nome da máquina indica servidor/VPS (ou é indeterminado)")


def verificar_nao_agendado(env=None, stdin_tty=None, stdout_tty=None) -> None:
    env = os.environ if env is None else env
    achou = [v for v in VARS_AGENDADO if env.get(v)]
    if achou:
        raise ErroAmbiente("recusado: execução agendada/serviço/CI detectada; o coletor só roda manualmente")
    si = sys.stdin.isatty() if stdin_tty is None else stdin_tty
    so = sys.stdout.isatty() if stdout_tty is None else stdout_tty
    if not (si and so):
        raise ErroAmbiente("recusado: execução não interativa (sem terminal); o coletor nunca roda agendado nem por pipe")


def confirmar(entrada=input, desafio=None) -> bool:
    """Confirmação digitada com DESAFIO aleatório (`CONFIRMO <código>`): `echo CONFIRMO |` não adivinha o código; só quem vê o terminal digita."""
    codigo = desafio or secrets.token_hex(3)
    try:
        resp = entrada(f"Coleta MANUAL somente leitura (dados públicos). Digite CONFIRMO {codigo} para executar: ")
    except EOFError:
        return False
    return str(resp).strip() == f"CONFIRMO {codigo}"
