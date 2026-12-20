#!/usr/bin/env python3
"""Ensaio do rollback com Docker (GitHub Actions). Só dados fictícios; corretora falsa; rede sem saída.

Pré-requisito: imagens palacio-quant-ai:pre-final (versão antiga), palacio-quant-ai:ensaio-novo e
palacio-quant-ai-frontend:pre-final (substituto). Rodar na raiz do repositório:
    python3 infra/ensaio_rollback/ensaio.py [cenario ...]
"""
import base64
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

RAIZ = Path.cwd()
TMP = Path(tempfile.mkdtemp(prefix="ensaio-"))
ANTIGA, NOVA = "pre-final", "ensaio-novo"
ARQUIVOS = ["docker-compose.yml", "infra/docker-compose.vps.yml", "infra/docker-compose.frontend.yml",
            "infra/docker-compose.sombra.yml", "infra/docker-compose.release.yml"]
VOLUME = "palacio-quant-ai_palacio-data"
APP = ["api", "worker", "telegram", "backup-contas"]
TEMPOS: dict[str, float] = {}
NOTAS: list[str] = []
palco = RAIZ


def log(texto):
    print(texto, flush=True)


def rodar(cmd, *, ok=True, env=None, cwd=None, timeout=900):
    r = subprocess.run(cmd, cwd=cwd or palco, env={**os.environ, **(env or {})}, capture_output=True, text=True,
                       timeout=timeout)
    if ok and r.returncode:
        raise AssertionError(f"comando falhou ({r.returncode}): {' '.join(map(str, cmd))[-250:]} :: "
                             f"{(r.stdout + r.stderr)[-900:]}")
    return r


def dc(*args, tag=NOVA, env=None, **kw):
    arquivos = [a for f in [*ARQUIVOS, str(TMP / "compose.ensaio.yml")] for a in ("-f", f)]
    return rodar(["docker", "compose", *arquivos, *args],
                 env={"PALACIO_RELEASE": tag, "PALACIO_FRONT_RELEASE": ANTIGA, **(env or {})}, **kw)


def resultado(saida: str):
    return json.loads([x for x in saida.splitlines() if x.startswith("RESULTADO ")][-1][10:])


def motorista(*args, servico="worker"):
    return resultado(dc("exec", "-T", servico, "python", "/ensaio/motorista.py", *args).stdout)


def avulso(*args, tag=ANTIGA):
    """Fora dos serviços (funciona com tudo parado)."""
    return resultado(rodar(["docker", "run", "--rm", "--network", "palacio-quant-ai_default", "-v",
                            f"{VOLUME}:/app/data", "-v", f"{TMP}:/ensaio:ro", "-e", "PYTHONPATH=/ensaio",
                            "--entrypoint", "python", f"palacio-quant-ai:{tag}", "/ensaio/motorista.py", *args]).stdout)


def estado():
    return avulso("estado")


def corretora(**corpo):
    return avulso("controle", json.dumps(corpo))


def ate(descricao, condicao, limite=150):
    fim = time.time() + limite
    while True:
        valor = condicao()
        if valor:
            return valor
        assert time.time() < fim, f"não aconteceu em {limite}s: {descricao}"
        time.sleep(1)


def saudavel(servico, tag):
    if servico == "api":
        cmd = ["python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=4)"]
    else:
        cmd = ["python", "-m", "palacio", "healthcheck"]
    return dc("exec", "-T", servico, *cmd, tag=tag, ok=False).returncode == 0


def subir(tag, *servicos, env=None):
    dc("up", "-d", "--no-build", "--no-deps", "--force-recreate", *servicos, tag=tag, env=env)


def parar():
    dc("stop", *APP)


def preparar(nome):
    """Ambiente novo: repositório limpo, volumes vazios, versão ANTIGA no ar e corretora falsa."""
    global palco
    log(f"\n===== {nome}: preparando =====")
    if palco != RAIZ:
        dc("down", "-v", "--remove-orphans", "-t", "5", ok=False)
    palco = TMP / f"palco-{nome}"
    cabeca = rodar(["git", "rev-parse", "HEAD"], cwd=RAIZ).stdout.strip()
    rodar(["git", "clone", "--quiet", str(RAIZ), str(palco)], cwd=TMP)
    rodar(["git", "checkout", "--quiet", "--detach", cabeca])
    (palco / ".env").write_text(
        f"POSTGRES_PASSWORD={secrets.token_hex(24)}\nPALACIO_API_TOKEN={secrets.token_hex(24)}\n"
        f"PALACIO_CREDENCIAIS_CHAVE={base64.b64encode(secrets.token_bytes(32)).decode()}\n"
        "FRONT_API_URL=http://localhost\nSUPABASE_URL=https://ficticio.invalid\nFRONT_SUPABASE_PUBLISHABLE_KEY=ficticia\n")
    (palco / "backups" / "contas").mkdir(parents=True)
    rodar(["sudo", "chown", "1000", str(palco / "backups" / "contas")])
    dc("up", "-d", "--wait", "postgres", "redis", tag=ANTIGA)
    subir(ANTIGA, "corretora")
    subir(ANTIGA, "api")
    ate("api antiga", lambda: saudavel("api", ANTIGA))
    subir(ANTIGA, "worker", "telegram", "frontend", "backup-contas")
    ate("trabalhador antigo", lambda: saudavel("worker", ANTIGA))


def banco_de(conta):
    return motorista("arquivo", conta)


def conta_com_compra(conta, symbol):
    motorista("conectar", conta)
    r = motorista("comprar", conta, symbol)
    assert r.get("resultado") == "enviada" and r.get("status") == "executada", r
    return banco_de(conta)


def migrar():
    """Implanta a versão nova por cima do mesmo volume; o trabalhador migra os bancos ao abrir."""
    t = time.time()
    parar()
    subir(NOVA, "api")
    ate("api nova", lambda: saudavel("api", NOVA))
    subir(NOVA, "worker", "telegram", "backup-contas")
    ate("trabalhador novo", lambda: saudavel("worker", NOVA))
    ate("bancos migrados", lambda: all(len(c["chave"]) == 3 for c in estado().values()))
    TEMPOS.setdefault("migrar", time.time() - t)


def vendeu(banco, symbol):
    c = estado()[banco]
    return (symbol not in c["carteira"]["positions"]
            and any(o[2] == "SELL" and o[1] == symbol and o[3] == "executada" for o in c["ordens"]))


def conferir_contra_corretora(rotulo):
    """Nada perdido: toda ordem e todo negócio da corretora estão no banco da conta certa, e vice-versa."""
    bancos, na_corretora = estado(), corretora()["ordens"]
    total_ordens = total_negocios = 0
    for banco, c in bancos.items():
        assert c["integridade"] == "ok", (rotulo, banco, c)
    for chave, ordens in na_corretora.items():
        if not ordens:
            continue
        cids = {o["clientOrderId"] for o in ordens}
        donos = [n for n, c in bancos.items() if cids & {o[0] for o in c["ordens"]}]
        assert len(donos) == 1, (rotulo, "ordens da corretora sem banco", chave[0], cids)
        c = bancos[donos[0]]
        assert cids == {o[0] for o in c["ordens"]}, (rotulo, "ordens diferem", c["ordens"])
        negocios = {(f["tradeId"], o["clientOrderId"]) for o in ordens for f in o["fills"]}
        assert negocios == {(e[0], e[1]) for e in c["execucoes"]}, (rotulo, "execuções diferem", c["execucoes"])
        total_ordens += len(cids)
        total_negocios += len(negocios)
    assert total_ordens == sum(len(c["ordens"]) for c in bancos.values()), (rotulo, "há ordem só no banco")
    return total_ordens, total_negocios


def preservado(antes, depois, rotulo):
    for banco, a in antes.items():
        d = depois[banco]
        assert {tuple(e) for e in a["execucoes"]} <= {tuple(e) for e in d["execucoes"]}, (rotulo, "execução sumiu", banco)
        assert {o[0] for o in a["ordens"]} <= {o[0] for o in d["ordens"]}, (rotulo, "ordem sumiu", banco)
        assert d["auditoria"][:len(a["auditoria"])] == a["auditoria"], (rotulo, "trilha de auditoria mudou", banco)


def rollback(modo=None, *, extra_env=None, processo=False):
    guarda = TMP / f"guarda-{palco.name}"
    env = {"GUARDA": str(guarda), "COMPOSE_EXTRA": str(TMP / "compose.ensaio.yml"), **(extra_env or {})}
    script = "infra/rollback.sh" if (palco / "infra/rollback.sh").exists() else str(guarda / "rollback.sh")
    cmd = ["bash", script, *([modo] if modo else [])]
    if processo:
        return subprocess.Popen(cmd, cwd=palco, env={**os.environ, **env}, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
    r = rodar(cmd, env=env, ok=False)
    r.tudo = r.stdout + r.stderr
    log(f"$ {' '.join(cmd)}  -> {r.returncode}\n{r.tudo}")
    return r


def operador_ignora_o_erro():
    """Sobe a versão antiga à mão, como se o erro não tivesse existido, e derruba o preço."""
    enviadas, antes = corretora()["enviadas"], estado()
    subir(ANTIGA, "api", "worker", "backup-contas")
    corretora(preco={"BTCUSDT": "47000"})
    time.sleep(45)
    r = dc("logs", "--no-color", "--tail", "200", "api", "worker", tag=ANTIGA)
    assert "FileExistsError" in r.stdout + r.stderr, (r.stdout + r.stderr)[-1500:]
    assert not saudavel("api", ANTIGA), "a API antiga subiu apesar da barreira"
    assert corretora()["enviadas"] == enviadas, "a versão antiga ENVIOU ordem"
    assert estado() == antes, "a versão antiga alterou os bancos"
    log("versão antiga não sobe (FileExistsError); em 45 s, 0 ordens enviadas e bancos iguais")
    parar()


def religar_atual(banco):
    t = time.time()
    r = rollback("--voltar-atual")
    assert r.returncode == 0, r.tudo
    TEMPOS.setdefault("voltar_atual", time.time() - t)
    ate("stop-loss da versão atual vende", lambda: vendeu(banco, "BTCUSDT"))


# ---------------------------------------------------------------- cenários
def principal():
    """Passos 1 a 9."""
    preparar("principal")                                                    # 1
    a = conta_com_compra("conta-a", "BTCUSDT")                               # 2 (código antigo)
    b = conta_com_compra("conta-b", "ETHUSDT")
    dados_antigos = estado()
    assert all(c["chave"] == ["trade_id"] for c in dados_antigos.values())
    migrar()                                                                 # 3
    preservado(dados_antigos, estado(), "migração")
    c = conta_com_compra("conta-c", "ETHUSDT")                               # 4 (código novo)
    corretora(preco={"ETHUSDT": "2300"})
    ate("stop-loss novo vende ETH de b e c", lambda: vendeu(b, "ETHUSDT") and vendeu(c, "ETHUSDT"))
    corretora(preco={"ETHUSDT": "2500"})
    motorista("conectar", "conta-d")
    d = banco_de("conta-d")
    n = corretora()["enviadas"]
    corretora(atraso=8)                                                      # 5: mata no meio do envio
    dc("exec", "-d", "worker", "python", "/ensaio/motorista.py", "comprar", "conta-d", "BTCUSDT")
    ate("ordem chegou à corretora", lambda: corretora()["enviadas"] == n + 1, 30)
    dc("kill", "api", "worker", "backup-contas")
    dc("stop", "telegram")
    corretora(atraso=0)
    meio = estado()
    assert [o[3] for o in meio[d]["ordens"]] == ["enviando"] and not meio[d]["execucoes"], meio[d]
    log("morto no meio do envio: ordem 'enviando' no banco, executada na corretora, sem execução local")

    r = rollback()                                                           # ordem sem resultado: recusa
    assert r.returncode == 1 and "ordem sem resultado" in r.tudo, r.tudo
    assert rollback("--voltar-atual").returncode == 0                        # a versão atual resolve antes de voltar
    ate("versão atual resolve a ordem interrompida",
        lambda: [o[3] for o in estado()[d]["ordens"]] == ["executada"])
    meio = estado()
    NOTAS.append("principal: rollback recusado com ordem sem resultado; resolvida na versão atual antes de voltar")
    t = time.time()
    r = rollback()                                                           # 6 e 7
    TEMPOS["rollback"] = time.time() - t
    assert r.returncode == 0, r.tudo
    NOTAS.append("rollback.sh: " + " | ".join(x for x in r.stdout.splitlines() if x.startswith("[t+")))
    for servico in ("api", "worker"):
        cid = dc("ps", "-aq", servico, tag=ANTIGA).stdout.strip()
        imagem = rodar(["docker", "inspect", "-f", "{{.Config.Image}}", cid]).stdout.strip()
        assert imagem == f"palacio-quant-ai:{ANTIGA}", (servico, imagem)
    assert rodar(["git", "rev-parse", "--short=7", "HEAD"]).stdout.strip() == "82f58e3"
    ate("versão antiga mantém a ordem resolvida",
        lambda: [o[3] for o in estado()[d]["ordens"]] == ["executada"])
    depois = estado()                                                        # 8
    assert all(x["chave"] == ["trade_id"] for x in depois.values()), depois
    preservado(meio, depois, "reversão")
    for banco in (a, b, c):
        for campo in ("ordens", "execucoes"):
            assert depois[banco][campo] == meio[banco][campo], (banco, campo)
        for campo in ("cash", "positions", "avg_cost", "protection", "entry_id"):
            assert depois[banco]["carteira"][campo] == meio[banco]["carteira"][campo], (banco, campo)
    assert "BTCUSDT" in depois[d]["carteira"]["positions"] and "BTCUSDT" in depois[a]["carteira"]["positions"]
    for conta in ("conta-a", "conta-b", "conta-c", "conta-d"):
        conferido = motorista("conferir", conta)
        assert conferido == {"ok": True, "problemas": [], "parada": False, "auditoria_integra": True}, (conta, conferido)
    n_ordens, n_negocios = conferir_contra_corretora("depois do rollback")

    corretora(preco={"BTCUSDT": "47000"})                                    # 9
    ate("stop-loss antigo vende BTC de a e d", lambda: vendeu(a, "BTCUSDT") and vendeu(d, "BTCUSDT"))
    e = conta_com_compra("conta-e", "ETHUSDT")
    assert "ETHUSDT" in estado()[e]["carteira"]["positions"]
    f_ordens, f_negocios = conferir_contra_corretora("operando na versão antiga")
    NOTAS.append(f"principal: 9 passos OK; após reverter {n_ordens} ordens/{n_negocios} negocios iguais aos da "
                 f"corretora; após operar na antiga {f_ordens}/{f_negocios} (2 stops e 1 compra registrados)")


def colisao_e_parcial():
    """Colisão de trade_id numa conta (Testnet zerada); outras reversíveis: bancos parcialmente revertidos."""
    preparar("colisao")
    corretora(proximo_id=7000)
    a = conta_com_compra("conta-a", "BTCUSDT")
    b = conta_com_compra("conta-b", "ETHUSDT")
    migrar()
    corretora(proximo_id=7000)  # numeração reiniciada: a venda repete o número do negócio da compra
    corretora(preco={"BTCUSDT": "47000"})
    ate("venda com número repetido", lambda: vendeu(a, "BTCUSDT"))
    corretora(preco={"BTCUSDT": "50000"})
    negocios = estado()[a]["execucoes"]
    assert len(negocios) == 2 and len({x[0] for x in negocios}) == 1, negocios
    f = conta_com_compra("conta-f", "BTCUSDT")
    parar()
    antes = estado()
    r = rollback()
    assert r.returncode == 1 and "NÃO REVERTIDO" in r.tudo, r.tudo
    meio = estado()
    assert len(meio[a]["chave"]) == 3 and meio[b]["chave"] == ["trade_id"] and meio[f]["chave"] == ["trade_id"], meio
    preservado(antes, meio, "reversão parcial")
    assert not dc("ps", "-q", "--status", "running", *APP).stdout.strip(), "algo ficou no ar"
    operador_ignora_o_erro()
    religar_atual(f)
    preservado(meio, estado(), "volta à atual")
    ate("revertidos são migrados de novo", lambda: all(len(x["chave"]) == 3 for x in estado().values()))
    NOTAS.append("colisao/parcial: rollback.sh saiu 1 (1 banco não revertido, 2 revertidos); antiga subida à mão não "
                 "iniciou (FileExistsError) e enviou 0 ordens; --voltar-atual religou, remigrou e vendeu no stop")


def kill_na_migracao():
    preparar("migracao")
    conta_com_compra("conta-a", "BTCUSDT")
    conta_com_compra("conta-b", "ETHUSDT")
    antes = estado()
    parar()
    subir(NOVA, "worker", env={"PALACIO_ENSAIO_TRAVAR": "DROP TABLE tn_execucoes_antiga|2"})
    ate("migração travada no 2º banco", lambda: "ENSAIO_TRAVADO" in dc("logs", "--no-color", "worker").stdout, 90)
    dc("kill", "worker")
    meio = estado()
    assert sorted(len(c["chave"]) for c in meio.values()) == [1, 3], meio
    for banco, c in meio.items():
        assert c["integridade"] == "ok" and c["execucoes"] == antes[banco]["execucoes"] \
            and c["ordens"] == antes[banco]["ordens"], (banco, c)
    r = rollback()
    assert r.returncode == 0 and "nada a fazer" in r.tudo and ": revertido" in r.tudo, r.tudo
    depois = estado()
    assert all(c["chave"] == ["trade_id"] for c in depois.values())
    preservado(antes, depois, "kill na migração")
    conferir_contra_corretora("kill na migração")
    NOTAS.append("kill na migracao (antes do COMMIT do 2o banco): 1 banco migrado e 1 intacto, nada perdido; "
                 "rollback.sh concluiu")


def kill_na_reversao():
    preparar("reversao")
    a = conta_com_compra("conta-a", "BTCUSDT")
    conta_com_compra("conta-b", "ETHUSDT")
    migrar()
    parar()
    antes = estado()
    (TMP / "trava.env").write_text("PALACIO_ENSAIO_TRAVAR=DROP TABLE tn_execucoes_nova|2\n")  # o valor tem espaços
    extra = f"-v {TMP}:/ensaio:ro -e PYTHONPATH=/ensaio --env-file {TMP}/trava.env"
    p = rollback(extra_env={"REVERSOR_ARGS": extra}, processo=True)
    ate("reversor travado no 2º banco",
        lambda: "ENSAIO_TRAVADO" in rodar(["docker", "logs", "palacio-reversor"], ok=False).stdout, 90)
    rodar(["docker", "kill", "palacio-reversor"])
    saida = p.communicate(timeout=120)[0]
    log(saida)
    assert p.returncode != 0 and "NÃO concluída" in saida, (p.returncode, saida)
    meio = estado()
    assert sorted(len(c["chave"]) for c in meio.values()) == [1, 3], meio
    assert all(c["integridade"] == "ok" for c in meio.values())
    preservado(antes, meio, "kill na reversão")
    operador_ignora_o_erro()
    r = rollback()
    assert r.returncode == 0, r.tudo
    preservado(antes, estado(), "reversão repetida")
    ate("stop-loss antigo vende depois da repetição", lambda: vendeu(a, "BTCUSDT"))
    conferir_contra_corretora("depois da reversão repetida")
    NOTAS.append(f"kill -9 do reversor no 2o banco: rollback.sh saiu {p.returncode}; 1 revertido e 1 não, íntegros; "
                 "antiga subida à mão não iniciou; repetir rollback.sh concluiu e o stop antigo registrou a venda")


def versao_incompativel():
    """Sem o rollback.sh: a versão antiga sobre o banco novo. Reproduz o envio sem registro."""
    preparar("incompativel")
    conta_com_compra("conta-a", "BTCUSDT")
    motorista("conectar", "conta-b")
    b = banco_de("conta-b")
    migrar()
    parar()
    subir(ANTIGA, "api")
    ate("api antiga sobe sobre banco novo", lambda: saudavel("api", ANTIGA))
    subir(ANTIGA, "worker")
    ate("trabalhador antigo sobe sobre banco novo", lambda: saudavel("worker", ANTIGA))
    n = corretora()["enviadas"]
    r = motorista("comprar", "conta-b", "ETHUSDT")
    time.sleep(20)
    c = estado()[b]
    assert "ON CONFLICT" in r.get("excecao", ""), r
    assert corretora()["enviadas"] == n + 1 and not c["execucoes"] and not c["carteira"]["positions"], (r, c)
    NOTAS.append(f"incompativel (SEM rollback.sh): a antiga sobe no banco novo, envia a ordem e falha ao registrar "
                 f"({r['excecao'][:90]}); banco após 20 s: {[o[3] for o in c['ordens']]}, 0 execuções, sem posição")


CENARIOS = {"principal": principal, "colisao": colisao_e_parcial, "migracao": kill_na_migracao,
            "reversao": kill_na_reversao, "incompativel": versao_incompativel}

if __name__ == "__main__":
    for arquivo in (RAIZ / "infra" / "ensaio_rollback").iterdir():
        if arquivo.is_file():
            shutil.copy(arquivo, TMP)
    shutil.copytree(RAIZ / "tests", TMP / "testes")
    os.chmod(TMP, 0o755)
    os.environ.update(COMPOSE_PROJECT_NAME="palacio-quant-ai", ENSAIO_DIR=str(TMP), TESTES_DIR=str(TMP / "testes"))
    falhas = []
    for nome in sys.argv[1:] or CENARIOS:
        t = time.time()
        try:
            CENARIOS[nome]()
            TEMPOS[f"cenario_{nome}"] = time.time() - t
            log(f"===== {nome}: OK =====")
        except Exception as exc:  # noqa: BLE001 - um cenário não esconde o resultado dos outros
            traceback.print_exc()
            falhas.append(nome)
            linha = [f.lineno for f in traceback.extract_tb(exc.__traceback__)]
            registros = dc("logs", "--no-color", "--tail", "25", "api", "worker", "corretora", ok=False).stdout
            log(registros)
            texto = f"linhas {linha}: {str(exc)[:1500]}\n{registros[-1500:]}"
            print(f"::error title=ensaio {nome}::" + texto.replace("%", "%25").replace("\n", "%0A"), flush=True)
    for nota in NOTAS:
        print("::notice title=ensaio::" + nota.replace("%", "%25").replace("\n", "%0A"), flush=True)
    print("::notice title=tempos (s)::" + ", ".join(f"{k}={v:.1f}" for k, v in TEMPOS.items()), flush=True)
    print(f"::notice title=resultado::cenários: {len(sys.argv[1:] or CENARIOS)}, falhas: {falhas or 'nenhuma'}")
    sys.exit(1 if falhas else 0)
