# Fase 24-M — Engenharia de custos

Leitura somente (painel Hostinger via conector de leitura, Supabase via conector de leitura, banco da produção).
Nenhuma assinatura foi alterada, cancelada ou contratada. Câmbio de referência: PTAX 5,7256 (24-L).

## 1. Custos separados por categoria

| Categoria | Item | Valor | Usado pelo Palácio? | Fonte |
|---|---|---|---|---|
| VPS | Hostinger KVM 2 (2 vCPU, 7,9 GB) | R$ 108,99/mês; vence 14/01/2027, **sem renovação automática** | **Sim** (toda a produção) | Hostinger, leitura |
| IA | Anthropic (Haiku + Sonnet) | US$ 0,596 acumulado (15–17/12); 16/12 US$ 0,052, 17/12 US$ 0,091 | Sim | `ai_calls` |
| Banco de dados | PostgreSQL dentro da VPS | R$ 0 adicional | Sim | docker |
| Banco de dados | Supabase (organização no plano **free**) | R$ 0 | Projeto `palacio-quant-ai` ativo; uso pela produção atual NÃO VERIFICADO | Supabase, leitura |
| Domínio | domínio **.com.br** da produção (API e site) | NÃO VERIFICADO (registrado fora da Hostinger) | **Sim** | `.env` da VPS (só o sufixo) |
| Domínio | `palaciodigital.tech` (Hostinger) | R$ 333,08/ano, já pago até 14/12/2027 | **Não**: não aponta para a VPS e não aparece na configuração da produção | Hostinger + DNS |
| Domínio | domínio `.online` (Hostinger, criado 17/12/2026) | R$ 188,08/ano | **Não**: outro projeto (custo compartilhado/alheio) | Hostinger |
| Hospedagem | Hospedagem Web Ilimitada | R$ 72,99/mês; vence 14/01, sem renovação | **Não** (o site do Palácio roda na VPS) | Hostinger |
| Hospedagem | Ecommerce Growth (teste) | R$ 24,99/mês, **renova automaticamente em 14/01** | **Não** (comércio eletrônico; outro projeto) | Hostinger |
| Front-end | Lovable | NÃO VERIFICADO | Editor do front-end | — |
| Auxiliares | Telegram, Binance pública, RSS de notícias | R$ 0 | Sim | código |

**Correção em relação à 24-L:** a 24-L somou os domínios da Hostinger (≈ R$ 43/mês) ao custo do Palácio. A
produção usa um domínio .com.br; os dois domínios da Hostinger não servem a produção. **Custo mensal comprovado
do Palácio: VPS R$ 108,99 + IA ≈ US$ 2,1 (≈ R$ 12) ≈ R$ 121/mês**, mais o domínio .com.br (NÃO VERIFICADO).

## 2. Consumo de IA por agente (desde o início do teste oficial, 16–17/12)

| Agente | Chamadas | Tokens | US$ | Observação |
|---|---|---|---|---|
| ORACLE | 50 | 198.104 | 0,0254 | bate a cota diária de 100 mil tokens às 14–15 h UTC (falha diária) |
| PULSE | 16 | 26.530 | 0,0042 | |
| CHALLENGER | 3 | 16.196 | 0,0418 | Sonnet; 3 reuniões em 2 dias |
| MAGNUS | 3 | 13.776 | 0,0359 | Sonnet |
| STRATEGIST | 3 | 11.948 | 0,0328 | Sonnet |
| SUPERVISOR | 3 | 14.998 | 0,0019 | Haiku |

O ORACLE gasta **70% dos tokens** e só **18% do custo**; os três agentes Sonnet custam **78%** do total com
12% das chamadas. Média desde 16/12: US$ 0,071/dia ⇒ **≈ US$ 2,1/mês** (teto configurado: US$ 0,50/dia, US$ 5/mês).

## 3. Cortes propostos (nenhum executado)

| # | Proposta | Economia | Risco | Precisa de autorização |
|---|---|---|---|---|
| 1 | Não renovar a Hospedagem Web Ilimitada (já sem renovação) | R$ 72,99/mês a partir de 14/01 | nenhum para o Palácio | já é o estado atual: só confirmar |
| 2 | Desligar a renovação automática do Ecommerce Growth antes de 14/01, se não for usado por outro projeto | R$ 24,99/mês | afeta outro projeto, se existir | **Sim (dono)** |
| 3 | Não renovar `palaciodigital.tech` em 12/2027, se continuar sem uso | R$ 333,08/ano | perder o nome | Sim, em 2027 |
| 4 | ORACLE otimizado (uma chamada para BTC+ETH, só notícias novas) | 31–65% dos tokens do ORACLE (replay) | integração | Sim (após o teste oficial) |
| 5 | Triagem por regras no lugar da IA nas horas sem notícia nova (62 de 112 reuniões) | chamadas do ORACLE nessas horas | perda de nuance (ver MEGA_BRAIN.md) | Sim |
| 6 | Conselho Sonnet só quando houver episódio novo (já é assim) | — | — | — |

**VPS:** é o único custo fixo essencial. Vence em 14/01/2027 e **não renova sozinha**: sem renovação o teste
oficial (que termina em 15/01) perde a infraestrutura um dia antes. Decisão exclusiva do dono.

## 4. Cenários de orçamento de IA (simulação; nenhum aumento autorizado)

Preços: Haiku US$ 0,10/0,50 e Sonnet US$ 2/10 por milhão de tokens (entrada/saída). Reunião completa do
conselho ≈ US$ 0,037 (média observada: Haiku SUPERVISOR + 3 Sonnet); ORACLE atual ≈ US$ 0,0005 por chamada.

| Orçamento/mês | O que permite | O que muda em relação ao atual | Como medir o benefício |
|---|---|---|---|
| **US$ 5 (atual)** | consumo observado (≈ US$ 2,1) com folga de 2,4×; ORACLE otimizado elimina a falha diária sem gastar mais | nada; folga para ≈ 75 reuniões extras do conselho/mês | decisões alteradas pela IA (hoje 0 de 14) |
| US$ 10 | conselho em **todas** as horas com sinal de TREND (≈ 150/mês) | mais deliberações, mesma regra de risco | comparação pareada IA × regras nas mesmas horas, critério pré-registrado |
| US$ 20 | sombra de IA (conselho Haiku) em todas as 24 h/dia para medir divergência | medição, não decisão | taxa de divergência e acerto das divergências após 24 h |
| US$ 50 | Sonnet no ORACLE/PULSE + conselho completo por hora | qualidade de leitura de notícia | precisão direcional das notas contra o retorno de 24 h (com taxa base) |
| US$ 100 | experimentos paralelos (vários prompts/modelos) | pesquisa | só tem valor com protocolo pré-registrado e dados novos |

**Conclusão de custo:** a evidência atual (IA mudou 0 de 14 decisões; conselho Mega Brain sem IA paga, ver
MEGA_BRAIN.md) **não justifica aumento**. O primeiro passo útil é gratuito: corrigir o ORACLE dentro dos US$ 5.
Um aumento só faria sentido depois de um experimento com critério pré-registrado mostrando que a IA muda decisões
para melhor.

## 5. Recursos da VPS (leitura em 17/12 22:01 UTC)
- 2 vCPU, 7,9 GB RAM (≈ 6,0 GB disponíveis), carga média 0,06–0,09.
- Maiores consumidores: Ollama 230 MB (sem modelo em execução), worker 178 MB, API 117 MB, Telegram 102 MB.
- Há folga de memória, mas **2 vCPU** limitam IA local: na sombra 24-K o qwen2.5:3b levou 88–200 s por papel.
