"""Saídas alternativas (pré-declaradas) para as MESMAS entradas. Decisão no fechamento da vela j (só informação até j); execução na abertura de j+1.
`v` = [(t, o, h, l, c, v)]; entrada na abertura de i_ent (preço de referência = essa abertura). Sem custos aqui (ver liquido())."""
import numpy as np

CUSTO_LADO = 0.0015
STOP, ALVO, TRAIL, MAX_H = 0.03, 0.06, 0.03, 168
NOCIONAL = 500.0


def liquido(valor, o_ent, o_sai, custo=CUSTO_LADO):
    return valor * (o_sai / o_ent * (1 - custo) - (1 + custo))


def idx_tempo_fixo(v, i_ent, horas):
    return min(i_ent + horas, len(v) - 1)


def idx_trailing(v, i_ent, trail=TRAIL, max_h=MAX_H):
    """Trailing stop sobre a máxima de FECHAMENTO desde a entrada (a referência inicial é o preço de entrada); sem alvo."""
    topo = v[i_ent][1]
    for j in range(i_ent, min(i_ent + max_h, len(v) - 1)):
        topo = max(topo, v[j][4])
        if v[j][4] <= topo * (1 - trail):
            return j + 1
    return min(i_ent + max_h, len(v) - 1)


def idx_stop_alvo(v, i_ent, stop=STOP, alvo=ALVO, max_h=MAX_H):
    """Sem saída por sinal: só stop e alvo (checados no fechamento) e limite de tempo."""
    ref = v[i_ent][1]
    for j in range(i_ent, min(i_ent + max_h, len(v) - 1)):
        if v[j][4] <= ref * (1 - stop) or v[j][4] >= ref * (1 + alvo):
            return j + 1
    return min(i_ent + max_h, len(v) - 1)


def idx_oraculo(v, i_ent, max_h=MAX_H):
    """TETO TEÓRICO (usa o futuro): a abertura mais alta nas próximas `max_h` horas. Inalcançável."""
    fim = min(i_ent + max_h, len(v) - 1)
    ab = np.array([v[j][1] for j in range(i_ent + 1, fim + 1)])
    return i_ent + 1 + int(ab.argmax())


REGRAS = {"S1_fixo_24h": lambda v, i, i_sai: idx_tempo_fixo(v, i, 24), "S2_fixo_72h": lambda v, i, i_sai: idx_tempo_fixo(v, i, 72),
          "S3_trailing_3pct": lambda v, i, i_sai: idx_trailing(v, i), "S4_sem_saida_por_sinal": lambda v, i, i_sai: idx_stop_alvo(v, i),
          "S0_real": lambda v, i, i_sai: i_sai, "ORACULO_TETO_TEORICO": lambda v, i, i_sai: idx_oraculo(v, i)}
