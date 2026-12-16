"""Fase 24-F — motor de backtest de REFERÊNCIA, escrito de forma independente do motor_v2.

Objetivo: auditabilidade, não velocidade. Contabilidade explícita barra a barra:
- caixa e quantidade de unidades de cada ativo;
- ordem decidida no FECHAMENTO da barra i, executada na ABERTURA da barra i+1;
- preço de execução = abertura × (1 ± deslizamento); taxa = `taxa` × valor negociado, paga em caixa;
- patrimônio = caixa + Σ unidades × último preço conhecido; conferido a cada barra (identidade contábil);
- livro de operações com preço de entrada, preço de saída, taxas e resultado de cada operação.

Dois modos de carteira:
- "unidades" (realista): entra com 1/vagas do patrimônio da hora e mantém as unidades até sair; sem rebalanceamento;
- "pesos" (réplica da convenção do motor_v2): a cada abertura, reajusta cada posição para 1/vagas do patrimônio.
  Com `taxa_no_reajuste=False` o reajuste não paga taxa (como no motor_v2); com True paga (realista).

Regras comuns (iguais às do pré-registro do Lab V2, reescritas aqui sem reaproveitar código):
- no máximo `vagas` posições; havendo mais candidatos, ficam os já em carteira e depois os de maior retorno
  de 20 barras no fechamento (desempate pelo índice do ativo);
- se o ativo não tem abertura na barra de execução (ausente ou deslistado), a posição é encerrada ao último
  fechamento conhecido (com taxa e deslizamento).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


def _nan(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


@dataclass
class Operacao:
    ativo: int
    barra_entrada: int
    preco_entrada: float
    unidades: float
    custo_entrada: float          # valor pago, taxa incluída
    barra_saida: int = -1
    preco_saida: float = float("nan")
    recebido_saida: float = 0.0   # valor recebido, taxa descontada
    motivo_saida: str = ""

    @property
    def retorno(self) -> float:
        return self.recebido_saida / self.custo_entrada - 1


@dataclass
class Resultado:
    patrimonio: np.ndarray                 # patrimônio no fechamento de cada barra
    operacoes: list[Operacao] = field(default_factory=list)
    taxas_pagas: float = 0.0
    deslizamento_pago: float = 0.0
    exposicao: np.ndarray = None           # fração do patrimônio investida no fechamento
    n_posicoes: np.ndarray = None


def retorno_20(c: np.ndarray) -> np.ndarray:
    r = np.full(c.shape, np.nan)
    r[20:] = c[20:] / c[:-20] - 1
    return r


def selecionar(desejo_i, fech_i, em_carteira: set, r20_i, vagas: int) -> set:
    """Conjunto alvo decidido no fechamento i (regra do pré-registro, reescrita)."""
    cand = [j for j in range(len(desejo_i)) if desejo_i[j] and not _nan(float(fech_i[j]))]
    manter = [j for j in cand if j in em_carteira]
    novos = [j for j in cand if j not in em_carteira]
    livres = vagas - len(manter)
    if len(novos) > livres:
        chave = lambda j: (-(r20_i[j] if not _nan(float(r20_i[j])) else -math.inf), j)
        novos = sorted(novos, key=chave)[:max(livres, 0)]
    return set(manter) | set(novos)


def simular(o, c, desejo, inicio: int = 0, vagas: int = 10, taxa: float = 0.0015, desliz: float = 0.0,
            modo: str = "unidades", taxa_no_reajuste: bool = True, conferir: bool = True,
            fracao_vaga: float | None = None) -> Resultado:
    """o, c: matrizes [barras × ativos] com NaN onde o ativo não negocia. desejo: 0/1 decidido no fechamento.
    fracao_vaga: fração do patrimônio por posição (padrão 1/vagas); menor que isso reduz a exposição máxima."""
    fv = (1.0 / vagas) if fracao_vaga is None else fracao_vaga
    T, K = c.shape
    r20 = retorno_20(c)
    caixa = 1.0
    unidades: dict[int, float] = {}
    abertas: dict[int, Operacao] = {}
    ultimo = np.full(K, np.nan)
    res = Resultado(patrimonio=np.full(T, np.nan), exposicao=np.zeros(T), n_posicoes=np.zeros(T, int))
    alvo_pendente: set | None = None

    def valor_posicoes(precos) -> float:
        return sum(q * precos[j] for j, q in unidades.items())

    for i in range(inicio, T):
        # ---- 1) execução na abertura i do alvo decidido no fechamento i-1 ----
        if alvo_pendente is not None:
            ref = np.where(np.isnan(o[i]), ultimo, o[i])          # preço de marcação na abertura
            # vendas: fora do alvo, ou sem abertura nesta barra
            for j in sorted(unidades):
                sem_preco = _nan(float(o[i, j]))
                if j not in alvo_pendente or sem_preco:
                    px_base = ultimo[j] if sem_preco else o[i, j]
                    px = px_base * (1 - desliz)
                    bruto = unidades[j] * px
                    tx = bruto * taxa
                    caixa += bruto - tx
                    res.taxas_pagas += tx; res.deslizamento_pago += unidades[j] * px_base * desliz
                    op = abertas.pop(j)
                    op.barra_saida, op.preco_saida, op.recebido_saida = i, px, bruto - tx
                    op.motivo_saida = "sem preço (ausente/deslistado)" if sem_preco else "sinal"
                    res.operacoes.append(op)
                    del unidades[j]
            pl = caixa + valor_posicoes(ref)
            # reajuste (modo pesos) das posições mantidas
            if modo == "pesos":
                for j in sorted(unidades):
                    alvo_val = pl * fv
                    dif = alvo_val - unidades[j] * o[i, j]
                    if abs(dif) < 1e-15:
                        continue
                    px = o[i, j] * (1 + desliz if dif > 0 else 1 - desliz)
                    dq = dif / px
                    tx = abs(dif) * taxa if taxa_no_reajuste else 0.0
                    caixa -= dq * px + tx
                    unidades[j] += dq
                    res.taxas_pagas += tx; res.deslizamento_pago += abs(dq) * o[i, j] * desliz
                    op = abertas[j]
                    if dif > 0:
                        op.custo_entrada += dq * px + tx
                    else:
                        op.recebido_saida += -dq * px - tx
            # compras
            for j in sorted(alvo_pendente):
                if j in unidades or _nan(float(o[i, j])):
                    continue
                valor = pl * fv
                if modo == "unidades":
                    valor = min(valor, max(caixa, 0.0) / (1 + taxa))
                if valor <= 0:
                    continue
                px = o[i, j] * (1 + desliz)
                q = valor / px
                tx = valor * taxa
                caixa -= valor + tx
                unidades[j] = q
                res.taxas_pagas += tx; res.deslizamento_pago += q * o[i, j] * desliz
                abertas[j] = Operacao(j, i, px, q, valor + tx)
        # ---- 2) marcação no fechamento i ----
        vivo = ~np.isnan(c[i])
        ultimo[vivo] = c[i, vivo]
        investido = valor_posicoes(ultimo)
        pl = caixa + investido
        if conferir:
            # no modo pesos, com as 10 vagas cheias, a taxa das compras deixa o caixa levemente negativo
            # (mesma aproximação do motor_v2); no modo unidades o caixa nunca pode ficar negativo
            assert caixa > (-1e-9 if modo == "unidades" else -0.01), f"caixa negativo na barra {i}: {caixa}"
            assert all(q > 0 for q in unidades.values()), "quantidade não positiva"
            assert len(unidades) <= vagas, "mais posições que vagas"
        res.patrimonio[i] = pl
        res.exposicao[i] = investido / pl if pl > 0 else 0.0
        res.n_posicoes[i] = len(unidades)
        # ---- 3) decisão no fechamento i ----
        alvo_pendente = selecionar(desejo[i], c[i], set(unidades), r20[i], vagas)
    # encerra o que ficou aberto ao último fechamento (marcação, sem taxa: só para o livro)
    for j, op in abertas.items():
        op.barra_saida, op.preco_saida = T - 1, ultimo[j]
        op.recebido_saida += unidades[j] * ultimo[j]
        op.motivo_saida = "aberta no fim (marcada a mercado)"
        res.operacoes.append(op)
    return res


def retornos_por_barra(patrimonio: np.ndarray, inicio: int) -> np.ndarray:
    p = patrimonio[inicio:]
    return np.concatenate([[p[0] - 1.0], p[1:] / p[:-1] - 1])


# ---------- sinais reescritos de forma independente (F1 e F4) ----------
def sinal_donchian(h, l, c, n: int) -> np.ndarray:
    """Entra se fechamento > máxima das n barras ANTERIORES; sai se fechamento < mínima das n//2 anteriores."""
    T, K = c.shape
    d = np.zeros((T, K))
    m = n // 2
    for j in range(K):
        dentro = False
        for i in range(T):
            ci = c[i, j]
            if math.isnan(ci):
                dentro = False
                continue
            if i >= m:
                janela_l = l[i - m:i, j]
                if dentro and not np.isnan(janela_l).any() and ci < janela_l.min():
                    dentro = False
            if not dentro and i >= n:
                janela_h = h[i - n:i, j]
                if not np.isnan(janela_h).any() and ci > janela_h.max():
                    dentro = True
            d[i, j] = 1.0 if dentro else 0.0
    return d


def sinal_momentum(c, L: int, a_cada: int = 42, vagas: int = 10) -> np.ndarray:
    T, K = c.shape
    d = np.zeros((T, K))
    escolhidos: list[int] = []
    for i in range(T):
        if i % a_cada == 0:
            pont = []
            for j in range(K):
                if i >= L and not math.isnan(c[i, j]) and not math.isnan(c[i - L, j]):
                    r = c[i, j] / c[i - L, j] - 1
                    if r > 0:
                        pont.append((-r, j))
            escolhidos = [j for _, j in sorted(pont)[:vagas]]
        for j in escolhidos:
            if not math.isnan(c[i, j]):
                d[i, j] = 1.0
    return d
