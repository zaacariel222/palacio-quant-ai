"""Replay histórico cronológico (só simulação, sem IA, sem rede).

Anti-vazamento por construção: a estratégia recebe apenas `velas[: i + 1]` (dias já fechados); a ordem é executada na ABERTURA de i+1.
A memória consultada antes de cada entrada só contém operações encerradas antes daquele instante. Regras e parâmetros são fixos (nada é otimizado).
"""
from __future__ import annotations

from datetime import datetime, timezone

CUSTO_LADO = 0.0015          # taxa + derrapagem por lado (0,3% ida e volta)
MIN_CASOS = 30               # a memória só veta com pelo menos 30 operações passadas na mesma situação
AQUECIMENTO = 200


def _media(x):
    return sum(x) / len(x)


def _rsi(c, n=14):
    d = [b - a for a, b in zip(c[-n - 1:-1], c[-n:])]
    g, p = sum(x for x in d if x > 0), -sum(x for x in d if x < 0)
    return 50.0 if g + p == 0 else 100 * g / (g + p)


# cada regra: (velas até hoje, estava comprado) -> ficar comprado?
def caixa(v, pos):
    return False


def comprar_manter(v, pos):
    return True


def sma_20_50(v, pos):
    c = [x[4] for x in v[-50:]]
    return _media(c[-20:]) > _media(c)


def rsi_reversao(v, pos):
    r = _rsi([x[4] for x in v[-15:]])
    return r < 30 if not pos else r < 55


def bollinger_reversao(v, pos):
    c = [x[4] for x in v[-20:]]
    m = _media(c)
    sd = (sum((x - m) ** 2 for x in c) / len(c)) ** 0.5
    return c[-1] < m - 2 * sd if not pos else c[-1] < m


def momentum_90(v, pos):
    return v[-1][4] > v[-91][4]


def donchian_20_10(v, pos):
    c = v[-1][4]
    if not pos:
        return c > max(x[2] for x in v[-21:-1])
    return c >= min(x[3] for x in v[-11:-1])


REGRAS = {f.__name__: f for f in (caixa, comprar_manter, sma_20_50, rsi_reversao, bollinger_reversao, momentum_90, donchian_20_10)}


def regime(v) -> str:
    return "alta" if v[-1][4] > _media([x[4] for x in v[-200:]]) else "baixa"


def _data(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def rodar(velas: list, regra: str, ativo: str = "", usar_memoria: bool = False, custo: float = CUSTO_LADO) -> dict:
    """velas = [(t_ms, abertura, máxima, mínima, fechamento, volume)] em ordem. Devolve retornos diários e experiências encerradas."""
    fn = REGRAS[regra]
    pos, aberta, retornos, experiencias, historico, vetos = False, None, [], [], {}, 0
    for i in range(AQUECIMENTO, len(velas) - 2):
        passado = velas[: i + 1]
        quer = bool(fn(passado, pos))
        if quer and not pos:
            reg = regime(passado)
            casos = historico.get(reg, [])
            conf = sum(x > 0 for x in casos) / len(casos) if len(casos) >= MIN_CASOS else None
            if usar_memoria and len(casos) >= MIN_CASOS and _media(casos) < 0:
                vetos += 1
                quer = False
            else:
                aberta = {"ativo": ativo, "regra": regra, "regime": reg, "decidido_em": _data(velas[i][0]), "entrada": velas[i + 1][1],
                          "confianca": conf, "casos_anteriores": len(casos)}
        r = 0.0
        if pos != quer:
            r -= custo
        if quer:
            r += velas[i + 2][1] / velas[i + 1][1] - 1
        elif pos and aberta:
            bruto = velas[i + 1][1] / aberta["entrada"] - 1
            liquido = bruto - 2 * custo
            erros = ([] if liquido > 0 else ["custo_eliminou_ganho"] if bruto > 0 else ["previsao_incorreta"])
            if liquido <= 0 and aberta["confianca"] is not None and aberta["confianca"] >= 0.6:
                erros.append("excesso_confianca")
            experiencias.append({**aberta, "encerrado_em": _data(velas[i + 1][0]), "bruto": bruto, "liquido": liquido, "erros": erros})
            historico.setdefault(aberta["regime"], []).append(liquido)
            aberta = None
        retornos.append((velas[i + 1][0], r))
        pos = quer
    return {"retornos": retornos, "experiencias": experiencias, "vetos_por_memoria": vetos}
