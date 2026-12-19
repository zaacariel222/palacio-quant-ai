"""TREND V3 (experimental, fase 24-X): três hipóteses fixadas no PROTOCOLO_24X, sem busca de parâmetros.

Não é usado pela produção. Só compra, exposição entre 0 e 1. `exposicoes(...)[i]` é o alvo decidido no
fechamento da vela diária i, só com dados até i; a execução é na abertura da vela seguinte (`simular`).

Interpretações fixadas antes da avaliação (o protocolo não as detalha):
* revisão semanal: no fechamento da vela de domingo (UTC), executada na abertura de segunda;
* volatilidade: desvio padrão amostral dos 30 últimos retornos diários, anualizado por raiz de 365;
* T2: tamanho também revisto só semanalmente; o limiar de 0,10 vale para reajustes, entrar e sair sempre executa;
* entre uma troca e outra mantêm-se as unidades (a exposição real flutua com o preço).
"""
import math
from datetime import datetime, timezone

CUSTO = 0.0015
ESTRATEGIAS = ("T1", "T2", "T3", "V1", "MM2050", "COMPRAR_E_MANTER", "CAIXA")


def _media(fechamentos, i, n):
    return sum(fechamentos[i - n + 1:i + 1]) / n


def _cruzamento(fechamentos, rapida, lenta):
    saida, atual = [], 0.0
    for i in range(len(fechamentos)):
        if i >= lenta - 1:
            r, l = _media(fechamentos, i, rapida), _media(fechamentos, i, lenta)
            if r != l:  # empate mantém a posição (WAIT)
                atual = 1.0 if r > l else 0.0
        saida.append(atual)
    return saida


def _volatilidade(fechamentos, i, n=30):
    r = [fechamentos[k] / fechamentos[k - 1] - 1 for k in range(i - n + 1, i + 1)]
    m = sum(r) / n
    return math.sqrt(sum((x - m) ** 2 for x in r) / (n - 1)) * math.sqrt(365)


def _revisao(tempo_ms):
    return datetime.fromtimestamp(tempo_ms / 1000, timezone.utc).weekday() == 6


def exposicoes(nome: str, tempos: list[int], fechamentos: list[float]) -> list[float]:
    """Alvo de exposição decidido em cada fechamento. `tempos`: abertura das velas diárias em ms."""
    n = len(fechamentos)
    if nome == "CAIXA":
        return [0.0] * n
    if nome == "COMPRAR_E_MANTER":
        return [1.0] * n
    if nome == "V1":
        return _cruzamento(fechamentos, 10, 30)
    if nome == "MM2050":
        return _cruzamento(fechamentos, 20, 50)
    if nome not in ("T1", "T2", "T3"):
        raise ValueError(f"estratégia desconhecida: {nome}")
    saida, atual = [], 0.0
    for i in range(n):
        if _revisao(tempos[i]):
            if nome == "T3":
                if i >= 199:
                    atual = 1.0 if fechamentos[i] > _media(fechamentos, i, 200) else 0.0
            elif i >= 90:
                if fechamentos[i] <= fechamentos[i - 90]:
                    atual = 0.0
                elif nome == "T1":
                    atual = 1.0
                else:
                    vol = _volatilidade(fechamentos, i)
                    alvo = min(1.0, 0.40 / vol) if vol > 0 else 1.0
                    if atual == 0.0 or abs(alvo - atual) >= 0.10:
                        atual = alvo
        saida.append(atual)
    return saida


def simular(aberturas, fechamentos, pesos, custo=CUSTO) -> dict:
    """`pesos[k]` é o alvo executado na abertura do dia k (decidido no fechamento anterior).

    Começa em caixa com capital 1; só negocia quando o alvo muda; zera no último fechamento, com custo.
    """
    caixa, unidades, anterior = 1.0, 0.0, 0.0
    curva, exposicao = [], []
    giro = custos = 0.0
    trocas = 0
    for abertura, fechamento, peso in zip(aberturas, fechamentos, pesos):
        if not 0.0 <= peso <= 1.0:
            raise ValueError("exposição fora de [0, 1]")
        if peso != anterior:
            valor = unidades * abertura
            patrimonio = caixa + valor
            # volume negociado tal que o peso APÓS o custo seja o alvo
            if peso * patrimonio >= valor:
                volume = (peso * patrimonio - valor) / (1 + peso * custo)
            else:
                volume = (peso * patrimonio - valor) / (1 - peso * custo)
            unidades += volume / abertura
            caixa -= volume + abs(volume) * custo
            if peso == 0.0:
                unidades = 0.0
            giro += abs(volume) / patrimonio
            custos += abs(volume) * custo
            trocas += 1
            anterior = peso
        patrimonio = caixa + unidades * fechamento
        curva.append(patrimonio)
        exposicao.append(unidades * fechamento / patrimonio)
    if unidades:
        valor = unidades * fechamentos[len(curva) - 1]
        giro += valor / curva[-1]
        custos += valor * custo
        curva[-1] -= valor * custo
    return {"curva": curva, "exposicao": sum(exposicao) / len(exposicao), "giro": giro,
            "custos": custos, "trocas": trocas}


def metricas(curva: list[float]) -> dict:
    """Líquido, Sharpe diário anualizado (sem taxa livre de risco) e queda máxima; capital inicial 1."""
    retornos = [b / a - 1 for a, b in zip([1.0] + curva, curva)]
    m = sum(retornos) / len(retornos)
    var = sum((x - m) ** 2 for x in retornos) / max(len(retornos) - 1, 1)
    pico, queda = 1.0, 0.0
    for v in curva:
        pico = max(pico, v)
        queda = min(queda, v / pico - 1)
    return {"liquido": curva[-1] - 1, "sharpe": m / math.sqrt(var) * math.sqrt(365) if var > 0 else 0.0,
            "queda_maxima": queda}
