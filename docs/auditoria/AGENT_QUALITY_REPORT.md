> Cópia do relatório mantido no repositório do frontend (`research/AGENT_QUALITY_REPORT.md`, branch `research/profitability-audit`), onde estão os dados, o replay do modo local e o laboratório. Os arquivos `research/*.py` e `research/results/backend_*.json` deste repositório são a parte do backend.

# Relatório de qualidade dos agentes (ETAPAS 02, 03 e 04)

Auditoria de rentabilidade — branch `research/profitability-audit`. Critério: um agente só é considerado **funcional** se existe código executado que produz o relatório e se esse relatório chega à decisão. Arquivo YAML ou system prompt não conta.

Não há notas arbitrárias. A influência de cada agente é medida por **ablação**: o mesmo replay, com os mesmos dados, período e custos, sem aquele agente; a diferença é testada por bootstrap pareado em blocos de 7 dias (5.000 reamostragens, semente fixa) com correção de Holm para comparações múltiplas (α = 5%). Resultados em `research/results/*.json`.

## 1. Dois sistemas diferentes

O PALÁCIO tem **dois motores de decisão independentes**, que não compartilham código:

| | Frontend (modo local, no navegador) | Backend (Python/FastAPI) |
|---|---|---|
| Onde está | `src/lib/agents/pipeline.ts`, `src/lib/store.ts` | `src/palacio/orchestrator/pipeline.py`, `analysts.py` |
| Usa IA? | **Não.** Nenhuma chamada a modelo de IA existe no frontend | Só 6 agentes podem usar IA (ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS), com chave, preço, teto diário e autorização do proprietário |
| Quem decide comprar | Soma dos sinais de 7 agentes técnicos (`challenge`) + regras fixas em `decide()` | Sem IA e sem `PALACIO_RULES_FALLBACK=1`: **ninguém** (sempre WAIT). Com o modo regras: apenas a TREND (SMA 10 × 30), se não houver nenhuma objeção |
| Histórico | `localStorage` do navegador do usuário (não acessível a esta auditoria) | Banco do backend (`ai_calls`, `orders`, `fills`, `events`) |

**Histórico real encontrado no backend** (`palacio.db` do teste conjunto de 13/12): 15 reuniões, todas com decisão **WAIT** porque o MAGNUS estava desconectado (sem chave de IA). 0 ordens, 0 execuções, 0 chamadas de IA, carteira intacta em 10.000 USDT. O backend **nunca operou** e, portanto, **nunca teve prejuízo**.

## 2. Os 24 agentes

Legenda da coluna "Influência na decisão":
- **Decide**: o sinal entra na regra de compra/venda.
- **Bloqueia**: pode impedir uma compra (objeção ou parada).
- **Dimensiona**: define o valor da ordem.
- **Nenhuma**: produz relatório que nenhuma regra lê.

| # | Agente | Frontend: o que o código faz | Influência (frontend) | Backend: o que o código faz | Influência (backend) |
|---|---|---|---|---|---|
| 01 | ATLAS | Volume/média de 20, ATR 14, variação do candle | Nenhuma (sinal sempre 0) | Variação de 24 candles, ATR, correlação | Nenhuma |
| 02 | ORACLE | Não existe código; marcado "pendente" | Bloqueia: toda sessão recebe a objeção "sem cobertura de ORACLE…" | Triagem de manchetes por palavras-chave, ou IA | Nenhuma no modo regras |
| 03 | PULSE | Pendente | Mesma objeção fixa | Índice Fear & Greed, ou IA | Nenhuma no modo regras |
| 04 | LEVIATHAN | Pendente | Mesma objeção fixa | Contagem de transações da rede Bitcoin | Nenhuma |
| 05 | MACRO | Pendente | Mesma objeção fixa | Inflação e juros dos EUA | Nenhuma |
| 06 | VISION | Engolfo, martelo, estrela cadente no último candle | Decide (±1 no placar) | Engolfo, RSI, MACD, Bollinger | Nenhuma |
| 07 | TREND | EMA 20/50/200 e preço | Decide (±1) e **encerra posição** quando vira para baixo | SMA 10 × 30 e objeção de divergência com SMA 100 | **Único que decide** |
| 08 | VOLUME | OBV de 20 candles × preço | Decide (±1) e bloqueia (objeção de divergência) | Volume/média de 20 | Bloqueia ("volume abaixo da média") |
| 09 | FLOW | Livro de ofertas | Decide (±1) quando há livro; **sem histórico, fica sem dados** | Livro de ofertas | Nenhuma |
| 10 | LEVELS | Rompimento de máxima/mínima de 50 candles | Decide (±1) | Faixa de 20 candles | Nenhuma |
| 11 | EINSTEIN (`quantum`) | Regime (ADX > 25) e percentil de volatilidade | Bloqueia (objeção "regime lateral") | Teste t do retorno médio | Nenhuma |
| 12 | CHRONOS | Backtest da estratégia escolhida 70/30 na janela | Decide (±1) e **veta compra se negativo** | Backtest SMA 10/30 na janela | Nenhuma |
| 13 | MULTIVERSE (`monte-carlo`) | 2.000 simulações de 24 candles por reamostragem | Decide (±1) | Monte Carlo dos trades | Nenhuma |
| 14 | NEURAL | Pendente | Mesma objeção fixa | Regressão logística com teste | Nenhuma |
| 15 | GUARDIAN | Exposição e drawdown | Nenhuma em `decide()` (fora do placar) | Drawdown | Bloqueia no limite |
| 16 | CAPITAL | Valor permitido pelos limites | Dimensiona | Exposição | Nenhuma (tamanho fixo no pipeline: 5% do caixa) |
| 17 | SHIELD | Relatório de stop/alvo | Nenhuma em `decide()`; o stop/alvo real é código do `store` | Relatório; stop/alvo real em `broker.protect` | Nenhuma |
| 18 | SENTINEL | Lacunas, idade do preço, ordens duplicadas | **Para o sistema (HALT)**, inclusive impedindo encerramentos | Lacunas e atraso de cotação | Bloqueia compra |
| 19 | SUPERVISOR | Conta relatórios válidos | Nenhuma | IA ou desconectado | Nenhuma sem IA |
| 20 | CHALLENGER | Soma o placar e lista objeções | Decide (é a soma) | IA, ou lista de objeções no modo regras | Bloqueia (qualquer objeção) |
| 21 | STRATEGIST (`director`) | Parecer textual | Nenhuma | IA ou desconectado | Nenhuma sem IA |
| 22 | MAGNUS (`ceo`) | `decide()` com regras fixas | Decide | IA; sem IA → WAIT | Decide (WAIT sem IA) |
| 23 | EXECUTOR | `submitMarketOrder` depois do motor de risco | Executa | Corretora simulada | Executa |
| 24 | AUDITOR | Registro local | Nenhuma | Trilha de auditoria | Nenhuma |

**Conclusão da etapa 02:** no frontend, **6 agentes** formam o placar (VISION, TREND, VOLUME, LEVELS, CHRONOS, MULTIVERSE; FLOW também, mas fica sem dados no histórico). Só bloqueiam: EINSTEIN, SENTINEL e os 5 pendentes (pela objeção fixa); o VOLUME também bloqueia, pela divergência. CAPITAL dimensiona; CHALLENGER, MAGNUS e EXECUTOR executam as regras. **6 não influenciam nenhuma decisão:** ATLAS, GUARDIAN, SHIELD (o stop/alvo real é código do `store`), SUPERVISOR, STRATEGIST e AUDITOR. No backend sem IA, **só a TREND decide**; VOLUME, SENTINEL e GUARDIAN só bloqueiam.

Os cinco agentes pendentes (ORACLE, PULSE, LEVIATHAN, MACRO, NEURAL) **não executam nada no frontend**, mas acrescentam a toda sessão uma objeção fixa. Como `decide()` aceita no máximo 2 objeções, essa objeção sempre ocupa uma das vagas: é um efeito real, e não intencional, de um agente que não existe.

## 3. Contribuição medida (ablação, ETAPA 03)

Os números completos estão em `STRATEGY_VALIDATION.md`, seção 3, e em `research/lab/RELATORIO_LAB.md` (JUDGE). Resumo dos 6 casos (BTC e ETH × desenvolvimento, validação e teste final), frontend com a correção do arredondamento:

| Agente | Retirar muda as decisões? | Efeito estatisticamente demonstrado? | Leitura |
|---|---|---|---|
| ATLAS | **Não**, em nenhum caso | — | Não influencia: só produz relatório |
| FLOW | **Não** | — | Sem histórico de livro de ofertas; no uso ao vivo pode influenciar, mas não é avaliável |
| SENTINEL | Só no desenvolvimento (lacuna real de 2023) | Não (p ajustado = 1,000) | Proteção de integridade; o HALT de 498 h não bloqueou nenhum encerramento |
| VISION, TREND, VOLUME, LEVELS, MULTIVERSE, EINSTEIN | Sim | **Não** (p ajustado ≥ 0,239) | Contribuição não demonstrada; o sinal do efeito muda entre períodos |
| CHRONOS | Sim; sem ele o resultado piora em 4 de 6 casos | **Não** (menor p ajustado = 0,186) | É o candidato mais promissor a contribuir, mas não está demonstrado |
| 5 pendentes (pela objeção fixa) | Sim | Não | Efeito idêntico ao de retirar o EINSTEIN: as duas objeções disputam o mesmo limite de 2 |

**Agentes que contribuem (com evidência):** nenhum.
**Agentes que causam problema (com evidência):**
- **CAPITAL**, pelo defeito de arredondamento descrito em `LOSS_INVESTIGATION.md`, seção 3: trava o sistema depois da primeira operação.
- **SENTINEL**, pelo desenho: conta lacunas na janela inteira de 499 candles e devolve HALT antes de olhar a posição. Nos dados auditados isso não custou dinheiro, mas pode impedir o encerramento de uma posição por até 21 dias.
- **Os 5 pendentes**: acrescentam uma objeção fixa sem fazer análise nenhuma.

**Tamanho da amostra:** 75 a 247 operações e 365 a 912 dias por caso. Com isso, o teste só detecta efeitos grandes; "não demonstrado" não quer dizer "comprovadamente inútil".

## 4. Auditoria de IA (ETAPA 04)

| Pergunta | Evidência | Resposta |
|---|---|---|
| Há modelo conectado? | `ai_calls` = 0 no banco do backend; 15 reuniões com "agente desconectado (claude: chave ausente…)"; frontend sem nenhuma chamada a IA | **Não.** Nenhuma decisão auditada teve participação de IA |
| Respostas simuladas apresentadas como IA? | Backend marca cada relatório com `mode` (`calculo`, `regras`, `ia`) e `model`; sem IA o status é `desconectado` | Não encontrado |
| Informação inventada | `gateway.ask` compara os números da resposta com os dados de entrada; número sem origem rebaixa o sinal para WAIT | Proteção existe; **não testada com modelo real** (nenhuma chamada feita) |
| Prompts incompletos | System prompts em `config/agents/*.yaml`; resposta validada por esquema (`AIAnswer`, campos extras proibidos) | Formato controlado; qualidade não avaliável sem chamadas |
| Atrasos | Tempo-limite 30 s; a decisão é revalidada com cotação atual antes de executar | Proteção existe; sem medições reais |
| Respostas repetitivas | Sem chamadas registradas | Não avaliável |
| Confiança arbitrária | Backend não pede confiança ao modelo. **Frontend:** `decide()` calcula "incerteza" = 0,25 + 0,1 × objeções + 0,3 × percentil de volatilidade (máx. 0,95). É uma fórmula fixa, **não calibrada** contra resultados | Encontrado no frontend (só exibição; não altera a ordem) |
| Custo de IA | 0 USD (nenhuma chamada). Teto: `PALACIO_AI_MAX_DAILY_USD` no servidor + autorização no painel; sem os dois, nada pago roda | Sem custo |

**Conclusão:** nenhum resultado desta auditoria pode ser atribuído a IA, positiva ou negativamente. A comparação "matemática × matemática + IA" pedida na ETAPA 03 **não pode ser feita** sem chamadas reais, que exigem orçamento autorizado. Ver a seção "Informações ausentes" em `PROFITABILITY_AUDIT.md`.
