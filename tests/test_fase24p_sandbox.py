"""Fase 24-P, Missão 4: isolamento do engenheiro autônomo — limites de CPU/memória reais no sandbox de processo e comando de contêiner
descartável (testado como texto: sem Docker nesta máquina). Sem IA paga; sem credenciais; sem publicação em produção."""
import shutil

import pytest

from palacio.autonomo import conteiner as K, niveis
from palacio.autonomo.limites import Limites
from palacio.autonomo import revisor as R
from palacio.autonomo.sandbox import Sandbox


def test_sandbox_normal_passa_com_os_limites_ativos():
    sb = Sandbox({"test_a.py": "def test_a():\n    assert 1 + 1 == 2\n"}, Limites(memoria_mb=400, cpu_s=20))
    try:
        r = sb.testes(60)
        assert r.passou and r.n_passou == 1
    finally:
        sb.limpar()


def test_limite_de_memoria_impede_alocacao_gigante_sem_afetar_o_hospedeiro():
    sb = Sandbox({"test_m.py": "def test_mem():\n    x = bytearray(1_500_000_000)\n    assert len(x) > 0\n"}, Limites(memoria_mb=300, cpu_s=20))
    try:
        r = sb.testes(60)
        assert not r.passou and "MemoryError" in r.saida, r.saida[-300:]
    finally:
        sb.limpar()


def test_limite_de_cpu_mata_laco_infinito_antes_do_timeout_geral():
    sb = Sandbox({"test_c.py": "def test_cpu():\n    while True:\n        pass\n"}, Limites(memoria_mb=300, cpu_s=2))
    try:
        r = sb.testes(45)
        assert not r.passou and r.falhas != ("TIMEOUT",), "deveria ter sido morto pelo limite de CPU, não pelo prazo geral"
    finally:
        sb.limpar()


def test_sandbox_continua_sem_credenciais_de_producao(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "nao-deve-vazar")
    monkeypatch.setenv("PALACIO_CREDENCIAIS_CHAVE", "nao-deve-vazar")
    sb = Sandbox({"m.py": "import os\ndef vazou():\n    return sorted(k for k in os.environ if any(t in k.upper() for t in ('KEY', 'TOKEN', 'SECRET', 'ANTHROPIC', 'PASS')))\n"})
    try:
        assert sb.avaliar("m.vazou()") == "[]"
    finally:
        sb.limpar()


def test_comando_de_conteiner_tem_todas_as_restricoes(tmp_path):
    c = K.comando(tmp_path)
    j = " ".join(c)
    for exigido in ("--rm", "--pull never", "--network none", "--read-only", "--cap-drop ALL", "no-new-privileges", "--user 65534:65534",
                    "--cpus 0.5", "--memory 256m", "--memory-swap 256m", "--pids-limit 64"):
        assert exigido in j, exigido
    assert "--privileged" not in j and "--env-file" not in j and "host" not in c and "--volumes-from" not in j
    montagens = [c[i + 1] for i, x in enumerate(c) if x == "-v"]
    assert len(montagens) == 1 and montagens[0].endswith(":/work:rw")                       # só a pasta de trabalho temporária
    assert [x for x in c if x == "-e"] and all(not any(t in c[i + 1].upper() for t in ("KEY", "TOKEN", "SECRET", "PASS"))
                                               for i, x in enumerate(c) if x == "-e")      # nenhuma credencial repassada


def test_conteiner_recusa_pasta_protegida(tmp_path):
    with pytest.raises(niveis.Negado):
        K.comando(tmp_path / "config" / "x")


def test_sem_docker_o_conteiner_declara_indisponibilidade_em_vez_de_fingir(tmp_path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda n: None)
    assert K.disponivel() is False
    with pytest.raises(K.ConteinerIndisponivel):
        K.testes(tmp_path)


def test_geracao_e_aprovacao_continuam_separadas():
    """O engenheiro nunca importa nem instancia o revisor, e o revisor recusa autor == revisor."""
    import inspect
    from palacio.autonomo import engenheiro
    import ast
    importados = {n.module or "" for n in ast.walk(ast.parse(inspect.getsource(engenheiro))) if isinstance(n, ast.ImportFrom)}
    importados |= {a.name for n in ast.walk(ast.parse(inspect.getsource(engenheiro))) if isinstance(n, ast.Import) for a in n.names}
    assert not any("revisor" in m for m in importados), importados          # o gerador não importa o aprovador
    assert "revisor_id" in inspect.signature(R.revisar).parameters       # a identidade de quem revisa é verificada contra a do autor


def test_nao_existe_funcao_de_deploy_nem_publicacao_automatica():
    import inspect
    from palacio.autonomo import engenheiro, revisor, sandbox, conteiner
    for m in (engenheiro, revisor, sandbox, conteiner):
        fonte = inspect.getsource(m)
        assert "git push" not in fonte and "docker push" not in fonte and "scp " not in fonte
        assert not [n for n in dir(m) if n.startswith(("deploy", "publicar"))]
