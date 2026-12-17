# Fichas individuais dos 24 agentes (Fase 24-M)

Gerado de `research/fase24/mega_brain_24m/FICHAS_24_AGENTES.json` por `gerar_md_fichas.py`. Regras de classificação fixadas
em `fichas.py` ANTES de ver as classes. **Nenhuma nota foi atribuída**: cada indicador tem teste reproduzível, amostra identificada e critério.
`classe_producao` = código em produção hoje; `classe_com_v2` = se a versão experimental v2 fosse adotada (NÃO adotada; exige autorização).

| Agente | Categoria | Produção hoje | Com v2 experimental | Treino v1 (ok/exc/silenc.) | Treino v2 | Evolução |
|---|---|---|---|---|---|---|
| ATLAS | científico | PRECISA DE MELHORIAS | EVIDÊNCIA INSUFICIENTE | 8/1/2 | 11/0/0 | MELHORIA COMPROVADA |
| ORACLE | científico | CRÍTICO | CRÍTICO | 0/1/0 | 1/0/0 | MELHORIA COMPROVADA |
| PULSE | científico | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | 0/1/0 | 1/0/0 | MELHORIA COMPROVADA |
| LEVIATHAN | científico | PRECISA DE MELHORIAS | EVIDÊNCIA INSUFICIENTE | 1/1/0 | 2/0/0 | MELHORIA COMPROVADA |
| MACRO | científico | PRECISA DE MELHORIAS | EVIDÊNCIA INSUFICIENTE | 0/1/0 | 1/0/0 | MELHORIA COMPROVADA |
| VISION | financeiro | PRECISA DE MELHORIAS | SATISFATÓRIO | 4/0/3 | 7/0/0 | MELHORIA COMPROVADA |
| TREND | financeiro | PRECISA DE MELHORIAS | SATISFATÓRIO | 6/0/1 | 7/0/0 | MELHORIA COMPROVADA |
| VOLUME | financeiro | PRECISA DE MELHORIAS | SATISFATÓRIO | 6/0/2 | 8/0/0 | MELHORIA COMPROVADA |
| FLOW | financeiro | EVIDÊNCIA INSUFICIENTE | EVIDÊNCIA INSUFICIENTE | 2/0/0 | 2/0/0 | n/a |
| LEVELS | financeiro | PRECISA DE MELHORIAS | SATISFATÓRIO | 5/0/2 | 7/0/0 | MELHORIA COMPROVADA |
| EINSTEIN | científico | PRECISA DE MELHORIAS | SATISFATÓRIO | 5/0/2 | 7/0/0 | MELHORIA COMPROVADA |
| CHRONOS | científico | EVIDÊNCIA INSUFICIENTE | EVIDÊNCIA INSUFICIENTE | 7/0/0 | 7/0/0 | SEM DIFERENÇA MEDIDA |
| MULTIVERSE | científico | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | 7/0/0 | 7/0/0 | SEM DIFERENÇA MEDIDA |
| NEURAL | científico | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | 7/0/0 | 7/0/0 | SEM DIFERENÇA MEDIDA |
| GUARDIAN | proteção | PRECISA DE MELHORIAS | SATISFATÓRIO | 1/1/0 | 2/0/0 | MELHORIA COMPROVADA |
| CAPITAL | proteção | PRECISA DE MELHORIAS | SATISFATÓRIO | 0/2/0 | 2/0/0 | MELHORIA COMPROVADA |
| SHIELD | proteção | PRECISA DE MELHORIAS | SATISFATÓRIO | 0/1/0 | 1/0/0 | MELHORIA COMPROVADA |
| SENTINEL | proteção | PRECISA DE MELHORIAS | SATISFATÓRIO | 6/0/7 | 13/0/0 | MELHORIA COMPROVADA |
| SUPERVISOR | operacional | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | –/–/– | –/–/– | n/a |
| CHALLENGER | operacional | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | –/–/– | –/–/– | n/a |
| STRATEGIST | operacional | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | –/–/– | –/–/– | n/a |
| MAGNUS | operacional | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | –/–/– | –/–/– | n/a |
| EXECUTOR | operacional | EVIDÊNCIA INSUFICIENTE | EVIDÊNCIA INSUFICIENTE | –/–/– | –/–/– | n/a |
| AUDITOR | operacional | EVIDÊNCIA INSUFICIENTE | EVIDÊNCIA INSUFICIENTE | –/–/– | –/–/– | n/a |

## Fichas

### ATLAS — científico

- **Função:** consolida os dados de mercado e conta problemas de qualidade · decide? não decide · usa modelo de IA: não
- **Entradas:** candles, pares · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.55 ms, p95 0.83 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 1 exceção(ões), 2 falha(s) silenciosa(s): duplicados, nan, preco_zero
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** conta incoerências que ninguém bloqueia; validar antes de calcular

### ORACLE — científico

- **Função:** triagem das manchetes de 24 h · decide? não decide (WAIT em 100% das respostas) · usa modelo de IA: sim
- **Entradas:** títulos, fonte, data · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 32 erros, taxa de sucesso 0.652
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 111 registros próprios
- **Classe (produção):** CRÍTICO — erro de execução em 35% das execuções em produção (32/92)
- **Classe (com v2):** CRÍTICO — ORACLE otimizado resolve a causa (replay), mas não está integrado
- **Plano de melhoria:** uma chamada por hora para os dois ativos, só notícias novas, ritmo diário

### PULSE — científico

- **Função:** lê o índice de medo e ganância · decide? não decide (WAIT em 100%) · usa modelo de IA: sim
- **Entradas:** índice agregado · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 147 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 1 exceção(ões), 0 falha(s) silenciosa(s): sem_indice_social; prompt atual sem 6 de 10 elementos: fontes autorizadas, critérios, evidências, contestação, abstenção, dados insuficientes; 3/28 respostas de IA inválidas
- **Classe (com v2):** PRECISA DE MELHORIAS — 3/28 respostas de IA inválidas
- **Plano de melhoria:** tratar índice ausente sem exceção; sem poder preditivo comprovado (Fase 06)

### LEVIATHAN — científico

- **Função:** descreve a atividade on-chain do Bitcoin · decide? não decide · usa modelo de IA: não
- **Entradas:** API on-chain pública · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 1 exceção(ões), 0 falha(s) silenciosa(s): onchain_sem_fonte
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** recusar resposta sem origem; dado descritivo, sem alvo verificável

### MACRO — científico

- **Função:** indicadores macroeconômicos e calendário do FOMC · decide? não decide · usa modelo de IA: não
- **Entradas:** inflação, juros, FOMC · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 1 exceção(ões), 0 falha(s) silenciosa(s): macro_sem_fonte
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** recusar resposta sem origem; calendário parcial

### VISION — financeiro

- **Função:** MACD, RSI, Bollinger e VWAP · decide? não decide · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.53 ms, p95 0.78 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 0 exceção(ões), 3 falha(s) silenciosa(s): dados_incompletos, nan, preco_zero
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** validar quantidade e qualidade dos candles antes de calcular

### TREND — financeiro

- **Função:** cruzamento de médias SMA10×30 e posição vs SMA100 · decide? DECIDE a entrada (BUY) e objeta (SMA100) · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** núcleo e pipeline
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.7 ms, p95 1.05 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 0 exceção(ões), 1 falha(s) silenciosa(s): preco_zero
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** sem vantagem de acerto medida; objeção da SMA100 reduz perdas (não significativo)

### VOLUME — financeiro

- **Função:** volume atual contra a média · decide? objeta entradas com volume baixo · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** núcleo e pipeline
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.19 ms, p95 0.33 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 0 exceção(ões), 2 falha(s) silenciosa(s): nan, preco_zero
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** tratar volume zero como dado ausente, não como volume baixo

### FLOW — financeiro

- **Função:** spread e desequilíbrio do livro de ofertas · decide? não decide · usa modelo de IA: não
- **Entradas:** livro de ofertas ao vivo · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 162 registros próprios
- **Classe (produção):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** sem histórico do livro: impossível medir

### LEVELS — financeiro

- **Função:** suportes, resistências e Fibonacci · decide? não decide · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.05 ms, p95 0.07 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 0 exceção(ões), 2 falha(s) silenciosa(s): nan, preco_zero
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** validar candles; acerto de rompimento abaixo da taxa base (não significativo)

### EINSTEIN — científico

- **Função:** estatística do retorno (t-teste, assimetria) · decide? não decide · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.18 ms, p95 0.28 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 0 exceção(ões), 2 falha(s) silenciosa(s): nan, preco_zero
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** validar candles

### CHRONOS — científico

- **Função:** teste histórico de cruzamento de médias · decide? não decide · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 1.91 ms, p95 2.6 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** nenhuma falha encontrada nos cenários

### MULTIVERSE — científico

- **Função:** simulação de cenários de preço · decide? não decide · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 10.28 ms, p95 14.49 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — calibração pior que a referência (habilidade -0.066)
- **Classe (com v2):** PRECISA DE MELHORIAS — calibração pior que a referência (habilidade -0.066)
- **Plano de melhoria:** probabilidade de queda mal calibrada (Brier pior que a referência)

### NEURAL — científico

- **Função:** regressão logística de direção · decide? não decide (ele mesmo avisa: 'não usar') · usa modelo de IA: não
- **Entradas:** candles · **saída usada por:** conselho (contexto)
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 28.38 ms, p95 36.54 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — calibração pior que a referência (habilidade -0.047)
- **Classe (com v2):** PRECISA DE MELHORIAS — calibração pior que a referência (habilidade -0.047)
- **Plano de melhoria:** calibração pior que a referência; manter sem autoridade

### GUARDIAN — proteção

- **Função:** mede o drawdown da carteira · decide? objeta no limite (nunca disparou) · usa modelo de IA: não
- **Entradas:** carteira, cotações · **saída usada por:** núcleo e pipeline
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.05 ms, p95 0.08 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 1 exceção(ões), 0 falha(s) silenciosa(s): posicao_sem_cotacao
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** tratar carteira inconsistente sem exceção

### CAPITAL — proteção

- **Função:** mede a exposição da carteira · decide? não decide · usa modelo de IA: não
- **Entradas:** carteira, cotações · **saída usada por:** painel
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.03 ms, p95 0.04 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 2 exceção(ões), 0 falha(s) silenciosa(s): carteira_zerada, posicao_sem_cotacao
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** divisão por zero com patrimônio zero

### SHIELD — proteção

- **Função:** acompanha o resultado da posição aberta · decide? não decide · usa modelo de IA: não
- **Entradas:** carteira, cotações · **saída usada por:** painel
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.02 ms, p95 0.02 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 1 exceção(ões), 0 falha(s) silenciosa(s): posicao_sem_cotacao
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** posição sem cotação gera exceção

### SENTINEL — proteção

- **Função:** bloqueia entradas com dado ruim · decide? objeta (bloqueia entrada) · usa modelo de IA: não
- **Entradas:** candles, cotações, relógio · **saída usada por:** núcleo e pipeline
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** 5232 execuções, latência mediana 0.09 ms, p95 0.16 ms
- **Memória:** 162 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — centro de treinamento (v1): 0 exceção(ões), 7 falha(s) silenciosa(s): dados_incompletos, dados_vazios, candle_velho, duplicados, nan, preco_zero, ohlc_incoerente
- **Classe (com v2):** SATISFATÓRIO — executa sem falha e passa em todos os cenários; contribuição significativa não demonstrada
- **Plano de melhoria:** só via lacunas e cotação atrasada: dado vazio/NaN/duplicado passa como 'íntegro'

### SUPERVISOR — operacional

- **Função:** consolida os relatórios (IA) · decide? não decide (WAIT em 100%) · usa modelo de IA: sim
- **Entradas:** relatórios · **saída usada por:** CHALLENGER e MAGNUS
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 14 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — prompt atual sem 4 de 10 elementos: critérios, evidências, contestação, abstenção; 2/16 respostas de IA inválidas
- **Classe (com v2):** PRECISA DE MELHORIAS — 2/16 respostas de IA inválidas
- **Plano de melhoria:** prompt v2 com contradições e abstenção; 14 reuniões só

### CHALLENGER — operacional

- **Função:** contesta a proposta (IA) · decide? não decide · usa modelo de IA: sim
- **Entradas:** relatórios, proposta · **saída usada por:** MAGNUS
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 14 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — prompt atual sem 3 de 10 elementos: critérios, abstenção, dados insuficientes; 2/16 respostas de IA inválidas
- **Classe (com v2):** PRECISA DE MELHORIAS — 2/16 respostas de IA inválidas
- **Plano de melhoria:** prompt v2 exige contestação quando a proposta não é WAIT

### STRATEGIST — operacional

- **Função:** define tamanho e invalidação (IA) · decide? não decide · usa modelo de IA: sim
- **Entradas:** proposta, limites · **saída usada por:** MAGNUS
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 14 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — prompt atual sem 6 de 10 elementos: fontes autorizadas, critérios, evidências, contestação, abstenção, dados insuficientes; 2/16 respostas de IA inválidas
- **Classe (com v2):** PRECISA DE MELHORIAS — 2/16 respostas de IA inválidas
- **Plano de melhoria:** prompt v2 limita ao teto recebido

### MAGNUS — operacional

- **Função:** propõe a decisão final ao motor de risco (IA) · decide? propõe; o risco veta (WAIT em 100%) · usa modelo de IA: sim
- **Entradas:** síntese, contestação, estratégia · **saída usada por:** motor de risco
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 14 registros próprios
- **Classe (produção):** PRECISA DE MELHORIAS — prompt atual sem 5 de 10 elementos: fontes autorizadas, critérios, contestação, abstenção, dados insuficientes; 2/16 respostas de IA inválidas
- **Classe (com v2):** PRECISA DE MELHORIAS — 2/16 respostas de IA inválidas
- **Plano de melhoria:** prompt v2 proíbe ignorar o veto do risco

### EXECUTOR — operacional

- **Função:** executa ordens aprovadas na carteira simulada · decide? executa; nenhuma ordem chegou · usa modelo de IA: não
- **Entradas:** decisão aprovada · **saída usada por:** carteira simulada
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 162 registros próprios
- **Classe (produção):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** função nunca exercitada em produção (0 ordens); coberta por testes

### AUDITOR — operacional

- **Função:** registra a reunião e a cadeia de auditoria · decide? não decide · usa modelo de IA: não
- **Entradas:** tudo · **saída usada por:** auditoria
- **Produção (16–17/12):** 92 execuções, 0 erros, taxa de sucesso 1.0
- **Replay histórico:** – execuções, latência mediana – ms, p95 – ms
- **Memória:** 162 registros próprios
- **Classe (produção):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Classe (com v2):** EVIDÊNCIA INSUFICIENTE — sem tarefa verificável gravada
- **Plano de melhoria:** função coberta por testes; sem alvo mensurável
