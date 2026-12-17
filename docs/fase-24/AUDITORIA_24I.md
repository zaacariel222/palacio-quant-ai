# Fase 24-I — Auditoria dos agentes, das reuniões sem ordens e da viabilidade econômica

> Só leitura da produção (commit 82f58e3, banco de auditoria). Período: 16/12/2026 00:00 a 17/12/2026 11:00 UTC, ou seja, 36 horas × 2 ativos (BTC e ETH, 1 h) = **72 reuniões, 0 ordens**. Nada na produção foi alterado.
> Configuração lida do worker: `PALACIO_IA_SO_OPORTUNIDADE=1` (IA do conselho só quando o TREND vira BUY sem posição) e `PALACIO_RULES_FALLBACK=0`. Limites de IA: US$ 0,50 por dia e US$ 5 por mês.

## 1. Agentes, um a um
O período tem 67 chamadas de IA, que custaram **US$ 0,137**. O conselho (Sonnet e Haiku) foi chamado em 3 reuniões, com custo de US$ 0,038 cada.

| Agente | Tipo | Chamadas / custo (36 h) | Papel real na decisão | Objeções (72 reuniões) | Mudou alguma decisão? | Substituível por cálculo? |
|---|---|---|---|---|---|---|
| TREND | cálculo | — | **Único sinal direcional** (SMA10/30, ADX); dispara a oportunidade | 27 (preço abaixo da SMA100) | É a base | Já é cálculo |
| VOLUME | cálculo | — | Filtro de confirmação | 49 (volume abaixo da média) | Filtro | Já é cálculo |
| SENTINEL | cálculo | — | **Trava de código**: objeção bloqueia BUY | 0 | Não (dados íntegros) | Já é cálculo |
| GUARDIAN, CAPITAL, SHIELD | cálculo | — | Leitura de carteira e queda; o veto real fica no motor de risco do broker | 0 | Não (sem posição) | Já é cálculo; redundantes entre si e com o motor de risco |
| ATLAS | cálculo | — | Dados e qualidade | 0 | Não | Já é cálculo; sobrepõe-se ao SENTINEL |
| VISION, LEVELS, FLOW, CHRONOS, EINSTEIN, MULTIVERSE, NEURAL | cálculo | — | Contexto citado pelo conselho | 0 | Não | Já são cálculo; informativos |
| LEVIATHAN, MACRO | regras | — | Contexto | 0 | Não | Já são regras |
| ORACLE (notícias) | IA, Haiku | 43 / US$ 0,0218 | Contexto | 53 | Não (nunca direcional) | **Sim**: contagem e corroboração de notícias por regra |
| PULSE (sentimento) | IA, Haiku | 12 / US$ 0,0032 | Contexto (índice Fear & Greed) | **72 de 72** (sempre) | Não | **Sim**: o índice já é um número |
| SUPERVISOR | IA, Haiku | 3 / US$ 0,0019 | Consolida para o conselho | 3 | Não | **Sim** |
| CHALLENGER | IA, Sonnet | 3 / US$ 0,0418 | Contesta | 3 | Não | **Sim** (o modo regras já existe) |
| STRATEGIST | IA, Sonnet | 3 / US$ 0,0327 | Alternativas | 3 | Não | **Sim** |
| MAGNUS | IA, Sonnet | 3 / US$ 0,0359 | Decide (WAIT nas 3) | 3 | **Não**: as regras teriam dado WAIT nas 3 | **Sim**, com a ressalva do item 3.3 |
| EXECUTOR, AUDITOR | cálculo | — | Registro | 0 | Não | Já são cálculo |

- **Influência medida:** nas 3 reuniões com conselho, o próprio TREND tinha objeção (preço abaixo da SMA100) e o VOLUME também (0,74×, 0,61× e 0,59× a média). Com as regras de cálculo, todas seriam WAIT. **A IA não mudou nenhuma decisão.** O mesmo vale para as 104 reuniões da 24-E e as 64 da Fase 23.
- **Contribuição para o risco:** a proteção real vem das travas de código (SENTINEL, regra de não acumular, venda só com posição) e do motor de risco independente. Nenhum agente de IA tem papel de risco que o cálculo não cubra.
- **Redundância:**
  - GUARDIAN, CAPITAL e SHIELD sobrepõem-se ao motor de risco do broker;
  - ATLAS sobrepõe-se ao SENTINEL;
  - os 4 membros do conselho repetem os mesmos argumentos (as objeções de CHALLENGER, STRATEGIST e MAGNUS são quase idênticas nas 3 reuniões).
- **Impacto econômico:** cerca de US$ 2,8 por mês projetados. O conselho custa US$ 0,038 por oportunidade, cerca de 2 oportunidades por dia. Isso dá R$ 14 a R$ 17 por mês com câmbio de R$ 5 a R$ 6, **cerca de 10% do custo fixo**. Substituir a IA economiza pouco dinheiro; o ganho principal é simplicidade e reprodutibilidade.

### Arquitetura proposta (só depois do teste oficial e com autorização; nada foi alterado)
1. **Núcleo determinístico:**
   - dados e integridade (ATLAS + SENTINEL);
   - sinal (TREND);
   - filtros (SMA100, volume);
   - motor de risco independente (GUARDIAN, CAPITAL e SHIELD fundidos no motor existente);
   - execução e auditoria.

   São 24 agentes reduzidos a cerca de 6 módulos.
2. **O conselho de IA sai do laço de decisão.** O MAGNUS passa a usar regras, as mesmas que a IA nunca contrariou.
3. **ORACLE e PULSE viram indicadores numéricos.** A IA, se mantida, gera só um resumo narrativo diário para a Central, fora da decisão e com custo próprio limitado.
4. **Cada mudança deve ser comparada lado a lado com a produção atual em sombra** antes de qualquer troca.

## 2. Por que 72 reuniões e 0 ordens
| Causa investigada | Constatação | Peso |
|---|---|---|
| **Condições desfavoráveis do mercado** | O TREND deu SELL em 44 de 72 horas. Das 28 horas de BUY, **27 estavam abaixo da média de 100 períodos**. O índice de medo e ganância ficou entre 6 e 8 de 100 (medo extremo). O BTC caiu cerca de 42% desde 02/11 (dados públicos diários). | **Principal** |
| **Ausência legítima de oportunidade** | 69 reuniões foram WAIT porque não houve nova virada do TREND para BUY sem posição (`sem_evento`). Nas 3 viradas, todos os filtros de cálculo e o conselho concordaram em WAIT. | **Principal** |
| Excesso de filtros | Os filtros que bloquearam (tendência longa e volume) são os mesmos que a auditoria do V4 mostrou serem necessários (exposição em tendência de baixa destrói capital). Não são excessivos neste regime. Há porém um **defeito de desenho** no portão de oportunidade (item 3.2). | Secundário |
| Bloqueios de consenso | Não existe votação. Quem decide é o MAGNUS, e ele concordou com as regras. Nenhum bloqueio por desacordo. | Nenhum |
| Falhas de comunicação | O ORACLE ficou sem orçamento diário de tokens em **19 de 72 reuniões (26%)**. É a proteção funcionando, sem efeito na decisão. Houve texto corrompido em 1 resposta do MAGNUS (item 3.4). | Baixo |
| Limitações operacionais | Só BTC e ETH, 1 h, compra de no máximo metade da fração de posição. Não bloqueou nada, porque não houve BUY. | Nenhum |
| Regras contraditórias | **Sim, latentes** (itens 3.2 e 3.3). | Médio |

**Conclusão:** a ausência de ordens foi legítima e coerente com o mercado. Os critérios **não** devem ser flexibilizados para gerar operações.

## 3. Inconsistências encontradas
1. **Stablecoins no universo do V3 e do V4 (viola o pré-registro "sem stablecoins").**
   - `UUSDT` e `USDEUSDT` não estão na lista de exclusão da Fase 22.
   - Com volatilidade perto de zero, recebem peso enorme no peso inverso à volatilidade. A U ficou 187 dias entre os 20 líquidos.
   - **V4:** sem as duas, a decisão não muda. B vai de Sharpe 0,76 para 0,82 (p Holm 0,17) e D de 0,47 para 0,62; nenhuma passa nos critérios.
   - **V3 (diagnóstico em dados já examinados):** sem as duas, **a escolha da H2 mudaria de K3 L14 para K5 L28**; H1, H3, H4 e H6 não mudam.
   - A sombra do V3 também baixava esses pares. **Corrigido em 17/12 com autorização do dono** (Emenda 2 do V3, `research/fase24/lab_v3/PRE_REGISTRO_V3.md`), antes de qualquer dado de confirmação.
2. **O portão de oportunidade só dispara na virada do TREND para BUY.**
   - Em 17/12 às 11:00, o ETH teve a primeira hora com TREND BUY **sem nenhuma objeção de cálculo**: preço acima da SMA100, volume 1,54× a média, dados íntegros.
   - Mesmo assim não houve análise, porque a virada tinha sido às 05:00 (com objeções).
   - O portão deveria considerar "BUY e (virada **ou** objeções resolvidas)". Proposta para depois do teste.
3. **O modo de regras nunca compraria.**
   - O CHALLENGER por regras junta todas as objeções, inclusive as do PULSE (presentes em 72 de 72) e do ORACLE (53 de 72).
   - Com a IA desligada, o sistema ficaria travado em WAIT para sempre. Qualquer substituição por cálculo precisa usar só as objeções dos agentes de cálculo.
4. **Texto corrompido** (UTF-8 lido como outra codificação) em 1 das 3 respostas do MAGNUS ("frĂĄgil"). Não afeta a decisão, mas suja as atas.
5. **O PULSE aparece como "ia" em 72 relatórios com só 12 chamadas reais** (resposta reaproveitada). O rótulo deveria indicar reaproveitamento.
6. **A primeira reunião depois de reiniciar o worker conta como oportunidade** (sem TREND anterior em memória). Isso gerou uma chamada do conselho em 16/12 00:00 (ETH).
7. **Premissas de custo diferentes:** o dossiê da produção usa taxa de 0,10%; a pesquisa V3 e V4 usa 0,15% (conservador). Precisam ser alinhadas no relatório final.
8. **O SUPERVISOR marca a memória do próprio conselho como "dado desatualizado".** É ruído nas objeções.

## 4. Viabilidade econômica (`research/fase24/economia_24e/viabilidade_24i.py`, 3 testes)
**Custo fixo:** VPS de R$ 108,99 por mês + domínio de R$ 333,08 por ano = **R$ 136,75 por mês**. Com a IA medida (US$ 2,8 por mês, câmbio R$ 5), são **R$ 1.809 por ano**. Dados de mercado são públicos e gratuitos.

**Negociação:** giro de 15× por ano × 0,20% por lado ≈ 3% do capital por ano.

| Cenário (retorno anual já líquido de taxas, antes dos custos fixos) | Base | Capital de equilíbrio | Resultado anual com R$ 10 mil | Resultado anual com R$ 50 mil |
|---|---|---|---|---|
| **Pessimista: −10%** | Perdas medidas nos labs (V2 −84% a −99% em 2023–26; B −0,6% e −4,8% em 2025–26) | **Nenhum capital empata** | −R$ 2.809 | −R$ 6.809 |
| **Neutro: −3%** | Sem vantagem: perde só o custo de giro | **Nenhum capital empata** | −R$ 2.109 | −R$ 3.309 |
| **Otimista: +9,7%** | B do V4 fora da amostra 2021–26: **reprovada e otimista** | **R$ 18,6 mil** (R$ 16,9 mil sem IA) | −R$ 837 | +R$ 3.053 |

- **Lucrar R$ 1.000 por mês acima dos custos** exigiria cerca de **R$ 142 mil** no cenário otimista.
- **Nos cenários sem vantagem comprovada, mais capital só aumenta a perda.**
- **Hoje não existe evidência de vantagem que sustente operar dinheiro real.** Nenhum desses números é promessa ou previsão.
