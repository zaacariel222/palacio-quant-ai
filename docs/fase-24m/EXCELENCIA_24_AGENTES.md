# Excelência dos 24 agentes — diagnóstico, melhorias e evidências (Fase 24-M)

Princípio: nenhuma nota sem teste reproduzível, amostra identificada e critério objetivo. Respostas mais elaboradas **não** foram tratadas
como mais competentes; IA **não** foi tratada como rentabilidade.

## 1. Diagnóstico
- 24 agentes reais; fichas individuais em `FICHAS_24_AGENTES.md` (dados em `FICHAS_24_AGENTES.json`).
- **Produção 16–17/12 (92 reuniões, todas WAIT):** 13 agentes de cálculo com 100 % de sucesso; **ORACLE falhou 32 de 92 execuções (34,8 %)** por cota
  diária de tokens (ver `MEGA_BRAIN.md`); PULSE 0 erros; respostas em formato inválido: 2/16 em cada agente do conselho, 3/28 PULSE, 3/76 ORACLE.
- **Centro de treinamento** (23 cenários × 18 analistas, `centro_treinamento.py`): v1 de produção = 65 ok, **9 exceções, 19 falhas silenciosas**; v2 experimental = 93 ok, 0, 0.
- **Defeitos distintos encontrados (7):** (1) SENTINEL declara "dados íntegros" sem candles, com NaN, preço zero, duplicados, OHLC incoerente ou último candle velho; (2) ATLAS conta OHLC incoerente e ninguém bloqueia; (3) VISION calcula com 10 candles; (4) ORACLE e (5) PULSE levantam exceção com lista vazia; (6) LEVIATHAN e MACRO dão KeyError sem `source`; (7) GUARDIAN/CAPITAL/SHIELD falham com patrimônio zero ou posição sem cotação.
- **Defeitos no código desta fase, achados na revisão e corrigidos:** virada de dia no orçamento do ORACLE; leitura de coluna inexistente (`tokens`); ORACLE sem trava contra duas threads; orçamento diário perdido em reinício; conselho "falhava aberto" se a memória ou um vigia quebrasse. Todos com teste de regressão.

## 2. Melhorias experimentais (nada em produção)
- `agentes_robustos.py`: validação de candles, exigência de fonte, vigias de carteira — v2 idêntica à v1 em dados limpos (0 divergências, `evolucao_historica.py`).
- `prompts_v2.py`: 6 prompts de IA com 10/10 elementos (identidade, responsabilidades, limites, formato, evidências, fontes, critérios, contestação, abstenção, dados insuficientes) + validador de resposta (números devem existir na entrada, precedência do risco, CHALLENGER precisa contestar, MAGNUS não age com contestação aberta).
- Funções matemáticas eficientes **não** viraram chamadas de IA.

## 3. Antes × depois
| Item | Antes (produção) | Depois (experimental) |
|---|---|---|
| Cenários de falha (ok / exceção / silenciosa) | 65 / 9 / 19 | 93 / 0 / 0 |
| Agentes com melhoria comprovada (mais cenários ok, 0 regressões, 0 divergência em dados limpos) | — | 14 de 17 comparáveis |
| Sem diferença medida | — | 3 (CHRONOS, MULTIVERSE, NEURAL) |
| Não comparáveis (7: sem versão v2 de função de cálculo) | — | FLOW, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS, EXECUTOR, AUDITOR |
| Elementos de prompt (dos 10) | 4 a 7 | 10 |
| Tokens do prompt (atual → v2) | ORACLE 382, PULSE 359, SUPERVISOR 523, CHALLENGER 506, STRATEGIST 473, MAGNUS 491 | 794, 671, 751, 723, 701, 755 (+4,4 % a +19,4 % do tamanho da chamada) |
| ORACLE tokens/3 dias (replay, 112 reuniões reais) | 276.570, 32 falhas de cota | 97.295 (−64,8 %), 0 falhas; pessimista 126.590 (−54,2 %) e 191.590 (−30,7 %) |

**Honestidade:** o v2 *aumenta* tokens por chamada; o ganho do ORACLE vem do lote único. Os tokens novos do ORACLE são **estimativa** (o prompt em lote nunca foi enviado). A competência real dos 6 agentes de IA em linguagem: **NÃO MEDIDA**.

## 4. Inteligência coletiva
Implementado no conselho experimental (`conselho.py`): contestação independente por família, detecção de contradições, consenso artificial (111 casos), memória de erros (323 consultas), divergências registradas, vetos independentes (SENTINEL e GUARDIAN **nunca** são superados por maioria), abstenção como padrão (ABSTER 1.620 × APOIAR 349). Não obriga concordância. Calibração: Brier 0,2727 (> 0,25: sem habilidade); faixa 0,6–0,8 com confiança 0,683 e acerto 0,502 → **superconfiança**.

## 5. Confiabilidade operacional
Testado em simulação: falha silenciosa (centro de treinamento), esgotamento de tokens (orçamento + disjuntor), reinício (exportar/importar), concorrência (trava), persistência (memória encadeada por hash, UPDATE/DELETE bloqueados), vigia quebrado (falha fechada), supervisor de saúde (`supervisor_saude.py`). Carteiras simuladas: não tocadas (0 fills no período; patrimônio 10.000). **NÃO VERIFICADO:** travamento real de processo e perda de execução na VPS (não se provoca falha em produção).

## 6. Limitações restantes
Período exploratório; 0 agentes EXCELENTE; B (IA) não reproduzível sem custo; confiança não é registrada pelo esquema atual; sem fills reais para medir resultado financeiro por agente.

## 7. Recomendações de integração
Somente após 15/01/2027 e autorização: (1) ORACLE em lote com sombra de 72 h; (2) validações v2 de SENTINEL/ATLAS/VISION/LEVIATHAN/MACRO/GUARDIAN/CAPITAL/SHIELD (corrigem falhas silenciosas, sem mudar decisão em dados limpos); (3) registrar confiança no esquema; (4) conselho só em sombra.
