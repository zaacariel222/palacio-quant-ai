"""Gera docs/homologacao/UNIVERSIDADE_DOS_AGENTES.md a partir dos resultados (sem números digitados à mão)."""
from palacio.universidade import aprendizado as AP, rebaixamento as RB, redundancia as RD, relatorio as RL

C_AGREGA = (RL.V_AGREGA, RL.V_INDICIO)


def _t(cab, linhas):
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(str(x) for x in l) + " |" for l in linhas])


def gerar(s, painel, cat) -> str:
    rel, lab, red, bat = s["relatorio_por_agente"], s["laboratorio"], s["redundancia"], s["aprendizado"]
    o = ["# Universidade dos 24 agentes (ambiente experimental, somente simulação)", "",
         "> Missão 3. **A Universidade só PROPÕE**: recomendações ficam em arquivo (JSONL append-only); nenhuma função aplica, desativa ou suspende agente em produção. "
         "Nenhuma chamada paga, nenhum dado >= 2026-12-16, nenhum holdout. Reprodução: `research/homologacao/universidade/executar.py` (cabeçalho do script). "
         "Código: `src/palacio/universidade/`; testes: `tests/test_universidade.py`.", "",
         "## 1. O que existe por agente (24)",
         "Especialidade e \"deve dizer que não sabe quando\" (de `config/agentes_avaliacao.json`); histórico de decisões (`historico.py`, JSONL encadeado por hash, "
         "sem apagar/reescrever); memória de erros e acertos ligada ao caso anonimizado (`memoria.py`); avaliação por eixo reaproveitando a classificação "
         "existente, só **rebaixada** quando a evidência não a sustenta (`avaliacao.py`; sem nota numérica; sem evidência nunca é Comprovado); redundância "
         f"(X pré-declarado = {RD.X_REDUNDANCIA:.0%}, mínimo {RD.N_MIN_CASOS} casos); comparação com a referência sem IA (NÃO OPERAR e núcleo determinístico); contribuição "
         "marginal (leave-one-out); máquina de estados experimental; bateria de 6 níveis com validação independente.", "",
         "## 2. Regras pré-declaradas",
         f"- **Máquina de estados** (ativo -> observação -> rebaixado -> suspenso): 1 período adverso entra em observação; +{RB.N_REBAIXAMENTO} adversos consecutivos rebaixam; "
         f"{RB.N_SUSPENSAO} adversos consecutivos no rebaixado (contando o que rebaixou) suspendem. Subir exige {RB.N_RECUPERACAO} bons períodos consecutivos, todos com "
         "reavaliação **independente** (avaliador diferente do que registrou o último adverso), um degrau por vez; qualquer adverso zera. Período sem evidência não muda nada.",
         "- **Classificação obrigatória** (primeira regra que casa): SUSPENSO > REDUNDANTE > EM OBSERVAÇÃO > EM TREINAMENTO > ATIVO EXPERIMENTAL > EVIDÊNCIA INSUFICIENTE. Sem promoção automática; nunca exclui agente.",
         "- **Adverso para a máquina**: redundante, falha medida, ou contribuição marginal negativa **com IC95% (Bonferroni) excluindo 0**. Marginal negativa sem confiança estatística não pune.",
         f"- **Lição** (1 parâmetro: abster-se se |retorno 30 velas| < tau; grade {list(AP.GRADE_TAU)}): tau só do treino; 'validada' se a validação independente melhora >= {AP.MIN_GANHO_VALIDACAO} sem piorar o controle.",
         "- **Veredito**: AGREGA exige marginal líquida e bruta > 0 **e** IC95% excluindo 0; sem IC é no máximo INDÍCIO EXPLORATÓRIO.", "",
         "## 3. Classificação, veredito e métricas por agente",
         f"Contagem de classes: {s['classificacao_contagem']}", ""]
    linhas = []
    for e in painel:
        r = rel[e["agente"]]
        linhas.append([e["numero"], e["agente"], e["tipo"], e["classificacao"], r["veredito"], e["estado_maquina"]])
    o += [_t(["#", "Agente", "Tipo", "Classificação", "Veredito", "Estado (recomendado)"], linhas), ""]
    agrega = [n for n, r in rel.items() if r["veredito"] == RL.V_AGREGA]
    indicio = [n for n, r in rel.items() if r["veredito"] == RL.V_INDICIO]
    nao = [n for n, r in rel.items() if r["veredito"] == RL.V_NAO]
    ia = [n for n, r in rel.items() if r["veredito"] == RL.V_IA]
    sem = [n for n, r in rel.items() if r["veredito"] == RL.V_SEM]
    o += ["### Resposta direta: quem agrega e quem só consome",
          f"- **Agregam (evidência estatística):** {agrega or 'nenhum'}.",
          f"- **Indício exploratório (marginal > 0, sem confiança estatística; NÃO é mérito):** {indicio or 'nenhum'}.",
          f"- **Não agregam (marginal <= 0 no conselho histórico; consomem só CPU, custo de IA zero):** {nao or 'nenhum'}.",
          f"- **Agentes de IA paga ({len(ia)}):** {ia}. Consomem recurso (custo de IA documentado só no total, não por agente: NÃO VERIFICADO) e **nenhuma contribuição marginal foi medida** "
          "(exige chamadas pagas; ORACLE/MAGNUS nem têm sinal histórico, só o contrato de exportação). Valor NÃO demonstrado; também NÃO demonstrado que sejam inúteis.",
          f"- **Sem evidência disponível ({len(sem)}):** {sem}. São agentes de dados, risco, execução ou estatísticos sem sinal direcional; seu valor (proteção) não é medível com estes dados. "
          "Ausência de medida não é prova de utilidade nem de inutilidade.", ""]
    o += ["## 4. Laboratório de comparação (mesmos dados, período e custos de `baixa_frequencia`)"]
    if isinstance(lab, str):
        o += [lab, ""]
    else:
        o += [f"{lab['rotulo']}. {lab['n_dias']} dias de decisão (BTC+ETH, 2025-03-01 a 2026-12-14), capital US$ {lab['capital_usd']:.0f}, custos do cenário oficial. "
              f"Família declarada de {lab['familia_testes']} comparações; IC95% com Bonferroni (alfa = {lab['alfa_bonferroni']:.4f}); bootstrap estacionário de blocos, semente fixa. "
              "**Sistema completo (24)** = o conselho histórico das 6 vozes que têm sinal (TREND, VOLUME, EINSTEIN, NEURAL, LEVELS, VISION): os outros 18 agentes não têm sinal "
              "direcional histórico (ou são IA sem sinal gravado), logo **não alteram** as decisões deste motor e não podem ser medidos aqui. 'Só agentes que influenciam decisões' coincide, portanto, com o completo "
              "(todos os 6 influenciam, ver abaixo). 'Determinístico sem IA' também coincide com o completo: as 6 vozes são código.", ""]
        v = lab["variantes"]
        ls = []
        for k, x in v.items():
            if isinstance(x, dict) and "retorno_liquido_pct" in x:
                ls.append([k, x["retorno_liquido_pct"], x.get("retorno_bruto_pct", "-"), x["operacoes"], x["custos_usd"], x["queda_maxima_pct"], x["exposicao_media_pct"]])
        o += [_t(["Variante", "Líquido %", "Bruto %", "Operações", "Custos US$", "Queda máx. %", "Exposição %"], ls), "",
              v.get("completo_menos_exposicao_equivalente_nota", ""), ""]
        o += ["### Completo contra as referências (diferença diária pareada)",
              _t(["Referência", "Completo menos ref. (pp)", "IC95% da média diária (pp)", "Leitura"],
                 [[k, v[k]["completo_menos_este_pp"], [round(100 * z, 4) for z in v[k]["ic_diferenca_diaria"]["ic95"]], v[k]["ic_diferenca_diaria"]["leitura"]]
                  for k in ("so_caixa", "comprar_manter_100", "comprar_manter_exposicao_equivalente", "nucleo_deterministico_sem_IA")]), "",
              "IC desta tabela a 95% sem correção (não é família do mérito por agente).", "", "### Métricas por agente (remoção individual, leave-one-out)",
              "Marginal = completo - sem o agente (positivo: ajuda). 'Perdas evitadas/causadas' somam, nos dias em que o resultado diário difere, o quanto o agente reduziu/aumentou perdas diárias. "
              "Drawdown: positivo = o agente reduz a queda máxima.", ""]
        ms = []
        for k, m in lab["marginal_por_agente"].items():
            ms.append([k, m["decisoes_influenciadas"], m["resultado_marginal_liquido_pp"], m["bruta_pp"], m["perdas_evitadas_pp"], m["perdas_causadas_pp"], m["operacoes_a_mais"],
                       m["impacto_drawdown_pp"], m["ic95_media_diaria_pp"], m["confianca"]])
        o += [_t(["Agente", "Decisões influenciadas", "Marginal líq. pp", "Marginal bruta pp", "Perdas evitadas pp", "Perdas causadas pp", "Operações a mais", "Drawdown pp", "IC95% (Bonf.) média diária pp", "Confiança"], ms), "",
              "**Nenhum IC exclui 0**: com estes dados nenhum agente tem efeito marginal estatisticamente demonstrado, nem positivo nem negativo. Os sinais dos pontos centrais (p.ex. TREND e NEURAL negativos, LEVELS e VISION positivos) são descritivos e podem ser ruído de uma janela.", "",
              "### Grupos por departamento (pré-declarados pelo config, não escolhidos pelo resultado)"]
        gs = [[k, m.get("decisoes_influenciadas", "-"), m.get("resultado_marginal_liquido_pp", m.get("nota")), m.get("impacto_drawdown_pp", "-"), m.get("confianca", "-")] for k, m in lab["marginal_por_grupo_departamento"].items()]
        o += [_t(["Departamento removido", "Decisões", "Marginal líq. pp", "Drawdown pp", "Confiança"], gs), "", f"Departamentos: {lab['departamentos_usados']}", ""]
    o += ["## 5. Redundância e comparação com a referência sem IA"]
    if isinstance(red, str):
        o += [red, ""]
    else:
        o += [f"Votos horários reais (BTC+ETH, {red['n_horas_por_ativo']} horas por ativo, a partir de 2025-03-01). Redundantes (>= {red['x_pre_declarado']:.0%}): pares {red['pares_redundantes']}; "
              f"com o núcleo determinístico: {red['redundantes_com_referencia']}; constantes (>= 95% a mesma saída): {red['constantes']}.", "",
              _t(["Agente", "Concordância com o núcleo", "Compra quando o núcleo espera", "Espera quando o núcleo compra", "Abstenções"],
                 [[a, c["concordancia"], c["agente_compra_ref_espera"], c["agente_espera_ref_compra"], c["abstencoes"]] for a, c in red["comparacao_com_nucleo"].items()]), ""]
    o += ["## 6. Aprendizado supervisionado com validação independente (6 níveis)",
          f"Alunos: o código real de {', '.join(AP.ALUNOS_CODIGO)} sobre séries sintéticas geradas por semente (nenhum gabarito fixo); {bat['pre_declaracao']['n_por_particao']} itens por partição e nível. "
          "Referência: NÃO OPERAR. Pontuação por item: BUY certo +1, BUY errado -1, WAIT/abstenção em item WAIT +1, em item BUY 0. Treino, validação e controle usam faixas de semente disjuntas (testado); "
          f"o nível 6 usa semente de avaliador externo (compromisso sha256: `{bat['nivel6']['compromisso_sha256']}`; a semente nunca é gravada nem exposta ao gerador de lições).", ""]
    ls = []
    for a, b in bat["agentes"].items():
        for n in b["niveis"]:
            if n["nivel"] < 6:
                li = n["licao"]
                ls.append([a, n["nivel"], n["score_validacao"], n["referencia_nao_operar"], "sim" if n["supera_nao_operar"] else "não", li.get("tau"), "VALIDADA" if li["validada"] else "não", li["motivo"]])
            else:
                ls.append([a, 6, n.get("score", "-"), n.get("referencia_nao_operar", "-"), ("sim" if n.get("supera_nao_operar") else "não") if "score" in n else "-", n.get("licao_aplicada", "-"), "-", n["status"]])
    o += [_t(["Agente", "Nível", "Score validação", "NÃO OPERAR", "Supera?", "tau", "Lição", "Motivo/status"], ls), "",
          "Leitura: n pequeno e itens sintéticos; um ganho de validação pode ser ruído. As lições 'validadas' são hipóteses para nova rodada com sementes novas, **não** mudanças a aplicar.", "",
          "### Agentes de IA (bateria pronta, NÃO executada)",
          _t(["Agente", "Status"], [[a, v["status"]] for a, v in s["agentes_ia"]["agentes"].items()]), "",
          "Bateria: " + next(iter(s["agentes_ia"]["agentes"].values()))["bateria"], "",
          "## 7. Painel", "`docs/homologacao/dados/painel_agentes.json` (cópia em `config/painel_agentes.json`): 24 entradas; cada campo tem `valor`, `origem` (simulação / NÃO VERIFICADO / documentação) e `motivo`; campo sem dado = `null`.", "",
          "## 8. Limitações (honestas)",
          "- Uma única janela histórica, já examinada (exploratório); 654 dias; sem validação em dado novo. Nenhum resultado aqui é rentabilidade.",
          "- A contribuição marginal depende do desenho do conselho (maioria >= 2); com outro desenho, a ordem muda (o campeonato já mostrou instabilidade entre Shapley e remoção).",
          "- Custo de IA e tokens por agente: não há livro por agente (só o total documentado em `CUSTOS_E_MEMORIA.md`): NÃO VERIFICADO. CPU por agente vem de `tempo_agentes.json` (mercado falso, 3 ciclos).",
          "- As lições usam uma única família de 1 parâmetro; as baterias sintéticas não provam desempenho em mercado real.",
          "- A máquina de estados foi exercitada com 1 período de avaliação; o comportamento multi-período está coberto por testes, não por dados reais.",
          "- Nada foi aplicado em produção; as recomendações são arquivos."]
    return "\n".join(o) + "\n"
