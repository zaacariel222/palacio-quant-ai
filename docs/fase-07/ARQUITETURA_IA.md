# Arquitetura de consumo de IA — Fase 07 (proposta; NADA ativado)

**Estado atual:** as APIs pagas estão desligadas (`PALACIO_AI_MAX_DAILY_USD=0`, sem chaves). Nenhuma chamada foi feita e nada foi gasto.

**Agentes que dependem de IA, desconectados no VPS:**
- SUPERVISOR: Haiku 5.5;
- CHALLENGER: Sonnet 5.5;
- STRATEGIST: Sonnet 5.5;
- MAGNUS: Sonnet 5.5.

**Agentes que não dependem dela:** ORACLE e PULSE estão configurados para IA, mas funcionam por regras quando as fontes respondem. No VPS os dois ficam "ok" sem IA.

## Simulação de custo — `research/fase07/custo_ia.py` (resultado em `custo_ia.json`)

**Premissas**
- Preços de `config/models.yaml`, conferidos com a tabela da Anthropic em 14/12/2026:
  - Sonnet 5.5: US$ 2 (entrada) e US$ 10 (saída) por milhão de tokens;
  - Haiku 5.5: US$ 0,10 e US$ 0,50.
- Volume: 48 reuniões por dia (24 h × 2 ativos).
- Tokens estimados a 4 caracteres por token. **Medir em `ai_calls` no primeiro dia ligado.**

| Cenário | Entrada por chamada | Chamadas/dia por agente | 24 h | 7 dias | 30 dias | Cabe nos tetos atuais? |
|---|---|---|---|---|---|---|
| A. Atual: IA em toda reunião, contexto bruto | ~6.000 tokens | 48 | **US$ 2,78** | US$ 19,47 | **US$ 83,45** | **Não**: estoura o teto do painel (US$ 2/dia) e os tetos diários de tokens dos 4 agentes (322 mil contra 100–150 mil) |
| B. Contexto resumido e rastreável | ~1.500 | 48 | US$ 1,46 | US$ 10,25 | US$ 43,92 | Em parte: o STRATEGIST passa do teto de tokens (106 mil contra 100 mil) |
| C. Por evento + resumo + cache | ~1.500 | **18,1** (medido) | **US$ 0,55** | US$ 3,86 | **US$ 16,56** | Sim, com folga |

**Frequência de eventos relevantes**, medida em **9.587 horas reais**:

| Ativo | Horas com evento |
|---|---|
| BTC | 37,7% |
| ETH | 37,0% |

Conta como evento: cruzamento SMA 10/30, movimento acima de 2× a mediana absoluta, ou nova máxima/mínima de 24 h.

**Provedores.** O `config/models.yaml` também lista OpenAI, Grok, Gemini e um modelo local na rota. **Não há preço verificado para eles no repositório**, então não foram comparados; sem preço, o gateway bloqueia o modelo (`gateway.py:136`). Para comparar, o proprietário informa os preços contratuais, e o mesmo script recalcula. Nenhum serviço foi consultado nem contratado.

## Componentes propostos

O cenário C exige estes componentes. Cada um vira uma tarefa de código com teste, sem tocar no motor de risco.

1. **Contexto resumido e rastreável.** O conselho recebe, em vez dos relatórios inteiros:
   - os números de cada analista (sinal, status, objeções) e o `id` de cada evidência;
   - o texto completo continua no banco, consultável pelo `id`.

   É a principal redução de entrada: de cerca de 6 mil para cerca de 1,5 mil tokens.
2. **Cache de análises repetidas.** Chave = hash dos números de entrada do agente. Se a entrada da hora é igual à da anterior (mercado parado), reaproveita a última resposta, registra `cache: true` e não chama a IA.
3. **Processamento incremental e deduplicação.**
   - Manchetes, on-chain e macro só entram no contexto quando **mudam** (hash por item).
   - O que já foi analisado vira só uma referência ao `id`.
4. **Chamadas por evento relevante.** Sem evento, o MAGNUS não é chamado e a decisão é WAIT por regra, com motivo "sem evento relevante". O motor de risco continua independente e soberano.
5. **Memória persistente útil.** **Achado:** hoje os 20 agentes não-IA gravam memória, mas **ninguém lê**. Só os 4 de IA leem as 3 últimas entradas próprias e coletivas. Proposta:
   - resumo diário por agente, com acertos e erros vindos de `research/fase07/avaliacao_decisoes.py`;
   - esse resumo entra no contexto do conselho no lugar do histórico bruto.
6. **Monitoramento por agente.**
   - Já existe a tabela `ai_calls`, com tokens e custo por chamada, e tetos diários por agente e no painel.
   - Falta um alerta quando um agente passa de 80% do teto.
7. **Bloqueio seguro sem orçamento.** Já existe: sem teto, sem chave ou sem preço, o agente fica `desconectado` e a decisão é WAIT. Nenhuma ordem nasce sem o MAGNUS e sem a aprovação do motor de risco.

## O que falta para ativar (decisão do proprietário)

- Autorizar gasto: definir `PALACIO_AI_MAX_DAILY_USD` e a chave no servidor.
- Implementar os componentes 1–4 antes de ligar; sem eles, o cenário A estoura os tetos até o meio-dia.
- Primeiro dia com medição real em `ai_calls`; recalcular com os tokens medidos.
