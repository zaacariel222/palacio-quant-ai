"""Funções comuns da investigação do EINSTEIN (sem rede, sem IA). t do EINSTEIN com a função REAL de `orchestrator.analysts`, ponto-no-tempo."""
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
sys.path.insert(0, str(AQUI.parent / "campeonato"))
from dados_locais import H  # noqa: E402
from cp_motor import PATRIMONIO, Sinal, simular  # noqa: E402

from palacio.custos import CUSTO_LADO  # noqa: E402
from palacio.data.binance import Candle  # noqa: E402
from palacio.orchestrator import analysts as A  # noqa: E402

LIMIAR = 1.96
JANELA = 300
_RE = re.compile(r"t=(-?[0-9.]+):")


def candles(velas):
    return [Candle(open_time=v[0], open=v[1], high=v[2], low=v[3], close=v[4], volume=v[5]) for v in velas]


def t_em(cs: list, i: int, simbolo: str = "X", janela: int = JANELA) -> float:
    """t do EINSTEIN decidido no fechamento da vela i: usa SOMENTE cs[: i+1] (a janela é cs[i-janela+1 : i+1])."""
    jan = cs[max(0, i - janela + 1): i + 1]
    agora = datetime.fromtimestamp((jan[-1].open_time + H) / 1000, timezone.utc)
    ctx = A.Context(symbol=simbolo, interval="1h", candles=jan, quotes={}, source="local", now=agora, portfolio=None, limits=None)
    r = A.einstein(ctx)
    if r.status != "ok":
        return 0.0
    m = _RE.search(r.summary)
    return float(m.group(1)) if m else 0.0


def t_serie(velas, i_ini: int, i_fim: int, simbolo: str = "X", janela: int = JANELA) -> np.ndarray:
    cs = candles(velas[: i_fim + 1])
    out = np.zeros(len(velas))
    for i in range(i_ini, i_fim + 1):
        out[i] = t_em(cs, i, simbolo, janela)
    return out


def sinais_de(t: np.ndarray, limiar: float = LIMIAR, sem_saida_sinal: bool = False):
    return t > limiar, (np.zeros(len(t), bool) if sem_saida_sinal else t <= 0)


def liquido(valor: float, o_ent: float, o_sai: float) -> float:
    """Mesma conta do motor: paga valor*(1+c) e recebe qtd*o_sai*(1-c), com qtd = valor/o_ent."""
    return valor * (o_sai / o_ent * (1 - CUSTO_LADO) - (1 + CUSTO_LADO))


def rodar(velas: dict, t_por_ativo: dict, i0: int, i_fim: int, limiar: float = LIMIAR, sem_saida_sinal: bool = False):
    sn = {a: Sinal(*sinais_de(t_por_ativo[a], limiar, sem_saida_sinal)) for a in velas}
    return simular(velas, sn, i0, i_fim, True)


def retorno_pct(ops: list) -> float:
    return 100 * sum(o["liquido"] for o in ops) / PATRIMONIO
