"""Motor único do campeonato (simulação; sem rede, sem IA, sem dinheiro real). Mesmo para todos os competidores.
Decisão no fechamento da vela i; ordem executada na ABERTURA de i+1; custo 0,15% por lado (palacio.custos); posição = 5% do patrimônio;
limites 10% por ativo, 30% no total, 3 posições; stop 3% / alvo 6% sobre o preço de entrada, checados no fechamento; cooldown de 4 h após saída.
Patrimônio marcado a mercado a cada hora (posição aberta valorizada líquida do custo de saída)."""
from dataclasses import dataclass

import numpy as np

from palacio.custos import CUSTO_LADO

PATRIMONIO = 10_000.0
FRACAO = 0.05
MAX_ATIVO, MAX_TOTAL, MAX_POSICOES = 0.10, 0.30, 3
STOP, ALVO = 0.03, 0.06
COOLDOWN_H = 4
JANELA_SEQUENCIA_H = 72


@dataclass
class Sinal:
    """ent[i]/sai[i]: booleanos conhecidos no fechamento de i. `veto(ativo, i, estado)` -> (operar, motivos) só para entradas."""
    ent: np.ndarray
    sai: np.ndarray
    veto: object = None


def simular(velas: dict, sinais: dict, i_ini: int, i_fim: int, protecao: bool = True, veto_global=None) -> dict:
    """velas = {ativo: [(t,o,h,l,c,v)]}; sinais = {ativo: Sinal}. Simula i_ini..i_fim (último índice com vela). Devolve equity por hora e operações."""
    ativos = list(velas)
    caixa = PATRIMONIO
    pos = {a: None for a in ativos}                    # {qtd, ref, custo_base, i_ent}
    pend = {a: None for a in ativos}                   # "ent" | "sai"
    livre_a_partir = {a: 0 for a in ativos}
    equity = np.zeros(i_fim - i_ini + 1)
    expo = np.zeros(i_fim - i_ini + 1)
    ops, ultimos = [], []                              # ultimos: líquidos das operações encerradas (ordem de encerramento)
    for i in range(i_ini, i_fim + 1):
        # 1) executa ordens decididas no fechamento anterior, na abertura de i
        for a in ativos:
            o = velas[a][i][1]
            if pend[a] == "sai" and pos[a]:
                p = pos[a]
                liq = p["qtd"] * o * (1 - CUSTO_LADO)
                caixa += liq
                net = liq - p["custo_base"]
                ops.append({"ativo": a, "i_ent": p["i_ent"], "i_sai": i, "liquido": net, "bruto": p["qtd"] * (o - p["ref"]),
                            "nocional": p["qtd"] * p["ref"], "motivo": p["motivo"]})
                ultimos.append(net)
                pos[a] = None
            elif pend[a] == "ent" and not pos[a]:
                eq = caixa + sum(pos[x]["qtd"] * velas[x][i][1] for x in ativos if pos[x])
                valor = FRACAO * eq
                if valor * (1 + CUSTO_LADO) <= caixa:
                    caixa -= valor * (1 + CUSTO_LADO)
                    pos[a] = {"qtd": valor / o, "ref": o, "custo_base": valor * (1 + CUSTO_LADO), "i_ent": i, "motivo": ""}
            pend[a] = None
        # 2) marca a mercado no fechamento de i
        mtm = sum(pos[a]["qtd"] * velas[a][i][4] * (1 - CUSTO_LADO) for a in ativos if pos[a])
        eq = caixa + mtm
        equity[i - i_ini] = eq
        expo[i - i_ini] = sum(pos[a]["qtd"] * velas[a][i][4] for a in ativos if pos[a]) / eq
        # 3) decide para a abertura de i+1
        if i == i_fim:
            break
        n_pos = sum(1 for a in ativos if pos[a])
        for a in ativos:
            c = velas[a][i][4]
            s = sinais[a]
            if pos[a]:
                p = pos[a]
                if protecao and c <= p["ref"] * (1 - STOP):
                    pend[a], p["motivo"] = "sai", "stop"
                elif protecao and c >= p["ref"] * (1 + ALVO):
                    pend[a], p["motivo"] = "sai", "alvo"
                elif s.sai[i]:
                    pend[a], p["motivo"] = "sai", "sinal"
                if pend[a]:
                    livre_a_partir[a] = i + 1 + COOLDOWN_H
            elif s.ent[i] and i >= livre_a_partir[a]:
                expo_atual = sum(pos[x]["qtd"] * velas[x][i][4] for x in ativos if pos[x]) / eq
                if n_pos >= MAX_POSICOES or expo_atual + FRACAO > MAX_TOTAL or FRACAO > MAX_ATIVO:
                    continue
                if s.veto is not None:
                    # F7 vale só para perdas encerradas nas últimas JANELA_SEQUENCIA_H horas (sem isso o filtro se auto-trava: sem novas operações a sequência nunca muda)
                    estado = {"ultimos_liquidos": [o["liquido"] for o in ops if i - o["i_sai"] <= JANELA_SEQUENCIA_H][-5:],
                              "outras_posicoes": sum(1 for x in ativos if x != a and (pos[x] is not None))}
                    ok, _ = s.veto(a, i, estado)
                    if not ok:
                        continue
                pend[a] = "ent"
                n_pos += 1
    return {"equity": equity, "exposicao": expo, "ops": ops, "i_ini": i_ini}
