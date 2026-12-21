"""Motor diário determinístico (simulação; sem rede, sem IA, sem dinheiro real).
Decisão no FECHAMENTO do dia d (alvo[d]); ordem executada na ABERTURA de d+1, ao preço de abertura, com custo por lado.
Spot, sem alavancagem (soma dos alvos <= 1), sem venda a descoberto. Posições abertas são liquidadas no fechamento do
último dia, COM custo. Equity marcada no fechamento (bruta, sem custo de saída), exceto o último dia (já liquidado)."""
import numpy as np

# Cenários de custo pré-registrados: (taxa + slippage) por lado, como fração.
CENARIOS = {"baixo": 0.00075 + 0.0002, "oficial": 0.0010 + 0.0005, "elevado": 0.0010 + 0.0010, "estresse": 0.0015 + 0.0020}
TAXA = {"baixo": 0.00075, "oficial": 0.0010, "elevado": 0.0010, "estresse": 0.0015}     # taxa de tabela (observada); o resto é slippage (premissa)
EPS = 1e-12


def simular(O, C, alvo, capital: float, lado: float, banda: float | None = None) -> dict:
    """O, C: aberturas e fechamentos, forma (n,) ou (n,k); alvo: fração do patrimônio por ativo decidida no fechamento de d.
    banda=None: negocia só quando o alvo muda. banda=x: reajusta quando |alvo - exposição no fechamento| > x (entrada de 0 e saída total
    sempre negociam)."""
    O = np.asarray(O, float).reshape(len(O), -1)
    C = np.asarray(C, float).reshape(len(C), -1)
    A = np.asarray(alvo, float).reshape(len(alvo), -1)
    n, k = O.shape
    assert C.shape == (n, k) and A.shape == (n, k) and n >= 2
    A = np.clip(np.nan_to_num(A, nan=0.0), 0.0, 1.0)
    soma = A.sum(1)
    A = np.where((soma > 1)[:, None], A / np.maximum(soma, 1e-300)[:, None], A)        # sem alavancagem
    cash, qty = float(capital), np.zeros(k)
    ultimo = np.zeros(k)
    pago, recebido, i_ent = np.zeros(k), np.zeros(k), [None] * k
    equity, expo, expo_dia = np.zeros(n), np.zeros(n), np.zeros(n)
    trades, ops = [], []
    custo, notional, caixa_min = 0.0, 0.0, cash
    equity[0] = capital

    def fechar(j, i):
        ops.append({"ativo": j, "i_ent": i_ent[j], "i_sai": i, "liquido": float(recebido[j] - pago[j])})
        pago[j] = recebido[j] = 0.0
        i_ent[j] = None

    for d in range(n):
        if d >= 1:
            tgt = A[d - 1]
            e_open = cash + float((qty * O[d]).sum())
            exp_ant = qty * C[d - 1] / equity[d - 1] if equity[d - 1] > 0 else np.zeros(k)
            muda = np.zeros(k, bool)
            for j in range(k):
                if banda is None:
                    muda[j] = abs(tgt[j] - ultimo[j]) > EPS
                else:
                    muda[j] = (tgt[j] <= EPS and qty[j] > EPS) or (tgt[j] > EPS and qty[j] <= EPS) or (tgt[j] > EPS and qty[j] > EPS and abs(tgt[j] - exp_ant[j]) > banda + EPS)
            for j in range(k):                                                          # vendas primeiro
                if not muda[j]:
                    continue
                ultimo[j] = tgt[j]
                pos = qty[j] * O[d, j]
                alvo_v = tgt[j] * e_open
                if tgt[j] <= EPS and qty[j] > EPS:
                    nv, q_v = pos, qty[j]
                elif pos - alvo_v > EPS * max(1.0, e_open) and qty[j] > EPS:
                    nv = pos - alvo_v
                    q_v = nv / O[d, j]
                else:
                    continue
                cash += nv * (1 - lado); recebido[j] += nv * (1 - lado)
                custo += nv * lado; notional += nv
                qty[j] = 0.0 if tgt[j] <= EPS else max(qty[j] - q_v, 0.0)
                trades.append({"i": d, "ativo": j, "tipo": "venda", "nocional": float(nv)})
                if qty[j] <= EPS:
                    qty[j] = 0.0
                    fechar(j, d)
            for j in range(k):                                                          # depois as compras
                if not muda[j] or tgt[j] <= EPS:
                    continue
                pos = qty[j] * O[d, j]
                nb = min(tgt[j] * e_open - pos, cash / (1 + lado))
                if nb <= EPS * max(1.0, e_open):
                    continue
                if qty[j] <= EPS:
                    i_ent[j] = d
                cash -= nb * (1 + lado); pago[j] += nb * (1 + lado)
                custo += nb * lado; notional += nb
                qty[j] += nb / O[d, j]
                trades.append({"i": d, "ativo": j, "tipo": "compra", "nocional": float(nb)})
            caixa_min = min(caixa_min, cash)
        val = float((qty * C[d]).sum())
        equity[d] = cash + val if d >= 1 else capital
        expo_dia[d] = val / equity[d] if equity[d] > 0 else 0.0
        expo[d] = expo_dia[d]
        if d == n - 1:
            for j in range(k):
                if qty[j] > EPS:
                    nv = qty[j] * C[d, j]
                    cash += nv * (1 - lado); recebido[j] += nv * (1 - lado)
                    custo += nv * lado; notional += nv
                    qty[j] = 0.0
                    trades.append({"i": d, "ativo": j, "tipo": "liquidacao_final", "nocional": float(nv)})
                    fechar(j, d)
            equity[d] = cash
            expo[d] = 0.0
    return {"equity": equity, "exposicao": expo, "exposicao_dia": expo_dia, "ops": ops, "trades": trades,
            "custo_total": float(custo), "notional": float(notional), "caixa_min": float(caixa_min)}
