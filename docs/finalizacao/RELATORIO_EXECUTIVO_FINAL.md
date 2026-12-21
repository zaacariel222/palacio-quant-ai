# Relatório executivo — correção dirigida, validação da inteligência e pesquisa de baixa frequência (21/12/2026)

Somente simulação. Nenhuma chamada paga, nenhum dinheiro real, nenhum deploy/merge, produção instalada (`82f58e3`) intocada, shadows e teste oficial intocados, holdout e dados ≥ 2026-12-16 não usados. Todas as branches abaixo são experimentais e publicadas; **nada foi mesclado**.

## 1. Branches (experimentais)
| Branch | Conteúdo |
|---|---|
| `claude/correcao-dirigida-h1-h2` (base `a30e54f`) | H-1, H-2, D-9, B-1, B-3, soak com mutantes, rota `/api/central/resumo` |
| `claude/hml-prejuizos` | investigação dos maiores prejuízos, regra de não operar, campeonato |
| `claude/hml-conhecimento` | biblioteca de conhecimento, 3 hipóteses, piloto A/E (poder) |
| `claude/hml-estatistica-piloto` | revisão da estimativa de 10,5 anos; confirmação do teto de US$ 0,50 |
| `claude/hml-einstein` | investigação do EINSTEIN e decomposição causal do resultado |
| `claude/hml-custos-execucao` | HF-3: custos reais no livro de ofertas (somente leitura pública) |
| `claude/hml-baixa-frequencia` | pesquisa de baixa frequência (Grok) e `GROK_RESEARCH_HANDOFF.md` |
| `claude/painel-competencia` (repositório do frontend, privado) | painel "Preciso agir?" e "Competência dos 24 agentes" |
Aviso: a branch de correção altera `risk/`, `orchestrator/pipeline.py` e `exchange/contas_testnet.py`, sob autorização expressa do fundador, apenas em branch experimental.

## 2. Antes e depois (defeitos)
| Item | Antes | Depois | Evidência |
|---|---|---|---|
| H-1 quantidade/preço negativo, zero, NaN, infinito, venda sem posição | aceitos | recusados no motor de risco e na segunda barreira | 37 testes (35 falhavam antes) |
| H-2 cotação incoerente com candles | aceita | BUY vira WAIT; saídas não são bloqueadas; tolerância cresce com a volatilidade | idem + revisão independente: sem contorno achado |
| D-9 falha intermitente | 7/120 execuções | 150/150; causa: `ORDER BY criada_em DESC` sem desempate com relógio de baixa resolução; corrigido na origem (instante estritamente crescente), sem retentativa | teste determinístico (falhava 3/3) |
| B-1 caminhos críticos fora da lista protegida | 5 alvos aceitos | protegidos; normalização de `./`, `//`, `x/../` (achado da revisão) | 23 testes |
| B-3 assinatura liberava outra proposta | alvo fixo | alvo = hash de diff+arquivos+teste+original+reversão; veredito preso à proposta (achado da revisão: o primeiro conserto cobria só o diff) | testes de troca de arquivos e de veredito alheio |
| Soak com invariantes vazios | vazios em parte | invariantes com verdade independente; 4 variações; **10 defeitos introduzidos de propósito, 10 detectados** | 35 testes |
| B-2, B-4 | abertos | **não tratados** nesta rodada | — |

## 3. Revisão independente (quem não implementou)
Veredito **aprovado com ressalvas**. Achados aplicados: B-3 incompleto (alta/média), caminho protegido contornável (média). Ressalvas aceitas e documentadas: unicidade de D-9 vale por processo (vários processos no mesmo banco ainda poderiam empatar; o ideal é desempatar também na consulta); o piso de 1,5% do H-2 pode bloquear entrada em mercado calmo (conservador); mutantes do soak provam o simulador, não o executor de produção; conversões de testes não enfraqueceram nada, exceto um teste que poderia checar o motivo.

## 4. CI e suíte
* CI em 2d14fde: 1ª rodada falhou em 2 testes (um por vazamento de relógio congelado no D-9; outro por texto proibido no `niveis.py`); ambos corrigidos e cobertos por teste. **Os commits posteriores (B-3/B-1 da revisão) têm de passar pelo CI de novo; resultado final: ver §10.**
* Suíte completa local: não repetida depois da última edição; o CI Linux (com PostgreSQL) é a referência.

## 5. Painel do fundador
Rota `/api/central/resumo` (resumo_fundador sobre o payload real, 401 sem token) e componentes `CentralResumo` e `CentralCompetencia` no frontend (agentes com especialidade, quando devem dizer "não sei", classificação por eixo e "nunca medido", NÃO VERIFICADO como veio; nenhuma nota inventada). 5 testes de frontend passam. **Não validado visualmente em 375/390/430 px e desktop** (NÃO VERIFICADO). Faltam no painel: histórico de evolução, custos por agente e lições validadas (o backend ainda não os serve).

## 6. Respostas às perguntas executivas
1. **O que os agentes ainda precisam aprender?** Entradas informativas: nas 429 operações históricas as entradas são indistinguíveis de aleatórias; ORACLE/MAGNUS/LEVIATHAN/MACRO/ATLAS não têm sinal histórico nem fonte verificada (biblioteca de conhecimento aponta as lacunas).
2. **Melhorias implementadas?** Correções H-1/H-2/D-9/B-1/B-3, soak com mutantes, painel. **Melhorias de especialização por agente e "Universidade dos agentes": não executadas nesta rodada.**
3. **Quais agentes evoluíram?** Nenhum comprovado. Campeonato (teste 2026): só EINSTEIN superou o caixa (+0,47%, 5 operações); investigado: um único episódio (ago/2026), p = 0,14 contra acaso (0,78 ajustado), 2 alvos geram o ganho, critérios de reprodutibilidade falham. **Não é vantagem provada.**
4. **Hipótese financeira promissora?** Nenhuma aprovada. Baixa frequência (TSMOM 30d, controle de volatilidade, rotação BTC/ETH/caixa) é positiva em todos os custos mas falha o critério 2 (IC95% contra comprar-e-manter de mesma exposição inclui zero; Sharpe deflacionado 0,65–0,87 < 0,95). **NENHUMA ESTRATÉGIA APROVADA**; todo o histórico já foi consultado, tudo é exploratório. O valor aparente vem de reduzir exposição num histórico com quedas fortes (2022).
5. **Causa principal dos prejuízos?** Falta de vantagem bruta nas entradas (bruto −US$ 135,58) somada a custos de 0,30%/operação (US$ 607,93 = 82% do prejuízo de US$ 743,51). Saídas não são o gargalo demonstrável. Custo real medido (livro de ofertas, 40 min, dia calmo): spread e slippage muito abaixo da premissa (até US$ 10 mil ≈ 0,03 bps no ETH); a taxa de 0,10% é o maior custo real. Mesmo sem nenhum slippage o líquido seria −US$ 540,87: **cortar custo não vira lucro**.
6. **Como reduzir perdas?** Operar bem menos (caixa por padrão), sem aumentar risco; giro alto é o que destrói o resultado.
7. **Caminho mais curto para validar estratégia lucrativa?** Registrar uma hipótese de baixa frequência já pré-registrada e acumular dados prospectivos limpos (≥ 2026-12-16). Estatística: detectar Sharpe verdadeiro 1,0 com poder 80% e Holm sobre 6 testes exige ≈ 10,5 anos (formula e premissas em `REVISAO_ESTIMATIVA_10_5_ANOS.md`; caudas e autocorrelação medidas não mudam o número: 10,8 anos); efeitos maiores exigem menos (Sharpe 1,5: ≈ 4,7 anos). Reprovar é rápido, aprovar é lento.
8. **O que falta para concluir o projeto?** Resultado do teste oficial (até 15/01/2027), decisões do fundador (abaixo), validação visual do painel, merge controlado das branches experimentais (só com autorização), e o que ficou fora desta rodada (§7).

## 7. Não feito nesta rodada (sem maquiar)
Universidade dos agentes (6 níveis); melhorias de especialização por agente; estudo de economia/eficiência; correções de B-2 e B-4; validação visual do painel; integração das branches `hml-*` numa umbrella; suíte completa local após a última edição.

## 8. Piloto A/E (sem chamada paga)
Teto de US$ 0,50 confirmado pela Guarda real: com saída real até 1,475× a esperada o piloto termina (gasto 0,3736 esperado; 0,4996 no limite); acima disso a Guarda interrompe sem passar de 0,50. Limite honesto: se o provedor cobrar acima do máximo reservado numa chamada, passa do teto por essa chamada (US$ 0,54 no ataque simulado) e a seguinte é bloqueada. Custo esperado por agente: PULSE 0,117, MAGNUS 0,128, CHALLENGER 0,129 (pior caso nominal 0,28–0,30 cada). Probabilidade de concluir a amostra: ≥ 83% se a saída real ≤ esperada; ~55–60% se 40% maior (premissa de planejamento, não medida). Etapa paga **não executada**.

## 9. Decisões que continuam sendo do fundador
Renovar a VPS antes de 14/01/2027; guardar `.env`/chave fora da VPS; revogar chave exposta; monitor externo e provedor de backup; publicação do frontend; liquidação ao parar; aceitar o teto mecânico de US$ 0,50 (ALT-0) ou exigir pior caso ≤ 0,50 (ALT-7, novo pré-registro); autorizar qualquer merge das branches experimentais.

## 10. CI
2d14fde (antes das correções da revisão): **verde** (workflow completo). As correções da revisão independente (B-3 e normalização de caminho) passaram nos 93 testes das áreas afetadas e nos 23 de B-1/B-3; o CI do commit final é consultado ao publicar.
