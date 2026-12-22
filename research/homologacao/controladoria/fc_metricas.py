"""Motor unificado e determinístico de métricas financeiras (Controladoria). Sem rede, sem IA, sem scipy.

Regra central: quando falta dado, amostra ou variância, o resultado é `NaoCalculavel` (com o motivo), NUNCA 0, inf ou NaN
apresentado como número. Isso corrige a divergência do inventário: vários módulos devolvem 0.0 (Sharpe com variância zero),
`math.inf` (profit factor sem perdas) ou `None` sem motivo para a mesma situação.

Convenções (únicas): retornos simples por período; equity em unidades monetárias (> 0); anualização EXPLÍCITA via
`periodos_ano` (365 para séries diárias de cripto, que operam todos os dias); Sharpe/Sortino sem taxa livre de risco (rf = 0, declarado);
desvio-padrão amostral (ddof = 1); Sortino usa o desvio abaixo de 0 sobre TODAS as observações (alvo 0); drawdown em fração negativa.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

_N = NormalDist()
EULER = 0.5772156649015329
MIN_OBS = 30          # amostra mínima para métricas de razão (declarada; parametrizável)
MIN_DIAS_CAGR = 30    # anualizar menos que isso é extrapolação sem sentido


@dataclass(frozen=True)
class NaoCalculavel:
    motivo: str

    def __bool__(self) -> bool:      # evita `if valor:` tratar NC como número
        return False

    def __float__(self):
        raise TypeError(f"NÃO CALCULÁVEL: {self.motivo}")

    def como_dict(self) -> dict:
        return {"status": "NÃO CALCULÁVEL", "motivo": self.motivo}


def calculavel(x) -> bool:
    return not isinstance(x, NaoCalculavel)


def para_json(x):
    """Converte recursivamente para JSON: NC vira {status, motivo}; NaN/inf viram NC (nunca número)."""
    if isinstance(x, NaoCalculavel):
        return x.como_dict()
    if isinstance(x, dict):
        return {str(k): para_json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [para_json(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return float(x) if math.isfinite(float(x)) else {"status": "NÃO CALCULÁVEL", "motivo": "valor não finito"}
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def _arr(x, nome="série"):
    a = np.asarray(x, dtype=float).ravel()
    return a


def _limpa(a: np.ndarray) -> NaoCalculavel | None:
    if a.size == 0:
        return NaoCalculavel("série vazia")
    if not np.all(np.isfinite(a)):
        return NaoCalculavel("série contém NaN/inf")
    return None


# ------------------------------------------------------------------ retorno e lucro
def lucro_absoluto(pnl) -> float | NaoCalculavel:
    a = _arr(pnl)
    erro = _limpa(a)
    return erro if erro is not None else float(a.sum())


def retorno(lucro: float, capital: float) -> float | NaoCalculavel:
    if not (capital and math.isfinite(capital) and capital > 0):
        return NaoCalculavel("capital inicial ausente ou não positivo")
    if not math.isfinite(lucro):
        return NaoCalculavel("lucro não finito")
    return float(lucro / capital)


def retorno_bruto_liquido(bruto: float, custos: float, capital: float) -> dict:
    liq = bruto - custos
    return {"lucro_bruto": bruto, "custos": custos, "lucro_liquido": liq,
            "retorno_bruto": retorno(bruto, capital), "retorno_liquido": retorno(liq, capital)}


def retornos_de_equity(eq) -> np.ndarray | NaoCalculavel:
    e = _arr(eq)
    erro = _limpa(e)
    if erro is not None:
        return erro
    if e.size < 2:
        return NaoCalculavel("equity com menos de 2 pontos")
    if np.any(e <= 0):
        return NaoCalculavel("equity não positiva: retorno simples indefinido")
    return e[1:] / e[:-1] - 1.0


def cagr(eq_ini: float, eq_fim: float, dias: float) -> float | NaoCalculavel:
    if not (eq_ini > 0):
        return NaoCalculavel("equity inicial não positiva")
    if dias < MIN_DIAS_CAGR:
        return NaoCalculavel(f"janela de {dias:g} dias < {MIN_DIAS_CAGR}: anualizar seria extrapolação")
    if eq_fim <= 0:
        return -1.0                       # perda total: -100% a.a. é exato, não é extrapolação de dado ausente
    return float((eq_fim / eq_ini) ** (365.0 / dias) - 1.0)


# ------------------------------------------------------------------ drawdown
def drawdown(eq) -> dict | NaoCalculavel:
    """Máximo drawdown (fração ≤ 0), duração do pior período submerso, tempo até recuperar o pico (em observações).
    `recuperacao_obs`: None se NÃO recuperou até o fim da série (declarado em `recuperado`)."""
    e = _arr(eq)
    erro = _limpa(e)
    if erro is not None:
        return erro
    if e.size < 2:
        return NaoCalculavel("equity com menos de 2 pontos")
    if np.any(e <= 0):
        return NaoCalculavel("equity não positiva")
    pico = np.maximum.accumulate(e)
    dd = e / pico - 1.0
    i_fundo = int(np.argmin(dd))
    mdd = float(dd[i_fundo])
    i_pico = int(np.nonzero(e[:i_fundo + 1] == pico[i_fundo])[0][0]) if mdd < 0 else i_fundo
    # duração máxima submersa (qualquer período) e recuperação do pior drawdown
    sub = dd < 0
    dur_max = atual = 0
    for s in sub:
        atual = atual + 1 if s else 0
        dur_max = max(dur_max, atual)
    rec = None
    recuperado = True
    if mdd < 0:
        pos = np.nonzero(e[i_fundo:] >= pico[i_fundo])[0]
        if pos.size:
            rec = int(pos[0])
        else:
            recuperado = False
    return {"max_drawdown": mdd, "indice_pico": i_pico, "indice_fundo": i_fundo,
            "duracao_max_submersa_obs": int(dur_max), "recuperado": recuperado,
            "recuperacao_obs_do_fundo": rec, "obs_do_pico_ao_fundo": int(i_fundo - i_pico),
            "submerso_no_fim": bool(dd[-1] < 0), "drawdown_final": float(dd[-1])}


def ulcer_index(eq) -> float | NaoCalculavel:
    e = _arr(eq)
    erro = _limpa(e)
    if erro is not None:
        return erro
    if e.size < 2 or np.any(e <= 0):
        return NaoCalculavel("equity insuficiente ou não positiva")
    dd = (e / np.maximum.accumulate(e) - 1.0) * 100.0
    return float(math.sqrt(float(np.mean(dd ** 2))))


# ------------------------------------------------------------------ razões risco/retorno
def _precheck_razao(r, periodos_ano, min_obs):
    a = _arr(r)
    erro = _limpa(a)
    if erro is not None:
        return erro
    if not (periodos_ano and periodos_ano > 0):
        return NaoCalculavel("periodos_ano (anualização) não informado")
    if a.size < min_obs:
        return NaoCalculavel(f"amostra de {a.size} < mínimo {min_obs}")
    return a


def sharpe(r, periodos_ano: float, min_obs: int = MIN_OBS) -> float | NaoCalculavel:
    a = _precheck_razao(r, periodos_ano, min_obs)
    if isinstance(a, NaoCalculavel):
        return a
    sd = float(a.std(ddof=1))
    if sd <= 1e-15 * max(1.0, abs(float(a.mean()))):
        return NaoCalculavel("variância zero: Sharpe indefinido (não é 0)")
    return float(a.mean() / sd * math.sqrt(periodos_ano))


def sortino(r, periodos_ano: float, min_obs: int = MIN_OBS) -> float | NaoCalculavel:
    a = _precheck_razao(r, periodos_ano, min_obs)
    if isinstance(a, NaoCalculavel):
        return a
    dd = math.sqrt(float(np.mean(np.minimum(a, 0.0) ** 2)))
    if dd <= 0:
        return NaoCalculavel("sem retornos negativos: desvio abaixo de 0 é zero, Sortino indefinido (não é infinito)")
    return float(a.mean() / dd * math.sqrt(periodos_ano))


def calmar(eq, periodos_ano: float, dias: float | None = None) -> float | NaoCalculavel:
    e = _arr(eq)
    erro = _limpa(e)
    if erro is not None:
        return erro
    d = drawdown(e)
    if isinstance(d, NaoCalculavel):
        return d
    if d["max_drawdown"] == 0:
        return NaoCalculavel("sem drawdown: Calmar indefinido")
    dias = dias if dias is not None else (e.size - 1) * 365.0 / periodos_ano
    c = cagr(float(e[0]), float(e[-1]), dias)
    if isinstance(c, NaoCalculavel):
        return c
    return float(c / abs(d["max_drawdown"]))


# ------------------------------------------------------------------ operações
def _pnl(pnls) -> np.ndarray | NaoCalculavel:
    a = _arr(pnls)
    if a.size == 0:
        return NaoCalculavel("zero operações")
    erro = _limpa(a)
    return erro if erro is not None else a


def taxa_acerto(pnls) -> float | NaoCalculavel:
    a = _pnl(pnls)
    return a if isinstance(a, NaoCalculavel) else float((a > 0).mean())


def expectativa(pnls) -> float | NaoCalculavel:
    a = _pnl(pnls)
    return a if isinstance(a, NaoCalculavel) else float(a.mean())


def profit_factor(pnls) -> float | NaoCalculavel:
    a = _pnl(pnls)
    if isinstance(a, NaoCalculavel):
        return a
    ganho, perda = float(a[a > 0].sum()), float(-a[a < 0].sum())
    if perda <= 0:
        return NaoCalculavel("sem perdas: profit factor indefinido (não é infinito)")
    return ganho / perda


def turnover(nocional_negociado: float, capital_medio: float, dias: float | None = None) -> dict | NaoCalculavel:
    """Nocional negociado (compras + vendas) / capital médio. `anualizado` só se a janela for informada e ≥ MIN_DIAS_CAGR."""
    if not (capital_medio and capital_medio > 0) or nocional_negociado < 0:
        return NaoCalculavel("capital médio ausente ou nocional negativo")
    t = float(nocional_negociado / capital_medio)
    out = {"turnover_periodo": t}
    if dias is not None and dias >= MIN_DIAS_CAGR:
        out["turnover_anualizado"] = t * 365.0 / dias
    return out


def exposicao_media(expo) -> float | NaoCalculavel:
    a = _arr(expo)
    erro = _limpa(a)
    return erro if erro is not None else float(a.mean())


# ------------------------------------------------------------------ PSR / DSR
def _momentos(a: np.ndarray):
    sd = a.std(ddof=1)
    z = (a - a.mean()) / a.std(ddof=0) if a.std(ddof=0) > 0 else np.zeros_like(a)
    return float(a.mean() / sd), float(np.mean(z ** 3)), float(np.mean(z ** 4))


def psr(r, sr_ref_por_periodo: float = 0.0, min_obs: int = MIN_OBS) -> float | NaoCalculavel:
    """Probabilistic Sharpe Ratio (Bailey & López de Prado 2012): P(SR verdadeiro > SR_ref). Sharpe POR PERÍODO (não anualizado)."""
    a = _arr(r)
    erro = _limpa(a)
    if erro is not None:
        return erro
    if a.size < min_obs:
        return NaoCalculavel(f"amostra de {a.size} < mínimo {min_obs}")
    if a.std(ddof=1) <= 0:
        return NaoCalculavel("variância zero: PSR indefinido")
    sr, g3, g4 = _momentos(a)
    den2 = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr * sr
    if den2 <= 0:
        return NaoCalculavel("variância estimada do Sharpe não positiva")
    return float(_N.cdf((sr - sr_ref_por_periodo) * math.sqrt(a.size - 1) / math.sqrt(den2)))


def sharpe_maximo_esperado(n_tentativas: int, var_sr: float) -> float | NaoCalculavel:
    """SR0 por período: sqrt(V) * ((1-γ) Φ⁻¹(1-1/N) + γ Φ⁻¹(1-1/(N e))). Exige N ≥ 2."""
    if n_tentativas < 2:
        return NaoCalculavel("N < 2: não há seleção a deflacionar")
    if not (var_sr > 0):
        return NaoCalculavel("variância dos Sharpe entre tentativas ausente/não positiva")
    return float(math.sqrt(var_sr) * ((1 - EULER) * _N.inv_cdf(1 - 1.0 / n_tentativas)
                                      + EULER * _N.inv_cdf(1 - 1.0 / (n_tentativas * math.e))))


def dsr(r, n_tentativas: int, var_sr_tentativas: float | None = None, min_obs: int = MIN_OBS) -> dict | NaoCalculavel:
    """Deflated Sharpe Ratio. `var_sr_tentativas` = variância (por período²) dos Sharpe das N tentativas. Se não informada, usa 1/(T-1)
    (premissa nula iid; MARCADA em `premissa_variancia`, pois subestima/superestima conforme as tentativas reais)."""
    a = _arr(r)
    erro = _limpa(a)
    if erro is not None:
        return erro
    if a.size < min_obs:
        return NaoCalculavel(f"amostra de {a.size} < mínimo {min_obs}")
    premissa = "informada"
    v = var_sr_tentativas
    if v is None:
        v, premissa = 1.0 / (a.size - 1), "1/(T-1) (nula iid; premissa, não medida)"
    sr0 = sharpe_maximo_esperado(n_tentativas, v)
    if isinstance(sr0, NaoCalculavel):
        return sr0
    p = psr(a, sr_ref_por_periodo=sr0, min_obs=min_obs)
    if isinstance(p, NaoCalculavel):
        return p
    return {"dsr": p, "sr0_por_periodo": sr0, "n_tentativas": n_tentativas, "premissa_variancia": premissa}


# ------------------------------------------------------------------ PBO (CSCV)
def pbo_cscv(matriz, n_blocos: int = 16, max_combinacoes: int = 20000) -> dict | NaoCalculavel:
    """Probability of Backtest Overfitting (Bailey, Borwein, López de Prado, Zhu) por validação cruzada simetricamente combinatória.
    `matriz`: T x N retornos (colunas = configurações/estratégias testadas). Métrica de desempenho = Sharpe do bloco (sem anualizar).
    PBO = fração das divisões em que a melhor configuração no treino fica abaixo da mediana fora da amostra (logit ≤ 0).
    Determinístico (todas as combinações; se C(S, S/2) > max_combinacoes → NC, para não amostrar em silêncio)."""
    m = np.asarray(matriz, dtype=float)
    if m.ndim != 2:
        return NaoCalculavel("matriz deve ser T x N")
    t, n = m.shape
    if n < 2:
        return NaoCalculavel("N < 2 configurações: PBO exige comparar ao menos 2")
    if not np.all(np.isfinite(m)):
        return NaoCalculavel("matriz contém NaN/inf")
    if n_blocos < 4 or n_blocos % 2:
        return NaoCalculavel("n_blocos deve ser par e ≥ 4")
    if t < n_blocos * 2:
        return NaoCalculavel(f"T={t} insuficiente para {n_blocos} blocos (mínimo 2 observações por bloco)")
    comb = math.comb(n_blocos, n_blocos // 2)
    if comb > max_combinacoes:
        return NaoCalculavel(f"C({n_blocos},{n_blocos // 2}) = {comb} > {max_combinacoes}")
    tam = t // n_blocos
    blocos = [m[i * tam:(i + 1) * tam] for i in range(n_blocos)]   # descarta o resto (t % n_blocos) do final: declarado
    logits = []
    for treino in itertools.combinations(range(n_blocos), n_blocos // 2):
        teste = [b for b in range(n_blocos) if b not in treino]
        a_in = np.vstack([blocos[b] for b in treino])
        a_out = np.vstack([blocos[b] for b in teste])
        def sh(x):
            sd = x.std(axis=0, ddof=1)
            return np.where(sd > 0, x.mean(axis=0) / np.where(sd > 0, sd, 1.0), 0.0)
        s_in, s_out = sh(a_in), sh(a_out)
        best = int(np.argmax(s_in))                                # empate: menor índice (determinístico)
        rank = 1 + int((s_out < s_out[best]).sum())                # 1..N
        w = rank / (n + 1.0)
        logits.append(math.log(w / (1.0 - w)))
    lg = np.asarray(logits)
    return {"pbo": float((lg <= 0).mean()), "n_combinacoes": comb, "n_configuracoes": n, "obs_por_bloco": tam,
            "obs_descartadas": int(t - tam * n_blocos), "logit_mediano": float(np.median(lg))}


# ------------------------------------------------------------------ resumos
def resumo_serie(eq, periodos_ano: float = 365.0, capital: float | None = None, min_obs: int = MIN_OBS) -> dict:
    e = _arr(eq)
    r = retornos_de_equity(e)
    cap = capital if capital is not None else (float(e[0]) if e.size else 0.0)
    out = {"n_obs": int(e.size), "periodos_ano": periodos_ano, "capital_inicial": cap}
    if isinstance(r, NaoCalculavel):
        for k in ("lucro_liquido", "retorno_liquido", "cagr", "drawdown", "ulcer", "sharpe", "sortino", "calmar", "psr_vs_0"):
            out[k] = r
        return para_json_ready(out)
    dias = (e.size - 1) * 365.0 / periodos_ano
    out.update({"lucro_liquido": float(e[-1] - e[0]), "retorno_liquido": retorno(float(e[-1] - e[0]), cap),
                "cagr": cagr(float(e[0]), float(e[-1]), dias), "drawdown": drawdown(e), "ulcer": ulcer_index(e),
                "sharpe": sharpe(r, periodos_ano, min_obs), "sortino": sortino(r, periodos_ano, min_obs),
                "calmar": calmar(e, periodos_ano, dias), "psr_vs_0": psr(r, 0.0, min_obs)})
    return para_json_ready(out)


def para_json_ready(x):
    return x   # mantido como objetos; use para_json() ao gravar


def resumo_operacoes(pnls) -> dict:
    return {"n": int(np.asarray(pnls).size), "lucro_total": lucro_absoluto(pnls), "expectativa": expectativa(pnls),
            "taxa_acerto": taxa_acerto(pnls), "profit_factor": profit_factor(pnls)}
