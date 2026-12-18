"""Bloqueio verificável de operações financeiras reais e de qualquer rede externa.
Três camadas independentes (cada uma testada): (1) o ambiente não pode conter credenciais de corretora/contas; (2) nenhum módulo de corretora
pode ser importado (hook em sys.meta_path, mais verificação de sys.modules); (3) sockets para fora do computador são recusados e REGISTRADOS."""
import ipaddress
import os
import socket
import sys

PADROES_ENV = ("BINANCE", "TESTNET", "PALACIO_CREDENCIAIS", "PALACIO_CONTAS", "EXCHANGE", "API_SECRET", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
               "GEMINI_API_KEY", "GROK_API_KEY", "TELEGRAM_BOT", "SUPABASE")
PREFIXOS_MODULOS_PROIBIDOS = ("palacio.exchange", "palacio.contas", "palacio.backup_contas", "palacio.telegram_bot")   # palacio.ai.providers é importado pelo pipeline (só define classes); chamadas pagas são barradas por chaves ausentes + rede bloqueada


class ReguaViolada(Exception):
    pass


def _local(host) -> bool:
    if host in ("localhost", "", None):
        return True
    try:
        return ipaddress.ip_address(str(host).strip("[]")).is_loopback
    except ValueError:
        return False


class _Finder:
    def find_spec(self, nome, caminho=None, alvo=None):
        if any(nome == p or nome.startswith(p + ".") for p in PREFIXOS_MODULOS_PROIBIDOS):
            raise ImportError(f"modo sombra: importação de '{nome}' é proibida (módulo de corretora/contas/IA paga)")
        return None


class Bloqueio:
    def __init__(self):
        self.tentativas_bloqueadas: list[str] = []
        self._orig = None
        self._finder = _Finder()
        self.ativo = False

    def verificar(self, env=None) -> dict:
        env = os.environ if env is None else env
        viol = [f"variável de ambiente proibida: {k}" for k in env if any(p in k.upper() for p in PADROES_ENV) and env[k]]
        viol += [f"módulo proibido já carregado: {m}" for m in sys.modules if any(m == p or m.startswith(p + ".") for p in PREFIXOS_MODULOS_PROIBIDOS)]
        return {"ok": not viol, "violacoes": viol, "rede_bloqueada": self.ativo, "importacoes_bloqueadas": self.ativo}

    def exigir(self, env=None) -> None:
        r = self.verificar(env)
        if not r["ok"]:
            raise ReguaViolada("; ".join(r["violacoes"]))

    def ativar(self) -> None:
        if self.ativo:
            return
        orig_connect, orig_connect_ex, orig_gai = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo
        self._orig = (orig_connect, orig_connect_ex, orig_gai)
        reg = self.tentativas_bloqueadas

        def _checa(addr):
            host = addr[0] if isinstance(addr, tuple) else addr
            if isinstance(addr, str) and not addr.startswith(("127.", "::1", "localhost")):
                return                                                      # AF_UNIX: caminho de arquivo
            if not _local(host):
                reg.append(str(host))
                raise PermissionError(f"modo sombra: conexão externa bloqueada ({host})")

        def connect(self_, addr):
            _checa(addr)
            return orig_connect(self_, addr)

        def connect_ex(self_, addr):
            _checa(addr)
            return orig_connect_ex(self_, addr)

        def getaddrinfo(host, *a, **k):
            if not _local(host):
                reg.append(str(host))
                raise PermissionError(f"modo sombra: resolução de nome externa bloqueada ({host})")
            return orig_gai(host, *a, **k)
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = connect, connect_ex, getaddrinfo
        sys.meta_path.insert(0, self._finder)
        self.ativo = True

    def desativar(self) -> None:
        if not self.ativo:
            return
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = self._orig
        if self._finder in sys.meta_path:
            sys.meta_path.remove(self._finder)
        self.ativo = False
