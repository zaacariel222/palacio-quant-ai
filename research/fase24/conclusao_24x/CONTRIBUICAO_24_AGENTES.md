# 24-X, missão 5: contribuição dos 24 agentes

Script: `ablacao_agentes.py`. Números: `RESULTADO_AGENTES.json`. Nenhum agente foi removido ou alterado.

## Método e limites
- "Retirar" = o relatório do agente vira `sem_dados` no `Pipeline._tracked`. Velas de 1 h de BTC e ETH, janela causal de 300.
- **Regras 24-J** (HEAD, sem IA): 12/10 a 11/12/2026, 2.928 ciclos, os 24. Período longo: 01/03/2025 a 11/12/2026, 31.248 ciclos, só TREND, VOLUME e a objeção do TREND.
- **Produção** (`82f58e3`, anterior à 24-J): mesmo período curto, com um MAGNUS **falso** que sempre pede BUY. Mostra só as travas de código. O efeito da IA real não foi medido (seria chamada paga).
- Notícias, sentimento, on-chain, macro e livro são sintéticos (sem histórico). Para esses agentes, "0 diferenças" significa que não há regra que leia a saída, não que a informação seja inútil.
- Atas, memória e eventos de interface foram desligados para caber na máquina. As contagens das regras ficaram idênticas com e sem eles.
- O período já foi examinado em fases anteriores. O longo reproduz a 24-J (−7,41% aqui, −7,44% lá, com janela e fim diferentes).
- Retirar CHALLENGER ou MAGNUS impede toda compra (falha fechada). Isso mede dependência estrutural, não valor.

## Quem pode mudar uma decisão
- **Na produção, por código:** só TREND (portão de oportunidade e saída por regra), SENTINEL (veta compra), CHALLENGER (precisa responder `ok`) e MAGNUS (decide). Os demais só chegam ao texto lido pela IA, pelo `HIERARCHY` em `orchestrator/pipeline.py`.
- **VOLUME e a nota SMA100 do TREND não travam nada na produção com a IA ligada.** Só bloqueiam no modo de regras, desligado na produção (`PALACIO_RULES_FALLBACK=0`, docs/fase-24/AUDITORIA_24I.md).
- ATLAS também alimenta `aprendizado.mudanca_de_regime` (ATR lido do resumo), que vai ao prompt.
- O motor de risco e a corretora não leem agente nenhum.

## Classificação
**Classes:** comprovada = efeito medido e favorável no resultado; operacional = faz parte do caminho que produz, trava ou registra a decisão, sem ganho medido; redundância = outra peça já faz a mesma proteção e isso foi exercitado; desconhecida = não há medida que separe; negativa = efeito desfavorável demonstrado contra controle. A auditoria final apontou que a fronteira entre operacional e redundância (AUDITOR, EXECUTOR x GUARDIAN, CAPITAL) continua sendo de julgamento.

"Rodando na produção": os 24 rodam; o conselho de IA só em oportunidade. FLOW, LEVIATHAN, MACRO, ORACLE e PULSE dependem de fonte externa.

| Agente | Lê | Produz → quem consome | Decisões diferentes ao retirar (período curto, 2.928 ciclos) | Classe e evidência |
|---|---|---|---|---|
| ATLAS | velas | preço, ATR, qualidade -> conselho, dossiê, regime (aprendizado.py) | regras 0; produção sim. 0 | **Contribuição operacional**: saída usada em dossiê e regime (aprendizado.py); 0 decisões diferentes; o bloqueio por lacuna é do SENTINEL |
| ORACLE | manchetes | relatório -> ata e conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças nas regras (dado sintético); 32 de 92 falhas por cota na produção (24-M); efeito sobre a IA não medido |
| PULSE | índice Fear & Greed | relatório -> ata e conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças (sintético); objetou em 72/72 reuniões sem mudar decisão (24-I); sem poder preditivo do índice (Fase 06, p Holm 0,986) |
| LEVIATHAN | estatísticas on-chain | relatório -> ata e conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças (sintético); Fase 06.2: on-chain não melhorou previsão |
| MACRO | CPI, juros, FOMC | relatório -> ata e conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças (sintético); nenhum medidor de utilidade |
| VISION | velas | engolfo, RSI, MACD, Bollinger -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 de 2.928; utilidade para a IA não medida |
| TREND | velas | sinal SMA10/30 e nota SMA100 -> portão, regras, saída, previsões | regras 649; produção sim. 537 | **Desconhecida** (revista pela auditoria): única fonte de entradas; retirar muda 10.844 decisões e iguala o caixa, como retirar CHALLENGER ou MAGNUS; sem a objeção SMA100 o período longo piora 1,39 pp |
| VOLUME | velas | volume/média, OBV, VWAP; objeção -> CHALLENGER por regras e núcleo | regras 110; produção sim. 0 | **Contribuição operacional**: regras: retirar muda 2.196 decisões, +39 compras e -1,28 pp; produção: 0 de 2.928 (sem trava de código); controle aleatório não concluído |
| FLOW | livro de ofertas | spread e desequilíbrio -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças (livro sintético); sem histórico de livro |
| LEVELS | velas | suporte, resistência, Fibonacci -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 de 2.928; utilidade não medida |
| EINSTEIN | retornos | teste t -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 de 2.928; utilidade não medida |
| CHRONOS | velas | backtest SMA10/30 -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 de 2.928; mesma regra do TREND, dentro da amostra |
| MULTIVERSE | velas/operações simuladas | cenários de perda -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 de 2.928; habilidade de Brier -0,066 (24-M) |
| NEURAL | fechamentos | probabilidade de alta -> conselho | regras 0; produção sim. 0 | **Desconhecida**: 0 de 2.928; habilidade de Brier -0,047 (24-M); declarado sem autoridade |
| GUARDIAN | carteira, cotações | drawdown e objeção -> CHALLENGER por regras, conselho | regras 0; produção sim. 0 | **Redundância**: 0 de 2.928; sem ele, motor de risco vetou 60/60 na queda injetada |
| CAPITAL | carteira, cotações | exposição -> conselho | regras 0; produção sim. 0 | **Redundância**: 0 de 2.928; limites de exposição já estão em risk/engine.py:111-114 |
| SHIELD | posição e custo médio | resultado da posição -> conselho, dossiê | regras 0; produção sim. 0 | **Desconhecida** (revista pela auditoria): o teste usou carteira sem posição e não o exercita |
| SENTINEL | velas, idade das cotações | objeção -> trava de compra em decide() | regras 0; produção sim. 0 | **Contribuição operacional**: lacuna injetada: 0/60 compras com ele, 60/60 sem ele; dados íntegros: 0 diferenças |
| SUPERVISOR | relatórios dos 18 de campo | consolidação -> CHALLENGER, STRATEGIST, MAGNUS | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças sem IA; com MAGNUS falso nada depende dele; efeito real não medido |
| CHALLENGER | SUPERVISOR e campo | objeções/status -> decide() | regras 649; produção sim. 537 | **Contribuição operacional**: sem resposta ok, nenhuma compra (537 diferenças na produção simulada); julgamento da IA não medido |
| STRATEGIST | SUPERVISOR, CHALLENGER, risco | parecer -> MAGNUS | regras 0; produção sim. 0 | **Desconhecida**: 0 diferenças; efeito real não medido |
| MAGNUS | conselho e risco | sinal -> decisão final | regras 649; produção sim. 537 | **Contribuição operacional**: emite a decisão (retirar: 537 diferenças); 0 de 14 diferentes das regras (24-M) |
| EXECUTOR | resultado do broker | registro -> ata, AUDITOR | regras 0; produção sim. 0 | **Contribuição operacional**: 0 diferenças: quem executa é o broker |
| AUDITOR | status dos relatórios | resumo de falhas -> ata | regras 0; produção sim. 0 | **Contribuição operacional**: 0 diferenças: a trilha íntegra é do Store, não dele |

## Contagem
- Contribuição comprovada: 0
- Contribuição operacional: 7: ATLAS, VOLUME, SENTINEL, CHALLENGER, MAGNUS, EXECUTOR, AUDITOR
- Redundância: 2: GUARDIAN, CAPITAL
- Desconhecida: 15: TREND, SHIELD, ORACLE, PULSE, LEVIATHAN, MACRO, VISION, FLOW, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, SUPERVISOR, STRATEGIST
- Contribuição negativa: 0

## VOLUME: por que não é "comprovada"
- No modo de regras, retirá-lo piora o resultado em 1,28 pp (−7,41% → −8,69%) com 39 compras a mais. Cada compra extra custou cerca de 0,033 pp, contra 0,017 pp da compra média da base: indício, não teste.
- O controle contra um filtro aleatório de mesma frequência foi iniciado e interrompido por tempo e falta de memória. Sem ele, não dá para separar "escolhe bem" de "opera menos".
- Na produção, com a IA ligada, a objeção dele não trava nada.

## Conclusões
1. Nenhum agente tem contribuição comprovada. Todas as configurações que compram terminam abaixo do caixa.
2. TREND é a única fonte de entradas e o conjunto perdeu dinheiro no período. Isso não separa o TREND do resto: a classificação "negativa" foi retirada pela auditoria final.
3. SENTINEL é a única trava contra lacuna nas velas: 0 compras em 60 casos com ele, 60 sem ele. É proteção, não ganho de resultado.
4. GUARDIAN e CAPITAL não mudaram nada, nem com queda de 15% injetada: o motor de risco vetou as 60 compras sem eles. SHIELD não foi exercitado.
5. NEURAL e MULTIVERSE têm probabilidades piores que a taxa base (habilidade de Brier −0,047 e −0,066, `mega_brain_24m/AVALIACAO_AGENTES.json`). Ficam como "desconhecida" porque não há efeito medido sobre decisões.
6. O valor dos 6 agentes de IA em linguagem continua não medido. Na produção, 0 de 14 decisões do conselho diferiram das regras (24-M); a amostra é pequena demais para concluir redundância.
