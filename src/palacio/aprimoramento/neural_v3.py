"""NEURAL V3 (experimental, Fase 24-X): abstém-se por padrão; feito para históricos curtos (300 velas).

A V2 testava o acerto da DIREÇÃO só no trecho fora da amostra e perdia quase toda a informação.
A V3 testa o coeficiente de defasagem 1 (usa o tamanho dos retornos), com três travas: o efeito
precisa persistir no terço recente, o ganho estimado precisa superar o custo e a deriva lenta é
removida antes do teste. É uma dependência linear estimada na amostra, não um lucro demonstrado.

Mesmas chaves de `neural_v2.analisar`. Diferenças de significado: `ic95_diferenca` é o intervalo
do coeficiente de defasagem 1, `p` é o valor-p dele (bilateral), e `acerto_fora`/`base_fora` são
informativos (não entram na decisão). `dependencia` indica dependência estatística mesmo quando o
custo a torna inútil. Sem autoridade de decisão e sem ligação com a produção.
"""
import math

import numpy as np

from palacio.aprimoramento.neural_v2 import _erro_padrao

MIN_CANDLES = 150
ALFA = 0.025
CUSTO = 0.0015          # por lado
JANELA_MEDIA = 101      # média móvel que remove deriva e mudanças de deriva
CORTE = 2.5             # desvios robustos; caudas pesadas não dominam
T_RECENTE = 0.5         # candidato escolhido no desenvolvimento (C1)
TREINO_C3 = 60


def _resposta(motivo: str, **campos) -> dict:
    saida = {"vantagem": False, "abster": True, "prob_alta": None, "acerto_fora": None, "base_fora": None,
             "ic95_diferenca": None, "p": None, "sobreajuste": False, "motivo": motivo, "dependencia": False}
    saida.update(campos)
    return saida


def _limpar(r: np.ndarray) -> tuple[np.ndarray, float]:
    """Centra em média móvel (só dados já fechados) e corta extremos; devolve também a média final."""
    n, janela = len(r), min(JANELA_MEDIA, len(r))
    soma = np.concatenate([[0.0], np.cumsum(r)])
    ini = np.clip(np.arange(n) - janela // 2, 0, n - janela)
    media = (soma[ini + janela] - soma[ini]) / janela
    e = r - media
    escala = 1.4826 * float(np.median(np.abs(e - np.median(e)))) or float(e.std())
    return np.clip(e, -CORTE * escala, CORTE * escala), float(media[-1])


def _coeficiente(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Coeficiente de y sobre x e seu erro padrão robusto a heterocedasticidade."""
    xx = float(x @ x)
    if xx == 0:
        return 0.0, 0.0
    b = float(x @ y) / xx
    u = y - b * x
    return b, math.sqrt(float((x * x) @ (u * u))) / xx


def _explora(z: np.ndarray, b: float, custo: float) -> bool:
    """Ganho bruto esperado por período contra o custo das trocas da regra sinal(b·retorno)."""
    lado = np.sign(b * z)
    return abs(b) * float(np.abs(z).mean()) > custo * float(np.abs(np.diff(lado)).mean())


def _walk_forward(r: np.ndarray):
    """MQO com janela crescente: previsão de r[t] usa só pares anteriores. Devolve (previsão, média histórica, alvo)."""
    x, y = r[:-1], r[1:]
    sx, sy, sxx, sxy = (np.cumsum(v)[TREINO_C3 - 1:-1] for v in (x, y, x * x, x * y))
    n = np.arange(TREINO_C3, len(x))
    var = sxx - sx * sx / n
    b = np.divide(sxy - sx * sy / n, var, out=np.zeros_like(var), where=var > 0)
    return b * (x[TREINO_C3:] - sx / n), sy / n, y[TREINO_C3:]


def analisar(closes: list[float], *, t_recente: float = T_RECENTE, custo: float = CUSTO) -> dict:
    """Analisa fechamentos já fechados, do mais antigo ao mais recente."""
    if len(closes) < MIN_CANDLES:
        return _resposta(f"amostra insuficiente: {len(closes)} fechamentos, mínimo {MIN_CANDLES}")
    preco = np.asarray(closes, dtype=float)
    if preco.ndim != 1 or not np.all(np.isfinite(preco)) or np.any(preco <= 0):
        return _resposta("dados inválidos: preço ausente, infinito ou não positivo")
    r = np.diff(np.log(preco))
    z, media = _limpar(r)
    b, ep = _coeficiente(z[:-1], z[1:])
    if ep == 0 or np.count_nonzero(r) < MIN_CANDLES - 1:
        return _resposta("poucos retornos não nulos ou sem variação")

    previsto, historica, alvo = _walk_forward(r)
    certo = (historica + previsto > 0) == (alvo > 0)
    p = math.erfc(abs(b) / ep / math.sqrt(2))
    campos = {"acerto_fora": float(certo.mean()), "base_fora": float(((historica > 0) == (alvo > 0)).mean()),
              "ic95_diferenca": [b - 1.96 * ep, b + 1.96 * ep], "p": p}
    if p > ALFA:
        return _resposta("dependência compatível com o acaso", **campos)
    corte = len(z) * 2 // 3
    br, epr = _coeficiente(z[corte:-1], z[corte + 1:])
    if epr == 0 or math.copysign(1, b) * br / epr < t_recente:
        return _resposta("dependência não aparece no terço recente", **campos)
    campos["dependencia"] = True
    if not _explora(z, b, custo):
        return _resposta("dependência pequena demais para pagar o custo", **campos)
    s = float(z.std())
    prob = 0.5 * math.erfc(-(media + b * z[-1]) / s / math.sqrt(2))
    campos.update(vantagem=True, abster=False, prob_alta=prob)
    return _resposta("dependência persistente e acima do custo estimado; não prova rentabilidade", **campos)


def candidato_c3(closes: list[float], *, custo: float = CUSTO) -> bool:
    """C3 do pré-registro (Clark-West fora da amostra); mantido só para reproduzir a escolha."""
    r = np.diff(np.log(np.asarray(closes, dtype=float)))
    previsto, historica, alvo = _walk_forward(r)
    f = (alvo - historica) * previsto
    ep = _erro_padrao(f)
    if ep == 0 or 0.5 * math.erfc(float(f.mean()) / ep / math.sqrt(2)) > ALFA or f[len(f) * 2 // 3:].mean() <= 0:
        return False
    z, _ = _limpar(r)
    return _explora(z, _coeficiente(z[:-1], z[1:])[0], custo)
