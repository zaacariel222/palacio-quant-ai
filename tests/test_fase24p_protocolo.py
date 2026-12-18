"""Fase 24-P, Missão 6: o protocolo de pesquisa de rentabilidade é verificável e a reserva de dados é inviolável pelo código."""
from datetime import datetime, timezone

import pytest

from palacio.homologacao import protocolo as P

OK = dict(id="H-001", hipotese="O núcleo supera o caixa após custos de 0,15 % por lado", dados_ate=datetime(2026, 12, 15, tzinfo=timezone.utc),
          metrica_primaria="retorno_liquido_composto_vs_caixa", criterio_aprovacao="IC95 do excesso sobre o caixa > 0 após Holm, em amostra nova",
          criterio_reprovacao="IC95 inclui 0 ou excesso negativo", variantes=3, autor="claude", revisor_independente="grok",
          limitacoes=("amostra exploratória já examinada",))


def teste_valido():
    return P.Preregistro(**OK)


def test_preregistro_completo_e_aceito():
    assert P.validar(teste_valido()) == []


@pytest.mark.parametrize("campo,valor", [
    ("hipotese", ""), ("dados_ate", datetime(2026, 12, 16, tzinfo=timezone.utc)), ("dados_ate", datetime(2026, 1, 1)),
    ("metrica_primaria", "retorno,sharpe"), ("baselines", ("caixa",)), ("custo_por_lado_pct", 0.05), ("custo_estresse_por_lado_pct", 0.10),
    ("variantes", 13), ("variantes", 0), ("correcao_multiplos_testes", "nenhuma"), ("alpha", 0.2), ("min_operacoes", 10),
    ("revisor_independente", "claude"), ("revisor_independente", ""), ("publica_resultado_negativo", False), ("limitacoes", ())])
def test_preregistro_invalido_e_recusado(campo, valor):
    p = P.Preregistro(**{**OK, campo: valor})
    assert P.validar(p), (campo, valor)
    with pytest.raises(P.PreregistroInvalido):
        P.exigir(p)


def test_guarda_recusa_leitura_que_alcanca_a_reserva_e_registra_a_tentativa():
    g = P.GuardaReserva(teste_valido())
    lidos = []
    g.ler(datetime(2025, 3, 1, tzinfo=timezone.utc), datetime(2026, 12, 15, tzinfo=timezone.utc), lambda a, b: lidos.append((a, b)))
    assert len(lidos) == 1
    for fim in (datetime(2026, 12, 16, 1, tzinfo=timezone.utc), datetime(2027, 1, 20, tzinfo=timezone.utc)):
        with pytest.raises(P.ReservaViolada):
            g.ler(datetime(2026, 12, 1, tzinfo=timezone.utc), fim, lambda a, b: lidos.append("NUNCA"))
    assert len(lidos) == 1 and len(g.tentativas_recusadas) == 2


def test_guarda_nao_existe_sem_preregistro_valido():
    with pytest.raises(P.PreregistroInvalido):
        P.GuardaReserva(P.Preregistro(**{**OK, "hipotese": ""}))


def test_nenhum_codigo_da_24p_le_candles_reais_da_reserva():
    """Os cenários da 24-P são sintéticos (rotulados) e nenhum módulo da fase abre banco/arquivo de mercado."""
    import inspect
    from palacio.homologacao import ambiente, cenarios, matriz
    for m in (ambiente, cenarios, matriz):
        fonte = inspect.getsource(m)
        assert "CandleCache" not in fonte and "market.db" not in fonte and "binance.fetch" not in fonte and "urlopen" not in fonte
