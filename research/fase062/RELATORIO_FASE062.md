# Relatório — Fase 06.2 (reengenharia quantitativa)

Data: 13/12/2026. Branch do backend: `research/fase-06-2`. Branch do site: `research/fase-06`.

Escopo: somente pesquisa e simulação.
- Sem dinheiro real e sem credenciais financeiras.
- Sem API paga.
- Sem alteração da `main` e sem redução de proteções.

**Natureza:** tudo nesta fase é **exploratório**. O histórico inteiro já tinha sido consultado (emenda 3 do pré-registro, c2cde8c, escrita antes de qualquer teste).

## Conclusão

**Nenhuma estratégia ou modelo demonstrou vantagem estatística.**

| Conjunto avaliado | Testes | Resultado (p de Holm) |
|---|---|---|
| Modelos de aprendizado de máquina | 20 | 1,0 em todos |
| Fontes de dados novas | 12 | 1,0 em todos |
| MULTIVERSE | 4 | 1,0 em todos |

- O ranking consolidado tem 175 linhas e **0 aprovadas**.
- O sistema permanece em pesquisa.

**Por que o sistema perdeu enquanto o mercado subia** — três causas medidas, em ordem de peso:
1. Exposição ínfima.
2. Custos maiores que o ganho bruto.
3. Ausência de habilidade de seleção.

Além disso, um defeito de proteção deixou o sistema parado 31% do tempo.

## 0. Ambiente e dependências

- **Instalação:** os 10 pacotes autorizados foram instalados **somente** em um ambiente virtual isolado de pesquisa (`venv-pesquisa`, fora do repositório).
  - Origem: índice oficial `https://pypi.org/simple`.
  - `pip check`: sem conflitos.
  - Lista travada em `requirements-pesquisa.lock.txt`.
- **Ambiente do backend (`.venv`):**
  - os pacotes instalados nele pela autorização anterior (scikit-learn, XGBoost, LightGBM) foram removidos;
  - voltou exatamente ao estado anterior (93 testes passam).
- Nenhum arquivo sinalizado foi executado.

| Pacote | Versão | Licença |
|---|---|---|
| scikit-learn | 1.10.0 | BSD-3 |
| XGBoost | 3.4.1 | Apache-2.0 |
| LightGBM | 4.7.0 | MIT |
| CatBoost | 1.2.10 | Apache-2.0 |
| SciPy | 1.18.1 | BSD |
| pandas | 3.1.2 | BSD-3 |
| statsmodels | 0.15.0 | BSD-3 |
| Optuna | 5.1.0 | MIT |
| SHAP | 0.54.1 | MIT |
| hmmlearn | 0.3.3 | BSD |

## 1. Forense dos prejuízos (sistema de agentes do site, 2018-07 → 2021-12)

Arquivo: `results/forense.json`. Capital de 10.000 USDT, mesmo período, mesmas premissas de execução do replay.

| | BTC | ETH |
|---|---|---|
| Retorno bruto | +520,76 USDT | +1.417,10 USDT |
| Custos (taxas + deslizamento) | 995,49 (**191% do bruto**) | 1.617,27 (**114% do bruto**) |
| Resultado líquido | **−474,73** | **−200,17** |
| Custo por operação (ida e volta) | 0,30% do valor | 0,30% do valor |
| Operações por ano / duração mediana | 97 / 10,5 h | 152 / 6,5 h |
| Tempo investido | 18,0% das horas | 18,0% das horas |
| **Exposição média de capital** | **1,72%** | **1,74%** |
| Comprar e manter 100% | +623% | +709% |
| **Comprar e manter com a mesma exposição média (1,7%)** | **+520,78 USDT** | +657,50 USDT |
| Mercado enquanto o sistema estava posicionado | +76,5% | +416,8% |
| Mercado enquanto estava em caixa | +309,7% | +56,6% |
| Horas em HALT (SENTINEL) | 9.604 (31%) | 9.604 (31%) |
| Mercado durante esses HALTs | +140,9% | +107,8% |
| Retorno 24 h após entrada (vs. média incondicional) | −0,08% (vs. +0,23%) | +0,54% (vs. +0,29%) |
| Controle aleatório (mesmas durações, valores e custos): fração melhor que o sistema | **50,2%** | 17,6% |

### Saídas por motivo, BTC

| Motivo | Operações | Líquido (USDT) | Preço subiu nas 24 h seguintes |
|---|---|---|---|
| Stop | 183 | −4.046 | 62% |
| Alvo | 108 | +3.965 | 54% |
| Encerramento por decisão | 47 | −394 | 45% |

### Saídas por motivo, ETH

| Motivo | Operações | Líquido (USDT) | Preço subiu nas 24 h seguintes |
|---|---|---|---|
| Stop | 311 | −7.080 | 52% |
| Alvo | 188 | +7.116 | 47% |
| Encerramento por decisão | 33 | −237 | 58% |

### Interpretação

1. **Exposição.**
   - Com posição máxima de 10% e só 18% do tempo posicionado, o sistema expôs em média 1,7% do capital.
   - No BTC, o ganho bruto (520,76) é **praticamente idêntico** ao de manter 1,7% do capital comprado o tempo todo (520,78).
   - O ganho bruto é exatamente o que a exposição passiva daria: **não há valor adicionado pela seleção de entradas.**
2. **Custos.**
   - Cerca de 0,30% por operação, com 100 a 150 operações por ano.
   - Consomem mais que o ganho bruto nos dois ativos.
3. **Seleção.**
   - No BTC, um sorteio de entradas com as mesmas durações e custos se sai igual ao sistema: 50% dos sorteios foram melhores.
   - No ETH, as entradas foram melhores que a média (17,6% dos sorteios foram melhores), o que não é significativo.
4. **HALT.**
   - O SENTINEL considera qualquer lacuna dentro da janela de 499 candles uma anomalia.
   - Cada manutenção da corretora (28 no período) bloqueou o sistema por cerca de 3 semanas: **9.621 horas explicadas por lacunas, contra 9.604 horas de HALT observadas.**
   - O mercado subiu 108–141% nesses intervalos.
   - Mesmo assim, na ablação, retirar o SENTINEL **piorou** o resultado (mais operações, mais custo). O bloqueio funcionava, por acaso, como filtro de frequência.
5. **Stops.**
   - Os stops geram as perdas.
   - No BTC, em 62% dos casos o preço subiu nas 24 h seguintes ao stop: sinal de stop curto para a volatilidade horária.
   - **Não** afrouxamos a proteção (regra inegociável). É assunto para estudo prospectivo com decisão do proprietário.
6. **Agentes individuais:** ablação na seção 4 (nenhum efeito significativo).

## 2. Laboratório de aprendizado de máquina (F62-M)

Arquivos: `results/ml_lab.json` e `ml_lab.log`.

**Protocolo:**
- walk-forward no desenvolvimento: 6 janelas de treino de 24 meses e teste de 6;
- teste de 2024-01 a 2026-12, diário, BTC e ETH, custo normal;
- posição comprada quando P(alta) > 0,5.

**Modelos:**
- regressão logística, floresta aleatória, extra trees, XGBoost, LightGBM, CatBoost;
- HMM gaussiano (hmmlearn, com **filtro causal**: probabilidade do estado usando só dados até t);
- ensemble por média e empilhamento logístico com validação interna;
- LightGBM ajustado pelo Optuna (25 tentativas, só na validação interna; relatado em separado).

| Modelo | BTC líquido % | BTC Brier (taxa-base 0,2500) | ETH líquido % | ETH Brier | Treino (s, 6 janelas) |
|---|---|---|---|---|---|
| Logística | −25,2 | 0,2524 | −22,6 | 0,2552 | 0,2 |
| Floresta aleatória | −40,4 | 0,2645 | −33,5 | 0,2614 | 8,1 |
| Extra trees | −34,5 | 0,2554 | −55,1 | 0,2546 | 6,4 |
| XGBoost | −60,8 | 0,2815 | −19,5 | 0,2773 | 5,0 |
| LightGBM | −44,1 | 0,3001 | −39,4 | 0,3045 | 1,2 |
| CatBoost | −55,0 | 0,2804 | −15,6 | 0,2827 | 6,5 |
| HMM | −45,0 | 0,2507 | −27,6 | 0,2501 | 3,1 |
| Ensemble (média) | −43,3 | 0,2658 | −38,9 | 0,2653 | — |
| Empilhamento | −1,4 | 0,2504 | −21,3 | 0,2522 | 25,5 |
| LightGBM + Optuna | −17,1 | 0,2520 | −64,3 | 0,2512 | 13,2 |
| **Regra simples 20/50 (controle)** | **+62,5** | — | **+75,7** | — | 0 |
| Comprar e manter | +10,8 | — | −36,6 | — | — |
| Aleatório, mesma exposição (mediana de 200) | −11,3 | — | −38,5 | — | — |
| Caixa | 0 | — | 0 | — | — |

- **Calibração:** nenhum modelo teve Brier melhor que prever sempre a taxa-base constante (0,25). Os modelos de árvores foram **piores** (excesso de confiança).
  - **Não há informação preditiva calibrada** no retorno do dia seguinte com estes atributos.
- **Econômico:** os 10 modelos perderam para a regra simples nos 2 ativos (p de Holm 1,0 nos 20 testes). A maioria ficou abaixo do sorteio com a mesma exposição.
  - O ajuste com Optuna não ajudou de forma consistente: melhorou no BTC (−17%) e piorou no ETH (−64%). É o comportamento típico de sobreajuste.
- **Deriva:** o ciclo contínuo mostrou que 9 a 10 dos 11 atributos estão com deriva forte (PSI > 0,25) nos últimos 90 dias. Os modelos sempre preveem fora da distribuição de treino.

## 3. Qualidade das informações (F62-D)

Arquivos: `data/` e `data/MANIFEST.json` (SHA-256). O valor incremental de cada família foi medido como LightGBM base + família contra LightGBM base, no mesmo walk-forward.

| Família | Fonte (pública, sem chave) | Defasagem | BTC diferença diária (pp) | ETH diferença diária (pp) | p de Holm |
|---|---|---|---|---|---|
| Microestrutura (compra agressora, nº de negócios) | klines diários Binance | dia fechado | −0,005 | +0,036 | 1,0 |
| Liquidez e volatilidade (amplitude, volume z, razão de volatilidade) | candles | dia fechado | +0,012 | +0,049 | 1,0 |
| Correlação entre ativos | candles do outro ativo | dia fechado | −0,010 | +0,044 | 1,0 |
| Derivativos (financiamento do perpétuo) | fapi Binance | liquidado no dia | −0,001 | 0,000 | 1,0 |
| Macro (juros de 10 anos dos EUA) | FRED DGS10 | **1 dia** | −0,010 | −0,012 | 1,0 |
| On-chain (transações por dia) | blockchain.info | **1 dia** | +0,007 | −0,007 | 1,0 |

- **Sem melhora significativa:** nenhuma família melhorou o resultado.
- **SHAP (última janela):** atributos novos aparecem entre os mais usados pelo modelo (compra agressora no BTC, juros de 10 anos no ETH). Isso **não** se traduziu em resultado: importância no modelo não é valor preditivo.
- **Notícias** com horário verificável: não avaliadas. Não há histórico gratuito com carimbo de horário confiável no volume necessário; fica registrado como lacuna.
- **Dados atuais × históricos:** toda série foi alinhada ao instante da decisão. Há teste automático da defasagem em `test_fase062.py`.

## 4. MULTIVERSE

Arquivo: `results/multiverse.json`. Uma amostra a cada 24 h, de 2018-07 a 2021-12 e de 2022-01 a 2026-12.

| | BTC 18–21 | ETH 18–21 | BTC 22–26 | ETH 22–26 |
|---|---|---|---|---|
| Sinais emitidos | 745 | 776 | 957 | 1.014 |
| Acerto | 54,9% | 53,0% | 47,3% | 49,5% |
| "Sempre alta" nas mesmas amostras | 54,4% | 55,2% | 50,5% | 49,5% |
| Concordância com o sinal do retorno dos últimos 499 candles | **99,2%** | **99,7%** | **100%** | **100%** |
| p binomial contra 50% (sem correção) | 0,004 | 0,053 | 0,95 | 0,64 |
| Diferença contra "sempre alta", p de Holm | 1,0 | 1,0 | 1,0 | 1,0 |
| n efetivo (o sinal dura cerca de 6 amostras) | ≈124 | ≈119 | ≈166 | ≈183 |

- **Tamanho da amostra e independência:** as amostras não se sobrepõem no alvo, mas o sinal é persistente. Por isso o n efetivo é cerca de 6 vezes menor que o nominal.
  - A autocorrelação dos acertos é ≈0.
- **Distribuição das classes:**
  - o acerto de 55% equivale à **taxa-base de altas** num período de alta;
  - no período seguinte, cai para 47–50%.
- **Vazamento temporal:** nenhum. A janela termina em t, o alvo é t+24 h e a semente do Monte Carlo é fixa.
- **Conclusão:** o MULTIVERSE é, na prática, um **filtro de momento de cerca de 21 dias** com aparência de simulação.
  - O p de 0,004 contra 50% some quando comparado com o preditor ingênuo correto.
  - **Não promovido.** Classificado como redundante.

## 5. Pesquisa contínua (item 05)

Arquivo: `pesquisa_continua.py`, com 5 testes.

**O que cada execução faz:**
1. Mede a qualidade dos dados e alerta quando ela muda: lacunas, duplicados, volume zero, saltos e OHLC incoerente.
2. Mede a deriva dos atributos (PSI).
3. Detecta mudança de regime.
4. Aponta redundância: pares com |correlação| > 0,9, como dist_sma50 × RSI (0,93).
5. Avalia degradação (guardião de perdas) e a competição contra o campeão (arena).
6. Registra tudo na memória somente-acréscimo, **inclusive os negativos**, com a versão do código.

**Promoção:**
- `memory.promote()` levanta erro;
- a arena sempre devolve "decisão do proprietário".

## 6. Auditoria dos 24 agentes

Arquivo: `results/classificacao_agentes.json`, com a evidência de cada classificação. É recomendação: **nada foi removido do site, e as identidades visuais no escritório 3D foram preservadas.**

| Classificação | Agentes |
|---|---|
| Necessário (7) | GUARDIAN, CAPITAL, SHIELD, STRATEGIST, MAGNUS, EXECUTOR, AUDITOR |
| Complementar (2) | SUPERVISOR, CHALLENGER |
| Redundante (1) | MULTIVERSE: é um filtro de momento |
| Inconclusivo (5) | VISION, TREND, FLOW (sem livro histórico), LEVELS, CHRONOS |
| Sem implementação funcional (6) | ATLAS (sinal fixo em 0), ORACLE, PULSE, LEVIATHAN, MACRO, NEURAL |
| Necessita reformulação (3) | SENTINEL (HALT por lacunas antigas), VOLUME (pior contribuição, mesmo sinal nos 2 ativos, não significativa), EINSTEIN (influência indireta não documentada) |

- **Agentes estruturais** (risco e orquestração): classificados pela função. Não foram ablados porque isso exigiria desligar proteções.
- **Mensagem do commit 98b2e28:** traz contagens erradas ("6 necessários, 4 reformulação"). As corretas são as da tabela acima.

## 7. Validação independente e teste prospectivo

- **Histórico:** tudo continua exploratório. O holdout de 2018–2021 foi usado uma vez (Fase 06) e a memória recusa reutilizá-lo.
- **Proteções aplicadas nesta fase:**
  - walk-forward;
  - Holm por família de testes;
  - controles aleatórios;
  - Optuna só na validação interna e relatado em separado;
  - pré-registro antes dos testes.
- **Teste prospectivo:** preservado.
  - O trabalhador rodou de novo às 23:27 UTC de 13/12.
  - As 2 previsões continuam registradas, com alvo no candle de 00:00 UTC de 14/12.
  - Nenhum resultado foi liquidado porque nenhum horizonte transcorreu (24 h a 90 dias: "não transcorrido").
- **⚠ Limitação declarada: não existe hoje um processo persistente** capaz de executar as próximas previsões sem esta sessão.
  - Não há serviço nem tarefa agendada nesta máquina.
  - O estado está numa pasta temporária.
  - A VPS não foi instalada.
  - Sem a instalação na VPS (`research/fase06/ops/LEIAME.md`), os relatórios prospectivos não serão produzidos.

## 8. Ranking

Arquivo: `RANKING.md` (175 linhas, todas as colunas pedidas; JSON em `results/ranking.json`).
- Bloco A: 145 configurações da Fase 06.
- Bloco B: o sistema de agentes.
- Bloco C: os 26 resultados de ML e controles.

**Aprovadas: 0.**

- **Bloco A:** as melhores linhas por Sharpe são de SOL em 2020–2021 (Sharpe 2,7–2,9). Todas tiveram retorno líquido **abaixo** de comprar e manter, e p de Holm ≥ 0,48.
- **Bloco C:** só a regra simples (controle) ficou positiva nos 2 ativos. Ela também não é validada: é exploratória e seria candidata apenas a teste prospectivo.

## 9. Recomendação

1. **Não operar.** Não há evidência de vantagem.
2. **Simplificar antes de sofisticar:** a regra de tendência diária simples superou todos os modelos complexos e o sistema de 24 agentes no mesmo período.
3. **Se o proprietário quiser continuar**, decidir sobre:
   - instalar o trabalhador prospectivo na VPS (sem isso não há validação possível);
   - revisar a regra de lacunas do SENTINEL, uma mudança de proteção que exige revisão humana;
   - escolher entre aumentar a exposição e reduzir a frequência. Isso muda o perfil de risco, é decisão do proprietário e deve ser testado só prospectivamente.
4. **Manter** o motor de risco, os limites e a subordinação da IA exatamente como estão.
