# Custo real e viabilidade econômica (Missões 1–2 de custo e Missão 5)

## 1. Disponibilidade de orçamento e controle de gastos (verificado antes de qualquer chamada)
Consulta SOMENTE LEITURA à tabela `ai_calls` da produção (18/12/2026):
| Dia (UTC) | Haiku (US$) | Sonnet (US$) | Total | Chamadas |
|---|---|---|---|---|
| 15/12 | 0,0241 | 0,4300 | **0,4541** | 90 |
| 16/12 | 0,0153 | 0,0361 | 0,0514 | 37 |
| 17/12 | 0,0162 | 0,0743 | 0,0905 | 41 |
| 18/12 (parcial) | 0,0066 | 0 | 0,0066 | 14 |
| **Mês até agora** | | | **0,6027** | |
* Folga hoje: US$ 0,50 − 0,007 = US$ 0,49; folga do mês: US$ 5 − 0,60 = **US$ 4,40**. Há orçamento.
* **Atenção:** em 15/12 a produção sozinha usou US$ 0,454 (91% do teto diário). Por isso o runner exige que o consumo da produção do dia seja informado e mantém margem de US$ 0,10; **não execute a avaliação em dia em que a produção esteja alta**.
* Run-rate de produção em regime (16–17/12): US$ 0,05–0,09/dia ⇒ ≈ US$ 1,5–2,7/mês; incluindo 15/12, a média dos 4 dias é US$ 0,15/dia ⇒ ≈ US$ 4,5/mês (próximo do teto de US$ 5). **A causa da diferença de 15/12 não foi investigada.**
* **Sonnet = 90% do gasto de IA** (US$ 0,54 de 0,60) com apenas 48 das 182 chamadas.
* Controle de gastos da **avaliação**: 10 testes automatizados (ver `INTELIGENCIA_6_AGENTES.md`). O controle de gastos **da produção** (`gateway.py`: teto diário/mensal reservado no banco antes de cada chamada) foi lido no código, **não** foi testado com chamadas reais por mim.

## 2. Custo da avaliação
| Item | Valor | Natureza |
|---|---|---|
| Gasto real até agora | **US$ 0,00** (nenhuma chamada: sem credencial) | MEDIDO |
| Pior caso (reserva por chamada: 1 token/2 caracteres + 400 tokens de saída) | US$ 0,305 para 1.170 chamadas | ESTIMADO, teste automatizado garante < US$ 0,84 |
| Esperado (≈ 3,2 caracteres/token, 150 tokens de saída) | ≈ US$ 0,13 | ESTIMADO |
| Autorizado | US$ 0,84 adicional; parcela diária padrão US$ 0,10 ⇒ **2 a 4 dias** | — |

## 3. Viabilidade econômica (Missão 5) — sem presumir rentabilidade
Premissas herdadas (câmbio R$ 5,72/US$ e preço da VPS **não verificados hoje**): capital R$ 500; VPS R$ 108,99/mês.
| Categoria | Item | Valor mensal |
|---|---|---|
| **Pesquisa (pontual, não recorrente)** | avaliação Haiku 24-T | ≤ US$ 0,84 ≈ R$ 4,8 uma vez (esperado ≈ R$ 0,75); horas de desenvolvimento **não contadas** |
| **Compartilhado** | VPS (hospeda produção, teste oficial de 30 dias, serviços de apoio; a sombra seria só mais um processo) | R$ 108,99 |
| **Compartilhado — NÃO VERIFICADO** | domínio, Lovable/Supabase, outros planos | desconhecido |
| **Diretamente atribuível à operação** | IA da produção | medido US$ 0,05–0,15/dia ≈ R$ 9–26/mês (teto de política US$ 5 ≈ R$ 28,6) |
| | taxas+derrapagem | 0,15%/lado ⇒ 0,3% do valor negociado por ida-e-volta |
Com R$ 500: custo fixo + IA ≈ R$ 118–135/mês ≈ **24–27% do capital por mês** só para empatar (≈ 20 operações a 10% de posição acrescentam ≈ R$ 1,5 a 3, conforme contem lado ou ida-e-volta). Atribuir toda a VPS a uma carteira de R$ 500 é o que a torna inviável; atribuir só a fatia usada pela sombra (processo de ≈ 0,3 s por hora) a faria desprezível, mas a VPS é paga por inteiro de qualquer forma — **a atribuição é uma decisão contábil, não técnica**.

### Alternativas de redução de custo (HIPÓTESES; nenhuma aplicada)
| Alternativa | Efeito esperado | Risco/limite |
|---|---|---|
| Rotear CHALLENGER/STRATEGIST/MAGNUS de Sonnet para Haiku | corta ≈ 90% do custo de IA (Sonnet é 90% do gasto) | **qualidade desconhecida** — só a avaliação com os dois modelos diria; esta fase autoriza só Haiku |
| Convocar menos reuniões quando não há evento (gating) | proporcional ao corte de chamadas | pode perder reação a evento; já há `wait_sem_evento` (256 de 284 oportunidades) — efeito do gating atual não medido |
| Usar a Ollama local para tarefas de baixo risco | custo de API zero | mediana 130 s/resposta, 1,2 CPU em rajadas; qualidade não medida (bateria pronta para medir se autorizado) |
| Cache de prompt | reduz entrada repetida | viabilidade para Haiku/Sonnet nos tamanhos reais **não verificada** |
| VPS menor/outra hospedagem após 14/01/2027 | corta o maior custo fixo | preços **não verificados**; migração é risco de estabilidade; decisão do fundador |
| Aumentar capital | dilui o custo fixo (R$ 109 = 1% do patrimônio em ≈ R$ 10,9 mil) | aumenta o risco absoluto; **não** é recomendação |
Nenhuma dessas medidas "torna lucrativo": nada aqui prevê retorno.
