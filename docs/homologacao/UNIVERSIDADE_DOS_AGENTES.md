# Universidade dos 24 agentes (ambiente experimental, somente simulação)

> Missão 3. **A Universidade só PROPÕE**: recomendações ficam em arquivo (JSONL append-only); nenhuma função aplica, desativa ou suspende agente em produção. Nenhuma chamada paga, nenhum dado >= 2026-12-16, nenhum holdout. Reprodução: `research/homologacao/universidade/executar.py` (cabeçalho do script). Código: `src/palacio/universidade/`; testes: `tests/test_universidade.py`.

## 1. O que existe por agente (24)
Especialidade e "deve dizer que não sabe quando" (de `config/agentes_avaliacao.json`); histórico de decisões (`historico.py`, JSONL encadeado por hash, sem apagar/reescrever); memória de erros e acertos ligada ao caso anonimizado (`memoria.py`); avaliação por eixo reaproveitando a classificação existente, só **rebaixada** quando a evidência não a sustenta (`avaliacao.py`; sem nota numérica; sem evidência nunca é Comprovado); redundância (X pré-declarado = 90%, mínimo 200 casos); comparação com a referência sem IA (NÃO OPERAR e núcleo determinístico); contribuição marginal (leave-one-out); máquina de estados experimental; bateria de 6 níveis com validação independente.

## 2. Regras pré-declaradas
- **Máquina de estados** (ativo -> observação -> rebaixado -> suspenso): 1 período adverso entra em observação; +2 adversos consecutivos rebaixam; 3 adversos consecutivos no rebaixado (contando o que rebaixou) suspendem. Subir exige 2 bons períodos consecutivos, todos com reavaliação **independente** (avaliador diferente do que registrou o último adverso), um degrau por vez; qualquer adverso zera. Período sem evidência não muda nada.
- **Classificação obrigatória** (primeira regra que casa): SUSPENSO > REDUNDANTE > EM OBSERVAÇÃO > EM TREINAMENTO > ATIVO EXPERIMENTAL > EVIDÊNCIA INSUFICIENTE. Sem promoção automática; nunca exclui agente.
- **Adverso para a máquina**: redundante, falha medida, ou contribuição marginal negativa **com IC95% (Bonferroni) excluindo 0**. Marginal negativa sem confiança estatística não pune.
- **Lição** (1 parâmetro: abster-se se |retorno 30 velas| < tau; grade [0.0, 0.01, 0.02, 0.03, 0.05, 0.08]): tau só do treino; 'validada' se a validação independente melhora >= 0.05 sem piorar o controle.
- **Veredito**: AGREGA exige marginal líquida e bruta > 0 **e** IC95% excluindo 0; sem IC é no máximo INDÍCIO EXPLORATÓRIO.

## 3. Classificação, veredito e métricas por agente
Contagem de classes: {'ATIVO EXPERIMENTAL': 1, 'EM TREINAMENTO': 5, 'EM OBSERVAÇÃO': 0, 'REDUNDANTE': 0, 'SUSPENSO': 0, 'EVIDÊNCIA INSUFICIENTE': 18}

| # | Agente | Tipo | Classificação | Veredito | Estado (recomendado) |
|---|---|---|---|---|---|
| 1 | ATLAS | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 2 | ORACLE | ia | EVIDÊNCIA INSUFICIENTE | CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO | ativo |
| 3 | PULSE | ia | EVIDÊNCIA INSUFICIENTE | CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO | ativo |
| 4 | LEVIATHAN | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 5 | MACRO | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 6 | VISION | codigo | EM TREINAMENTO | INDÍCIO EXPLORATÓRIO (sem confiança estatística) | ativo |
| 7 | TREND | codigo | EM TREINAMENTO | NÃO AGREGA (marginal <= 0) | ativo |
| 8 | VOLUME | codigo | EM TREINAMENTO | NÃO AGREGA (marginal <= 0) | ativo |
| 9 | FLOW | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 10 | LEVELS | codigo | EM TREINAMENTO | INDÍCIO EXPLORATÓRIO (sem confiança estatística) | ativo |
| 11 | EINSTEIN | codigo | EM TREINAMENTO | INDÍCIO EXPLORATÓRIO (sem confiança estatística) | ativo |
| 12 | CHRONOS | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 13 | MULTIVERSE | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 14 | NEURAL | codigo | ATIVO EXPERIMENTAL | NÃO AGREGA (marginal <= 0) | ativo |
| 15 | GUARDIAN | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 16 | CAPITAL | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 17 | SHIELD | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 18 | SENTINEL | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 19 | SUPERVISOR | ia | EVIDÊNCIA INSUFICIENTE | CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO | ativo |
| 20 | CHALLENGER | ia | EVIDÊNCIA INSUFICIENTE | CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO | ativo |
| 21 | STRATEGIST | ia | EVIDÊNCIA INSUFICIENTE | CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO | ativo |
| 22 | MAGNUS | ia | EVIDÊNCIA INSUFICIENTE | CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO | ativo |
| 23 | EXECUTOR | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |
| 24 | AUDITOR | codigo | EVIDÊNCIA INSUFICIENTE | SEM EVIDÊNCIA DISPONÍVEL | ativo |

### Resposta direta: quem agrega e quem só consome
- **Agregam (evidência estatística):** nenhum.
- **Indício exploratório (marginal > 0, sem confiança estatística; NÃO é mérito):** ['VISION', 'LEVELS', 'EINSTEIN'].
- **Não agregam (marginal <= 0 no conselho histórico; consomem só CPU, custo de IA zero):** ['TREND', 'VOLUME', 'NEURAL'].
- **Agentes de IA paga (6):** ['ORACLE', 'PULSE', 'SUPERVISOR', 'CHALLENGER', 'STRATEGIST', 'MAGNUS']. Consomem recurso (custo de IA documentado só no total, não por agente: NÃO VERIFICADO) e **nenhuma contribuição marginal foi medida** (exige chamadas pagas; ORACLE/MAGNUS nem têm sinal histórico, só o contrato de exportação). Valor NÃO demonstrado; também NÃO demonstrado que sejam inúteis.
- **Sem evidência disponível (12):** ['ATLAS', 'LEVIATHAN', 'MACRO', 'FLOW', 'CHRONOS', 'MULTIVERSE', 'GUARDIAN', 'CAPITAL', 'SHIELD', 'SENTINEL', 'EXECUTOR', 'AUDITOR']. São agentes de dados, risco, execução ou estatísticos sem sinal direcional; seu valor (proteção) não é medível com estes dados. Ausência de medida não é prova de utilidade nem de inutilidade.

## 4. Laboratório de comparação (mesmos dados, período e custos de `baixa_frequencia`)
REAL (sinais determinísticos históricos, sem IA), exploratório, 1 janela; IC com Bonferroni sobre a família declarada de 8 comparações. 653 dias de decisão (BTC+ETH, 2025-03-01 a 2026-12-14), capital US$ 10000, custos do cenário oficial. Família declarada de 8 comparações; IC95% com Bonferroni (alfa = 0.0063); bootstrap estacionário de blocos, semente fixa. **Sistema completo (24)** = o conselho histórico das 6 vozes que têm sinal (TREND, VOLUME, EINSTEIN, NEURAL, LEVELS, VISION): os outros 18 agentes não têm sinal direcional histórico (ou são IA sem sinal gravado), logo **não alteram** as decisões deste motor e não podem ser medidos aqui. 'Só agentes que influenciam decisões' coincide, portanto, com o completo (todos os 6 influenciam, ver abaixo). 'Determinístico sem IA' também coincide com o completo: as 6 vozes são código.

| Variante | Líquido % | Bruto % | Operações | Custos US$ | Queda máx. % | Exposição % |
|---|---|---|---|---|---|---|
| completo_6_vozes | -15.5752 | 5.4248 | 149 | 2146.75 | -24.29 | 21.26 |
| sem_TREND | 24.1626 | 31.0517 | 36 | 636.98 | -16.17 | 13.07 |
| sem_VOLUME | -3.9541 | 13.2869 | 114 | 1911.56 | -40.38 | 47.76 |
| sem_EINSTEIN | -15.7574 | 5.1297 | 148 | 2159.58 | -25.81 | 20.61 |
| sem_NEURAL | 15.8489 | 30.2281 | 78 | 1285.06 | -13.92 | 14.01 |
| sem_LEVELS | -20.4814 | -2.3818 | 137 | 1941.26 | -29.82 | 20.35 |
| sem_VISION | -19.5805 | -2.2095 | 134 | 1970.59 | -33.26 | 18.68 |
| sem_departamento_tecnica | -47.7751 | -47.5565 | 3 | 33.46 | -64.72 | 62.99 |
| so_departamento_tecnica | 20.2363 | 33.5541 | 70 | 1162.63 | -12.66 | 12.69 |
| sem_departamento_quant | 20.2363 | 33.5541 | 70 | 1162.63 | -12.66 | 12.69 |
| so_departamento_quant | -47.7751 | -47.5565 | 3 | 33.46 | -64.72 | 62.99 |
| so_caixa | 0.0 | - | 0 | 0.0 | 0.0 | 0.0 |
| comprar_manter_100 | -42.3787 | - | 2 | 23.63 | -69.22 | 100.0 |
| comprar_manter_exposicao_equivalente | -9.0251 | - | 2 | 5.03 | -22.54 | 22.45 |
| nucleo_deterministico_sem_IA | -11.3104 | - | 90 | 1251.78 | -17.25 | 14.31 |

exposição média do completo = 21.26% (peso fixo por ativo)

### Completo contra as referências (diferença diária pareada)
| Referência | Completo menos ref. (pp) | IC95% da média diária (pp) | Leitura |
|---|---|---|---|
| so_caixa | -15.5752 | [-0.08, 0.0442] | sem evidência estatística (IC inclui 0) |
| comprar_manter_100 | 26.8035 | [-0.196, 0.2487] | sem evidência estatística (IC inclui 0) |
| comprar_manter_exposicao_equivalente | -6.55 | [-0.0671, 0.0473] | sem evidência estatística (IC inclui 0) |
| nucleo_deterministico_sem_IA | -4.2647 | [-0.073, 0.0617] | sem evidência estatística (IC inclui 0) |

IC desta tabela a 95% sem correção (não é família do mérito por agente).

### Métricas por agente (remoção individual, leave-one-out)
Marginal = completo - sem o agente (positivo: ajuda). 'Perdas evitadas/causadas' somam, nos dias em que o resultado diário difere, o quanto o agente reduziu/aumentou perdas diárias. Drawdown: positivo = o agente reduz a queda máxima.

| Agente | Decisões influenciadas | Marginal líq. pp | Marginal bruta pp | Perdas evitadas pp | Perdas causadas pp | Operações a mais | Drawdown pp | IC95% (Bonf.) média diária pp | Confiança |
|---|---|---|---|---|---|---|---|---|---|
| TREND | 291 | -39.7377 | -25.6269 | 46.5829 | 119.5074 | 113 | -8.1179 | [-0.146161, 0.022761] | sem evidência estatística (IC inclui 0) |
| VOLUME | 342 | -11.6211 | -7.8621 | 182.4733 | 79.2231 | 35 | 16.0902 | [-0.185041, 0.129137] | sem evidência estatística (IC inclui 0) |
| EINSTEIN | 11 | 0.1822 | 0.2951 | 5.8252 | 6.4289 | 1 | 1.5233 | [-0.015415, 0.024678] | sem evidência estatística (IC inclui 0) |
| NEURAL | 164 | -31.4241 | -24.8033 | 13.0151 | 79.8382 | 71 | -10.3673 | [-0.113658, 0.025181] | sem evidência estatística (IC inclui 0) |
| LEVELS | 33 | 4.9062 | 7.8066 | 11.4818 | 13.5699 | 12 | 5.532 | [-0.014851, 0.037636] | sem evidência estatística (IC inclui 0) |
| VISION | 89 | 4.0053 | 7.6343 | 18.3357 | 23.1061 | 15 | 8.9688 | [-0.045822, 0.057261] | sem evidência estatística (IC inclui 0) |

**Nenhum IC exclui 0**: com estes dados nenhum agente tem efeito marginal estatisticamente demonstrado, nem positivo nem negativo. Os sinais dos pontos centrais (p.ex. TREND e NEURAL negativos, LEVELS e VISION positivos) são descritivos e podem ser ruído de uma janela.

### Grupos por departamento (pré-declarados pelo config, não escolhidos pelo resultado)
| Departamento removido | Decisões | Marginal líq. pp | Drawdown pp | Confiança |
|---|---|---|---|---|
| tecnica | 729 | 32.1999 | 40.431 | sem evidência estatística (IC inclui 0) |
| quant | 177 | -35.8115 | -11.6258 | sem evidência estatística (IC inclui 0) |

Departamentos: {'tecnica': ['TREND', 'VOLUME', 'LEVELS', 'VISION'], 'quant': ['EINSTEIN', 'NEURAL']}

## 5. Redundância e comparação com a referência sem IA
Votos horários reais (BTC+ETH, 15720 horas por ativo, a partir de 2025-03-01). Redundantes (>= 90%): pares []; com o núcleo determinístico: []; constantes (>= 95% a mesma saída): [].

| Agente | Concordância com o núcleo | Compra quando o núcleo espera | Espera quando o núcleo compra | Abstenções |
|---|---|---|---|---|
| TREND | 0.6281 | 11694 | 0 | 0 |
| VOLUME | 0.6406 | 0 | 4218 | 11299 |
| EINSTEIN | 0.026 | 857 | 3936 | 29765 |
| NEURAL | 0.2467 | 7392 | 3305 | 15023 |
| LEVELS | 0.0697 | 448 | 3289 | 28732 |
| VISION | 0.0983 | 2551 | 3816 | 25423 |

## 6. Aprendizado supervisionado com validação independente (6 níveis)
Alunos: o código real de TREND, VOLUME, LEVELS, VISION, EINSTEIN sobre séries sintéticas geradas por semente (nenhum gabarito fixo); 40 itens por partição e nível. Referência: NÃO OPERAR. Pontuação por item: BUY certo +1, BUY errado -1, WAIT/abstenção em item WAIT +1, em item BUY 0. Treino, validação e controle usam faixas de semente disjuntas (testado); o nível 6 usa semente de avaliador externo (compromisso sha256: `7920edfb4ebc86233cf509ea8d6312dca2803e8c58e3f9124ac83ade49cfa13e`; a semente nunca é gravada nem exposta ao gerador de lições).

| Agente | Nível | Score validação | NÃO OPERAR | Supera? | tau | Lição | Motivo/status |
|---|---|---|---|---|---|---|---|
| TREND | 1 | 0.675 | 0.5 | sim | 0.08 | VALIDADA | melhora a validação independente sem piorar o controle |
| TREND | 2 | 0.45 | 0.55 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| TREND | 3 | 0.0 | 0.675 | não | 0.08 | não | piora o controle |
| TREND | 4 | 0.05 | 1.0 | não | 0.08 | VALIDADA | melhora a validação independente sem piorar o controle |
| TREND | 5 | 0.425 | 0.5 | não | 0.03 | não | ganho na validação abaixo do mínimo pré-declarado |
| TREND | 6 | -0.05 | 0.675 | não | 0.08 | - | executado |
| VOLUME | 1 | 0.5 | 0.5 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VOLUME | 2 | 0.55 | 0.55 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VOLUME | 3 | 0.675 | 0.675 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VOLUME | 4 | 1.0 | 1.0 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VOLUME | 5 | 0.5 | 0.5 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VOLUME | 6 | 0.675 | 0.675 | não | None | - | executado |
| LEVELS | 1 | 0.875 | 0.5 | sim | 0.08 | não | ganho na validação abaixo do mínimo pré-declarado |
| LEVELS | 2 | 0.525 | 0.55 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| LEVELS | 3 | 0.625 | 0.675 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| LEVELS | 4 | 0.0 | 1.0 | não | 0.08 | não | piora o controle |
| LEVELS | 5 | 0.475 | 0.5 | não | 0.08 | não | piora o controle |
| LEVELS | 6 | 0.25 | 0.675 | não | None | - | executado |
| VISION | 1 | 0.575 | 0.5 | sim | 0.02 | não | ganho na validação abaixo do mínimo pré-declarado |
| VISION | 2 | 0.55 | 0.55 | não | 0.05 | não | ganho na validação abaixo do mínimo pré-declarado |
| VISION | 3 | 0.65 | 0.675 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VISION | 4 | 1.0 | 1.0 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VISION | 5 | 0.525 | 0.5 | sim | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| VISION | 6 | 0.6 | 0.675 | não | None | - | executado |
| EINSTEIN | 1 | 0.85 | 0.5 | sim | 0.08 | não | ganho na validação abaixo do mínimo pré-declarado |
| EINSTEIN | 2 | 0.6 | 0.55 | sim | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| EINSTEIN | 3 | -0.35 | 0.675 | não | 0.02 | VALIDADA | melhora a validação independente sem piorar o controle |
| EINSTEIN | 4 | 0.6 | 1.0 | não | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| EINSTEIN | 5 | 0.525 | 0.5 | sim | 0.0 | não | nenhuma lição proposta (tau=0: o treino não achou ganho) |
| EINSTEIN | 6 | 0.675 | 0.675 | não | 0.02 | - | executado |

Leitura: n pequeno e itens sintéticos; um ganho de validação pode ser ruído. As lições 'validadas' são hipóteses para nova rodada com sementes novas, **não** mudanças a aplicar.

### Agentes de IA (bateria pronta, NÃO executada)
| Agente | Status |
|---|---|
| ORACLE | NÃO VERIFICADO – exige chamada paga |
| PULSE | NÃO VERIFICADO – exige chamada paga |
| SUPERVISOR | NÃO VERIFICADO – exige chamada paga |
| CHALLENGER | NÃO VERIFICADO – exige chamada paga |
| STRATEGIST | NÃO VERIFICADO – exige chamada paga |
| MAGNUS | NÃO VERIFICADO – exige chamada paga |

Bateria: mesmos 6 níveis e geradores; itens anonimizados (sem nome de ativo/data); corretor determinístico congelado; dimensões 24-T (calibração, contestação, incerteza, matemática, premissa falsa); nível 6 com semente externa

## 7. Painel
`docs/homologacao/dados/painel_agentes.json` (cópia em `config/painel_agentes.json`): 24 entradas; cada campo tem `valor`, `origem` (simulação / NÃO VERIFICADO / documentação) e `motivo`; campo sem dado = `null`.

## 8. Limitações (honestas)
- Uma única janela histórica, já examinada (exploratório); 654 dias; sem validação em dado novo. Nenhum resultado aqui é rentabilidade.
- A contribuição marginal depende do desenho do conselho (maioria >= 2); com outro desenho, a ordem muda (o campeonato já mostrou instabilidade entre Shapley e remoção).
- Custo de IA e tokens por agente: não há livro por agente (só o total documentado em `CUSTOS_E_MEMORIA.md`): NÃO VERIFICADO. CPU por agente vem de `tempo_agentes.json` (mercado falso, 3 ciclos).
- As lições usam uma única família de 1 parâmetro; as baterias sintéticas não provam desempenho em mercado real.
- A máquina de estados foi exercitada com 1 período de avaliação; o comportamento multi-período está coberto por testes, não por dados reais.
- Nada foi aplicado em produção; as recomendações são arquivos.
