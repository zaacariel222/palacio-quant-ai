"""MAE/MFE e replay causal: definições explícitas (PALÁCIO, simulação; nenhum dado externo é baixado).

CONVENÇÕES (declaradas, validadas contra os dados em mm_operacoes.validar_convencoes):
- Candles 1h; open_time_ms = INÍCIO da vela. Timestamps das operações são UTC ingênuos.
- Entrada em T: preco_ref_entrada = fechamento da vela que começa em T-1h (= abertura de T).
  Saída em S: a posição existe nas velas com início em [T, S) (inclui a vela de entrada, exclui a que começa em S).
- LONG: MAE = min(low)/entrada - 1 (<=0), MFE = max(high)/entrada - 1 (>=0).  SHORT: MAE = 1 - max(high)/entrada (<=0), MFE = 1 - min(low)/entrada.
  USD = pct * nocional (quantidade * preco_ref_entrada).
- LIMITE DE RESOLUÇÃO: 1h. A ordem de high/low dentro da vela é desconhecida; velas parciais (entrada/saída no meio da vela)
  não existem nesta base (tudo é alinhado à hora), mas a ÚLTIMA vela de uma saída por alvo/stop contém movimento posterior à saída
  intrabarra: por isso há também a versão '_sem_ult_vela' (limite inferior da excursão: última vela excluída, preço de saída incluído).
- Custos oficiais do simulador: taxa 0,10% e deslizamento 0,05% por lado (mesma contabilidade do registro: ver liquido()).
"""
from __future__ import annotations

TAXA, SLIP = 0.001, 0.0005
H = 3_600_000


def mae_mfe(lado, entrada, highs, lows):
    """Retorna (mae_pct, mfe_pct) em % do preço de entrada. highs/lows: extremos das velas DENTRO da posição."""
    if not highs or not lows or entrada <= 0:
        return None, None
    hi, lo = max(highs), min(lows)
    if lado == "long":
        return (min(lo, entrada) / entrada - 1) * 100, (max(hi, entrada) / entrada - 1) * 100
    if lado == "short":
        return (1 - max(hi, entrada) / entrada) * 100, (1 - min(lo, entrada) / entrada) * 100
    raise ValueError(lado)


def liquido(q, re, rs, lado="long"):
    """Contabilidade do registro 24-K: bruto - taxas(sobre preço executado) - deslizamento(sobre preço de referência)."""
    s = 1 if lado == "long" else -1
    bruto = s * q * (rs - re)
    exe_e = re * (1 + s * SLIP)
    exe_s = rs * (1 - s * SLIP)
    taxas = TAXA * q * exe_e + TAXA * q * exe_s
    desl = SLIP * q * re + SLIP * q * rs
    return bruto - taxas - desl, bruto, taxas + desl


def preco_equilibrio(re, lado="long"):
    """Preço de referência de saída em que o líquido é zero (mesma contabilidade de liquido())."""
    if lado == "long":
        return re * (1 + SLIP + TAXA * (1 + SLIP)) / (1 - SLIP - TAXA * (1 - SLIP))
    return re * (1 - SLIP - TAXA * (1 - SLIP)) / (1 + SLIP + TAXA * (1 + SLIP))


def primeiro_fechamento_acima(lado, be, closes):
    """Índice do primeiro fechamento horário que cobre os custos (long: close>=be; short: close<=be) ou None."""
    for i, c in enumerate(closes):
        if (lado == "long" and c >= be) or (lado == "short" and c <= be):
            return i
    return None


# ---------------------------------------------------------------- replay causal
REGRAS = {
    # declaradas ANTES de olhar qualquer resultado; sem varredura. gatilho = pct acima da entrada que arma a proteção (None = custos cobertos)
    "R1_equilibrio": {"arma_pct": None, "descricao": "arma no 1o fechamento >= preço de equilíbrio; sai na abertura seguinte se um fechamento posterior < equilíbrio"},
    "R2_arma_1pct": {"arma_pct": 1.0, "descricao": "arma no 1o fechamento >= entrada+1,0%; sai na abertura seguinte se um fechamento posterior < equilíbrio"},
    "R3_corta_ao_cobrir": {"arma_pct": None, "sai_ao_armar": True, "descricao": "sai na abertura seguinte ao 1o fechamento >= equilíbrio (realiza o mínimo)"},
}


def replay_protecao(regra, re, be, opens, closes, **_):
    """Decisão causal. opens/closes = velas da posição, na ordem. A decisão no fechamento da vela j só vê closes[0..j];
    a saída ocorre em opens[j+1] (só se j+1 existir DENTRO da posição, i.e. antes da saída original). Retorna (indice_vela_de_saida, preço_de_saída) ou None."""
    cfg = REGRAS[regra]
    nivel = be if cfg["arma_pct"] is None else re * (1 + cfg["arma_pct"] / 100)
    armado = None
    for j in range(len(closes) - 1):          # a última vela não tem 'abertura seguinte' antes da saída original
        if armado is None:
            if closes[j] >= nivel:
                armado = j
                if cfg.get("sai_ao_armar"):
                    return j + 1, opens[j + 1]
        elif closes[j] < be:
            return j + 1, opens[j + 1]
    return None
