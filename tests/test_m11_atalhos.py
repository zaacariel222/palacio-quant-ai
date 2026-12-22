import json
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "conhecimento"))
import kc_atalhos as AT  # noqa: E402
import kc_recepcao_privada as RP  # noqa: E402


def _mk(tmp_path, itens, gab):
    repo = tmp_path / "repo"; repo.mkdir(); subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    fora = tmp_path / "priv"; fora.mkdir()
    (fora / "p.json").write_text(json.dumps({"itens": itens}), encoding="utf-8")
    (fora / "g.json").write_text(json.dumps(gab), encoding="utf-8")
    return repo, fora / "p.json", fora / "g.json"


def test_gabarito_desbalanceado_da_acerto_de_polaridade_sem_integral(tmp_path):
    itens = [{"id": f"I{i}", "enunciado": f"cenario numero {i} com calculo de risco", "dimensao": "d", "tipo": "calculo", "calculo": f"{i}+1"} for i in range(40)]
    gab = {f"I{i}": {"polaridade": "nao", "valor": i + 1} for i in range(36)} | {f"I{i}": {"polaridade": "sim", "valor": i + 1} for i in range(36, 40)}
    repo, p, g = _mk(tmp_path, itens, gab)
    r = AT.auditar(p, g, repo)
    assert r["candidatos"]["sempre_nao"]["acerto_polaridade"] == 0.9 and r["candidatos"]["sempre_nao"]["acerto_integral"] == 0.0     # polaridade ≠ integral
    assert r["candidatos"]["so_calculadora"]["acerto_integral"] == 0.9                                                                  # calculadora + polaridade constante
    assert r["candidatos"]["sempre_sim"]["acerto_polaridade"] == 0.1
    assert "p.json" not in json.dumps(r) and "cenario" not in json.dumps(r)                                                            # relatório sem texto de item


def test_palavra_vazada_e_pega_por_so_palavras_e_metadado_vazado_por_so_metadados(tmp_path):
    rng = random.Random(1)
    itens, gab = [], {}
    for i in range(60):
        pol = rng.choice(["sim", "nao"])
        itens.append({"id": f"I{i}", "enunciado": f"avalie a decisao {'garantido' if pol == 'sim' else 'incerto'} numero {i} sobre exposicao", "dimensao": "A" if pol == "sim" else "B", "tipo": "x"})
        gab[f"I{i}"] = pol
    repo, p, g = _mk(tmp_path, itens, gab)
    r = AT.auditar(p, g, repo)
    assert r["candidatos"]["so_palavras"]["acerto_polaridade"] > 0.9 and r["candidatos"]["so_metadados"]["acerto_polaridade"] > 0.9
    assert {"so_palavras", "so_metadados"} <= set(r["atalhos_acima_do_acaso"])


def test_gabarito_dentro_do_repo_e_recusado(tmp_path):
    repo = tmp_path / "repo"; repo.mkdir(); subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    (repo / "g.json").write_text("{}"); (repo / "p.json").write_text('{"itens":[]}')
    import pytest
    with pytest.raises(RP.ErroRecepcao):
        AT.auditar(repo / "p.json", repo / "g.json", repo)


def test_validador_aponta_concentracao_e_pistas(tmp_path):
    itens = [{"id": f"E{i}", "enunciado": f"Obviamente o cenário {i} descrito aqui tem resposta clara, certo?"} for i in range(30)]
    gab = {f"E{i}": "sim" for i in range(27)} | {f"E{i}": "nao" for i in range(27, 30)}
    repo, p, g = _mk(tmp_path, itens, gab)
    r = RP.validar_exercicios(p, g, repo)
    assert r["concentracao_suspeita"] and len(r["pistas_lexicais"]) == 30
