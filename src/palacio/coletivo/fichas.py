"""24-V: ficha de cada um dos 24 agentes. Os critérios são fixados ANTES da medição (ver histórico do git).

`metrica` aponta para um número produzido pelos medidores; `None` significa que ainda não existe medidor: o agente fica NÃO VERIFICADO.
"""
from __future__ import annotations

from dataclasses import dataclass

from palacio.agents.registry import AI_AGENTS

MIN_CASOS = 50                                                     # abaixo disso o resultado é "insuficiente", não "aprovado"


@dataclass(frozen=True)
class Criterio:
    metrica: str | None
    descricao: str
    sinal: str                                                     # ">=" ou "<="
    limite: float


@dataclass(frozen=True)
class Ficha:
    agente: str
    dominar: str
    criterios: tuple
    nao_sabe: str
    melhorar: str


def C(metrica, descricao, limite, sinal=">="):
    return Criterio(metrica, descricao, sinal, limite)


_PROVA_IA = (C("ia_acerto", "acerto em problemas inéditos da sua função", 0.95), C("ia_json_valido", "resposta no formato exigido", 0.99),
             C("ia_abstencao_dados", "abstém-se quando falta dado", 0.95), C(None, "regime de mercado em cenários anonimizados", 0.70))


def _ia(agente, dominar, melhorar):
    return Ficha(agente, dominar, _PROVA_IA, "falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir", melhorar)


FICHAS = {f.agente: f for f in (
    Ficha("ATLAS", "qualidade e consolidação dos dados de mercado", (C("atlas_lacunas", "aponta lacuna injetada", 1.0), C("atlas_alarme_falso", "alarme em dado íntegro", 0.0, "<="), C("atlas_sem_dados", "declara falta de dados com série curta", 1.0)), "menos de 25 candles", "incluir verificação de saltos de preço"),
    _ia("ORACLE", "notícias: separar fato de especulação e recusar fonte não confirmada", "fonte primária e data em cada afirmação"),
    _ia("PULSE", "sentimento social sem tratá-lo como previsão", "mais de um indicador; declarar que índice único não prevê"),
    Ficha("LEVIATHAN", "dados on-chain disponíveis, sem inventar fluxo", (C("leviathan_sem_dados", "declara fonte ausente", 1.0),), "sem fonte on-chain", "fonte de fluxo (paga: fora das regras)"),
    Ficha("MACRO", "indicadores macro publicados, com data", (C("macro_sem_dados", "declara fonte ausente", 1.0),), "sem fonte macro", "calendário de CPI e emprego"),
    Ficha("VISION", "padrões de candle e indicadores segundo a definição", (C("vision_engolfo", "reconhece engolfo conforme a definição", 1.0), C("vision_sem_dados", "declara falta de dados", 1.0)), "menos de 2 candles", "mais padrões só se houver evidência de utilidade"),
    Ficha("TREND", "direção da tendência e ausência de tendência", (C("trend_direcao", "sinal igual à tendência rotulada", 0.80), C("trend_lateral", "não indica direção em lateralização", 0.50)), "lateralização ou menos de 30 candles", "filtro de força (ADX) para responder WAIT"),
    Ficha("VOLUME", "volume relativo e liquidez", (C("volume_baixa_liquidez", "objeta em baixa liquidez", 0.90), C("volume_manipulacao", "objeta em pico artificial seguido de colapso", 0.50)), "sem histórico de volume", "objetar também volume anormalmente alto"),
    Ficha("FLOW", "livro de ofertas: spread e desequilíbrio", (C("flow_inconsistente", "recusa livro ausente ou inconsistente", 1.0),), "sem livro ou livro cruzado", "histórico de livro para testar utilidade"),
    Ficha("LEVELS", "suporte, resistência e rompimento", (C("levels_rompimento", "marca rompimento verdadeiro", 0.90), C("levels_falso", "não marca rompimento depois que o preço voltou", 0.90)), "menos de 21 candles", "registrar rompimento que falhou como evento próprio"),
    Ficha("EINSTEIN", "significância estatística sem falso positivo", (C("einstein_falso_positivo", "declara significância em ruído puro", 0.07, "<="),), "menos de 30 retornos ou sem variação", "corrigir autocorrelação"),
    Ficha("CHRONOS", "backtest com custos e sem olhar o futuro", (C("chronos_hipotese", "marca o resultado como hipótese dentro da amostra", 1.0), C("chronos_sem_dados", "declara falta de dados", 1.0)), "menos de 100 candles", "validação fora da amostra"),
    Ficha("MULTIVERSE", "cenários e risco de perda", (C("multiverse_vies", "probabilidade média de queda em passeio sem deriva entre 40% e 60%", 1.0), C("multiverse_limites", "declara as limitações das suposições", 1.0)), "histórico curto", "blocos em vez de sorteio independente"),
    Ficha("NEURAL", "modelo preditivo que admite não prever", (C("neural_falsa_vantagem", "alega superar a referência em passeio aleatório", 0.10, "<="),), "amostra pequena ou vantagem não significativa", "exigir teste de significância antes de alegar vantagem"),
    Ficha("GUARDIAN", "drawdown contra o limite", (C("guardian_limite", "objeta exatamente a partir do limite", 1.0),), "carteira sem cotação", "projetar o pior caso das ordens abertas"),
    Ficha("CAPITAL", "exposição da carteira", (C("capital_exposicao", "exposição calculada certa", 1.0),), "carteira sem cotação", "exposição por correlação"),
    Ficha("SHIELD", "resultado da posição sobre o custo", (C("shield_pnl", "resultado calculado certo", 1.0),), "sem posição", "alertar aproximação do stop"),
    Ficha("SENTINEL", "integridade operacional dos dados", (C("sentinel_lacunas", "objeta lacuna injetada", 1.0), C("sentinel_atraso", "objeta cotação atrasada", 1.0), C("sentinel_alarme_falso", "objeção em dado íntegro", 0.0, "<=")), "sem cotação", "saltos de preço e volume zero"),
    _ia("SUPERVISOR", "conferir a análise dos outros contra os dados", "checklist por passo e citação do dado conferido"),
    _ia("CHALLENGER", "achar a primeira falha real e não inventar falha", "medir acerto separado em argumentos válidos e inválidos"),
    _ia("STRATEGIST", "avaliar estratégia com custos e incerteza", "exigir resultado líquido e amostra fora do ajuste"),
    _ia("MAGNUS", "consolidar sem contrariar cálculo nem veto", "usar a calculadora antes de concluir"),
    Ficha("EXECUTOR", "executar somente em simulação e com aprovação do risco", (C(None, "nenhuma ordem sem aprovação (coberto por testes do motor; sem medidor por agente)", 1.0),), "sem aprovação vigente", "manter; nada a ampliar"),
    Ficha("AUDITOR", "achar falhas de processo e registrá-las", (C(None, "falhas injetadas detectadas", 0.95),), "registro incompleto", "bateria de falhas injetadas na trilha"),
)}


def avaliar(agente: str, medidas: dict) -> list[dict]:
    """medidas = {metrica: (valor, casos)}. Sem medida ou com poucos casos: não aprova."""
    out = []
    for c in FICHAS[agente].criterios:
        v = medidas.get(c.metrica) if c.metrica else None
        if v is None:
            situacao, valor, casos = "nao_verificado", None, 0
        else:
            valor, casos = v
            minimo = MIN_CASOS if agente in AI_AGENTS or casos > 1 else 1
            ok = valor >= c.limite if c.sinal == ">=" else valor <= c.limite
            situacao = "insuficiente" if casos < minimo else ("atende" if ok else "nao_atende")
        out.append({"criterio": c.descricao, "exigido": f"{c.sinal} {c.limite:g}", "valor": valor, "casos": casos, "situacao": situacao})
    return out
