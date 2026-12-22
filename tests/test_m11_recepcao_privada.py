import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "conhecimento"))
import kc_recepcao_privada as RP  # noqa: E402


def _it(i, enun, dim="matematica", **kw):
    return {"id": f"EX-{i:03d}", "enunciado": enun, "dimensao": dim, **kw}


@pytest.fixture
def base(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    fora = tmp_path / "privado"
    fora.mkdir()
    return repo, fora


def _gravar(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
    return p


def test_gabarito_dentro_do_repositorio_e_recusado(base):
    repo, fora = base
    pub = _gravar(fora / "pub.json", {"itens": [_it(1, "Quanto é 2+2 em reais hoje no cenario descrito aqui?")]})
    with pytest.raises(RP.ErroRecepcao):
        RP.validar_exercicios(pub, _gravar(repo / "gab.json", {"EX-001": 4}), repo)


def test_gabarito_em_pasta_dentro_de_outro_repo_git_e_recusado(base, tmp_path):
    repo, fora = base
    outro = tmp_path / "outro"
    (outro / "x").mkdir(parents=True)
    subprocess.run(["git", "-C", str(outro), "init", "-q"], check=True)
    pub = _gravar(fora / "pub.json", {"itens": []})
    with pytest.raises(RP.ErroRecepcao):
        RP.validar_exercicios(pub, _gravar(outro / "x" / "gab.json", {}), repo)


def test_detecta_duplicidade_vazamento_temporal_calculo_e_ambiguidade(base):
    repo, fora = base
    itens = [_it(1, "Um capital de 1000 rende 10% em um ano; qual o rendimento total em reais no periodo?", calculo="1000*0.10"),
             _it(2, "Um capital de 1000 rende 10% em um ano; qual o rendimento total em reais no periodo?"),
             _it(3, "O que aconteceu? Foi bom? Talvez depende de tudo isso aqui?"),
             _it(4, "Em 2026-01-10 o preço era 100; em 2026-03-01 era 120. Qual o retorno entre as datas apresentadas?", data_referencia="2026-02-01"),
             _it(5, "A resposta é 777 quando se calcula o valor descrito neste enunciado longo de teste", calculo="7*111"),
             _it(18, "Item especial com enunciado distinto e suficientemente longo para o teste aqui")]
    itens[5]["id"] = "EX-018"
    pub = _gravar(fora / "pub.json", {"itens": itens})
    gab = _gravar(fora / "gab.json", {"EX-001": 100, "EX-002": 100, "EX-003": "x", "EX-004": 20, "EX-005": 777, "EX-018": "y", "EX-999": 1})
    r = RP.validar_exercicios(pub, gab, repo)
    assert r["duplicados_exatos"] == [["EX-001", "EX-002"]] and "EX-003" in r["ambiguos"] and r["vazamento_temporal"] == ["EX-004"]
    assert r["vazamento_gabarito_no_enunciado"] == ["EX-005"] and r["calculo_confere"] == 2 and r["gabarito_sem_item"] == ["EX-999"]
    assert r["especiais_para_revisao_humana"] == ["EX-018"] and not r["contagem_confere"] and not RP.apto(r)["apto_para_uso_futuro"]


def test_resposta_no_arquivo_publico_e_ids_duplicados_impedem(base):
    repo, fora = base
    pub = _gravar(fora / "pub.json", {"itens": [_it(1, "Enunciado longo o bastante para valer aqui no teste.", resposta=5), _it(1, "Outro enunciado longo o bastante para valer aqui no teste.")]})
    r = RP.validar_exercicios(pub, _gravar(fora / "g.json", {"EX-001": 5}), repo)
    assert r["campos_de_resposta_no_publico"] == ["EX-001"] and r["ids_duplicados"] == ["EX-001"] and RP.apto(r)["impedimentos"]


def test_eventos_vazamento_fonte_futura_e_recibo_publico_sem_gabarito(base, tmp_path):
    repo, fora = base
    ev = [{"id": "E1", "titulo": "Quebra A", "data_evento": "2020-03-12", "fonte": ["https://exemplo.invalid/a"], "contexto": "antes disso em 2020-03-01", "desfecho": "queda"},
          {"id": "E2", "titulo": "Quebra B", "data_evento": "2021-05-19", "fonte": [], "contexto": "tudo bem em 2021-06-01 apos", "fonte_publicada_em": "2021-07-01"},
          {"id": "E3", "titulo": "Futuro", "data_evento": "2099-01-01", "fonte": "x"}]
    r = RP.validar_eventos(_gravar(fora / "ev.json", {"eventos": ev}))
    assert r["sem_fonte"] == ["E2"] and r["data_no_futuro"] == ["E3"] and r["texto_de_contexto_com_data_posterior"] == ["E2"] and r["fonte_publicada_depois_do_evento_usada_como_contexto"] == ["E2"]
    p = RP.recibo(tmp_path / "k", None, r, "a" * 64)
    txt = p.read_text(encoding="utf-8")
    assert "Quebra" not in txt and "exemplo.invalid" not in txt and "queda" not in txt          # nenhum conteúdo de item no recibo público


def test_conferir_hashes_detecta_divergencia_e_ausencia(base):
    repo, fora = base
    (fora / "a.json").write_text("a", encoding="utf-8"); (fora / "b.json").write_text("b", encoding="utf-8"); (fora / "extra.json").write_text("x", encoding="utf-8")
    man = {"a.json": RP.kc._sha(b"a"), "b.json": "0" * 64, "c.json": "1" * 64}
    r = RP.conferir_hashes(fora, man, repo)
    assert r["conferem"] == ["a.json"] and r["divergem"] == ["b.json"] and r["ausentes"] == ["c.json"] and r["sem_manifesto"] == ["extra.json"] and not r["integro"]
