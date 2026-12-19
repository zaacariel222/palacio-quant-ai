"""Simula a PERDA TOTAL da VPS em ambiente descartável local. SOMENTE SIMULAÇÃO. Não toca a VPS nem a produção.

Usa só o que existe fora da VPS (repositórios Git deste computador e cópias dos backups), numa pasta NOVA:
clona o código de produção, restaura banco, carteiras e pesquisa, sobe a API com credenciais FICTÍCIAS e sem
trabalhador (nenhum ciclo, nenhuma chamada à corretora ou a IA), confere agentes, carteiras e cadeia de auditoria
e apaga só a pasta que criou. A saída tem contagens e tempos, nunca conteúdo nem nomes de carteiras.

    python infra/ensaio_perda_total.py --backups PASTA --trabalho PASTA_NOVA --repo . --commit 82f58e3 \
        [--front-repo ../frontend --front-commit b6d9d48] [--pg-bin PASTA_BIN] [--manter]

O dump é do PostgreSQL 17 (formato 1.16) e o pg_restore 16 deste computador não o lê (e o pacote pgserver não traz
zlib). Por isso o ensaio converte o dump em SQL com um leitor próprio (dump_para_sql). Num desastre real, com
PostgreSQL 17 no servidor novo, use o pg_restore normal.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import secrets
import shutil
import stat
import subprocess
import sys
import time
import urllib.request
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ensaio_restauracao as base  # noqa: E402


def dump_para_sql(dump: Path, destino: Path) -> dict:
    """Lê o dump no formato custom (1.14 a 1.16) e escreve o SQL equivalente, sem pg_restore.

    Privilégios e donos ficam de fora (como em --no-owner --no-privileges). Falha se sobrar ou faltar qualquer bloco.
    """
    dados = io.BytesIO(dump.read_bytes())

    def ler(n: int) -> bytes:
        b = dados.read(n)
        if len(b) != n:
            raise ValueError("dump truncado")
        return b

    if ler(5) != b"PGDMP":
        raise ValueError("não é um dump no formato custom do PostgreSQL")
    maior, menor, _, int_t, off_t, formato = ler(6)
    if maior != 1 or not 14 <= menor <= 16 or formato != 1:
        raise ValueError(f"formato de dump não suportado: {maior}.{menor}")
    if menor >= 15:
        compressao = ler(1)[0]
    else:
        compressao = None

    def inteiro() -> int:
        sinal = ler(1)[0]
        v = int.from_bytes(ler(int_t), "little")
        return -v if sinal else v

    def texto() -> str | None:
        n = inteiro()
        return None if n < 0 else ler(n).decode("utf-8")

    if compressao is None:
        compressao = 1 if inteiro() else 0
    if compressao not in (0, 1):
        raise ValueError("só dumps sem compressão ou com gzip")
    for _ in range(7):  # data do dump
        inteiro()
    for _ in range(3):  # banco, versão do servidor, versão do pg_dump
        texto()

    itens = {}
    for _ in range(inteiro()):
        dump_id, _tem_dados = inteiro(), inteiro()
        _tableoid, _oid, _tag, desc = texto(), texto(), texto(), texto()
        inteiro()  # seção
        defn, _drop, copia = texto(), texto(), texto()
        _ns, _espaco, _metodo = texto(), texto(), texto()
        if menor >= 16:
            inteiro()  # tipo da relação (relkind), acrescentado no formato 1.16
        _dono, _oids = texto(), texto()
        while texto() is not None:  # dependências
            pass
        ler(1 + off_t)  # posição dos dados (os blocos são lidos em sequência)
        itens[dump_id] = (desc, defn or "", copia or "")

    blocos = {}
    while tipo := dados.read(1):
        if tipo != b"\x01":
            raise ValueError("bloco não suportado (objetos grandes)")
        dump_id, partes = inteiro(), []
        while n := inteiro():
            partes.append(ler(n))
        bruto = b"".join(partes)
        blocos[dump_id] = zlib.decompress(bruto) if compressao else bruto

    com_dados = {i for i, (_, _, copia) in itens.items() if copia}
    if com_dados - set(blocos):
        raise ValueError("dump incompleto: tabela sem bloco de dados")
    with destino.open("wb") as s:
        for dump_id, (desc, defn, copia) in itens.items():
            if desc in ("ACL", "DEFAULT ACL", "DATABASE"):
                continue
            s.write(defn.encode("utf-8") + b"\n")
            if copia:
                s.write(copia.encode("utf-8") + blocos[dump_id] + b"\n")
    return {"formato": f"1.{menor}", "itens": len(itens), "tabelas_com_dados": len(com_dados),
            "comprimido": bool(compressao)}


def apagar(pasta: Path) -> None:
    def liberar(func, caminho, _):  # objetos do Git são somente leitura no Windows
        os.chmod(caminho, stat.S_IWRITE)
        func(caminho)
    shutil.rmtree(pasta, onerror=liberar)


def clonar(repo: Path, commit: str, destino: Path) -> str:
    def git(*a: str) -> str:
        return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout.strip()
    git("clone", "-q", "--no-hardlinks", "--no-checkout", str(repo.resolve()), str(destino))
    git("-C", str(destino), "checkout", "-q", "--detach", commit)
    return git("-C", str(destino), "rev-parse", "--short", "HEAD")


def ambiente(app: Path, url: str, token: str) -> dict:
    """Ambiente limpo: nada de chaves do computador; credenciais inventadas agora."""
    herdar = ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "HOME", "USERPROFILE")
    return {**{k: os.environ[k] for k in herdar if k in os.environ},
            "PYTHONPATH": str(app / "src"), "PYTHONUTF8": "1", "DATABASE_URL": url, "PALACIO_API_TOKEN": token,
            "PALACIO_WORKER": "0", "PALACIO_METRICS": "1", "PALACIO_CONTAS_DIR": str(app / "data" / "contas"),
            "PALACIO_CONFIG": str(app / "config")}


def api(app: Path, env: dict, tempos: dict) -> dict:
    porta = base._porta_livre()
    inicio = time.perf_counter()
    log = (app.parent / "api.log").open("wb")
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "palacio.api.app:create_app", "--factory",
                          "--host", "127.0.0.1", "--port", str(porta)], cwd=app, env=env, stdout=log, stderr=log)

    def pedir(rota: str):
        req = urllib.request.Request(f"http://127.0.0.1:{porta}{rota}",
                                     headers={"authorization": f"Bearer {env['PALACIO_API_TOKEN']}"})
        with urllib.request.urlopen(req, timeout=20) as r:
            corpo = r.read().decode("utf-8")
        return corpo if rota == "/metrics" else json.loads(corpo)

    try:
        while True:
            try:
                saude = pedir("/health")
                break
            except OSError:
                if p.poll() is not None or time.perf_counter() - inicio > 90:
                    raise RuntimeError("a API não subiu") from None
                time.sleep(0.5)
        tempos["api_no_ar"] = round(time.perf_counter() - inicio, 2)
        sistema = pedir("/api/system/health")
        carteira = pedir("/wallet?conta=sistema")
        metricas = dict(l.split(" ", 1) for l in pedir("/metrics").splitlines() if l.startswith("palacio_")
                        and "{" not in l)
        return {"health": saude, "saude_do_sistema": {k: v for k, v in sistema.items()
                                                      if isinstance(v, (str, bool, int, float))},
                "agentes": len(pedir("/agents")), "reunioes": pedir("/audit/summary")["meetings"],
                "posicoes_abertas": len(carteira["open_positions"]), "operacoes": carteira["trades"],
                "parada_ativa": carteira["halted"], "ultimo_evento": int(float(metricas["palacio_last_event_seq"]))}
    finally:
        p.terminate()
        p.wait(timeout=30)
        log.close()


def ensaio(backups: Path, trabalho: Path, repo: Path, commit: str, front_repo: Path | None = None,
           front_commit: str | None = None, pg_bin: Path | None = None, manter: bool = False) -> dict:
    trabalho = trabalho.resolve()
    trabalho.mkdir(parents=True, exist_ok=False)
    tempos: dict[str, float] = {}
    saida: dict = {"tempos_s": tempos}
    total = time.perf_counter()

    def passo(nome, func):
        t = time.perf_counter()
        r = func()
        tempos[nome] = round(time.perf_counter() - t, 2)
        return r

    pg_dados = trabalho / "pg"
    exe = ".exe" if os.name == "nt" else ""
    try:
        app = trabalho / "app"
        saida["codigo"] = passo("clonar_codigo", lambda: clonar(repo, commit, app))
        if front_repo:
            saida["frontend"] = passo("clonar_frontend",
                                      lambda: clonar(front_repo, front_commit, trabalho / "frontend"))
        saida["carteiras"] = passo("carteiras", lambda: base.carteiras(
            base.mais_recente(backups / "contas", "contas-*.tar.gz"), app / "data" / "contas"))
        saida["pesquisa"] = passo("pesquisa", lambda: base.pesquisa(
            base.mais_recente(backups / "pesquisa", "*.tar.gz"), trabalho / "pesquisa"))

        if pg_bin is None:
            import pgserver

            pg_bin = Path(pgserver.__file__).parent / "pginstall" / "bin"
        dump = base.mais_recente(backups / "banco", "palacio-*.dump")
        sql = trabalho / "banco.sql"
        saida["banco"] = {"arquivo": dump.name,
                          **passo("converter_dump_em_sql", lambda: dump_para_sql(dump, sql))}
        senha, porta = secrets.token_hex(16), base._porta_livre()
        (trabalho / "senha").write_text(senha, "ascii")
        amb = {**os.environ, "PGPASSWORD": senha}
        alvo = ("-h", "127.0.0.1", "-p", str(porta), "-U", "palacio")

        def pg(prog, *a, **kw):
            kw.setdefault("capture_output", True)
            r = subprocess.run([str(pg_bin / (prog + exe)), *a], env=amb, **kw)
            if r.returncode:
                erro = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()
                raise RuntimeError(f"{prog} falhou: {erro[0][:160] if erro else r.returncode}")
            return (r.stdout or b"").decode("utf-8", "replace").strip()

        passo("initdb", lambda: pg("initdb", "-D", str(pg_dados), "-U", "palacio", "-A", "scram-sha-256",
                                   "-E", "UTF8", "--no-locale", f"--pwfile={trabalho / 'senha'}"))
        # sem tubos: o postgres os herdaria e o subprocess esperaria para sempre no Windows
        mudo = dict(capture_output=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        passo("partida_do_postgres", lambda: pg("pg_ctl", "-D", str(pg_dados), "-w", "-l", str(trabalho / "pg.log"),
                                                "-o", f"-p {porta} -h 127.0.0.1", "start", **mudo))
        try:
            pg("psql", *alvo, "-d", "postgres", "-qc", "CREATE DATABASE palacio")
            passo("restauracao_do_banco", lambda: pg("psql", *alvo, "-d", "palacio", "-q", "-v", "ON_ERROR_STOP=1",
                                                     "-1", "-f", str(sql)))

            def contar():
                nomes = pg("psql", *alvo, "-d", "palacio", "-tAc",
                           "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1").split()
                return {n: int(pg("psql", *alvo, "-d", "palacio", "-tAc", f'SELECT count(*) FROM public."{n}"'))
                        for n in nomes}

            saida["banco"]["linhas"] = passo("contagens", contar)
            url = f"postgresql://palacio:{senha}@127.0.0.1:{porta}/palacio"

            def cadeia():
                from palacio.store import Store

                s = Store(url)
                try:
                    return s.verify_audit()
                finally:
                    s.close()

            saida["banco"]["cadeia_integra"] = passo("cadeia_de_auditoria", cadeia)
            saida["api"] = passo("api", lambda: api(app, ambiente(app, url, secrets.token_hex(24)), tempos))
            saida["banco"]["cadeia_integra_depois_da_api"] = cadeia()
        finally:
            pg("pg_ctl", "-D", str(pg_dados), "-w", "-m", "fast", "stop", **mudo)
    finally:
        if manter:
            # os dados restaurados não ficam: só os clones, para o build do frontend
            for sobra in (pg_dados, trabalho / "pesquisa", trabalho / "app" / "data", trabalho / "banco.sql",
                          trabalho / "senha", trabalho / "pg.log", trabalho / "api.log"):
                if sobra.is_dir():
                    apagar(sobra)
                else:
                    sobra.unlink(missing_ok=True)
        else:
            apagar(trabalho)
    tempos["total"] = round(time.perf_counter() - total, 2)
    c, p, b = saida["carteiras"], saida["pesquisa"], saida["banco"]
    saida["aprovado"] = bool(c["integras"] == c["carteiras"] and c["cadeias_integras"] == c["com_auditoria"]
                             and not p["divergentes"] and p["sqlite_integros"] == p["sqlite"]
                             and b["cadeia_integra"] and b["cadeia_integra_depois_da_api"]
                             and saida["api"]["agentes"])
    return saida


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--backups", type=Path, required=True)
    a.add_argument("--trabalho", type=Path, required=True)
    a.add_argument("--repo", type=Path, default=Path("."))
    a.add_argument("--commit", required=True)
    a.add_argument("--front-repo", type=Path)
    a.add_argument("--front-commit")
    a.add_argument("--pg-bin", type=Path)
    a.add_argument("--manter", action="store_true", help="mantém só os clones de código na pasta de trabalho")
    n = a.parse_args()
    r = ensaio(n.backups, n.trabalho, n.repo, n.commit, n.front_repo, n.front_commit, n.pg_bin, n.manter)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0 if r["aprovado"] else 1


if __name__ == "__main__":
    sys.exit(main())
