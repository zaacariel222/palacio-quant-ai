"""Ensaio de restauração em ambiente descartável LOCAL. SOMENTE SIMULAÇÃO. Não toca a VPS nem a produção.

Usa as cópias que já estão neste computador (pastas banco/, contas/ e pesquisa/), restaura tudo dentro de uma pasta
NOVA, confere a integridade, mede o tempo de cada passo e apaga só a pasta que criou. A saída tem contagens e tempos;
nunca o conteúdo dos dados nem os nomes das carteiras (são identificadores de usuário).

    python infra/ensaio_restauracao.py --backups PASTA_DAS_COPIAS --trabalho PASTA_NOVA
        [--pg-bin PASTA_BIN_DO_POSTGRES]   # precisa de initdb, pg_ctl, psql, pg_restore
        [--sql ARQUIVO.sql]                # dump já convertido, quando o pg_restore local é mais antigo que o do dump
        [--sem-banco]

O dump de produção é do PostgreSQL 17 (formato 1.16): o pg_restore 16 NÃO o lê. Use --pg-bin com binários 17 ou
--sql com a saída de `pg_restore --no-owner --no-privileges -f - < arquivo.dump` feita por um pg_restore 17.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from palacio import backup_contas  # noqa: E402

# linhas que só o PostgreSQL mais novo entende (o restante do SQL é aplicado como está)
_SO_NOVO = re.compile(r"^(\\(un)?restrict [A-Za-z0-9]+|SET transaction_timeout = 0;)\s*$")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def mais_recente(pasta: Path, padrao: str) -> Path:
    achados = sorted(pasta.glob(padrao))  # o nome carrega a data UTC
    if not achados:
        raise FileNotFoundError(f"nenhum arquivo {padrao} em {pasta.name}/")
    return achados[-1]


def filtrar_sql(origem: Path, destino: Path) -> None:
    with origem.open("rb") as e, destino.open("wb") as s:
        for linha in e:
            if not _SO_NOVO.match(linha.decode("utf-8", "replace")):
                s.write(linha)


def carteiras(pacote: Path, destino: Path) -> dict:
    """Restaura o pacote, confere integrity_check e a cadeia de auditoria de cada carteira."""
    from palacio.store import Store

    man = backup_contas.restaurar(pacote, destino)
    integras = cadeias = com_auditoria = linhas = 0
    for nome, info in man["carteiras"].items():
        con = sqlite3.connect(destino / nome)
        try:
            integras += con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        finally:
            con.close()
        linhas += sum(info["linhas"].values())
        if "audit" in info["linhas"]:
            com_auditoria += 1
            store = Store(destino / nome)
            try:
                cadeias += store.verify_audit()
            finally:
                store.close()
    return {"arquivo": pacote.name, "carteiras": len(man["carteiras"]), "integras": integras,
            "com_auditoria": com_auditoria, "cadeias_integras": cadeias, "linhas_no_total": linhas}


def pesquisa(pacote: Path, destino: Path) -> dict:
    """Confere cada arquivo do pacote de preservação contra o MANIFEST.json e abre os SQLite."""
    destino.mkdir(parents=True)
    with tarfile.open(pacote, "r:gz") as tar:
        tar.extractall(destino, filter="data")
    manifesto = next(destino.rglob("MANIFEST.json"))
    arquivos = json.loads(manifesto.read_text("utf-8"))["arquivos"]
    divergentes, sqlites, integros = 0, 0, 0
    for rel, esperado in arquivos.items():
        p = manifesto.parent / rel
        if not p.is_file() or sha256(p) != esperado["sha256"]:
            divergentes += 1
        elif "sqlite" in esperado:
            sqlites += 1
            con = sqlite3.connect(p)
            try:
                integros += con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            finally:
                con.close()
    return {"arquivo": pacote.name, "arquivos": len(arquivos), "divergentes": divergentes,
            "sqlite": sqlites, "sqlite_integros": integros}


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def banco(dump: Path, trabalho: Path, pg_bin: Path, sql: Path | None, tempos: dict) -> dict:
    """Postgres descartável novo dentro de `trabalho`, só em 127.0.0.1, com senha aleatória."""
    import os

    from palacio.store import Store

    exe = ".exe" if os.name == "nt" else ""
    senha, porta, dados = secrets.token_hex(16), _porta_livre(), trabalho / "pg"
    arq_senha = trabalho / "senha"
    arq_senha.write_text(senha, "ascii")
    amb = {**os.environ, "PGPASSWORD": senha}

    def rodar(prog: str, *args: str, **kw) -> str:
        kw.setdefault("capture_output", True)
        r = subprocess.run([str(pg_bin / (prog + exe)), *args], env=amb, **kw)
        if r.returncode:
            # a mensagem do Postgres pode citar linhas de dados: só o início da primeira linha de erro
            erro = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()
            raise RuntimeError(f"{prog} falhou: {erro[0][:160] if erro else r.returncode}")
        return (r.stdout or b"").decode("utf-8", "replace")

    def passo(nome: str, inicio: float) -> None:
        tempos[nome] = round(time.perf_counter() - inicio, 2)

    if sql is None:
        t = time.perf_counter()
        itens = [l for l in rodar("pg_restore", "--list", str(dump)).splitlines() if l and not l.startswith(";")]
        passo("pg_restore_list", t)
    else:
        itens = None
    t = time.perf_counter()
    rodar("initdb", "-D", str(dados), "-U", "palacio", "-A", "scram-sha-256", "-E", "UTF8",
          "--no-locale", f"--pwfile={arq_senha}")
    passo("initdb", t)
    t = time.perf_counter()
    # sem captura: o postgres herda os tubos e o subprocess esperaria para sempre no Windows
    rodar("pg_ctl", "-D", str(dados), "-w", "-l", str(trabalho / "pg.log"), "-o", f"-p {porta} -h 127.0.0.1",
          "start", capture_output=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    passo("partida_do_postgres", t)
    try:
        alvo = ("-h", "127.0.0.1", "-p", str(porta), "-U", "palacio")
        rodar("psql", *alvo, "-d", "postgres", "-qc", "CREATE DATABASE palacio")
        t = time.perf_counter()
        if sql is None:
            rodar("pg_restore", *alvo, "-d", "palacio", "--no-owner", "--exit-on-error", str(dump))
        else:
            filtrar_sql(sql, trabalho / "restaurar.sql")
            rodar("psql", *alvo, "-d", "palacio", "-q", "-v", "ON_ERROR_STOP=1", "-1", "-f",
                  str(trabalho / "restaurar.sql"))
        passo("restauracao_do_banco", t)

        def consulta(q: str) -> str:
            return rodar("psql", *alvo, "-d", "palacio", "-tAc", q).strip()

        t = time.perf_counter()
        tabelas = consulta("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1").split()
        linhas = {n: int(consulta(f'SELECT count(*) FROM public."{n}"')) for n in tabelas}
        passo("contagens", t)
        t = time.perf_counter()
        store = Store(f"postgresql://palacio:{senha}@127.0.0.1:{porta}/palacio")
        try:
            cadeia = store.verify_audit()
        finally:
            store.close()
        passo("cadeia_de_auditoria", t)
    finally:
        rodar("pg_ctl", "-D", str(dados), "-w", "-m", "fast", "stop", capture_output=False,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"arquivo": dump.name, "itens_no_indice": None if itens is None else len(itens),
            "linhas": linhas, "cadeia_auditoria_integra": cadeia}


def ensaio(backups: Path, trabalho: Path, pg_bin: Path | None = None, sql: Path | None = None,
           sem_banco: bool = False) -> dict:
    trabalho = trabalho.resolve()
    trabalho.mkdir(parents=True, exist_ok=False)  # nunca reaproveita (nem apaga) pasta que já existia
    tempos: dict[str, float] = {}
    saida: dict = {"tempos_s": tempos}
    total = time.perf_counter()
    try:
        arquivos = {"carteiras": mais_recente(backups / "contas", "contas-*.tar.gz"),
                    "pesquisa": mais_recente(backups / "pesquisa", "*.tar.gz")}
        if not sem_banco:
            arquivos["banco"] = mais_recente(backups / "banco", "palacio-*.dump")
        saida["sha256"] = {a.name: sha256(a) for a in arquivos.values()}
        for nome, func in (("carteiras", carteiras), ("pesquisa", pesquisa)):
            t = time.perf_counter()
            saida[nome] = func(arquivos[nome], trabalho / nome)
            tempos[nome] = round(time.perf_counter() - t, 2)
        if not sem_banco:
            if pg_bin is None:
                import pgserver  # só para localizar os binários embutidos

                pg_bin = Path(pgserver.__file__).parent / "pginstall" / "bin"
            saida["banco"] = banco(arquivos["banco"], trabalho, pg_bin, sql, tempos)
    finally:
        shutil.rmtree(trabalho)
    tempos["total"] = round(time.perf_counter() - total, 2)
    c, p, b = saida["carteiras"], saida["pesquisa"], saida.get("banco")
    saida["aprovado"] = (c["integras"] == c["carteiras"] and c["cadeias_integras"] == c["com_auditoria"]
                         and not p["divergentes"] and p["sqlite_integros"] == p["sqlite"]
                         and (b is None or b["cadeia_auditoria_integra"]))
    return saida


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--backups", type=Path, required=True)
    a.add_argument("--trabalho", type=Path, required=True)
    a.add_argument("--pg-bin", type=Path)
    a.add_argument("--sql", type=Path)
    a.add_argument("--sem-banco", action="store_true")
    n = a.parse_args()
    r = ensaio(n.backups, n.trabalho, n.pg_bin, n.sql, n.sem_banco)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0 if r["aprovado"] else 1


if __name__ == "__main__":
    sys.exit(main())
