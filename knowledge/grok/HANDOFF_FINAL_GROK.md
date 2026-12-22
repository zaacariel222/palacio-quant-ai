# Handoff Final — Grok
**Data UTC:** 2026-12-22T12:00:00Z
**Autor:** Grok

## PEND-GRK-009 — Diagnóstico

`calcular_mae_mfe.py` retorna None porque espera as chaves `ts_entrada_ms` e `ts_saida_ms` no dicionário da operação. O JSON real (`OPERACOES_24K.json`) usa campos diferentes (provavelmente `entrada`/`saida` em ISO ou outro formato). A função falha na primeira verificação e retorna `janela_invalida`.

**Correção proposta para o Claude:**
Adaptar o parser para o esquema real do JSON e alinhar timestamps com os candles (ms). Criar teste unitário que falhe se 429 resultados forem None.

Não foi possível executar o script nesta sessão.

## Auditoria do Gestor (mae_mfe_chatgpt)

Arquivos em `knowledge/grok/auditorias/mae_mfe_chatgpt/` (commit `1ee6d72`):
- Conferência aritmética do CSV: consistente com o script `verificar_429.py`.
- Reprodução independente sobre candles brutos: não realizada por Grok.
- Cenário de saída no primeiro fechamento positivo: −743,51 → −621,86. Metodologicamente frágil (requer conhecimento futuro para selecionar as 168; destrói vencedoras se aplicado a todas).

## Principais descobertas

- Resultado líquido histórico: −US$ 743,51 (custos ~82% do prejuízo).
- Bruto negativo mesmo sem custos.
- TREND associado à maioria das saídas e do prejuízo.
- Indício de devolução de ganhos (MFE positivo em muitas perdedoras), mas sem regra causal validada.
- Nenhuma estratégia aprovada após custos.

## O que evitar

- Otimizar parâmetros no histórico das 429 operações.
- Tratar MFE/MAE como lucro capturável sem teste causal.
- Adicionar complexidade de agentes sem evidência de contribuição marginal.
- Declarar correção sem teste executável.

## Prioridades

1. Corrigir e testar `calcular_mae_mfe.py` com o esquema real do JSON.
2. Reproduzir MAE/MFE sobre candles brutos (Binance Vision).
3. Teste prospectivo ou walk-forward de regra de saída causal (trailing/break-even) pré-registrada.
4. Registro completo de sinais dos 24 agentes para ablação.

## Parecer final

**Maior obstáculo:** Ausência de vantagem preditiva líquida após custos. O sistema perde principalmente por entradas sem edge e custos elevados; gestão de saída é secundária e não comprovada.

**Investigação de maior valor:** Validação temporal rigorosa de qualquer regra de saída ou filtro, com dados fora da amostra das 429.

**Preservar:** Motor de risco, isolamento de contas, auditoria de execução, dados históricos verificáveis.

**Medir inteligência dos agentes:** Contribuição marginal líquida em ablação com sinais históricos completos e validação prospectiva.

**Cinco próximas ações:**
1. Corrigir parser de timestamps em calcular_mae_mfe.py e adicionar teste que falhe com None.
2. Executar reprodução independente sobre ZIPs da Binance Vision.
3. Pré-registrar e testar uma regra de saída causal em walk-forward.
4. Exportar histórico completo de sinais por agente.
5. Manter capital de R$ 500 em simulação até evidência de edge líquido.
