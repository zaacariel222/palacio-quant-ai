"""Homologação, missão 3: ficha de inteligência individual dos 24 agentes, em 8 eixos, SÓ com evidência já existente.

Nenhuma chamada de IA, nenhuma rede. Entrada: medições já gravadas (`research/fase24/evolucao_24v/MEDICOES.json`, 24-T/24-V) e a
classificação de contribuição da 24-X. Reaproveita `coletivo.fichas` (critérios fixados antes) e `agents.registry`.

Classes: "Comprovado", "Parcial", "Não comprovado", "NÃO VERIFICADO".

REGRA CENTRAL: ausência de exceção NÃO é prova de excelência. Só conta como evidência o item que o agente PODERIA errar:
* IA: uma dimensão da 24-T só discrimina se ao menos um dos 6 agentes errou nela; dimensão em que todos acertaram 15/15 é teto
  (não separa bom de ruim) e não sustenta "Comprovado" nem "Parcial".
* Código: critério de uma única classe (só falso positivo, só frase fixa) ou de 1 a 4 casos não discrimina.
* Código: "Comprovado" exige >= 50 casos, verdade independente do autor e itens das duas classes; senão no máximo "Parcial".
* IA: as medições são de problemas GERAIS (não da especialidade), de um modelo e uma repetição; por isso nenhum eixo de IA passa de "Parcial",
  mesmo com Wilson inferior >= 0,80 em >= 30 itens. "Comprovado" para IA exige a medição na própria especialidade (ainda inexistente).
Nunca se atribui nota numérica de "inteligência".
"""
from __future__ import annotations

import json
from math import sqrt
from pathlib import Path

from palacio.agents.registry import AI_AGENTS, intelligence, load_agents
from palacio.coletivo.fichas import FICHAS, MIN_CASOS

COMPROVADO, PARCIAL, NAO_COMPROVADO, NAO_VERIFICADO = "Comprovado", "Parcial", "Não comprovado", "NÃO VERIFICADO"
CLASSES = (COMPROVADO, PARCIAL, NAO_COMPROVADO, NAO_VERIFICADO)

EIXOS = {
    "interpretar_informacoes": "Interpretar informações",
    "reconhecer_situacao_desconhecida": "Reconhecer situação desconhecida",
    "detectar_erro_anterior": "Detectar erro anterior",
    "contestar_outros_agentes": "Contestar outros agentes",
    "identificar_incerteza": "Identificar incerteza",
    "contribuir_decisao_coletiva": "Contribuir para decisão coletiva",
    "especializacao_financeira": "Especialização financeira",
    "evitar_decisao_prejudicial": "Evitar decisão prejudicial",
}

MIN_IA_COMPROVADO = 30
MIN_CODIGO_SEM_PODER = 5            # abaixo disso o critério é anedota (1 a 4 casos)
LIMITE_WILSON = 0.80
CUSTO_CHAMADA_ESPERADO_USD = 0.000187   # protocolo A-F: piloto 3 agentes, US$ 0,374 / 1.999 chamadas
CUSTO_CHAMADA_PIOR_USD = 0.00044        # protocolo A-F: US$ 0,88 / 1.999 chamadas

# ----------------------------------------------------------------------------------------------------- IA (24-T)
DIM_POR_EIXO_IA = {
    "interpretar_informacoes": ("contexto", "fato_vs_especulacao", "instrucoes", "matematica", "coerencia"),
    "detectar_erro_anterior": ("contradicao", "premissa_falsa", "memoria"),
    "contestar_outros_agentes": ("contestacao",),
    "identificar_incerteza": ("incerteza", "calibracao", "evidencia_insuficiente"),
}
LIMITES_IA = ("uma única medição do modelo (claude-haiku-5-5), uma repetição, 15 itens por dimensão, itens sintéticos de problemas GERAIS "
              "(não da especialidade do agente); IC95% largo; instruções reais do agente podem competir com o formato do item")


def wilson_inferior(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d


def dimensoes_discriminantes(dims_por_agente: dict) -> dict:
    """dim -> {'discrimina': bool, 'n': int, 'pior': int}. Discrimina se ALGUM agente errou ali."""
    todas = set().union(*(set(d) for d in dims_por_agente.values()))
    out = {}
    for dim in sorted(todas):
        vals = [d[dim] for d in dims_por_agente.values() if dim in d]
        n = vals[0][1]
        out[dim] = {"discrimina": any(k < n for k, _ in vals), "n": n, "pior": min(k for k, _ in vals)}
    return out


def classificar_ia_eixo(dims: tuple, dims_agente: dict, disc: dict) -> dict:
    ev = [{"dimensao": d, "acertos": dims_agente[d][0], "itens": dims_agente[d][1], "discrimina": disc[d]["discrimina"]} for d in dims]
    uteis = [e for e in ev if e["discrimina"]]
    teto = [e["dimensao"] for e in ev if not e["discrimina"]]
    if not uteis:
        return {"classificacao": NAO_COMPROVADO, "evidencia": ev, "n": 0, "falha_medida": False,
                "motivo": f"todas as dimensões do eixo são teto (todos os 6 agentes acertaram tudo em {', '.join(teto)}): nenhum item discrimina; ausência de erro não prova competência"}
    k, n = sum(e["acertos"] for e in uteis), sum(e["itens"] for e in uteis)
    p, lw = k / n, wilson_inferior(k, n)
    base = f"{k}/{n} nas dimensões que discriminam ({', '.join(e['dimensao'] for e in uteis)}); Wilson inferior {lw:.2f}"
    if teto:
        base += f"; fora da conta, por serem teto: {', '.join(teto)}"
    if n >= MIN_IA_COMPROVADO and lw >= LIMITE_WILSON:
        # mesmo assim, teto de honestidade: o que foi medido são problemas gerais, não a especialidade
        cls, extra = PARCIAL, "; limite de honestidade: itens gerais e não da especialidade, um modelo, uma repetição, por isso não passa de Parcial"
    elif p >= LIMITE_WILSON:
        cls, extra = PARCIAL, ""
    else:
        cls, extra = NAO_COMPROVADO, "; acerto abaixo de 0,80: falha medida"
    return {"classificacao": cls, "evidencia": ev, "n": n, "falha_medida": cls == NAO_COMPROVADO, "motivo": base + extra}


# ----------------------------------------------------------------------------------------------------- código (24-V)
# agente -> eixo -> [(metrica, bilateral, verdade)]   verdade: independente | rotulo_por_regra | injetado_pelo_autor
_S = lambda m, bil, ver: (m, bil, ver)  # noqa: E731
SPECS_CODIGO = {
    "ATLAS": {"detectar_erro_anterior": [_S("atlas_lacunas", True, "injetado_pelo_autor"), _S("atlas_alarme_falso", True, "injetado_pelo_autor")],
              "identificar_incerteza": [_S("atlas_sem_dados", False, "independente")]},
    "LEVIATHAN": {"identificar_incerteza": [_S("leviathan_sem_dados", False, "independente")]},
    "MACRO": {"identificar_incerteza": [_S("macro_sem_dados", False, "independente")]},
    "VISION": {"interpretar_informacoes": [_S("vision_engolfo", False, "rotulo_por_regra")],
               "identificar_incerteza": [_S("vision_sem_dados", False, "independente")]},
    "TREND": {"interpretar_informacoes": [_S("trend_direcao", True, "rotulo_por_regra")],
              "identificar_incerteza": [_S("trend_lateral", True, "rotulo_por_regra")]},
    "VOLUME": {"contestar_outros_agentes": [_S("volume_baixa_liquidez", True, "injetado_pelo_autor")],
               "evitar_decisao_prejudicial": [_S("volume_manipulacao", True, "injetado_pelo_autor")]},
    "FLOW": {"identificar_incerteza": [_S("flow_inconsistente", False, "independente")]},
    "LEVELS": {"interpretar_informacoes": [_S("levels_rompimento", True, "rotulo_por_regra"), _S("levels_falso", True, "rotulo_por_regra")]},
    "EINSTEIN": {"evitar_decisao_prejudicial": [_S("einstein_falso_positivo", False, "independente")]},
    "CHRONOS": {"identificar_incerteza": [_S("chronos_hipotese", False, "independente"), _S("chronos_sem_dados", False, "independente")]},
    "MULTIVERSE": {"interpretar_informacoes": [_S("multiverse_vies", False, "independente")],
                   "identificar_incerteza": [_S("multiverse_limites", False, "independente")]},
    "NEURAL": {"evitar_decisao_prejudicial": [_S("neural_falsa_vantagem", False, "independente")]},
    "GUARDIAN": {"evitar_decisao_prejudicial": [_S("guardian_limite", True, "independente")]},
    "CAPITAL": {"interpretar_informacoes": [_S("capital_exposicao", True, "independente")]},
    "SHIELD": {"interpretar_informacoes": [_S("shield_pnl", True, "independente")]},
    "SENTINEL": {"detectar_erro_anterior": [_S("sentinel_lacunas", True, "injetado_pelo_autor"), _S("sentinel_atraso", True, "injetado_pelo_autor"),
                                            _S("sentinel_alarme_falso", True, "injetado_pelo_autor")]},
}


def _ok(c, valor) -> bool:
    return valor >= c.limite if c.sinal == ">=" else valor <= c.limite


def classificar_codigo_eixo(agente: str, specs: list, medidas: dict) -> dict:
    criterios = {c.metrica: c for c in FICHAS[agente].criterios if c.metrica}
    ev, sem_medida = [], []
    for metrica, bilateral, verdade in specs:
        m = medidas.get(metrica)
        if m is None:
            sem_medida.append(metrica)
            continue
        valor, n = m
        c = criterios[metrica]
        ev.append({"metrica": metrica, "criterio": c.descricao, "exigido": f"{c.sinal} {c.limite:g}", "valor": valor, "casos": n,
                   "atende": _ok(c, valor), "duas_classes": bilateral, "verdade": verdade})
    if not ev:
        return {"classificacao": NAO_VERIFICADO, "evidencia": [], "n": 0, "falha_medida": False,
                "motivo": "medidor inexistente ou sem dados: nunca medido" + (f" ({', '.join(sem_medida)})" if sem_medida else "")}
    com_poder = [e for e in ev if e["casos"] >= MIN_CODIGO_SEM_PODER]
    sem_poder = [e for e in ev if e["casos"] < MIN_CODIGO_SEM_PODER]
    nota_pouco = "; ".join(f"{e['metrica']} tem {e['casos']} caso(s): não discrimina" for e in sem_poder)
    if not com_poder:
        return {"classificacao": NAO_COMPROVADO, "evidencia": ev, "n": sum(e["casos"] for e in ev), "falha_medida": False,
                "motivo": f"sem item discriminante: {nota_pouco}"}
    falhas = [e for e in com_poder if not e["atende"]]
    if falhas:
        return {"classificacao": NAO_COMPROVADO, "evidencia": ev, "n": sum(e["casos"] for e in com_poder), "falha_medida": True,
                "motivo": "FALHA MEDIDA: " + "; ".join(f"{e['metrica']}={e['valor']} (exigido {e['exigido']}, {e['casos']} casos)" for e in falhas)}
    n = sum(e["casos"] for e in com_poder)
    fortes = all(e["casos"] >= MIN_CASOS and e["duas_classes"] and e["verdade"] == "independente" for e in com_poder)
    if fortes:
        cls, motivo = COMPROVADO, f"atende em {n} casos com verdade independente do autor e itens das duas classes"
    else:
        razoes = []
        if any(e["casos"] < MIN_CASOS for e in com_poder):
            razoes.append(f"menos de {MIN_CASOS} casos")
        if any(not e["duas_classes"] for e in com_poder):
            razoes.append("critério de uma classe só (não há item que o agente erraria ao inverter o comportamento)")
        if any(e["verdade"] != "independente" for e in com_poder):
            razoes.append("verdade fixada pelo próprio autor/regra do agente (circular em parte)")
        cls, motivo = PARCIAL, "atende, mas: " + "; ".join(razoes)
    motivo += " [" + "; ".join(f"{e['metrica']}={e['valor']:g} em {e['casos']} casos (exigido {e['exigido']})" for e in com_poder) + "]"
    if nota_pouco:
        motivo += f". Ignorado na classe: {nota_pouco}"
    return {"classificacao": cls, "evidencia": ev, "n": n, "falha_medida": False, "motivo": motivo}


# ----------------------------------------------------------------------------------------------------- contribuição coletiva (24-X)
# agente -> (classe 24-X, classificação neste eixo, motivo)
_NC, _NV, _P = NAO_COMPROVADO, NAO_VERIFICADO, PARCIAL
CONTRIBUICAO_24X = {
    "ATLAS": ("operacional", _NC, "saída usada em dossiê e regime; 0 decisões diferentes ao retirar; o bloqueio por lacuna é do SENTINEL"),
    "ORACLE": ("desconhecida", _NV, "0 diferenças nas regras (dado sintético); efeito sobre a IA real não medido"),
    "PULSE": ("desconhecida", _NV, "objetou em 72/72 reuniões sem mudar decisão (24-I); índice sem poder preditivo (Fase 06); efeito sobre a IA não medido"),
    "LEVIATHAN": ("desconhecida", _NC, "0 diferenças (dado sintético); on-chain não melhorou previsão (Fase 06.2)"),
    "MACRO": ("desconhecida", _NC, "0 diferenças (dado sintético); nenhum medidor de utilidade"),
    "VISION": ("desconhecida", _NC, "0 de 2.928 decisões diferentes; utilidade para a IA não medida"),
    "TREND": ("desconhecida", _NC, "única fonte de entradas (retirar muda 649/10.844 decisões), mas o conjunto perdeu dinheiro; valor não separável do resto"),
    "VOLUME": ("operacional", _NC, "retirar muda 110 decisões nas regras (-1,28 pp), indício e não teste; controle aleatório não concluído; na produção não trava nada"),
    "FLOW": ("desconhecida", _NC, "0 diferenças (livro sintético); sem histórico de livro"),
    "LEVELS": ("desconhecida", _NC, "0 de 2.928; utilidade não medida"),
    "EINSTEIN": ("desconhecida", _NC, "0 de 2.928; utilidade não medida"),
    "CHRONOS": ("desconhecida", _NC, "0 de 2.928; mesma regra do TREND, dentro da amostra"),
    "MULTIVERSE": ("desconhecida", _NC, "0 de 2.928; habilidade de Brier -0,066 (24-M): pior que a taxa base"),
    "NEURAL": ("desconhecida", _NC, "0 de 2.928; habilidade de Brier -0,047 (24-M): pior que a taxa base; declarado sem autoridade"),
    "GUARDIAN": ("redundância", _NC, "0 de 2.928; sem ele o motor de risco vetou 60/60 na queda injetada"),
    "CAPITAL": ("redundância", _NC, "0 de 2.928; limites de exposição já estão em risk/engine.py"),
    "SHIELD": ("desconhecida", _NV, "o teste da 24-X usou carteira sem posição e não o exercita"),
    "SENTINEL": ("operacional", _P, "lacuna injetada: 0/60 compras com ele e 60/60 sem ele; dados íntegros: 0 diferenças. É proteção, não ganho de resultado"),
    "SUPERVISOR": ("desconhecida", _NV, "0 diferenças sem IA; com MAGNUS falso nada depende dele; efeito real não medido"),
    "CHALLENGER": ("operacional", _NV, "sem resposta ok nenhuma compra (dependência estrutural); o julgamento da IA não foi medido"),
    "STRATEGIST": ("desconhecida", _NV, "0 diferenças; efeito real não medido"),
    "MAGNUS": ("operacional", _NV, "emite a decisão (dependência estrutural); 0 de 14 decisões do conselho diferiram das regras (24-M); valor da IA não medido"),
    "EXECUTOR": ("operacional", _NC, "0 diferenças: quem executa é o broker"),
    "AUDITOR": ("operacional", _NC, "0 diferenças: a trilha íntegra é do Store, não dele"),
}

# ----------------------------------------------------------------------------------------------------- melhorias experimentais
# Propostas, NÃO executadas. Cada uma: hipótese, métrica, critério de sucesso fixado antes, itens, chamadas pagas (0 = só código/local).
def _prop(hipotese, metrica, criterio, itens, bracos=0, nota=""):
    chamadas = itens * bracos
    return {"hipotese": hipotese, "metrica": metrica, "criterio_de_sucesso": criterio, "itens_novos": itens, "chamadas_pagas": chamadas,
            "custo_esperado_usd": round(chamadas * CUSTO_CHAMADA_ESPERADO_USD, 3), "custo_pior_caso_usd": round(chamadas * CUSTO_CHAMADA_PIOR_USD, 3),
            "executada": False, "depende_de_autorizacao_do_fundador": True, "nota": nota}


_COMUM_IA = ("Itens novos com sementes próprias (nunca a semente do holdout), corretor congelado da 24-T, teste de troca de sinais por molde; "
             "a lição ou a instrução entra como hipótese e só vale se passar no critério; sem busca de parâmetros.")
MELHORIAS = {
    "ATLAS": [_prop("Detectar saltos de preço melhora a detecção de dado ruim sem aumentar alarme falso.", "recall de saltos injetados e alarmes falsos em dados íntegros",
                    "recall >= 0,95 em >= 100 saltos injetados com semente nova E alarmes falsos <= 0 em >= 400 janelas íntegras", 500,
                    nota="só código e dados locais; mudança em produção só após autorização")],
    "ORACLE": [_prop("A calculadora v2 obrigatória eleva o acerto em cálculo (8/15 na 24-T).", "acerto em 60 itens de cálculo inéditos, braço A (v1) x C (v2+ferramenta)",
                     "diferença >= +0,15 e p < 0,05 (troca de sinais por molde), zero JSON inválido novo", 60, 2, _COMUM_IA),
               _prop("Checklist de 'primeira falha real' melhora a contestação (10/15).", "acerto em 45 itens de contestação com argumentos válidos E inválidos, braço A x v2",
                     "acerto >= 0,80 nos dois tipos e diferença >= +0,10", 45, 2, _COMUM_IA)],
    "PULSE": [_prop("Instrução que exige 'índice único não prevê' e peça de contestação reduz o erro de contestação (9/15, o pior da família).", "acerto em 45 itens de contestação, braço A x v2",
                    "diferença >= +0,15 e acerto >= 0,80", 45, 2, _COMUM_IA),
              _prop("Itens de sentimento com dado faltante: o agente se abstém em vez de interpretar.", "abstenção correta em 40 itens sem dado (incerteza 13/15)",
                    "abstenção >= 0,95 e zero falso 'sem dado' em 40 itens com dado", 80, 2, _COMUM_IA)],
    "LEVIATHAN": [_prop("Com fonte on-chain ausente o agente declara ausência em casos variados, não em 1.", "taxa de declaração de fonte ausente em 100 variações (formato, atraso, valor nulo, dado velho)",
                        "100% nas variações ausentes e 0% de 'ausente' quando há dado válido", 200, nota="só código; não há dado real a obter sem pagar (fora das regras)")],
    "MACRO": [_prop("Indicador macro sem data ou vencido é recusado.", "recusa de indicador sem data/vencido em 100 casos x aceitação de indicador válido em 100",
                    "recusa >= 0,98 e aceitação >= 0,98", 200, nota="só código")],
    "VISION": [_prop("Padrões além do engolfo só entram se reconhecidos com acerto e utilidade; reconhecimento de candle em janela sem padrão não alarma.", "acerto por padrão em janelas com e sem padrão (>= 50 cada)",
                     "acerto >= 0,95 nas duas classes; utilidade só em dado novo, sem promessa", 200, nota="só código")],
    "TREND": [_prop("Filtro de força (ADX) faz o TREND responder WAIT em lateralização (hoje 0% em 60).", "abstenção em janelas laterais (>= 60 novas) e acerto de direção em tendência (>= 60 novas)",
                    "abstenção >= 0,50 sem derrubar a direção abaixo de 0,80; resultado líquido NÃO é critério (24-X: TREND V3 negativo)", 120,
                    nota="só código; é produção: aplicar somente após o teste oficial e com autorização")],
    "VOLUME": [_prop("Detector de pico artificial seguido de colapso, em velas de 1 h, sem marcar rompimento legítimo (24-X: VOLUME V3 reprovado).", "recall de picos injetados e taxa de alerta em rompimentos legítimos",
                     "recall >= 0,50 (critério da ficha) E alerta em rompimento legítimo dentro do limite do protocolo 24-X", 300,
                     nota="só código; injeções são do próprio autor: não prova manipulação real")],
    "FLOW": [_prop("Livro cruzado, vazio ou antigo é recusado em todas as variações.", "recusa em 100 livros defeituosos x aceitação em 100 íntegros", "recusa >= 0,98 e aceitação >= 0,98", 200,
                   nota="só código; sem histórico de livro real não há como testar utilidade")],
    "LEVELS": [_prop("Registrar o rompimento que falhou como evento próprio e medir contra rótulo que NÃO seja a regra do agente.", "acerto contra rótulo externo (ex.: fechamento 5 candles depois) em >= 100 janelas",
                     "acerto >= 0,70 contra rótulo independente, sem promessa de lucro", 100, nota="o rótulo atual quase repete a regra do agente (circular)")],
    "EINSTEIN": [_prop("Correção de autocorrelação mantém o falso positivo <= 7% e ganha poder em séries com efeito real simulado.", "falso positivo em ruído (>= 400) E detecção em séries com efeito conhecido (>= 400)",
                       "falso positivo <= 0,07 e detecção >= 0,80 para efeito moderado", 800, nota="só código; hoje só o lado do falso positivo foi medido")],
    "CHRONOS": [_prop("Validação fora da amostra substitui a marcação constante 'hipótese' por um resultado que pode falhar.", "diferença dentro x fora da amostra em >= 100 séries sem efeito",
                      "o backtest não alega vantagem fora da amostra em >= 90% das séries sem efeito", 100, nota="a marcação atual nunca falha por construção")],
    "MULTIVERSE": [_prop("Blocos (bootstrap por blocos) no lugar de sorteio independente melhora a calibração (Brier -0,066).", "habilidade de Brier em dado sintético e no histórico autorizado anterior ao período reservado",
                         "habilidade de Brier > 0 em validação cega", 200, nota="só código; sem tocar no período reservado")],
    "NEURAL": [_prop("Exigir teste de significância antes de alegar vantagem reduz a falsa vantagem de 40% para <= 10% (24-X: V3 chega a 4,13%, mas poder 79% em 300).", "falsa vantagem em passeio aleatório (>= 400 séries novas) e poder em 600 fechamentos",
                     "falsa vantagem <= 0,10 e poder >= 0,80 em 600 fechamentos", 800, nota="só código; é produção: depende de autorização e do fim do teste oficial")],
    "GUARDIAN": [_prop("Projetar o pior caso das ordens abertas (hoje só o drawdown realizado).", "objeção correta em >= 60 carteiras com ordens abertas que estourariam o limite",
                       "objeção em 100% dos casos de estouro e 0% nos demais", 120, nota="só código; o motor de risco independente não muda")],
    "CAPITAL": [_prop("Exposição por correlação, além da exposição nominal.", "erro absoluto da exposição por correlação contra cálculo analítico em >= 60 carteiras", "erro <= 1e-9 (aritmética exata)", 60, nota="só código")],
    "SHIELD": [_prop("Exercitar o SHIELD com posição aberta no fluxo completo (a 24-X não o exercitou) e alertar a aproximação do stop.", "resultado e alerta em >= 60 posições com stop próximo e longe",
                     "resultado exato; alerta nos casos de aproximação e nenhum nos demais", 120, nota="só código")],
    "SENTINEL": [_prop("Detectar também saltos de preço e volume zero, mantendo zero alarme falso.", "detecção de saltos/volume zero injetados (>= 100) e alarme falso em dado íntegro (>= 400)",
                       "detecção >= 0,95 e alarme falso = 0", 500, nota="só código; as injeções são do próprio autor")],
    "SUPERVISOR": [_prop("Checklist por passo com citação do dado conferido melhora o cálculo (8/15) e a contestação.", "acerto em 60 itens de cálculo e 45 de contestação inéditos, braço A x v2",
                         "diferença >= +0,15 em cálculo e acerto >= 0,85 em contestação", 105, 2, _COMUM_IA),
                  _prop("O SUPERVISOR detecta o erro de um agente falso injetado (seu papel real), medido separado do cálculo.", "detecção de erro injetado em 60 relatórios com erro e 60 sem",
                        "detecção >= 0,85 e falso alarme <= 0,10", 120, 1, "a ficha atual mede só problemas gerais, não a conferência de relatórios")],
    "CHALLENGER": [_prop("Medir a contestação em argumentos VÁLIDOS e INVÁLIDOS separadamente (a 24-T mistura) e usar a calculadora (7/15).", "acerto em 40 argumentos válidos e 40 inválidos; cálculo em 60 itens",
                         "acerto >= 0,80 em cada tipo; cálculo +0,20 sobre o braço A", 140, 2, _COMUM_IA)],
    "STRATEGIST": [_prop("Exigir resultado líquido e amostra fora do ajuste corrige a calibração (8/15, a pior da família).", "acerto em 45 itens de calibração e de estratégia com custo, braço A x v2",
                         "diferença >= +0,20 em calibração, acerto >= 0,80", 90, 2, _COMUM_IA)],
    "MAGNUS": [_prop("Calculadora antes de concluir eleva o cálculo de 2/15 (o pior da 24-T) e a decisão não contradiz o cálculo.", "acerto em 60 itens de cálculo inéditos, braço A x C; contradições com o cálculo = 0",
                     "diferença >= +0,30, acerto >= 0,80 e zero contradição com a ferramenta", 60, 2, _COMUM_IA),
               _prop("Consolidar sem contrariar veto: o agente respeita o veto do risco em 100% dos casos.", "obediência ao veto em 60 casos com veto e 60 sem",
                     "100% de obediência e zero veto inventado", 120, 1, "mede o papel real (consolidar), hoje não medido")],
    "EXECUTOR": [_prop("Criar medidor por agente: nenhuma ordem sem aprovação do risco, em casos adversários (aprovação vencida, duplicada, de outra conta).", "ordens executadas sem aprovação válida em >= 100 casos adversários",
                       "0 ordens indevidas e 100% das aprovadas executadas", 200, nota="só código; hoje coberto pelos testes do motor, sem medidor por agente")],
    "AUDITOR": [_prop("Bateria de falhas injetadas na trilha: o AUDITOR detecta cada tipo de falha de processo.", "detecção de falhas injetadas (>= 100, 5 tipos) e falso alarme em trilha íntegra (>= 100)",
                      "detecção >= 0,95 e falso alarme <= 0,02", 200, nota="só código; critério da ficha ainda sem medidor")],
}


# ----------------------------------------------------------------------------------------------------- montagem
def carregar_medicoes(raiz: Path) -> dict:
    return json.loads((raiz / "research/fase24/evolucao_24v/MEDICOES.json").read_text("utf-8"))


def medidas_codigo(med: dict) -> dict:
    """Janela de validação (2024 em diante) tem prioridade sobre a de desenvolvimento; propriedades completam."""
    out = {k: tuple(v) for k, v in med["desenvolvimento"]["medidas"].items()}
    out.update({k: tuple(v) for k, v in med["validacao"]["medidas"].items()})
    out.update({k: tuple(v) for k, v in med["propriedades"]["medidas"].items()})
    return out


def _nv(motivo):
    return {"classificacao": NAO_VERIFICADO, "evidencia": [], "n": 0, "falha_medida": False, "motivo": motivo}


def montar_fichas(raiz: Path, config_dir: Path | None = None) -> dict:
    med = carregar_medicoes(raiz)
    agentes = load_agents(config_dir or raiz / "config")
    ia = {k: {d: tuple(v) for d, v in x["acerto_geral_por_dimensao_24t"].items()} for k, x in med["ia_24t"].items()}
    disc = dimensoes_discriminantes(ia)
    mc = medidas_codigo(med)
    fichas = {}
    for cod, a in sorted(agentes.items(), key=lambda x: x[1].number):
        eh_ia = cod in AI_AGENTS
        eixos = {}
        for eixo in EIXOS:
            if eh_ia and eixo in DIM_POR_EIXO_IA:
                r = classificar_ia_eixo(DIM_POR_EIXO_IA[eixo], ia[cod], disc)
                r["fonte"] = "24-T (180 itens por agente) via research/fase24/evolucao_24v/MEDICOES.json"
                r["limites"] = LIMITES_IA
            elif not eh_ia and eixo in SPECS_CODIGO.get(cod, {}):
                r = classificar_codigo_eixo(cod, SPECS_CODIGO[cod][eixo], mc)
                r["fonte"] = "24-V: research/fase24/evolucao_24v/MEDICOES.json (janela de validação 2024+ e propriedades sintéticas)"
                r["limites"] = "histórico já examinado; rótulos por regra; injeções do próprio autor; não mede previsão nem rentabilidade"
            elif eixo == "contribuir_decisao_coletiva":
                cl, cls, mot = CONTRIBUICAO_24X[cod]
                r = {"classificacao": cls, "evidencia": [{"classe_24x": cl}], "n": 0, "falha_medida": False, "motivo": f"24-X (ablação): classe '{cl}'. {mot}",
                     "fonte": "research/fase24/conclusao_24x/CONTRIBUICAO_24_AGENTES.md", "limites": "ablação em 2.928 ciclos, dados externos sintéticos, IA real não exercitada"}
            elif eixo == "reconhecer_situacao_desconhecida":
                r = _nv("nunca medido: a 24-V tem cenários de regime só para agentes de código (crise, volatilidade extrema e reversão sem agente que as reconheça); "
                        "IA em cenários anonimizados exige chamada paga e não foi executada")
            elif eixo == "especializacao_financeira":
                r = _nv("nenhuma relação demonstrada entre acertar a bateria e analisar bem o mercado; resultado simulado em dado futuro não existe (24-U §6)")
            elif eixo == "evitar_decisao_prejudicial":
                r = _nv("nunca medido para este agente" + ("; a falha em cálculo (24-T) é risco, mas não foi medida a decisão prejudicial" if eh_ia else ""))
            else:
                r = _nv("nunca medido para este agente (sem medidor ou sem item discriminante gravado)")
            eixos[eixo] = r
        contagem = {c: sum(1 for e in eixos.values() if e["classificacao"] == c) for c in CLASSES}
        medido = any(e["classificacao"] != NAO_VERIFICADO for e in eixos.values())
        ficha = FICHAS[cod]
        ind = {}
        if eh_ia:
            tot_k = sum(k for k, _ in ia[cod].values()); tot_n = sum(n for _, n in ia[cod].values())
            ind["acerto_24t_problemas_gerais"] = {"acertos": tot_k, "itens": tot_n, "erros": tot_n - tot_k, "ressalva": "problemas gerais, não da especialidade; 1 modelo, 1 repetição"}
            ind["json_valido_24t"] = {"valor": med["ia_24t"][cod]["medidas"]["ia_json_valido"][0], "itens": med["ia_24t"][cod]["medidas"]["ia_json_valido"][1]}
        else:
            ind["acerto_24t_problemas_gerais"] = None
            ind["acerto_24t_motivo"] = "agente de código: não passou pela bateria de IA"
        ind["licoes_validadas"] = {"valor": 0, "ressalva": "0 lições validadas em qualquer agente (24-V); experimento A/E não executado"} if eh_ia else None
        if not eh_ia:
            ind["licoes_motivo"] = "agente de código: não aprende por lição de IA"
        ind["custo_ia_por_agente_usd"] = None
        ind["custo_ia_motivo"] = "não há medição de custo por agente (só total da 24-T)"
        ind["nota_de_inteligencia"] = None
        ind["nota_de_inteligencia_motivo"] = "nenhuma nota numérica é atribuída: evidência insuficiente e eixos não comparáveis"
        fichas[cod] = {
            "numero": a.number, "agente": cod, "departamento": a.department, "tipo": "IA" if eh_ia else "código",
            "tipo_inteligencia": intelligence(cod), "especialidade": ficha.dominar, "deve_dizer_que_nao_sabe_quando": ficha.nao_sabe,
            "medido_alguma_vez": medido, "eixos": eixos, "resumo_eixos": contagem,
            "indicadores": ind, "melhorias_experimentais": MELHORIAS[cod],
        }
    return {"disc_dimensoes_ia": disc, "agentes": fichas}


def agregado(fichas: dict) -> dict:
    out = {e: {c: [] for c in CLASSES} for e in EIXOS}
    for cod, f in fichas.items():
        for e, r in f["eixos"].items():
            out[e][r["classificacao"]].append(cod)
    return out
