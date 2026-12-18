"""Fase 24-P, Missão 3: recuperação em processos locais REAIS, em pasta descartável: queda sem limpeza (os._exit), kill externo pelo
PID do próprio teste, reinicialização, checkpoint perdido/corrompido e janela limitada das chaves de idempotência.
Só mata processos que o próprio teste criou. Nada toca a produção; sem rede nem chaves."""
import json
import queue
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from palacio.mega_brain.memoria import MemoriaExperimental
from palacio.resiliencia.recuperacao import Checkpoint, Idempotencia
from palacio.store import Store

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "research/fase24/excelencia_24p/worker_homologacao.py"


def rodar(pasta, ini, fim, *extra, esperar=True):
    cmd = [sys.executable, "-I", str(WORKER), str(pasta), str(ini), str(fim), *extra]
    if not esperar:
        return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=180)
    return p


def ciclos(saida):
    return {int(l.split()[1]): l.split()[2] for l in saida.splitlines() if l.startswith("CICLO")}


def contadores(saida):
    l = next(x for x in saida.splitlines() if x.startswith("PAINEL"))
    return eval(l[len("PAINEL "):])        # noqa: S307  (saída do próprio worker de teste)


def estado_do_banco(pasta):
    s = Store(Path(pasta) / "palacio.db")
    reunioes = [m["at"] for m in s.events("meeting")]
    return {"reunioes": len(reunioes), "unicas": len(set(reunioes)), "fills": len(s.fills()), "auditoria": s.verify_audit()}


def test_queda_sem_limpeza_depois_de_gravar_a_reuniao_nao_duplica(tmp_path):
    a = rodar(tmp_path, 0, 4, "--queda", "depois_do_pipeline:2")
    assert a.returncode == 137 and ciclos(a.stdout) == {0: "processado"}                    # morreu no ciclo 1, depois do pipeline
    b = rodar(tmp_path, 0, 4)
    assert b.returncode == 0, b.stderr[-500:]
    r = ciclos(b.stdout)
    assert r[0] == "ignorado" and r[1] == "recuperado" and r[2] == r[3] == "processado"
    est = estado_do_banco(tmp_path)
    assert est["reunioes"] == est["unicas"] == 4 and est["fills"] <= 1 and est["auditoria"]


def test_queda_antes_do_pipeline_reprocessa_uma_unica_vez(tmp_path):
    a = rodar(tmp_path, 0, 3, "--queda", "antes_do_pipeline:2")
    assert a.returncode == 137
    b = rodar(tmp_path, 0, 3)
    assert ciclos(b.stdout) == {0: "ignorado", 1: "processado", 2: "processado"}
    est = estado_do_banco(tmp_path)
    assert est["reunioes"] == est["unicas"] == 3


def test_kill_externo_pelo_pid_no_meio_do_ciclo(tmp_path):
    proc = rodar(tmp_path, 0, 4, "--dormir", "depois_do_pipeline:2", esperar=False)
    linhas: queue.Queue = queue.Queue()
    threading.Thread(target=lambda: [linhas.put(l) for l in proc.stdout], daemon=True).start()
    try:
        vistos = []
        while True:
            l = linhas.get(timeout=90)
            vistos.append(l.strip())
            if l.startswith("PRONTO"):
                break
    finally:
        proc.kill()                                                    # só o processo que ESTE teste criou
        proc.wait(timeout=30)
    assert proc.returncode != 0 and "CICLO 0 processado" in vistos
    b = rodar(tmp_path, 0, 4)
    assert ciclos(b.stdout) == {0: "ignorado", 1: "recuperado", 2: "processado", 3: "processado"}
    assert estado_do_banco(tmp_path)["reunioes"] == estado_do_banco(tmp_path)["unicas"] == 4


def test_janela_limitada_evento_antigo_nao_reprocessa_depois_que_a_chave_expira(tmp_path):
    a = rodar(tmp_path, 0, 10, "--max-chaves", "3")
    assert all(v == "processado" for v in ciclos(a.stdout).values())
    idem = json.loads(json.loads((tmp_path / "idem.json").read_text())["estado"])["vistas"]
    assert len(idem) == 3 and not any(k.endswith(":" + str(0)) for k in idem), "a janela deveria ter descartado as chaves antigas"
    antes = estado_do_banco(tmp_path)
    b = rodar(tmp_path, 0, 6, "--max-chaves", "3")                      # reapresenta eventos de 6 a 10 ciclos atrás (fora da janela)
    assert set(ciclos(b.stdout).values()) == {"ignorado"}
    c = contadores(b.stdout)
    assert c["processados"] == 0 and c["ignorados_antigos"] >= 3, c      # quem barrou foi a marca-d'água, não a chave expirada
    assert estado_do_banco(tmp_path) == antes


def test_idempotencia_sozinha_repete_depois_da_janela_por_isso_existe_a_marca_dagua(tmp_path):
    """Limite do componente isolado, dito às claras: fora da janela a chave é esquecida e o efeito se repetiria."""
    idem = Idempotencia(Checkpoint(tmp_path / "i.json"), max_chaves=3)
    feitos = []
    for k in range(6):
        idem.uma_vez(f"c{k}", lambda k=k: feitos.append(k))
    idem.uma_vez("c0", lambda: feitos.append("c0-de-novo"))
    assert feitos[-1] == "c0-de-novo" and len(idem.vistas) == 3


def test_checkpoint_perdido_ou_corrompido_o_banco_continua_sendo_a_fonte_da_verdade(tmp_path):
    rodar(tmp_path, 0, 4)
    antes = estado_do_banco(tmp_path)
    for f in tmp_path.glob("*.json*"):
        f.unlink()                                                       # perda total do checkpoint e do .bak
    b = rodar(tmp_path, 0, 4)
    assert b.returncode == 0 and set(ciclos(b.stdout).values()) == {"recuperado"}
    assert estado_do_banco(tmp_path) == antes                            # nenhuma reunião, ordem ou execução duplicada
    est = tmp_path / "estado.json"
    est.write_text(est.read_text()[:30])                                 # arquivo truncado (queda durante a escrita sem a escrita atômica)
    c = rodar(tmp_path, 0, 6)
    assert c.returncode == 0 and ciclos(c.stdout)[4] == ciclos(c.stdout)[5] == "processado"
    assert estado_do_banco(tmp_path)["reunioes"] == 6


def test_memorias_persistem_e_continuam_integras_depois_de_queda(tmp_path):
    rodar(tmp_path, 0, 5, "--queda", "depois_de_concluir:3")
    assert MemoriaExperimental(tmp_path / "mega.db").cadeia_integra()
    s = Store(tmp_path / "palacio.db")
    assert s.verify_audit() and s.recall("MAGNUS", 5) is not None
    import sqlite3
    assert sqlite3.connect(tmp_path / "incidentes.db").execute("SELECT COUNT(*) FROM incidentes").fetchone()[0] >= 0


def test_so_a_pasta_descartavel_foi_tocada(tmp_path):
    """O worker grava apenas dentro da pasta recebida; nenhum arquivo 'data/' ou banco de produção do repositório é criado."""
    antes = {p for p in (ROOT / "data").glob("*")} if (ROOT / "data").exists() else set()
    rodar(tmp_path, 0, 2)
    depois = {p for p in (ROOT / "data").glob("*")} if (ROOT / "data").exists() else set()
    assert antes == depois
    assert {p.name for p in tmp_path.iterdir()} >= {"palacio.db", "estado.json", "idem.json", "mega.db", "incidentes.db"}
