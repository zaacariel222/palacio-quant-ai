#!/usr/bin/env python3
"""Batimento para um vigia FORA da VPS (dead man switch). EXPERIMENTAL, NÃO INSTALADO. Ver docs/finalizacao/MONITORAMENTO.md.

Roda no host, só lê, e envia ao monitor externo apenas NOMES de verificações e o estado de cada uma. Nenhum número,
ativo, conta, saldo, texto de erro ou credencial sai da máquina. Se a VPS parar, o batimento para e o monitor avisa.

Estados: ok | atencao | falha | desconhecido (não deu para verificar: conta como problema) | nao_suportado (a versão
instalada não informa: aparece no corpo, não dispara alarme).

Uso: python3 batimento.py [--seco]      (--seco mostra o que enviaria, sem enviar)
Ambiente: PALACIO_HB_URL (geral) e/ou PALACIO_HB_URL_SISTEMA|OPERACAO|PROTECAO|CUSTOS. A URL é segredo: nunca é impressa.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

OK, ATENCAO, FALHA, DESCONHECIDO, NAO_SUPORTADO = "ok", "atencao", "falha", "desconhecido", "nao_suportado"
PROBLEMA = {ATENCAO, FALHA, DESCONHECIDO}
# Um check por grupo no monitor: uma falha de custo não esconde, depois, uma falha de proteção.
GRUPOS = {
    "sistema": ("api", "banco", "trabalhador", "disco"),
    "operacao": ("reunioes", "agentes", "ia_falhas"),
    "protecao": ("protecao_sistema", "protecao_testnet"),
    "custos": ("orcamento_ia", "backup", "backup_externo"),
}
SOB_DEMANDA = {"SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}   # igual a resiliencia.monitor.INVENTARIO (testado)
TOTAL_AGENTES = 24
IA_DIA_USD, IA_MES_USD = 0.50, 5.00
REUNIAO_MAX_S = 4800                      # o mesmo limite do infra/alertas.sh
AGENTE_MAX_S = 2 * 3600 + 300             # o mesmo critério de "desatualizado" do escritório
SEM_SINAL_S = 90


def _idade_s(iso: str, agora: datetime) -> float:
    return (agora - datetime.fromisoformat(iso)).total_seconds()


def _api(url: str, **_) -> str:
    with urllib.request.urlopen(url, timeout=10) as r:
        return OK if json.load(r).get("status") == "ok" else FALHA


def _trabalhador(sql, agora) -> str:
    sinais = {n: (s, at) for n, s, at in sql("SELECT name, status, at FROM services")}
    for nome in ("worker", "monitor"):          # "monitor" é o laço do stop-loss
        if nome not in sinais or _idade_s(sinais[nome][1], agora) > SEM_SINAL_S:
            return FALHA
    return FALHA if sinais["worker"][0] == "error" else OK


def _protecao_sistema(sql, agora) -> str:
    sinais = {n: (s, at) for n, s, at in sql("SELECT name, status, at FROM services")}
    s = sinais.get("monitor")
    if not s or s[0] != "ok" or _idade_s(s[1], agora) > SEM_SINAL_S:
        return FALHA
    halt = sql("SELECT value FROM state WHERE key='halt'")
    return ATENCAO if halt and json.loads(halt[0][0]) else OK


def _reunioes(sql, agora) -> str:
    ultima = sql("SELECT max(created_at) FROM audit WHERE event='meeting'")
    if not ultima or not ultima[0][0]:
        return DESCONHECIDO
    if _idade_s(ultima[0][0], agora) > REUNIAO_MAX_S:
        return FALHA
    desde = (agora - timedelta(hours=6)).isoformat()
    tecnicas = sum(1 for (p,) in sql(f"SELECT payload FROM audit WHERE event='meeting' AND created_at >= '{desde}'")
                   if json.loads(p).get("tipo_wait") == "falha_tecnica")
    return FALHA if tecnicas >= 3 else OK


def _agentes(sql, agora) -> str:
    linhas = sql("SELECT agent, data FROM agent_state")
    if len(linhas) < TOTAL_AGENTES:
        return DESCONHECIDO
    for nome, dados in linhas:
        d = json.loads(dados)
        status, ultima = d.get("status"), d.get("last_run_at")
        if status == "error":
            return FALHA
        if nome in SOB_DEMANDA and status != "working":
            continue
        if not ultima or _idade_s(ultima, agora) > AGENTE_MAX_S:
            return FALHA
    return OK


def _ia_falhas(sql, agora) -> str:
    desde = (agora - timedelta(hours=6)).isoformat()
    n = sql(f"SELECT count(*) FROM ai_calls WHERE status IN ('falha','formato_invalido') AND at >= '{desde}'")
    return FALHA if int(n[0][0]) >= 3 else OK


def _orcamento_ia(sql, agora) -> str:
    hoje, mes = agora.date().isoformat(), agora.date().replace(day=1).isoformat()
    linhas = sql(f"SELECT day, cost_usd FROM ai_calls WHERE day >= '{mes}'")
    total = sum(float(c) for _, c in linhas)
    dia = sum(float(c) for d, c in linhas if d == hoje)
    return ATENCAO if dia >= 0.8 * IA_DIA_USD or total >= 0.8 * IA_MES_USD else OK


def _protecao_testnet(pasta: Path, suportado, sql) -> str:
    """Stop-loss suspenso (protecao_falhando), ordens a conciliar, conta parada e divergência da reconciliação."""
    geral = sql("SELECT status FROM services WHERE name='testnet'")
    if geral and geral[0][0] == "error":
        return FALHA
    if not suportado():
        return NAO_SUPORTADO
    if not pasta.is_dir():
        return DESCONHECIDO
    estado = OK
    for arq in sorted(pasta.glob("*.db")):
        con = sqlite3.connect(arq.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
        try:
            valores = {k: json.loads(v) for k, v in con.execute(
                "SELECT key, value FROM state WHERE key IN ('protecao_falhando','halt')")}
            pendentes = con.execute("SELECT count(*) FROM tn_ordens WHERE status='nao_enviada'").fetchone()[0]
        finally:
            con.close()
        if valores.get("protecao_falhando") or pendentes:
            return FALHA
        if valores.get("halt"):
            estado = ATENCAO
    return estado


def _backup(estado_monitor: Path, agora) -> str:
    d = json.loads(estado_monitor.read_text(encoding="utf-8"))
    if _idade_s(d["em"], agora) > 900:
        return DESCONHECIDO                         # o monitor local parou: as idades abaixo estão velhas
    b = d["backups"]
    return OK if all(0 <= b[k] <= b.get("limite_h", 26) for k in ("banco_idade_h", "contas_idade_h")) else FALHA


def _backup_externo(marca: Path) -> str:
    if not marca.parent.is_dir():
        return NAO_SUPORTADO                        # backup_externo_vps.sh ainda não instalado
    return OK if marca.exists() and time.time() - marca.stat().st_mtime <= 26 * 3600 else FALHA


def _disco(caminho: str) -> str:
    u = shutil.disk_usage(caminho)
    return FALHA if u.used / u.total >= 0.85 else OK


def coletar(*, sql, agora: datetime | None = None, url_health: str, pasta_testnet: Path, testnet_suportada,
            estado_monitor: Path, marca_externa: Path, disco: str = "/") -> dict[str, str]:
    agora = agora or datetime.now(timezone.utc)

    def tentar(fn, *a) -> str:
        try:
            return fn(*a)
        except Exception:  # noqa: BLE001  o texto do erro nunca sai: só "desconhecido"
            return DESCONHECIDO

    try:
        banco = OK if sql("SELECT 1") else FALHA
    except Exception:  # noqa: BLE001
        banco = FALHA
    try:
        api = _api(url_health)
    except Exception:  # noqa: BLE001  sem resposta = servidor/backend travado
        api = FALHA
    return {
        "api": api, "banco": banco,
        "trabalhador": tentar(_trabalhador, sql, agora),
        "disco": tentar(_disco, disco),
        "reunioes": tentar(_reunioes, sql, agora),
        "agentes": tentar(_agentes, sql, agora),
        "ia_falhas": tentar(_ia_falhas, sql, agora),
        "protecao_sistema": tentar(_protecao_sistema, sql, agora),
        "protecao_testnet": tentar(_protecao_testnet, pasta_testnet, testnet_suportada, sql),
        "orcamento_ia": tentar(_orcamento_ia, sql, agora),
        "backup": tentar(_backup, estado_monitor, agora),
        "backup_externo": tentar(_backup_externo, marca_externa),
    }


def montar(estados: dict[str, str], env) -> list[tuple[str, str, bool, str]]:
    """(url, rótulo, tem_problema, corpo). Sem URL de grupo, o grupo vai junto no check geral."""
    geral, envios, resto = env.get("PALACIO_HB_URL", ""), [], []
    for grupo, checks in GRUPOS.items():
        url = env.get(f"PALACIO_HB_URL_{grupo.upper()}", "")
        if url:
            envios.append((url, grupo, checks))
        else:
            resto.extend(checks)
    if geral and resto:
        envios.append((geral, "geral", tuple(resto)))
    return [(url, rotulo, any(estados[c] in PROBLEMA for c in checks),
             " ".join(f"{c}={estados[c]}" for c in checks)) for url, rotulo, checks in envios]


def enviar(url: str, problema: bool, corpo: str, tentativas: int = 3, espera_s: float = 5.0) -> bool:
    partes = urlsplit(url)
    if partes.scheme != "https" and not (partes.scheme == "http" and partes.hostname in ("127.0.0.1", "localhost")):
        return False
    destino = url.rstrip("/") + ("/fail" if problema else "")
    for n in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(destino, data=corpo.encode()), timeout=10) as r:
                return 200 <= r.status < 300
        except Exception:  # noqa: BLE001  sem imprimir: a exceção pode conter a URL
            if n < tentativas - 1:
                time.sleep(espera_s)
    return False


# ---- fontes reais (host da VPS) ----
def sql_psql(consulta: str) -> list[list[str]]:
    r = subprocess.run(["docker", "exec", "-i", "palacio-quant-ai-postgres-1", "sh", "-c",
                        'PGOPTIONS="-c default_transaction_read_only=on" psql -X -q -tA -F "$(printf \'\\037\')" '
                        '-v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'],
                       input=consulta + ";", capture_output=True, text=True, timeout=30)
    if r.returncode:
        raise RuntimeError("consulta falhou")
    return [x.split("\x1f") for x in r.stdout.split("\n") if x]


def testnet_suportada() -> bool:
    r = subprocess.run(["docker", "exec", "palacio-quant-ai-worker-1", "python", "-c",
                        "import inspect,palacio.exchange.contas_testnet as m;"
                        "print('protecao_falhando' in inspect.getsource(m))"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError("não foi possível consultar a versão instalada")
    return r.stdout.strip() == "True"


def main(argv: list[str], env=os.environ) -> int:
    estados = coletar(
        sql=sql_psql, testnet_suportada=testnet_suportada,
        url_health=env.get("PALACIO_HB_HEALTH", "http://127.0.0.1:8000/health"),
        pasta_testnet=Path(env.get("PALACIO_HB_TESTNET",
                                   "/var/lib/docker/volumes/palacio-quant-ai_palacio-data/_data/contas/testnet")),
        estado_monitor=Path(env.get("PALACIO_HB_MONITOR", "/var/lib/palacio-monitor/estado.json")),
        marca_externa=Path(env.get("PALACIO_HB_BACKUP", "/var/lib/palacio-backup/ultimo_ok")))
    if "--seco" in argv:
        print(json.dumps(estados, ensure_ascii=False))
        return 0
    envios = montar(estados, env)
    if not envios:
        print("nenhum destino configurado")
        return 2
    falhas = [rotulo for url, rotulo, problema, corpo in envios if not enviar(url, problema, corpo)]
    print(json.dumps({"estados": estados, "nao_enviados": falhas}, ensure_ascii=False))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
