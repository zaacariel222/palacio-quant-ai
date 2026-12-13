> Cópia do relatório mantido no repositório do frontend (`research/LOSS_INVESTIGATION.md`, branch `research/profitability-audit`), onde estão os dados, o replay do modo local e o laboratório. Os arquivos `research/*.py` e `research/results/backend_*.json` deste repositório são a parte do backend.

# Investigação dos prejuízos (ETAPA 01)

Auditoria de rentabilidade — branch `research/profitability-audit`. Simulação apenas; nenhum dado inventado.

## 1. O que havia para investigar

| Fonte | O que existe | Situação |
|---|---|---|
| Backend (`palacio.db` do teste de 13/12) | 15 reuniões, 0 ordens, 0 execuções, 0 chamadas de IA | **Nenhuma operação.** O MAGNUS ficou desconectado (sem chave de IA) e decidiu WAIT nas 15 vezes. Carteira intacta em 10.000 USDT |
| Frontend (modo local) | Histórico no `localStorage` do navegador do usuário | **Inacessível a esta auditoria.** Não foi possível investigar operações passadas do usuário |
| Modo demonstração do frontend | Candles sintéticos (passeio aleatório com semente) | Qualquer resultado é **fictício** (erro de dados por construção) |

Como os registros eram insuficientes, foi implementada primeiro a coleta: um **replay** que executa o código de produção, sem alterações, sobre 5 anos de candles reais de 1 hora da Binance (BTCUSDT e ETHUSDT), registrando cada operação com todos os campos pedidos. O que segue são operações **reproduzidas pelo código atual**, não as operações históricas do usuário.

Arquivos: `research/engine.ts` (frontend), `research/replay_backend.py` no backend; resultados por operação em `research/results/{desenvolvimento,validacao,teste_final}.json` (campo `operacoes_completo`) e `research/results/backend_*.json` no backend.

## 2. Campos registrados por operação

Data/hora de entrada e de saída (UTC), ativo, preço de referência e preço executado nas duas pontas, quantidade, valor, **resultado bruto**, **deslizamento**, **taxas**, **resultado líquido** (USDT e %), motivo da saída (`stop`, `alvo`, `decisao_close`, `fim_do_periodo`), sinais na entrada (placar, número de objeções, agentes a favor e contra, regime, percentil de volatilidade, probabilidade de perda do MULTIVERSE), horas em que o HALT do SENTINEL impediu um encerramento pedido pela TREND, e a categoria do prejuízo.

Estratégia de cada operação: conselho local (`decide()` sobre o placar de VISION, TREND, VOLUME, FLOW, LEVELS, CHRONOS e MULTIVERSE) com a estratégia de referência `ema_cross` do CHRONOS. IA: nenhuma participou.

## 3. Descoberta principal: o modo local, como está, quase não opera

O CAPITAL publica o valor permitido como texto arredondado a centavos (`"1.000,09 USDT"`), e `decide()` converte o texto de volta para número. Se o arredondamento sobe, a ordem fica 0,0001% acima do limite de 10% por posição e o **motor de risco recusa a compra** ("Tamanho da posição"). Sem posição aberta o patrimônio não muda, então a mesma recusa se repete em todas as sessões seguintes.

| Período | Ativo | Compras decididas | Recusadas por "Tamanho da posição" | Operações realizadas |
|---|---|---|---|---|
| Desenvolvimento | BTCUSDT | 2.198 | 2.196 | 2 |
| Desenvolvimento | ETHUSDT | 1.888 | 1.886 | 2 |
| Validação | BTCUSDT | 1.169 | 1.168 | 1 |
| Validação | ETHUSDT | 770 | 769 | 1 |
| Teste final | BTCUSDT | 783 | 780 | 3 |
| Teste final | ETHUSDT | 1.216 | 1.215 | 1 |

O motor de risco está certo em recusar: o defeito está na conversão do valor. Categoria: **2. erro matemático/de implementação**. Reproduzido no teste `src/lib/agents/capital-rounding.audit.test.ts`. **O código de produção não foi alterado nesta auditoria.** A correção proposta (arredondar para baixo ou passar o número sem passar por texto) foi avaliada só como variante de pesquisa.

Consequência prática: no navegador, quem usa o modo local vê muitos alertas "Ordem bloqueada pelo motor de risco: Tamanho da posição" e quase nenhuma operação. Um prejuízo grande vindo do conselho local, **com este código**, é improvável. Prejuízos vistos na tela provavelmente vêm de: (a) modo demonstração (fictício); (b) ordens manuais; (c) as primeiras operações antes do travamento; ou (d) uma versão anterior do código. Sem o histórico do navegador não é possível dizer qual.

## 4. Operações com a correção (para avaliar a estratégia em si)

Sistema completo com a correção de arredondamento, 10.000 USDT por ativo, taxa de 0,1% e deslizamento de 5 bps por lado (os valores do simulador):

| Período | Ativo | Operações | Bruto | Taxas | Deslizamento | **Líquido** | Acerto | Drawdown máx. |
|---|---|---|---|---|---|---|---|---|
| Desenvolvimento (2022-01 → 2024-06) | BTC | 208 | +755,50 | 420,31 | 210,15 | **+125,04** | 38,5% | 2,60% |
| Desenvolvimento | ETH | 247 | +396,40 | 484,70 | 242,40 | **−330,60** | 34,8% | 5,06% |
| Validação (2024-07 → 2025-06) | BTC | 119 | −11,20 | 233,60 | 116,80 | **−361,60** | 30,3% | 4,49% |
| Validação | ETH | 125 | +80,30 | 247,30 | 123,70 | **−290,60** | 32,0% | 4,03% |
| Teste final (2025-07 → 2026-12) | BTC | 75 | +41,90 | 149,20 | 74,60 | **−181,90** | 26,7% | 2,77% |
| Teste final | ETH | 137 | +295,90 | 275,80 | 137,90 | **−117,80** | 34,3% | 4,80% |
| **Total** | | **911** | **+1.558,8** | **1.810,9** | **905,6** | **−1.157,7** | | |

Backend em modo de regras (`PALACIO_RULES_FALLBACK=1`, só TREND SMA 10×30; posição de 5% do caixa; stop 3%, alvo 6%):

| Período | Ativo | Operações | Bruto | Taxas | Deslizamento | **Líquido** |
|---|---|---|---|---|---|---|
| Desenvolvimento | BTC | 387 | +94,21 | 377,29 | 188,64 | **−471,72** |
| Desenvolvimento | ETH | 410 | −28,94 | 397,05 | 198,53 | **−624,52** |
| Validação | BTC | 142 | +161,26 | 142,24 | 71,12 | **−52,11** |
| Validação | ETH | 178 | −143,13 | 174,90 | 87,45 | **−405,48** |
| Teste final | BTC | 181 | −91,44 | 178,10 | 89,05 | **−358,60** |
| Teste final | ETH | 223 | +143,61 | 223,65 | 111,82 | **−191,87** |
| **Total** | | **1.521** | **+135,7** | **1.493,2** | **746,5** | **−2.104,3** |

No modo padrão (sem IA e sem modo de regras), o backend decidiu WAIT em todas as 61.000 sessões de cada ativo: nenhuma operação, nenhum prejuízo.

## 5. Categorias de prejuízo

Cada operação perdedora recebeu uma categoria por regra fixa, usando só o que está registrado nela (`research/stats.ts: lossCategory`; backend: `research/analyze_backend.py`).

| Categoria | Frontend (com correção) | Backend (regras) | Observação |
|---|---|---|---|
| 1. Erro de dados | 0 operações | 0 | Dados reais verificados (ver `DATA_INTEGRITY_REPORT.md`). Em modo demonstração, 100% |
| 2. Erro matemático | Afeta o sistema todo, não operações isoladas | 0 | Defeito do arredondamento: impede operações em vez de causar perdas |
| 3. Erro de interpretação | 0 | 0 | Nenhuma IA participou |
| 4. Erro de execução simulada | 0 | 0 | O HALT do SENTINEL (lacuna real de 2023-03-24) durou 498 horas, mas **não bloqueou nenhum encerramento** nas operações reproduzidas |
| 5. Custos operacionais (bruto ≥ 0, líquido < 0) | 17 das 602 perdedoras | 74 das 1.055 perdedoras | Poucas operações individualmente, mas **no agregado os custos são a maior causa**; ver seção 6 |
| 6. Falha de gestão de risco | 0 | 0 | Nenhum stop foi ultrapassado na abertura; a maior perda individual foi exatamente o stop mais os custos (−2,25% no frontend, −3,15% no backend) |
| 7/8. Sem vantagem demonstrada / variação normal | 585 das 602 perdedoras | 981 das 1.055 perdedoras | Por operação não é possível separar as duas. O teste agregado (seção 6) mostra que **não há vantagem demonstrada** |

## 6. Por que perde (no agregado)

1. **Sem custos, o resultado fica em torno de zero.** Frontend com custo zero: +759 e +439 (desenvolvimento), −39 e +71 (validação), +3 e +282 (teste final). O resultado médio bruto por operação tem intervalo de confiança de 95% que **inclui zero** em todos os períodos e ativos, nos dois sistemas.
2. **Os custos transformam "zero" em prejuízo.** Ida e volta custa ≈ 0,30% do valor da posição. No frontend os custos somaram 2.716,5 USDT contra um ganho bruto de 1.558,8; no backend, 2.239,7 contra 135,7. A diferença entre custo zero e custo real é estatisticamente significativa em todos os períodos (p < 0,02).
3. **As saídas favorecem perdas pequenas e frequentes.** Acerto de 27% a 39%, com ganho médio de ≈ 31–34 USDT e perda média de ≈ 14–20 USDT. A relação ganho/perda não cobre a baixa taxa de acerto depois dos custos (fator de lucro 0,75 a 1,05).

## 7. Maiores perdas

- **Maior perda individual:** −23,15 USDT (−2,25%), BTCUSDT, entrada 2024-02-28 17:00 UTC, saída pelo stop 30 minutos depois. Seis agentes a favor, uma objeção, regime de tendência, volatilidade no percentil 100. Categoria 7/8 (movimento contrário).
- **Maior sequência de perdas:** 10 seguidas (BTC desenvolvimento, BTC teste final, ETH validação); maior perda acumulada numa sequência: −174,91 USDT (BTC desenvolvimento).
- **Maior drawdown:** 5,06% (frontend, ETH desenvolvimento) e 7,17% (backend, ETH desenvolvimento).
