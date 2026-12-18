"""Fase 24-R: índice de reuniões (otimização experimental), guarda de dados reais e contêiner restrito. Sem rede, sem Docker, sem dados reais."""
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from palacio.autonomo import conteiner as CT
from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "research/fase24/excelencia_24r"))


def _rodar(pasta, indice, ordem):
    amb = Ambiente(pasta, clock=lambda: C.AGORA.timestamp(), indice_reunioes=indice)
    saidas = []
    for i in ordem:
        saidas.append(amb.ciclo(replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio))["resultado"])
    cont = dict(amb.contadores)
    amb.fechar()
    return saidas, cont


def test_indice_de_reunioes_equivale_a_consulta_original(tmp_path):
    ordem = [0, 1, 2, 1, 0, 3, 3, 2, 4]                       # repetições e reenvio fora de ordem
    a = _rodar(tmp_path / "a", False, ordem)
    b = _rodar(tmp_path / "b", True, ordem)
    assert a == b
    assert a[1]["processados"] == 5 and a[1]["ignorados_duplicados"] + a[1]["ignorados_antigos"] + a[1]["recuperados_sem_reprocessar"] == 4


def test_indice_e_reconstruido_do_banco_apos_reinicio(tmp_path):
    amb = Ambiente(tmp_path, clock=lambda: C.AGORA.timestamp())
    amb.ciclo(replace(C.contexto_na_hora(0), portfolio=amb.broker.portfolio))
    amb.fechar()
    (tmp_path / "estado.json").unlink(missing_ok=True)          # checkpoint perdido: só o banco sabe
    (tmp_path / "estado.json.bak").unlink(missing_ok=True)
    (tmp_path / "idem.json").unlink(missing_ok=True)
    (tmp_path / "idem.json.bak").unlink(missing_ok=True)
    amb2 = Ambiente(tmp_path, clock=lambda: C.AGORA.timestamp())
    r = amb2.ciclo(replace(C.contexto_na_hora(0), portfolio=amb2.broker.portfolio))
    assert r["resultado"] == "recuperado"
    n = amb2.store.db.execute("SELECT COUNT(*) FROM audit WHERE event='meeting'")[0][0]
    amb2.fechar()
    assert n == 1


def test_sincrono_invalido_e_recusado(tmp_path):
    with pytest.raises(KeyError):
        Ambiente(tmp_path, sincrono="QUALQUER")


def test_leitor_real_nunca_carrega_periodo_reservado(tmp_path):
    from dados_reais import RESERVA_MS, ler
    linhas = ["t,o,h,l,c,v"] + [f"{RESERVA_MS + k * 3_600_000 - 5 * 3_600_000},1,2,0.5,1.5,10" for k in range(10)]
    (tmp_path / "BTCUSDT_1h.csv").write_text("\n".join(linhas), encoding="utf-8")
    velas = ler("BTCUSDT", tmp_path)
    assert len(velas) == 5 and max(c.open_time for c in velas) < RESERVA_MS


def test_contenir_argv_restrito_tem_todas_as_travas(tmp_path):
    argv = CT.argv_restrito(tmp_path, CT.PoliticaConteiner())
    for flag in ("--network", "none", "--read-only", "--cap-drop", "ALL", "no-new-privileges", "--pids-limit", "--memory", "--cpus", "--pull", "never"):
        assert flag in " ".join(argv), flag
    assert argv[-1] == CT.IMAGEM_PADRAO and "docker.sock" not in " ".join(argv)


def test_conteiner_recusa_pasta_protegida():
    from palacio.autonomo import niveis
    with pytest.raises(niveis.Negado):
        CT.argv_restrito(Path("projeto") / niveis.PROTEGIDOS[0].strip("/"), CT.PoliticaConteiner())
