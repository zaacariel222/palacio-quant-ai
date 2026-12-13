# Relatório executivo — Fases 06 e 06.1 (Palácio Quant AI)

Data: 13/12/2026. Escopo: somente pesquisa e simulação. Sem dinheiro real, sem credenciais financeiras, sem API paga, sem alteração da `main`.

## Conclusão em uma frase

**Nenhuma estratégia demonstrou vantagem estatística sustentável depois dos custos.** O sistema permanece em pesquisa.

Isso vale para:
- as 145 configurações testadas no holdout pré-registrado;
- os 14 testes da camada adaptativa (regimes e aprendizado de máquina).

## 1. O que foi implementado (e onde)

| Item | Onde | Verificação |
|---|---|---|
| Correção do arredondamento do CAPITAL | site, `claude/corrige-arredondamento-capital` (4743880) | teste de 5.000 patrimônios falha sem a correção e passa com ela; replay de validação: de 1–3 para 119/125 operações |
| Pré-registro de hipóteses, segmentos, custos e critérios C1–C7, publicado antes dos dados | `research/fase06/PRE_REGISTRO.md` (562f1c8), emendas 1 e 2 | commit anterior a qualquer download |
| Dados: 6 ativos, 1 h, desde a listagem; manifesto com SHA-256; retomada de download, cache, limite de requisições | `fetch_data.py`, `data/MANIFEST.json` | conferência candle a candle com o download independente da auditoria: 43.843 comuns, 0 divergências |
| Laboratório: 9 famílias × 3 tempos gráficos, custos normal/elevado/extremo com impacto por liquidez, controles (caixa, comprar e manter, aleatório) | `lab.py`, `run_fase06.py` | 20 testes (sem antecipação, custo nunca zero, agregação, Holm, Monte Carlo) |
| Validação: walk-forward, bootstrap em blocos, Monte Carlo de 10 mil cenários, Holm, regimes, estabilidade de parâmetros | `validate.py` | testes unitários |
| Holdout único (2018-07 → 2021-12), com código congelado antes (f08e525) | `results/resultados.json` (50499eb) | a memória recusa uma segunda execução (verificado) |
| Métricas descritivas: Calmar, ruína, custos decompostos, estresse | `descritivo_fase06.py` | vereditos não recalculados |
| Agentes: fontes indisponíveis por criticidade, latência, replay no período independente, previsões por regime | site, `research/fase-06` | 4 testes novos no site |
| Memória evolutiva somente-acréscimo (hipóteses, vereditos, contexto, versões, erros e lições) | `memory.py`, `results/memoria_fase06.sqlite` | os gatilhos recusam UPDATE/DELETE e promoção (testado) |
| Experimento de IA A/B/C/D: preparado e **não executado** | `ai_experiment.py` | a IA só reduz posição; sem autorização e orçamento, levanta erro (testado) |
| Operação 24/7 na VPS, em simulação | `ops/` | ciclo real executado nesta máquina; **systemd não testado** (a VPS não existe) |
| Fase 06.1: motor de regimes, modelos em numpy, guardião de perdas, Champion vs Challenger, previsões prospectivas e contratos de API | `research/fase061/` | 6 testes; previsão atrasada e resultado antecipado são recusados pelo banco |

## 2. Integridade dos dados

| Ativo | Candles | Primeiro | Último | Lacunas (candles faltantes) | Volume zero |
|---|---|---|---|---|---|
| BTCUSDT | 81.564 | 2017-08-17 04:00 | 2026-12-11 23:00 | 28 (128) | 4 |
| ETHUSDT | 81.564 | 2017-08-17 04:00 | 2026-12-11 23:00 | 28 (128) | 6 |
| BNBUSDT | 79.627 | 2017-11-06 03:00 | 2026-12-11 23:00 | 27 (122) | 4 |
| XRPUSDT | 75.360 | 2018-05-04 08:00 | 2026-12-11 23:00 | 25 (88) | 3 |
| ADAUSDT | 75.772 | 2018-04-17 04:00 | 2026-12-11 23:00 | 25 (88) | 3 |
| SOLUSDT | 55.510 | 2020-08-11 06:00 | 2026-12-11 23:00 | 10 (20) | 2 |

- **Nenhum problema encontrado em:**
  - duplicados;
  - candles fora de ordem;
  - timestamps no futuro;
  - candles não fechados;
  - OHLC incoerente.
- **Lacunas:** caem nos mesmos horários em todos os ativos (manutenções da corretora).
- **Saltos acima de 25% em 1 h:** 4 casos isolados (BNB 2018-03, XRP 2020-12, ADA 2025-03, SOL 2020-09), mantidos como dado real.

## 3. Resultado do holdout (execução única, custo normal)

### Universo de testes

| Etapa | Quantidade |
|---|---|
| Configurações avaliadas no desenvolvimento | 417 |
| Configurações congeladas e testadas no holdout | 145 |

A correção de Holm cobriu os 145 testes do holdout.

### Quantas passaram em cada critério

| Critério | Passaram |
|---|---|
| C1 walk-forward | 26/145 |
| C2 estabilidade da grade | 77/145 |
| **C3 significância (Holm < 0,05)** | **0/145** |
| C4 Sharpe acima de comprar e manter | 56/145 |
| C5 custo elevado positivo | 109/145 |
| C6 drawdown ≤ comprar e manter | 111/145 |
| C7 Monte Carlo P(perda) < 50% | 119/145 |

- Menor p sem correção: 0,0011 (força relativa, carteira diária). Depois de Holm: 0,159.
- O período 2018–2021 foi de alta forte; comprar e manter rendeu:

| BTC | ETH | BNB | XRP | ADA | SOL |
|---|---|---|---|---|---|
| +622% | +708% | +3.366% | +72% | +1.686% | +1.149% |

- Por isso, retornos absolutos altos **não** indicam habilidade.
- Só 45 das 145 configurações superaram comprar e manter em retorno líquido.
- 97 de 144 superaram o controle aleatório com a mesma rotatividade (a força relativa não tem esse controle).

**Custos por tempo gráfico (média no holdout):**

| Tempo gráfico | Custo (% do capital) | Operações | Sharpe |
|---|---|---|---|
| 1 h | 96,2% | 309 | 0,79 |
| 4 h | 27,1% | 87 | 1,18 |
| 1 dia | 4,6% | 15 | 1,33 |

Exemplo extremo: momentum/1h/ETH teve bruto de +2.079% e líquido de +238%; os custos somaram 186% do capital em 606 operações.

**Decomposição média dos custos no desenvolvimento:**
- taxas: 48,4% do capital;
- spread e deslizamento: 24,2%;
- impacto de liquidez: 1,6%;
- funding: não se aplica (operação à vista).

### Configurações mais próximas da aprovação

Todas falharam **apenas** em C3.

| Configuração | Sharpe | Sharpe C&M | DD % | DD C&M % |
|---|---|---|---|---|
| volume/1d/BTC | 1,66 | 1,14 | 46 | 63 |
| combinação/1d/BTC | 1,54 | 1,14 | 30 | 63 |
| combinação/1d/BNB | 1,78 | 1,46 | 61 | 76 |
| tendência/1d/BTC | 1,36 | 1,14 | 45 | 63 |
| tendência/1d/ETH | 1,34 | 1,11 | 64 | 83 |
| momentum/1d/ETH | 1,34 | 1,11 | 67 | 83 |
| volume/1d/BNB | 1,62 | 1,46 | 60 | 76 |
| combinação/1d/ETH | 1,39 | 1,11 | 50 | 83 |

O padrão é coerente: **seguir tendência no diário reduziu a queda máxima em relação a comprar e manter**. Mas a vantagem não é estatisticamente comprovada, e o resultado vale para um único ciclo de alta.

### Métricas financeiras completas (holdout, custo normal)

Valores selecionados; a tabela de todas as 145 está em `RESULTADOS_TABELAS.md` e `results/descritivo.json`.

| Configuração | Bruto % | Líquido % | Custos % | Oper. | Acerto % | Fator de lucro | Expect. %/oper. | Sharpe | Sortino | Calmar | DD % | Exposição % | IC95 retorno diário % | P(ruína) | Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tendência/1h/BTC (50,200) | 538 | 378 | 28,9 | 95 | 34 | 1,97 | 2,43 | 1,12 | 1,78 | 1,31 | 43 | 55 | [0,004; 0,32] | 0,10 | 1,00 |
| momentum/1h/ETH (120) | 2.079 | 238 | 186,3 | 606 | 24 | 1,36 | 0,38 | 0,85 | 1,37 | 0,78 | 53 | 55 | [−0,05; 0,37] | 0,40 | 1,00 |
| reversão/4h/BTC (25) | −54 | −57 | 7,9 | 26 | 58 | 0,55 | −2,40 | −0,42 | −0,52 | −0,31 | 70 | 14 | [−0,15; 0,05] | 0,22 | 1,00 |

- **Premissas da ruína:** P(queda ≥ 50% em 1 ano), com 10 mil reamostragens em blocos de 7 dias dos retornos diários do período.
- **Comparação:** a média de comprar e manter no desenvolvimento foi 0,613.

## 4. Desenvolvimento e estresse

| Cenário (desenvolvimento 2022–2026) | Configurações com líquido > 0 |
|---|---|
| Custo normal | 68/145 |
| Custo elevado | 54/145 |
| Custo extremo | 38/145 |

- **Estresse de latência (1 candle):** o resultado piorou em 88 das 144 configurações.
- **Período mínimo de permanência de 1 dia:** melhorou o resultado em 59 das 144.
- **Comprar e manter no desenvolvimento:**

| BTC | ETH | BNB | XRP | ADA | SOL |
|---|---|---|---|---|---|
| +1,4% | −60,6% | −14,0% | −6,0% | −90,5% | −65,9% |

## 5. Fase 06.1 — camada adaptativa (exploratória: todo o histórico já foi consultado)

Configuração: walk-forward no desenvolvimento (treino de 24 meses, teste de 6), diário, BTC e ETH, de 2024-01 a 2026-12.

| Participante | BTC líquido % | BTC Sharpe | ETH líquido % | ETH Sharpe |
|---|---|---|---|---|
| Regra simples (tendência 20/50, diário) | +62,5 | 0,66 | +75,7 | 0,66 |
| Melhor estratégia única (escolhida no treino) | +101,9 | 0,88 | +18,2 | 0,33 |
| Por regime (com caixa quando sem evidência) | +16,9 | 0,33 | −23,1 | −0,04 |
| Regressão logística | −17,3 | −0,02 | −34,6 | −0,03 |
| Floresta aleatória | −37,0 | −0,28 | −67,0 | −0,46 |
| Gradient boosting | −53,3 | −0,55 | −34,8 | −0,02 |
| HMM gaussiano | −50,4 | −0,54 | −69,5 | −0,53 |
| Ensemble | −13,7 | 0,02 | −43,7 | −0,12 |
| Ensemble + filtro de anomalias | −23,9 | −0,12 | −54,3 | −0,29 |
| Comprar e manter | +10,8 | 0,31 | −36,6 | 0,11 |
| Referência (tendência 10/30 em 1 h, aproxima o modo de regras) | −75,4 | −1,19 | −78,6 | −0,82 |
| Caixa | 0 | — | 0 | — |

- **Testes:** H-M1 (6 modelos × 2 ativos) e H-R1 (2 ativos), com Holm sobre os 14 testes. **p de Holm = 1,0 em todos: rejeitados.**
- **Complexidade:** os modelos complexos foram **piores** que a regra simples e custaram mais processamento (≈ 25 s de treino do boosting por ativo, contra 0 da regra).
- **Champion vs Challenger** (campeão = referência 10/30 em 1 h): no BTC, superaram o campeão com significância a regra simples (Holm 0,005), a melhor única (0,002) e comprar e manter (0,027).
  - Isso mostra que **operar em 1 h destrói valor com custos**. Não é evidência de lucro.
- **Sentimento** (substituto exploratório do PULSE, emenda 1): o índice de medo e ganância não previu o retorno de 7 dias (menor p de Holm 0,986).

## 6. Agentes — período independente 2018-07 → 2021-12 (replay com o código real do site)

### Resultado do sistema de agentes do site

Patrimônio de 10.000 USDT, posições de até 10%, custos de produção.

| Ativo | Operações | Bruto USDT | Taxas | Deslizamento | Líquido USDT | DD % | Comprar e manter 10% | Sem custos |
|---|---|---|---|---|---|---|---|---|
| BTC | 338 | +520,76 | 663,66 | 331,83 | **−474,73** | 6,04 | +62,1% (+6.210 USDT) | +616,48 |
| ETH | 532 | +1.417,10 | 1.078,18 | 539,09 | **−200,17** | 8,16 | +70,7% (+7.070 USDT) | +1.486,05 |

O sistema tem ganho bruto, mas **os custos consomem todo ele**. Num ciclo de alta, ele ficou muito abaixo de simplesmente manter 10% comprados.

### Poder preditivo (H-A1)

Sinal × retorno das 24 h seguintes, Holm sobre 12 testes:
- **Nenhum agente é significativo.** Menor p de Holm: LEVELS no BTC, 0,113.
- MULTIVERSE e TREND tiveram p sem correção < 0,05 em algum ativo, que não sobrevive à correção.

### CHRONOS em período independente (H-A2)

- **Rejeitada:** p de Holm 0,926 nos dois ativos.
- O efeito sugerido no desenvolvimento não se repetiu.

### Redundância (H-A3)

- Nenhum par de agentes com correlação de sinais > 0,7.
- **Nenhuma redundância detectada** por esse critério.

### Por que ATLAS não influencia

Por construção:
- seu sinal é fixo em 0;
- ele não está entre os sinais somados pelo CHALLENGER (`TECH`);
- `decide()` não lê os dados dele.

Retirar ATLAS dá resultado idêntico ao sistema. **É um relatório informativo, não um agente de decisão.**

FLOW também é idêntico, mas por outro motivo: não há livro de ofertas histórico, e no replay ele fica sem dados.

### Taxa de acerto e falsos positivos

Amostra a cada 24 h, 1.276 por ativo (`agentes_por_regime_holdout.json`):
- todos ficam perto de 50%;
- MULTIVERSE: 53–55%;
- LEVELS: 51–59%, com só 4% de sinais emitidos.

Nenhum ganhou autoridade adicional.

### Latência e custo

- **Latência mediana por sessão:** MULTIVERSE 5,2 ms, todos os outros < 1 ms.
- **Custo de processamento:** desprezível (CPU local), sem custo pago.

### Ranking por contribuição efetiva (ablação)

Contribuição = resultado líquido com o agente menos o resultado sem ele, média BTC/ETH. **Nenhuma contribuição é estatisticamente distinguível de zero** (Holm).

| # | Agente | Contribuição média (USDT) | Observação |
|---|---|---|---|
| 1 | SENTINEL | +312 | sem ele: mais operações, perdas maiores e drawdown de 10% (o motor de risco passou a bloquear) |
| 2 | CHRONOS | +194 | |
| 3 | LEVELS | +35 | |
| 4 | ATLAS | 0 | idêntico, por construção |
| 4 | FLOW | 0 | idêntico, sem dados históricos |
| 6 | MULTIVERSE | −64 | |
| 7 | EINSTEIN | −65 | |
| 8 | VISION | −101 | |
| 9 | TREND | −278 | |
| 10 | VOLUME | −517 | |

- **Contribuição negativa** significa que o sistema sem o agente perdeu menos.
- **O sinal não é confiável** (p de Holm ≥ 0,54): nenhum agente deve ser retirado ou promovido com base nisso.

### Fichas individuais

- Arquivo: `fase061/results/fichas_agentes.json`, com estado, dados, análises, histórico por regime, poder preditivo, ablação, redundância, latência e erros recorrentes.
- **Fontes indisponíveis:** ORACLE e MACRO (criticidade alta, geram contestação), LEVIATHAN (média), PULSE e NEURAL (baixa).

### Combinação de agentes

Melhora o desempenho líquido? **Não há evidência:**
- o sistema completo perdeu nos dois ativos;
- nenhuma remoção individual mudou o resultado de forma significativa;
- o conselho determinístico (combinação de famílias de sinais) também não passou C3 no holdout.

## 7. Limitações estatísticas

- **O histórico se esgotou.** Desenvolvimento e holdout já foram consultados; a partir daqui, **só o teste prospectivo** pode confirmar algo.
- **Um só ciclo no holdout:** 2018–2021 foi um ciclo de alta, e as conclusões são condicionais a esse regime.
- **Poder estatístico:** com 145 testes, Holm exige p individual ≈ 0,0003 para o primeiro. Um efeito real pequeno pode existir e não ser detectável.
- **Modelo de custos:** fixo por cenário (taxa 0,10% + deslizamento), com impacto por raiz do volume. Faltam:
  - fila do livro;
  - falhas de execução;
  - funding e empréstimo (fora do escopo à vista).
- **Contaminação:** o autor conhece a história geral do mercado; as estratégias e grades eram clássicas e congeladas antes.
- **Modelos de aprendizado:** são implementações próprias em numpy. XGBoost e LightGBM **não foram avaliados** (não instalados).
- **Referência do modo de regras:** é uma aproximação (sem os stops de 3%/6% do backend).

## 8. Riscos críticos

1. Tratar o histórico já consultado como validação. Qualquer nova "descoberta" nele é exploratória.
2. Operar em 1 h: os custos superam o ganho bruto na média.
3. Promover por taxa de acerto: os agentes acertam ≈ 50% e só sinais com teste corrigido têm valor.
4. Backups externos dependem de destino configurado pelo proprietário; sem ele, a cópia é só local.

## 9. Pendências técnicas

- Instalar o trabalhador prospectivo na VPS (instruções em `ops/LEIAME.md`) e escrever `configs.json`, decisão do proprietário.
- Avaliar XGBoost/LightGBM/scikit-learn **se você autorizar a instalação** (pacotes gratuitos).
- Experimento de IA B/C: exige autorização expressa e orçamento (`PALACIO_IA_AUTORIZADO`, `PALACIO_IA_ORCAMENTO_USD`).
- Fontes gratuitas verificadas (respondem sem chave em 13/12/2026); os termos de uso devem ser lidos pelo proprietário:

| Fonte | Endereço | Uso candidato |
|---|---|---|
| alternative.me | `/fng` | PULSE (testada e rejeitada) |
| mempool.space | — | taxas da rede (LEVIATHAN parcial) |
| blockchain.info | `/charts` | volume on-chain |
| FRED | `fredgraph.csv` | juros, MACRO |
| CoinDesk | RSS | notícias, ORACLE |
| GDELT | — | notícias; limite de 1 requisição a cada 5 s |

- Rotas da Central de Aprendizado: contratos prontos (`fase061/contratos.py`), rotas não montadas.
- Falha preexistente no site: `world.test.ts`, já corrigida em `claude/escritorio-3d-v2`.

## 10. Recomendação

- **Rejeitar** as hipóteses de vantagem histórica.
- **Manter o sistema em pesquisa**, com o motor de risco intacto.
- **Se quiser continuar**, a única via cientificamente válida é o teste prospectivo das configurações diárias mais próximas da aprovação, que só reduziram drawdown. Observar por ≥ 90 dias, decidir só com os relatórios de 30/60/90 dias e manter a promoção como decisão do proprietário.
- **Não aumentar a complexidade (ML, regimes)** enquanto ela não superar uma regra simples em dados novos.

## 11. Arquitetura anterior × nova: o que teve evidência de benefício

| Mudança | Evidência de benefício? |
|---|---|
| Correção do CAPITAL | **Sim (funcional):** o sistema volta a operar (de 1–3 para 119/125 operações na validação). Não tornou o sistema lucrativo. |
| Fontes indisponíveis tratadas por criticidade | Proteção igual à anterior (ORACLE e MACRO mantêm a contestação); o estado ficou verdadeiro. Sem efeito financeiro medido. |
| Motor de regimes + estratégia por regime | **Não:** perdeu para a melhor estratégia única nos 2 ativos. |
| Regressão logística, floresta, boosting, HMM, ensemble, filtro de anomalias | **Não:** todos perderam para a regra simples. |
| Índice de medo e ganância (PULSE) | **Não:** sem poder preditivo. |
| Operar em diário em vez de 1 h | **Sugestivo, não comprovado:** custos de 4,6% contra 96% do capital e Sharpe médio maior no holdout, mas nenhum teste corrigido significativo. |
| Guardião de perdas, Champion vs Challenger, previsões prospectivas, memória, operação 24/7 | Infraestrutura testada; benefício só mensurável com o teste prospectivo. |

## 12. Commits e branches (nenhum na `main`, nenhum force-push)

| Repositório | Branch | Commits principais |
|---|---|---|
| backend `palacio-quant-ai` | `research/fase-06` (a partir de `research/profitability-audit`) | 562f1c8 pré-registro · c86f3fb laboratório · f08e525 manifesto e código congelado · 50499eb holdout · f25b7f1 emenda 1 · ae2f989 retomada, memória, auditoria · dd409da descritivo · 64f6190 emenda 2 · 94da998 Fase 06.1 · 792254d arena, prospectivo, contratos · 9d24335 relatório |
| site `palacio-quant-ai-9174984f` | `claude/corrige-arredondamento-capital` (a partir da `main` 8518a55) | 4743880 correção · 99f9882 limite de tempo do teste |
| site | `research/fase-06` (a partir de `research/profitability-audit`) | 3bd45cf correção (cherry-pick) · 81fef6b fontes por criticidade · 5d24176 replay independente · 879d8f7 latência · 0832beb agentes por regime · 19c94a8 resultado do replay · d86e9c5 limite de tempo |

## 13. Testes efetivamente executados

| Conjunto | Resultado |
|---|---|
| Backend `pytest` (repositório) | 93 passaram, 11 ignorados |
| Testes da pesquisa (fase06 + fase061) | 26/26 |
| Site, branch de correção (`vitest`) | 47/48 |
| Site, branch Fase 06 (`vitest`) | 59/60 |
| `tsc` (site e pesquisa) | sem erros |

- **Única falha do site:** `world.test.ts` (3D), preexistente na `main` 8518a55 e corrigida em `claude/escritorio-3d-v2`.
- **Replays executados:** validação com o código corrigido, e período independente para BTC e ETH.
- **Ciclo real do trabalhador:** 2 vezes, incluindo a recuperação pelo checkpoint.
