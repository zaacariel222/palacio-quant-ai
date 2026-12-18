"""Fase 24-Q: regressão dos 13 agentes que 'precisam de melhorias' + fuzz de corrupção + preservação do comportamento limpo.

Os critérios são OS MESMOS da 24-P (falso-OK, exceção nua, consistência, incerteza reconhecida); o conjunto de cenários foi AMPLIADO
(`cenarios_q`), não afrouxado. A v1 (produção) é medida junto como linha de base: os defeitos que a v1 tem continuam sendo afirmados."""
import math
import random
import warnings
from dataclasses import replace

import pytest

from palacio.aprimoramento import agentes_q as Q
from palacio.data.binance import Candle
from palacio.homologacao import cenarios_q as CQ
from palacio.homologacao import matriz as M
from palacio.homologacao.cenarios import AGORA, H, cotacao, normal

warnings.simplefilter("ignore")
TREZE = ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL", "GUARDIAN", "SHIELD", "SENTINEL")
CANDLES = ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL", "SENTINEL")


@pytest.fixture(scope="module")
def v1_q():
    return M.rodar(M.FUNCOES_V1, CQ.CENARIOS_Q, CQ.SENSIVEL_Q)


@pytest.fixture(scope="module")
def v4_q():
    return M.rodar(M.funcoes_v4(), CQ.CENARIOS_Q, CQ.SENSIVEL_Q)


@pytest.fixture(scope="module")
def v4_17():
    return M.rodar(M.funcoes_v4())


def test_conjunto_ampliado_tem_cenarios_sensiveis_para_todos_os_agentes_de_entrada():
    assert len(CQ.CENARIOS_Q) == 22
    for a in (*TREZE, "FLOW", "LEVIATHAN", "MACRO", "PULSE", "ORACLE", "CAPITAL"):
        assert CQ.SENSIVEL_Q[a], a


def test_linha_de_base_a_v1_tem_falso_ok_nos_cenarios_novos(v1_q):
    """Antes: os mesmos agentes que 'precisam de melhorias' falham o conjunto ampliado (sem isto o 'depois' não significaria nada)."""
    for a in CANDLES:
        assert v1_q[a]["contagem"][M.FALSO_OK] >= 8, a
    assert v1_q["SENTINEL"]["contagem"][M.FALSO_OK] == 8
    assert v1_q["LEVIATHAN"]["contagem"][M.EXCECAO] == 1 and v1_q["MACRO"]["contagem"][M.EXCECAO] == 1


@pytest.mark.parametrize("agente", sorted(M.FUNCOES_V1))
def test_v4_zero_falso_ok_zero_excecao_zero_degradacao_no_conjunto_ampliado(v4_q, agente):
    c = v4_q[agente]["contagem"]
    assert c[M.FALSO_OK] == 0 and c[M.EXCECAO] == 0 and c[M.DEGRADA] == 0, (agente, c)
    assert v4_q[agente]["reconhece_incerteza"] in (1.0, None)


@pytest.mark.parametrize("agente", sorted(M.FUNCOES_V1))
def test_v4_mantem_os_17_cenarios_da_24p_e_e_consistente(v4_17, agente):
    c = v4_17[agente]["contagem"]
    assert c[M.FALSO_OK] == 0 and c[M.EXCECAO] == 0 and c[M.DEGRADA] == 0, (agente, c)
    assert v4_17[agente]["consistente"] and v4_17[agente]["normal_ok"]


def _assinatura(r):
    return (r.status, str(r.signal), r.summary, tuple(r.objections), r.uncertainties)


def _serie(seed, n=150, sigma=0.01):
    rnd = random.Random(seed)
    t0 = (int(AGORA.timestamp() * 1000) // H - n) * H
    p, out = 100.0, []
    for i in range(n):
        o = p
        p = max(1.0, p * (1 + rnd.gauss(0, sigma)))
        hi, lo = max(o, p) * (1 + abs(rnd.gauss(0, sigma / 3))), min(o, p) * (1 - abs(rnd.gauss(0, sigma / 3)))
        out.append(Candle(open_time=t0 + i * H, open=o, high=hi, low=lo, close=p, volume=rnd.uniform(5, 50)))
    return out


@pytest.mark.parametrize("seed", range(40))
def test_dado_limpo_e_volatil_a_v4_devolve_exatamente_o_que_a_v1_devolve(seed):
    """Sem falso-positivo: 40 passeios aleatórios (σ de 1 % ao candle; 3 % a cada 4ª série) não podem ser recusados."""
    v = _serie(seed, sigma=0.03 if seed % 4 == 0 else 0.01)
    ctx = replace(normal(), candles=v, quotes=cotacao(round(v[-1].close, 2)))
    f4 = M.funcoes_v4()
    for a in ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL"):
        assert _assinatura(f4[a](ctx)) == _assinatura(M.FUNCOES_V1[a](ctx)), (a, seed)
    assert f4["SENTINEL"](ctx).objections == () and f4["SENTINEL"](ctx).status == "ok"


def test_queda_real_de_30_por_cento_e_dado_valido_e_nao_e_recusada():
    from palacio.homologacao.cenarios import POR_NOME
    ctx = POR_NOME["queda_30pct"].aplicar(normal())
    assert Q.validar_candles_q(ctx) == [] and M.funcoes_v4()["SENTINEL"](ctx).objections == ()


def test_volume_zero_em_poucos_candles_nao_e_mercado_parado():
    v = list(normal().candles)
    for i in (-40, -30, -20):
        c = v[i]
        v[i] = Candle(open_time=c.open_time, open=c.open, high=c.high, low=c.low, close=c.close, volume=0.0)
    assert not any("sem negociação" in p for p in Q.validar_candles_q(replace(normal(), candles=v)))


def _corromper(kind, v, rnd):
    v = list(v)
    i = rnd.randrange(2, len(v) - 3)
    c = v[i]

    def troca(**k):
        d = dict(open_time=c.open_time, open=c.open, high=c.high, low=c.low, close=c.close, volume=c.volume)
        d.update(k)
        v[i] = Candle(**d)
    if kind == "nan":
        troca(close=float("nan"))
    elif kind == "inf":
        troca(close=float("inf"))
    elif kind == "negativo":
        troca(close=-abs(c.close))
    elif kind == "zero":
        troca(open=0.0)
    elif kind == "high_low":
        troca(high=c.low * 0.9, low=c.high * 1.1)
    elif kind == "duplicado":
        v[i] = v[i - 1]
    elif kind == "ordem":
        v[i], v[i + 1] = v[i + 1], v[i]
    elif kind == "volume_negativo":
        troca(volume=-1.0)
    elif kind == "spike_alto":
        k = rnd.uniform(5, 100)
        troca(open=c.open * k, high=c.high * k, low=c.low * k, close=c.close * k)
    elif kind == "spike_baixo":
        k = rnd.uniform(5, 50)
        troca(open=c.open / k, high=c.high / k, low=c.low / k, close=c.close / k)
    elif kind == "lacuna":
        del v[i:i + rnd.randrange(3, 30)]
    elif kind == "futuro":
        v[-1] = Candle(open_time=v[-1].open_time + rnd.randrange(3, 20) * H, open=v[-1].open, high=v[-1].high, low=v[-1].low,
                       close=v[-1].close, volume=v[-1].volume)
    return v


@pytest.mark.parametrize("kind", ["nan", "inf", "negativo", "zero", "high_low", "duplicado", "ordem", "volume_negativo",
                                  "spike_alto", "spike_baixo", "lacuna", "futuro"])
def test_fuzz_nenhuma_corrupcao_aleatoria_passa_como_normal_na_v4(kind):
    """25 posições/intensidades aleatórias por tipo de corrupção; todos os 10 agentes de candles precisam reagir (status != ok ou objeção)."""
    rnd = random.Random(f"24q-{kind}")
    f4 = M.funcoes_v4()
    falhas = []
    for t in range(25):
        base = normal()
        v = _corromper(kind, base.candles, rnd)
        ctx = replace(base, candles=v, quotes=cotacao(round(base.candles[-1].close, 2)))
        for a in CANDLES:
            r = f4[a](ctx)
            if r.status == "ok" and not r.objections:
                falhas.append((t, a))
    assert not falhas, falhas[:5]


def test_fuzz_a_mesma_corrupcao_engana_a_v1(request):
    """Calibra o fuzz: a v1 tem de falhar com frequência, senão o teste acima seria fácil demais."""
    rnd = random.Random("24q-calibracao")
    enganados = total = 0
    for kind in ("nan", "inf", "negativo", "high_low", "spike_alto", "lacuna"):
        for _ in range(10):
            base = normal()
            ctx = replace(base, candles=_corromper(kind, base.candles, rnd))
            for a in ("TREND", "VISION", "ATLAS"):
                try:
                    r = M.FUNCOES_V1[a](ctx)
                    total += 1
                    enganados += r.status == "ok" and not r.objections
                except Exception:  # noqa: BLE001
                    total += 1
    assert enganados / total > 0.5, (enganados, total)


def test_carteira_validada_antes_do_calculo():
    from palacio.homologacao.cenarios_q import POR_NOME_Q
    for nome in ("patrimonio_negativo", "quantidade_negativa", "pico_inconsistente"):
        ctx = POR_NOME_Q[nome].aplicar(normal())
        for a in ("GUARDIAN", "CAPITAL", "SHIELD"):
            r = M.funcoes_v4()[a](ctx)
            assert r.status != "ok" and "carteira inconsistente" in r.summary, (nome, a)


def test_fontes_de_apoio_invalidas_viram_sem_dados():
    from palacio.homologacao.cenarios_q import POR_NOME_Q
    f4 = M.funcoes_v4()
    assert f4["LEVIATHAN"](POR_NOME_Q["onchain_lixo"].aplicar(normal())).status == "sem_dados"
    assert f4["MACRO"](POR_NOME_Q["macro_lixo"].aplicar(normal())).status == "sem_dados"
    assert f4["PULSE"](POR_NOME_Q["social_lixo"].aplicar(normal())).status == "sem_dados"
    assert f4["ORACLE"](POR_NOME_Q["noticia_futura"].aplicar(normal())).status == "sem_dados"
    for a, ok in (("LEVIATHAN", normal()), ("MACRO", normal()), ("PULSE", normal()), ("ORACLE", normal())):
        assert f4[a](ok).status == "ok"


def test_sentinel_v4_bloqueia_cotacao_de_outro_ativo_e_do_futuro():
    from palacio.homologacao.cenarios_q import POR_NOME_Q
    for nome in ("cotacao_outro_ativo", "cotacao_no_futuro"):
        r = M.funcoes_v4()["SENTINEL"](POR_NOME_Q[nome].aplicar(normal()))
        assert r.objections, nome


@pytest.mark.parametrize("indice", [0, 1, 3, 9, 10, 75, 148, 149])
def test_spike_em_qualquer_posicao_inclusive_nas_pontas_e_detectado(indice):
    """Limitação encontrada na primeira versão do detector (cego aos 10 primeiros candles): corrigida e fixada aqui."""
    v = list(normal().candles)
    c = v[indice]
    v[indice] = Candle(open_time=c.open_time, open=c.open * 50, high=c.high * 50, low=c.low * 50, close=c.close * 50, volume=c.volume)
    assert any("outlier" in p for p in Q.validar_candles_q(replace(normal(), candles=v)))
