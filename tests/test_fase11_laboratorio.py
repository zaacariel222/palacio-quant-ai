"""Fase 11: laboratório — alinhamento temporal, congelamento, checkpoint idêntico e walk-forward sem vazamento."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "fase11"))
import dados  # noqa: E402
import estatistica as est  # noqa: E402
import laboratorio as lab  # noqa: E402
from estrategias import CANDIDATAS, adaptativa, sma  # noqa: E402
from motor import CUSTO_OFICIAL, metricas, retornos_liquidos  # noqa: E402
from registro import Registro  # noqa: E402


def precos(n=900, semente=1):
    r = np.random.default_rng(semente).normal(0.0005, 0.03, n - 1)
    return 100 * np.concatenate([[1.0], np.cumprod(1 + r)])


@pytest.mark.parametrize("nome", list(CANDIDATAS))
def test_sinais_sao_causais(nome):
    """Mudar o futuro não muda nenhuma decisão passada."""
    f = precos()
    a = CANDIDATAS[nome](f)
    g = f.copy()
    g[600:] *= np.linspace(0.3, 3.0, len(g) - 600)
    b = CANDIDATAS[nome](g)
    assert np.array_equal(a[:600], b[:600])


def test_custo_e_alinhamento():
    f = np.array([100.0, 110.0, 99.0, 99.0])
    pos = np.array([1.0, 1.0, 0.0, 0.0])                  # compra no fechamento 0, vende no fechamento 2
    g = retornos_liquidos(f, pos, 0.0015)
    assert g[0] == pytest.approx(0.10 - 0.0015)          # entra no fechamento 0 e ganha o dia 1
    assert g[1] == pytest.approx(-0.10)                  # segue comprado no dia 2
    assert g[2] == pytest.approx(-0.0015)                # vendeu no fechamento 2: só o custo
    m = metricas(g, pos)
    assert m.trocas == 2 and m.drawdown_max < 0


def test_sma_igual_a_definicao():
    f = precos(300)
    p = sma(20, 50)(f)
    t = 120
    assert p[t] == float(f[t - 19:t + 1].mean() > f[t - 49:t + 1].mean())
    assert p[:49].sum() == 0


def test_adaptativa_fica_em_caixa_com_volatilidade_alta():
    f = precos(400, 3)
    f[200:260] *= np.where(np.arange(60) % 2, 1.1, 0.9)
    assert adaptativa()(f)[220:260].sum() == 0


def test_retrato_imutavel_e_conferido(tmp_path):
    def falso(simbolo):
        return [[86_400_000 * i, "1", "1", "1", str(100 + i), "1", 86_400_000 * (i + 1) - 1] for i in range(60)]
    man = dados.congelar(tmp_path / "r", ("BTCUSDT",), falso)
    assert man["ativos"]["BTCUSDT"]["candles"] == 60
    with pytest.raises(FileExistsError):
        dados.congelar(tmp_path / "r", ("BTCUSDT",), falso)
    f, d, _ = dados.carregar(tmp_path / "r", "BTCUSDT")
    assert f[-1] == 159 and d[0] == "1970-01-01"
    p = tmp_path / "r" / "BTCUSDT_1d.csv"
    p.write_bytes(p.read_bytes().replace(b",159,", b",160,"))
    with pytest.raises(ValueError):
        dados.carregar(tmp_path / "r", "BTCUSDT")


def test_baixar_descarta_candle_aberto():
    class R:
        def __init__(self, corpo): self.corpo = corpo
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps(self.corpo).encode()
    lote = [[0, "1", "1", "1", "1", "1", 999], [1000, "1", "1", "1", "2", "1", 5000]]
    linhas = dados.baixar("BTCUSDT", agora_ms=2000, abrir=lambda *a, **k: R(lote))
    assert [l[0] for l in linhas] == [0]


def test_amostras_deterministicas_por_indice():
    """Lote 0..99 + lote 100..199 == 0..199 de uma vez: retomar não muda resultado."""
    f = precos(500)
    e = CANDIDATAS["sma_20_50"]
    assert est.montecarlo_nulo(f, e, 0, 100, 11) + est.montecarlo_nulo(f, e, 100, 100, 11) == est.montecarlo_nulo(f, e, 0, 200, 11)
    g1 = retornos_liquidos(f, e(f))
    g2 = retornos_liquidos(f, np.ones(len(f)))
    assert est.bootstrap_pareado(g1, g2, 0, 30, 7) + est.bootstrap_pareado(g1, g2, 30, 30, 7) == est.bootstrap_pareado(g1, g2, 0, 60, 7)


def test_montecarlo_preserva_retorno_do_mercado():
    f = precos(400)
    nulos = est.montecarlo_nulo(f, CANDIDATAS["comprar_manter"], 0, 20, 1)
    assert np.allclose(nulos, nulos[0], rtol=1e-3)        # mesmo produto de retornos; só o custo de entrada varia


def test_holm():
    a = est.holm({"a": 0.01, "b": 0.02, "c": 0.04})
    assert a == pytest.approx({"a": 0.03, "b": 0.04, "c": 0.04})


def test_walk_forward_escolhe_so_com_o_treino():
    f = precos(1200, 5)
    r1 = lab.walk_forward(f, CANDIDATAS, 730, 90)
    g = f.copy()
    g[731 + 90:] *= 5                                    # muda só depois da 1ª janela de teste
    r2 = lab.walk_forward(g, CANDIDATAS, 730, 90)
    assert r1["dobras"][0]["escolhida"] == r2["dobras"][0]["escolhida"]
    assert len(r1["dobras"]) == (len(f) - 1 - 730) // 90


def test_registro_retoma_e_nao_repete(tmp_path, monkeypatch):
    reg = Registro(tmp_path / "lab.db")
    spec = {"tipo": "montecarlo", "x": 1}
    k, estado = reg.abrir(spec, "sha")
    assert estado == "em_andamento"
    reg.gravar_lote(k, 0, [1.0, 2.0])
    reg.gravar_lote(k, 2, [3.0])
    assert reg.feitos(k) == 3 and reg.valores(k) == [1.0, 2.0, 3.0]
    reg.concluir(k, {"ok": 1}, "rejeitada")
    assert Registro(tmp_path / "lab.db").abrir(spec, "sha") == (k, "concluido")
    assert reg.chave(spec, "outro_retrato") != k          # outro retrato = outro experimento


def test_execucao_ponta_a_ponta_pequena(tmp_path, monkeypatch):
    def falso(simbolo):
        f = precos(1000, hash(simbolo) % 100)
        return [[86_400_000 * i, "1", "1", "1", f"{x:.6f}", "1", 86_400_000 * (i + 1) - 1] for i, x in enumerate(f)]
    dados.congelar(tmp_path / "r", dados.SIMBOLOS, falso)
    monkeypatch.setattr(lab, "LOTE", 40)
    args = ["executar", "--retrato", str(tmp_path / "r"), "--dados", str(tmp_path / "d"), "--n", "100", "--uma-vez"]
    lab.main(args)
    md = next((tmp_path / "d" / "relatorios").glob("*.md")).read_text(encoding="utf-8")
    assert "Experimentos concluídos: 100 de 100" in md and "| Veredito |" in md   # 36 da Fase 11 + 64 da Fase 12
    assert "família A — novas famílias" in md and "família B — robustez da SMA 10/30" in md
    antes = (tmp_path / "d" / "laboratorio.db").stat().st_size
    lab.main(args)                                        # segunda execução: nada repetido
    reg = Registro(tmp_path / "d" / "laboratorio.db")
    assert sum(reg.resumo().values()) == 100


def test_oos_cobra_entrada_e_trocas_reais(monkeypatch):
    # Seleção determinística por janela para isolar a contabilidade do Sharpe.
    notas = iter([1, 0, 1, 0, 0, 1, 1, 0])
    monkeypatch.setattr(est, "_sharpe", lambda _: next(notas))
    candidatas = {"comprar_manter": np.ones_like, "caixa": np.zeros_like}
    r = lab.walk_forward(np.ones(11), candidatas, treino_min=2, teste=2, custo=.01)
    assert [d["retorno"] for d in r["dobras"]] == pytest.approx([-.01, 0, -.01, -.01])
    assert r["oos"]["retorno_total"] == pytest.approx(.99 ** 3 - 1)
    assert r["oos"]["trocas"] == 3
    assert r["comprar_manter_oos"]["retorno_total"] == pytest.approx(-.01)
    assert r["comprar_manter_oos"]["trocas"] == 1


def test_versao_do_codigo_ignora_quebra_de_linha(tmp_path, monkeypatch):
    """CRLF (checkout no Windows) e LF geram a mesma versão: checkpoints não são invalidados por isso."""
    import shutil
    import registro
    pasta = Path(registro.__file__).parent
    lf, crlf = tmp_path / "lf", tmp_path / "crlf"
    for d in (lf, crlf):
        d.mkdir()
    for nome in ("dados.py", "motor.py", "estrategias.py", "estatistica.py"):
        corpo = (pasta / nome).read_bytes().replace(b"\r\n", b"\n")
        (lf / nome).write_bytes(corpo)
        (crlf / nome).write_bytes(corpo.replace(b"\n", b"\r\n"))
    versoes = []
    for d in (lf, crlf):
        shutil.copy(pasta / "registro.py", d / "registro.py")
        monkeypatch.setattr(registro, "__file__", str(d / "registro.py"))
        versoes.append(registro.versao_codigo())
    assert versoes[0] == versoes[1]


def test_fase12_familias_sao_causais_e_nao_alavancam():
    from familias import FAMILIAS
    f = precos(1200, 3)
    for nome, estrat in FAMILIAS.items():
        p1 = estrat(f)
        g = f.copy()
        g[900:] *= 3                                      # muda só o futuro a partir de 900
        p2 = estrat(g)
        assert np.array_equal(p1[:900], p2[:900]), nome   # posição até 899 não enxerga o futuro
        assert p1.min() >= 0 and p1.max() <= 1, nome     # sem venda a descoberto nem alavancagem


def test_fase12_nao_refaz_checkpoints_da_fase11():
    """As especificações e chaves da Fase 11 continuam idênticas; as novas vêm depois e têm versão própria."""
    import registro
    specs = list(lab.especificacoes(10_000))
    antigas = [s for s in specs if "versao_familias" not in s]
    novas = [s for s in specs if "versao_familias" in s]
    assert len(antigas) == 36 and len(novas) == 64
    assert specs[:36] == antigas                          # ordem: tudo da Fase 11 primeiro
    assert registro.versao_codigo() == "46cff7727e1b"     # mesma versão dos 1 280 lotes gravados na VPS


def test_fase121_ranking_completo_somente_leitura(tmp_path):
    import ranking
    def falso(simbolo):
        f = precos(1000, hash(simbolo) % 100)
        return [[86_400_000 * i, "1", "1", "1", f"{x:.6f}", "1", 86_400_000 * (i + 1) - 1] for i, x in enumerate(f)]
    dados.congelar(tmp_path / "r", dados.SIMBOLOS, falso)
    (tmp_path / "d" / "relatorios").mkdir(parents=True)
    r = ranking.ranking(tmp_path / "r", tmp_path / "d")
    assert len(r["linhas"]) == 4 * (6 + 8)                       # 6 da Fase 11 (com referências) + 8 novas
    bh = next(l for l in r["linhas"] if l["estrategia"] == "comprar_manter" and l["ativo"] == "BTCUSDT")
    assert bh["vs_comprar_manter"] == 0 and bh["operacoes"] == 1 and bh["exposicao"] == 1
    caixa = next(l for l in r["linhas"] if l["estrategia"] == "caixa")
    assert caixa["retorno_total"] == 0 and caixa["operacoes"] == 0 and caixa["taxa_de_acerto"] is None
    md = ranking.markdown(r)
    assert "Profit F." in md and "não é teste inédito" in md
    assert not (tmp_path / "d" / "laboratorio.db").exists()     # não cria nem grava checkpoints


def test_fase122_protecao_causal_sem_alavancagem_e_original_intacta():
    import protecao
    f = precos(1500, 7)
    base = protecao.REGRAS["sma_10_30"](f)
    assert np.array_equal(protecao.posicoes(f, base, "original"), base)
    g = f.copy()
    g[1000:] *= np.linspace(1, 0.2, len(f) - 1000)        # muda só o futuro a partir de 1000
    for mec in protecao.MECANISMOS:
        p = protecao.posicoes(f, base, mec)
        assert p.min() >= 0 and p.max() <= 1
        q = protecao.posicoes(g, protecao.REGRAS["sma_10_30"](g), mec)
        assert np.array_equal(p[:1000], q[:1000]), mec     # nada antes de 1000 depende do futuro
    # nunca aumenta a exposição em relação ao sinal original
    for mec in protecao.MECANISMOS:
        assert np.all(protecao.posicoes(f, base, mec) <= base + 1e-12)


def test_fase122_perda_maxima_pausa_depois_do_limite():
    import protecao
    f = np.concatenate([np.linspace(100, 200, 300), np.linspace(200, 60, 100), np.linspace(60, 90, 200)])
    base = np.ones(len(f))
    p = protecao.posicoes(f, base, "perda_maxima")
    r = protecao.avaliar(f, p, base)
    assert r["drawdown_max"] > -0.40 > protecao.avaliar(f, base)["drawdown_max"]
    assert r["perda_evitada"] > 0 and (p == 0).sum() >= protecao.PARAMETROS["dd_pausa"]


def test_fase122_campeonato_preregistro_idempotente_e_sem_reescrita(tmp_path):
    import campeonato
    from datetime import datetime, timezone, timedelta
    serie = precos(700, 3)

    def falso(ativo, inicio, fim):
        n = int((fim - inicio) // campeonato.DIA_MS)
        return [[inicio + i * campeonato.DIA_MS, "1", "1", "1", f"{x:.6f}"] for i, x in enumerate(serie[:n])]
    d0 = datetime.fromtimestamp(campeonato.INICIO_SERIE_MS / 1000, timezone.utc) + timedelta(days=400, hours=1)
    r = campeonato.rodar(tmp_path, d0, falso, {"equity": 10000})
    assert r["carteiras"] == 9 * 2 + 3 + 1
    assert "já registrado" in campeonato.rodar(tmp_path, d0, falso)["situacao"]
    campeonato.rodar(tmp_path, d0 + timedelta(days=1), falso)
    db = campeonato._db(tmp_path)
    assert db.execute("SELECT COUNT(DISTINCT dia) FROM diario").fetchone()[0] == 2
    for alvo, in db.execute("SELECT alvo FROM diario"):
        assert 0 <= alvo <= 1
    caixa = db.execute("SELECT patrimonio FROM diario WHERE carteira='caixa'").fetchall()
    assert all(abs(p - 10000) < 1e-9 for p, in caixa)
    est = __import__("json").loads((tmp_path / "estado.json").read_text("utf-8"))
    assert est["vereditos"]["ETHUSDT:sma_10_30"].startswith("em andamento")
    reg = __import__("json").loads((tmp_path / "registro.json").read_text("utf-8"))
    reg["hash"] = "outro"
    (tmp_path / "registro.json").write_text(__import__("json").dumps(reg), encoding="utf-8")
    with pytest.raises(RuntimeError):
        campeonato.rodar(tmp_path, d0 + timedelta(days=2), falso)
