# Fase 22 — Motor Quant de Rentabilidade: relatório

Data: 15/12/2026. Branch `claude/fase-21-auditoria`, pasta `research/fase22/`. Somente pesquisa: sem dinheiro real, sem IA e sem alteração do sistema oficial.

## Conclusão

**Nenhuma estratégia foi aprovada. Decisão: WAIT.**

As 4 candidatas do laboratório, testadas em 323 criptoativos que o projeto nunca tinha examinado, **não mostraram vantagem estatística**.
- O p de Holm é 1,0 contra comprar-e-manter e 1,0 contra posição aleatória.
- O sistema oficial continua como está: simulação, Testnet com os limites atuais, sem dinheiro real.

## 1. O que foi implementado

- **Pré-registro** (`7fc3b99`, publicado antes de qualquer dado):
  - 4 candidatas congeladas;
  - universo inédito definido por regra mecânica;
  - família de 8 testes com correção de Holm;
  - critérios A1 a A9.
- **`universo.py`:**
  - lê a lista completa de pares da Binance, inclusive os suspensos, e aplica as regras;
  - baixa só candles fechados e congela os dados com sha256.
- **`avaliacao.py`** (`a2741ab`, congelado antes dos dados):
  - carteira de peso igual;
  - T1: bootstrap estacionário pareado, 5.000 reamostras;
  - T2: permutação conjunta, 1.000 caminhos;
  - custos dobrados, atraso de 1 dia, 8 vizinhos de parâmetro, 4 subperíodos;
  - amplitude por ativo, janelas de 180 dias e Sharpe deflacionado com N = 500.
- **Testes de mecânica:** 7 aprovados, com séries artificiais. Eles verificam que o código não olha o futuro e que a permutação preserva a correlação entre ativos.
- **Execução:** contêiner isolado na VPS, sem rede, com 1 CPU e 1 GB e o laboratório montado só para leitura.

## 2. Evidências

| Item | Valor |
|---|---|
| Dados | `research/fase22/dados/MANIFESTO.json` |
| Pares avaliados | 713 pares pré-filtrados de 3.770 listados |
| Ativos incluídos | 323 (210 negociados e 113 suspensos) |
| Ativos excluídos | 390 (387 com menos de 3 anos e 3 com mais de 1% de dias faltando) |
| sha256 | os 323 conferidos na VPS antes da avaliação |
| Janela | 2020-01-01 → 2026-12-14, 2.540 dias |

Resultados completos, com todos os números:
- `research/fase22/resultados/confirmatorio.json`;
- `exploratorio_lab.json`;
- `sensibilidade_sem_saltos.json`.

## 3. Resultados financeiros (carteira de peso igual, custo 0,15% por lado)

| Estratégia | Sharpe | Δ Sharpe vs comprar-e-manter | Drawdown máx. |
|---|---|---|---|
| Comprar-e-manter | 0,39 | — | −90,6% |
| sma_12_36 | 0,57 | +0,19 | −53,2% |
| sma_10_40 | 0,58 | +0,19 | −53,4% |
| sma_10_30 | 0,55 | +0,16 | −59,3% |
| sma_8_24 | 0,55 | +0,16 | −58,7% |

**Os retornos absolutos não são confiáveis** e por isso não aparecem como resultado. O comprar-e-manter mostra +2,16 milhões %, inflado por dois motivos:
- os saltos de ticker da Seção 6;
- o rebalanceamento diário sem custo entre 320 fatias.

## 4. Resultados estatísticos (família confirmatória)

| Candidata | p T1 | p T2 | Holm T1/T2 | Sharpe deflacionado | Subperíodos > 0 | Falhou |
|---|---|---|---|---|---|---|
| sma_12_36 | 0,311 | 0,185 | 1,0 / 1,0 | 0,981 | 2 de 4 | A1, A5 |
| sma_10_40 | 0,316 | 0,193 | 1,0 / 1,0 | 0,988 | 2 de 4 | A1, A5 |
| sma_10_30 | 0,285 | 0,186 | 1,0 / 1,0 | 0,933 | 2 de 4 | A1, A5, A8 |
| sma_8_24 | 0,282 | 0,188 | 1,0 / 1,0 | 0,920 | 2 de 4 | A1, A5, A8, A9 |

- Passaram em todas as candidatas:
  - custos dobrados;
  - atraso de 1 dia;
  - 8 de 8 vizinhos positivos;
  - amplitude de 66% a 82%.
- Essas provas só mostram que o resultado não depende de um ajuste fino. **Não provam vantagem.**

**Sensibilidade sem os 3 ativos defeituosos** (posterior e exploratória):
- contra comprar-e-manter a diferença fica significativa: sma_10_40 com Holm 0,008 e sma_12_36 com 0,013;
- **contra posição aleatória continua sem significância** (Holm 0,80);
- o Sharpe deflacionado cai para 0,42–0,63.

Leitura: a "vantagem" sobre comprar-e-manter vem de **ficar fora do mercado metade do tempo** num universo de altcoins que caiu até −93%. Estar fora metade do tempo ao acaso dá resultado parecido. **Não há evidência de habilidade de entrar e sair na hora certa.**

**Exploratório nos 4 ativos do laboratório** (viesado, porque foi lá que as candidatas foram escolhidas):
- sma_12_36 e sma_10_40 passam em T1 e T2;
- falham no Sharpe deflacionado (0,90–0,93) e nas janelas de 180 dias (43%).
- Mesmo com o viés a favor, nenhuma passa.

## 5. Custos

- IA: US$ 0,00. Nenhuma chamada.
- Serviços: nenhum contratado. API pública da Binance, sem chave.
- VPS: um contêiner temporário de 1 CPU e 1 GB, sem impacto nos serviços (carga antes: 0,02).
- Disco: cerca de 40 MB de dados em `/var/lib/palacio-fase22`. A cópia local é a pasta de trabalho.

## 6. Riscos e limitações

- **Sobrevivência:** pares removidos por completo da Binance não puderam ser obtidos.
- **Saltos de ticker:** LUNA, COCOS e DREP distorcem os valores absolutos. Uma próxima rodada precisa de uma regra de qualidade pré-registrada para isso.
- **Rebalanceamento diário entre fatias sem custo:** infla os retornos absolutos das duas pontas da comparação.
- **Mesmo período:** o teste usa o mesmo período já conhecido. O mercado cripto é correlacionado, então o teste é inédito nos ativos, não no tempo.

## 7. Estratégias rejeitadas

- sma_12_36, sma_10_40, sma_10_30 e sma_8_24: rejeitadas para a fase prospectiva.
- Controles fora da família: sma_20_50 falha em A1, A5, A8 e A9; sma_50_200 falha em quase todos.

## 8. Pendências

- **Fase 23:** estudo de remoção dos 24 agentes e cálculo determinístico onde a IA não é necessária, com o teto mensal de IA.
- **Fase 24:**
  - sem estratégia aprovada, o teste prospectivo acompanha o sistema oficial em WAIT;
  - as candidatas só podem ser registradas em sombra, sem ordens, se o proprietário quiser;
  - os critérios de 30 dias devem ser pré-registrados antes.
- **Saltos de ticker:** pré-registrar uma regra de qualidade antes de qualquer nova rodada.

## 9. Commits

| Commit | Conteúdo |
|---|---|
| `7fc3b99` | pré-registro |
| `a2741ab` | código e testes |
| `64db8d3` | manifesto dos dados |
| este | resultados, emenda 1 e relatório |

## 10. Bloqueios

**Não há evidência de estratégia lucrativa.** Por isso nada justifica dinheiro real nem aumento de limites. O sistema permanece em WAIT, em simulação e Testnet.
