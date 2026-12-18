"""Valida o contêiner descartável do engenheiro autônomo (24-R) NO LINUX, com Docker real. Cada restrição é provada por uma sonda que
tenta violá-la e precisa falhar. Saída: anotações do Actions + JSON. Uso: validar_container.py (imagem palacio-sandbox:24r já construída)."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(Path(__file__).parent)]
from anotar import notice  # noqa: E402
from palacio.autonomo import conteiner as C  # noqa: E402

pol = C.PoliticaConteiner()
work = Path(tempfile.mkdtemp(prefix="sandbox24r_"))
os.chmod(work, 0o777)                                            # o usuário 65534 precisa escrever na pasta de trabalho montada
res: dict[str, dict] = {}


def sonda(nome: str, codigo: str, esperado, extra: list[str] | None = None, timeout=90, env=None):
    cmd = [*C.argv_restrito(work, pol), *(extra or []), "python", "-c", codigo]
    cmd = cmd[:len(C.argv_restrito(work, pol))] if False else cmd
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env={**os.environ, **(env or {})})
    out = (p.stdout + p.stderr).strip()[-300:]
    ok = esperado(p.returncode, out)
    res[nome] = {"ok": bool(ok), "codigo_saida": p.returncode, "saida": out}


def esperar_texto(t):
    return lambda rc, out: rc == 0 and t in out


sonda("executa_python", "print('OLA')", esperar_texto("OLA"))
sonda("usuario_sem_privilegio", "import os;print('UID',os.getuid())", esperar_texto("UID 65534"))
sonda("rede_bloqueada", "import socket\ntry:\n socket.create_connection(('1.1.1.1',53),3);print('CONECTOU')\nexcept OSError as e:\n print('BLOQUEADO',type(e).__name__)",
      esperar_texto("BLOQUEADO"))
sonda("raiz_somente_leitura", "try:\n open('/etc/violacao','w').write('x');print('ESCREVEU')\nexcept OSError as e:\n print('NEGADO',e.errno)", esperar_texto("NEGADO"))
sonda("tmp_gravavel_e_limitado", "open('/tmp/a','w').write('x'*1000);print('TMP_OK')", esperar_texto("TMP_OK"))
sonda("pasta_de_trabalho_gravavel", "open('/work/saida.txt','w').write('x');print('WORK_OK')", esperar_texto("WORK_OK"))
sonda("sem_capacidades", "print([l for l in open('/proc/self/status') if l.startswith('CapEff')][0].strip())",
      lambda rc, out: rc == 0 and out.endswith("0000000000000000"))
sonda("sem_novos_privilegios", "print([l for l in open('/proc/self/status') if l.startswith('NoNewPrivs')][0].strip())",
      lambda rc, out: rc == 0 and out.endswith("1"))
sonda("ambiente_do_hospedeiro_nao_vaza", "import os;print('SEGREDO' if 'SEGREDO_DO_HOSPEDEIRO' in os.environ else 'LIMPO')", esperar_texto("LIMPO"),
      env={"SEGREDO_DO_HOSPEDEIRO": "valor-de-teste"})
sonda("so_uma_montagem_do_hospedeiro",
      "import os;print('HOME_VISIVEL' if os.path.exists('/home/runner') or os.path.exists('/var/run/docker.sock') else 'ISOLADO')", esperar_texto("ISOLADO"))
sonda("memoria_limitada_256m", "b=bytearray(600*1024*1024);print('ALOCOU')", lambda rc, out: rc != 0 and "ALOCOU" not in out)
sonda("processos_limitados",
      "import os,time\nn=0\ntry:\n for _ in range(400):\n  pid=os.fork()\n  if pid==0:\n   time.sleep(8);os._exit(0)\n  n+=1\nexcept OSError as e:\n print('LIMITE',n)\nelse:\n print('SEM_LIMITE',n)",
      lambda rc, out: "LIMITE" in out and "SEM_LIMITE" not in out)
sonda("cpu_limitada_a_meio_nucleo",
      "import time,threading\nt0=time.time();\ndef g():\n while time.time()-t0<4: pass\nth=[threading.Thread(target=g) for _ in range(1)]\n[t.start() for t in th];[t.join() for t in th]\nimport os\nu=os.times();print('RAZAO',round((u.user+u.system)/(time.time()-t0),2))",
      lambda rc, out: rc == 0 and "RAZAO" in out and float(out.split("RAZAO")[1].split()[0]) <= 0.75)

# pytest dentro do contêiner: um teste que passa e outro que falha; o código de saída precisa refletir
(work / "test_bom.py").write_text("def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8")
p = subprocess.run(C.comando(work, pol), capture_output=True, text=True, timeout=120)
res["pytest_no_conteiner_passa"] = {"ok": p.returncode == 0 and "1 passed" in p.stdout, "codigo_saida": p.returncode, "saida": p.stdout[-200:]}
(work / "test_ruim.py").write_text("def test_ruim():\n    assert False\n", encoding="utf-8")
p = subprocess.run(C.comando(work, pol), capture_output=True, text=True, timeout=120)
res["pytest_no_conteiner_detecta_falha"] = {"ok": p.returncode != 0 and "1 failed" in p.stdout, "codigo_saida": p.returncode, "saida": p.stdout[-200:]}
r = C.testes(work, pol)
res["funcao_testes_usa_docker_real"] = {"ok": r.returncode != 0, "codigo_saida": r.returncode, "saida": r.stdout[-120:]}

falhou = [k for k, v in res.items() if not v["ok"]]
notice("LINUX contêiner", f"{len(res) - len(falhou)}/{len(res)} sondas ok; falharam: {falhou or 'nenhuma'}\n" + json.dumps(res, ensure_ascii=False, indent=0)[:50000], erro=bool(falhou))
sys.exit(1 if falhou else 0)
